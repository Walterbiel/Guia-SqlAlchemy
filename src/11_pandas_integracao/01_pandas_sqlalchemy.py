# ============================================================
# Integração SQLAlchemy + Pandas
# ============================================================
# SQLAlchemy e Pandas se integram nativamente.
# Use para:
#   - Ler dados do banco como DataFrame (análise)
#   - Salvar DataFrames de volta ao banco (ETL)
#   - Pipeline completo: banco → transformação → banco
#   - Relatórios e dashboards com dados relacionais
# ============================================================

import pandas as pd
import numpy as np
from decimal import Decimal
from sqlalchemy import create_engine, text, String, Integer, Float, Date, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from datetime import date


class Base(DeclarativeBase):
    pass


class Venda(Base):
    __tablename__ = "vendas"
    id:        Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    data:      Mapped[date]  = mapped_column(Date, nullable=False)
    produto:   Mapped[str]   = mapped_column(String(100), nullable=False)
    categoria: Mapped[str]   = mapped_column(String(50), nullable=False)
    regiao:    Mapped[str]   = mapped_column(String(50), nullable=False)
    qtd:       Mapped[int]   = mapped_column(Integer, nullable=False)
    preco:     Mapped[float] = mapped_column(Float, nullable=False)


engine = create_engine("sqlite:///./dados/pandas_sqlalchemy.db", echo=False)
Base.metadata.create_all(engine)


# ── 1. Criando dados de exemplo ───────────────────────────────
import random
random.seed(42)

with Session(engine) as session:
    from datetime import date, timedelta

    dados = []
    base_data = date(2024, 1, 1)
    produtos = [("Notebook", "Eletrônico", 4500), ("Mouse", "Eletrônico", 120),
                ("Camiseta", "Vestuário", 89), ("Tênis", "Calçados", 320)]
    regioes = ["SP", "RJ", "MG", "RS", "BA"]

    for i in range(500):
        produto, cat, preco_base = random.choice(produtos)
        dados.append(Venda(
            data=base_data + timedelta(days=random.randint(0, 364)),
            produto=produto,
            categoria=cat,
            regiao=random.choice(regioes),
            qtd=random.randint(1, 50),
            preco=preco_base * random.uniform(0.9, 1.1),
        ))

    session.add_all(dados)
    session.commit()
    print(f"✅ {len(dados)} vendas inseridas!")


# ============================================================
# 2. pd.read_sql — Lendo banco como DataFrame
# ============================================================
print("\n" + "=" * 55)
print("2. pd.read_sql — BANCO → DATAFRAME")
print("=" * 55)

with engine.connect() as conn:

    # ── Forma 1: SQL puro (mais controle) ────────────────────
    df_sql = pd.read_sql(
        sql="""
            SELECT
                data,
                produto,
                categoria,
                regiao,
                qtd,
                preco,
                qtd * preco AS receita
            FROM vendas
            ORDER BY data
        """,
        con=conn,
        parse_dates=["data"],  # Converte string → datetime automaticamente
    )

    print(f"  DataFrame shape: {df_sql.shape}")
    print(f"  Tipos das colunas:\n{df_sql.dtypes}\n")
    print(df_sql.head(3).to_string(index=False))

    # ── Forma 2: SQLAlchemy select() (mais seguro, evita SQL Injection) ─
    stmt = select(Venda).where(Venda.categoria == "Eletrônico")
    df_orm = pd.read_sql(stmt, con=conn, parse_dates=["data"])
    print(f"\n  Eletrônicos: {len(df_orm)} registros")

    # ── Forma 3: chunksize — ler em pedaços (datasets grandes) ──────────
    # Útil quando o DataFrame não cabe na memória de uma vez
    total_receita = 0.0
    for chunk in pd.read_sql("SELECT qtd * preco AS receita FROM vendas", con=conn, chunksize=100):
        total_receita += chunk["receita"].sum()
    print(f"\n  Receita total (leitura em chunks): R$ {total_receita:,.2f}")


# ============================================================
# 3. Análise com Pandas após leitura
# ============================================================
print("\n" + "=" * 55)
print("3. ANÁLISE COM PANDAS")
print("=" * 55)

with engine.connect() as conn:
    df = pd.read_sql("SELECT *, qtd * preco AS receita FROM vendas", con=conn, parse_dates=["data"])

    # Adiciona coluna de mês/ano para agrupamento
    df["mes_ano"] = df["data"].dt.to_period("M")

    # Receita por categoria
    receita_categoria = (
        df.groupby("categoria")["receita"]
        .agg(["sum", "mean", "count"])
        .rename(columns={"sum": "total", "mean": "media", "count": "qtd_vendas"})
        .sort_values("total", ascending=False)
    )
    print("  Receita por Categoria:")
    print(receita_categoria.to_string())

    # Top 3 regiões
    top_regioes = df.groupby("regiao")["receita"].sum().nlargest(3)
    print(f"\n  Top 3 regiões: {dict(top_regioes.apply(lambda x: f'R${x:,.0f}'))}")

    # Crescimento mensal
    mensal = df.groupby("mes_ano")["receita"].sum()
    crescimento = mensal.pct_change() * 100
    print(f"\n  Crescimento médio mensal: {crescimento.mean():.1f}%")


# ============================================================
# 4. DataFrame → Banco com to_sql()
# ============================================================
print("\n" + "=" * 55)
print("4. DataFrame → BANCO com to_sql()")
print("=" * 55)

# Criando DataFrame de resumo para salvar no banco
with engine.connect() as conn:
    df_fonte = pd.read_sql("SELECT *, qtd * preco AS receita FROM vendas", con=conn, parse_dates=["data"])

df_resumo = (
    df_fonte.groupby(["categoria", "regiao"])
    .agg(
        total_receita=("receita", "sum"),
        qtd_vendas=("id", "count"),
        ticket_medio=("receita", "mean"),
    )
    .round(2)
    .reset_index()
)

print(f"  DataFrame de resumo: {df_resumo.shape}")
print(df_resumo.head(5).to_string(index=False))

# Salvando o resumo de volta no banco
with engine.connect() as conn:
    df_resumo.to_sql(
        name="resumo_vendas",       # Nome da tabela destino
        con=conn,
        if_exists="replace",        # replace: substitui | append: adiciona | fail: erro
        index=False,                # False = não salva o índice do DataFrame como coluna
        chunksize=500,              # Insere em lotes de 500 (eficiente para grandes DFs)
        dtype={                     # Força tipos específicos do SQLAlchemy
            "total_receita": Float(),
            "ticket_medio":  Float(),
        },
    )
    conn.commit()
    print(f"\n  ✅ Tabela 'resumo_vendas' criada no banco!")

    # Verificando
    df_check = pd.read_sql("SELECT * FROM resumo_vendas", con=conn)
    print(f"  Verificação: {len(df_check)} linhas na tabela")


# ============================================================
# 5. Pipeline completo: Banco → Pandas → Transformação → Banco
# ============================================================
print("\n" + "=" * 55)
print("5. PIPELINE COMPLETO ETL")
print("=" * 55)

def pipeline_etl():
    """
    Exemplo de pipeline ETL completo usando SQLAlchemy + Pandas.

    EXTRACT  → Lê dados brutos do banco
    TRANSFORM → Aplica regras de negócio no Pandas
    LOAD     → Salva resultado processado de volta
    """

    with engine.connect() as conn:

        # ── EXTRACT ──────────────────────────────────────────
        df_raw = pd.read_sql(
            "SELECT *, qtd * preco AS receita FROM vendas",
            con=conn,
            parse_dates=["data"],
        )
        print(f"  [E] Extraídos: {len(df_raw):,} registros")

        # ── TRANSFORM ────────────────────────────────────────
        # 1. Remover outliers (receita > percentil 99)
        p99 = df_raw["receita"].quantile(0.99)
        df_limpo = df_raw[df_raw["receita"] <= p99].copy()

        # 2. Adicionar colunas derivadas
        df_limpo["ano_mes"] = df_limpo["data"].dt.strftime("%Y-%m")
        df_limpo["margem_estimada"] = df_limpo["receita"] * 0.35  # 35% de margem

        # 3. Agregar para relatório executivo
        df_resultado = (
            df_limpo.groupby(["ano_mes", "categoria"])
            .agg(
                receita_liquida=("receita", "sum"),
                margem_total=("margem_estimada", "sum"),
                volume=("qtd", "sum"),
                transacoes=("id", "count"),
            )
            .round(2)
            .reset_index()
        )

        print(f"  [T] Transformados: {len(df_resultado)} agregações")

        # ── LOAD ─────────────────────────────────────────────
        df_resultado.to_sql(
            "relatorio_executivo",
            con=conn,
            if_exists="replace",
            index=False,
        )
        conn.commit()
        print(f"  [L] Carregados: {len(df_resultado)} linhas em 'relatorio_executivo'")

        return df_resultado


resultado_etl = pipeline_etl()
print(f"\n  📊 Amostra do relatório executivo:")
print(resultado_etl.head(5).to_string(index=False))


# ── 💡 Dicas importantes ─────────────────────────────────────
print("""
  💡 Boas práticas — Pandas + SQLAlchemy:

  ✅ Use parse_dates=['coluna'] no read_sql para datas corretas
  ✅ Use chunksize para grandes datasets (evita OOM)
  ✅ Prefira if_exists='replace' em relatórios, 'append' em logs
  ✅ Especifique dtype={} para garantir tipos corretos no banco
  ✅ Use SQLAlchemy select() em vez de SQL string quando possível
     (evita SQL injection)
  ✅ Para análise ad-hoc, DuckDB é mais rápido que SQLite/PostgreSQL
     com DataFrames grandes
""")

print("✅ Integração Pandas + SQLAlchemy demonstrada!")
