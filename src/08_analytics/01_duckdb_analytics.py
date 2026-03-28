# ============================================================
# Bancos Analytics com SQLAlchemy — DuckDB, BigQuery, Redshift
# ============================================================
# Bancos OLAP (Online Analytical Processing) são otimizados para:
#   - Leitura de grandes volumes de dados
#   - Agregações e GROUP BY em bilhões de linhas
#   - Colunar storage (lê apenas as colunas necessárias)
#   - Integração com Pandas, Parquet, CSV, JSON
#
# ❌ NÃO são bons para:
#   - Muitas transações simultâneas (OLTP)
#   - Atualizações frequentes linha a linha
# ============================================================

import os
import pandas as pd
from sqlalchemy import create_engine, text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy import String, Integer, Float, Date


class Base(DeclarativeBase):
    pass


class VendaMensal(Base):
    """Tabela de fatos para análise de vendas."""
    __tablename__ = "vendas_mensais"

    id:           Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    ano:          Mapped[int]   = mapped_column(Integer, nullable=False)
    mes:          Mapped[int]   = mapped_column(Integer, nullable=False)
    produto:      Mapped[str]   = mapped_column(String(100), nullable=False)
    categoria:    Mapped[str]   = mapped_column(String(50), nullable=False)
    regiao:       Mapped[str]   = mapped_column(String(50), nullable=False)
    quantidade:   Mapped[int]   = mapped_column(Integer, nullable=False)
    receita:      Mapped[float] = mapped_column(Float, nullable=False)
    custo:        Mapped[float] = mapped_column(Float, nullable=False)


# ============================================================
# 1. DuckDB — O banco analytics embarcado
# ============================================================
# DuckDB é como o SQLite do analytics:
#   - Embarcado (sem servidor), corre localmente
#   - Colunar, muito rápido para agregações
#   - Lê Parquet, CSV, JSON nativamente
#   - Integração nativa com Pandas
#   - Ideal para análise exploratória e ETL local

print("=" * 55)
print("1. DuckDB — Analytics Embarcado")
print("=" * 55)

# Instalar: pip install duckdb duckdb-engine
engine_duck = create_engine(
    "duckdb:///./dados/analytics.duckdb",  # Arquivo DuckDB
    echo=False,
)

Base.metadata.create_all(engine_duck)

# Gerando dados de vendas para análise
import random
random.seed(42)

produtos = [
    ("Notebook",      "Eletrônico"),
    ("Mouse",         "Eletrônico"),
    ("Monitor",       "Eletrônico"),
    ("Camiseta",      "Vestuário"),
    ("Calça Jeans",   "Vestuário"),
    ("Tênis Running", "Calçados"),
]
regioes = ["Norte", "Sul", "Sudeste", "Centro-Oeste", "Nordeste"]

dados_vendas = []
for ano in [2022, 2023, 2024]:
    for mes in range(1, 13):
        for produto, categoria in produtos:
            for regiao in regioes:
                qtd = random.randint(10, 500)
                preco = random.uniform(50, 5000)
                margem = random.uniform(0.3, 0.7)
                dados_vendas.append({
                    "ano": ano,
                    "mes": mes,
                    "produto": produto,
                    "categoria": categoria,
                    "regiao": regiao,
                    "quantidade": qtd,
                    "receita": round(qtd * preco, 2),
                    "custo": round(qtd * preco * (1 - margem), 2),
                })

with Session(engine_duck) as session:
    session.bulk_insert_mappings(VendaMensal, dados_vendas)
    session.commit()
    print(f"  ✅ {len(dados_vendas):,} registros inseridos no DuckDB!")


# ── Queries analíticas no DuckDB ─────────────────────────────
with engine_duck.connect() as conn:

    # Query 1: Receita total por ano e categoria
    resultado1 = conn.execute(text("""
        SELECT
            ano,
            categoria,
            SUM(receita)    AS receita_total,
            SUM(quantidade) AS unidades,
            ROUND(SUM(receita) / SUM(quantidade), 2) AS ticket_medio
        FROM vendas_mensais
        GROUP BY ano, categoria
        ORDER BY ano, receita_total DESC
    """)).fetchall()

    print("\n  📊 Receita por ano e categoria:")
    ano_atual = None
    for linha in resultado1[:9]:  # Primeiras 9 linhas
        if linha.ano != ano_atual:
            print(f"\n    📅 Ano {linha.ano}:")
            ano_atual = linha.ano
        print(f"      {linha.categoria:15s}: R$ {linha.receita_total:>12,.0f} | {linha.unidades:>6,} un.")

    # Query 2: Window Function — crescimento MoM (Month over Month)
    resultado2 = conn.execute(text("""
        WITH vendas_mes AS (
            SELECT
                ano,
                mes,
                SUM(receita) AS receita
            FROM vendas_mensais
            WHERE ano = 2024
            GROUP BY ano, mes
        )
        SELECT
            ano,
            mes,
            receita,
            LAG(receita) OVER (ORDER BY mes) AS receita_mes_anterior,
            ROUND(
                (receita - LAG(receita) OVER (ORDER BY mes)) /
                LAG(receita) OVER (ORDER BY mes) * 100,
                1
            ) AS crescimento_pct
        FROM vendas_mes
        ORDER BY mes
    """)).fetchall()

    print("\n  📊 Crescimento mensal 2024 (MoM):")
    for linha in resultado2:
        cresc = f"{linha.crescimento_pct:+.1f}%" if linha.crescimento_pct else "  ---"
        print(f"    {linha.ano}/{linha.mes:02d}: R$ {linha.receita:>12,.0f}  {cresc}")

    # Query 3: DuckDB lendo CSV diretamente (sem tabela ORM!)
    # Esta é uma feature única do DuckDB
    # conn.execute(text("SELECT * FROM read_csv_auto('./dados/vendas.csv')"))

    # Query 4: Top 3 regiões por lucro
    resultado3 = conn.execute(text("""
        SELECT
            regiao,
            SUM(receita - custo) AS lucro_total,
            ROUND(SUM(receita - custo) / SUM(receita) * 100, 1) AS margem_pct
        FROM vendas_mensais
        GROUP BY regiao
        ORDER BY lucro_total DESC
        LIMIT 5
    """)).fetchall()

    print("\n  📊 Top 5 regiões por lucro:")
    for i, linha in enumerate(resultado3, 1):
        print(f"    {i}. {linha.regiao:15s}: R$ {linha.lucro_total:>12,.0f}  (margem: {linha.margem_pct:.1f}%)")


# ── DuckDB + Pandas — integração nativa ──────────────────────
print("\n  🐼 DuckDB + Pandas:")

with engine_duck.connect() as conn:
    # Lendo resultado direto para Pandas DataFrame
    df = pd.read_sql(
        "SELECT categoria, SUM(receita) AS receita FROM vendas_mensais GROUP BY categoria",
        con=conn,
    )
    print(f"  DataFrame criado: {df.shape[0]} linhas x {df.shape[1]} colunas")
    print(df.to_string(index=False))


# ============================================================
# 2. BigQuery — Referência de configuração
# ============================================================
print("\n" + "=" * 55)
print("2. Google BigQuery")
print("=" * 55)

print("""
  📦 Instalação:
    pip install sqlalchemy-bigquery google-cloud-bigquery

  🔗 URL de conexão:
    bigquery://seu-projeto/seu-dataset

  ⚙️  Engine:
    from google.oauth2 import service_account

    credenciais = service_account.Credentials.from_service_account_file(
        "credenciais/bigquery_key.json",
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )

    engine = create_engine(
        "bigquery://meu-projeto/meu-dataset",
        credentials_base=credenciais,
    )

  💡 Dicas BigQuery:
    - Particionamento por data é essencial (evita full scans caros)
    - Use clustering nas colunas de filtro frequente
    - AVOID SELECT * — especifique apenas as colunas que precisa
    - Use LIMIT no desenvolvimento (cobrado por bytes lidos!)
    - Salve resultados em tabelas temporárias para reutilizar
""")


# ============================================================
# 3. Redshift — Referência de configuração
# ============================================================
print("=" * 55)
print("3. Amazon Redshift")
print("=" * 55)

print("""
  📦 Instalação:
    pip install sqlalchemy-redshift redshift_connector

  🔗 URL de conexão:
    redshift+redshift_connector://usuario:senha@cluster.id.us-east-1.redshift.amazonaws.com:5439/banco

  ⚙️  Engine:
    engine = create_engine(
        os.getenv("REDSHIFT_URL"),
        connect_args={"sslmode": "verify-ca"},
    )

  💡 Dicas Redshift:
    - DISTKEY: coluna usada para distribuir dados pelos nós
    - SORTKEY: ordena dados no disco (acelera ORDER BY e range queries)
    - COPY command: melhor forma de carregar dados em massa (via S3)
    - VACUUM: reorganiza dados após DELETE/UPDATE pesados
    - Prefira Redshift Serverless para cargas variáveis

  ⚡ Comparação analítica:
    DuckDB     → Local, gratuito, perfeito para análise até ~50GB
    BigQuery   → Serverless, paga por query, escala para petabytes
    Redshift   → Cluster gerenciado, melhor para cargas previsíveis
    Snowflake  → Multi-cloud, separação storage/compute
""")

print("\n✅ Bancos Analytics demonstrados!")
