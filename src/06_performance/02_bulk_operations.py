# ============================================================
# Performance — Bulk Operations e Connection Pool
# ============================================================
# Quando você precisa inserir/atualizar/deletar MUITOS registros,
# a abordagem convencional (session.add() em loop) é lenta.
#
# SQLAlchemy oferece operações em lote muito mais eficientes:
#   bulk_insert_mappings  → insere dicts sem criar objetos ORM
#   execute() com INSERT  → SQL direto para máxima performance
#   bulk_update_mappings  → atualiza em lote
#   Connection Pooling    → reutiliza conexões abertas
# ============================================================

import time
from sqlalchemy import create_engine, String, Integer, Float, text, insert, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session


class Base(DeclarativeBase):
    pass


class Transacao(Base):
    __tablename__ = "transacoes"
    id:       Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo:   Mapped[str]   = mapped_column(String(20), nullable=False)
    valor:    Mapped[float] = mapped_column(Float, nullable=False)
    status:   Mapped[str]   = mapped_column(String(20), nullable=False, default="pendente")


engine = create_engine(
    "sqlite:///./dados/bulk.db",
    echo=False,
    # ── Connection Pool ───────────────────────────────────────
    # pool_size: quantas conexões manter abertas permanentemente
    # max_overflow: quantas extras criar em picos de demanda
    # pool_timeout: segundos para esperar por uma conexão livre
    # pool_recycle: fecha e reabre conexões a cada N segundos
    #               (evita conexões "mortas" com o banco)
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800,  # 30 minutos
)

Base.metadata.create_all(engine)

N = 10_000  # Quantidade de registros para teste


# ── 1. FORMA LENTA — add() em loop ───────────────────────────
print("=" * 55)
print("COMPARAÇÃO DE PERFORMANCE — INSERÇÃO EM LOTE")
print("=" * 55)

with Session(engine) as session:
    inicio = time.perf_counter()

    for i in range(100):  # Apenas 100 para não demorar muito
        session.add(Transacao(
            codigo=f"TRX-{i:06d}",
            valor=float(i * 10.5),
        ))

    session.commit()
    fim = time.perf_counter()
    print(f"  1. add() em loop (100 registros): {(fim - inicio)*1000:.0f}ms")

# Limpa a tabela para o próximo teste
with engine.connect() as conn:
    conn.execute(text("DELETE FROM transacoes"))
    conn.commit()


# ── 2. FORMA INTERMEDIÁRIA — add_all() ───────────────────────
with Session(engine) as session:
    inicio = time.perf_counter()

    objetos = [
        Transacao(codigo=f"TRX-{i:06d}", valor=float(i * 10.5))
        for i in range(N)
    ]
    session.add_all(objetos)   # Adiciona todos de uma vez à session
    session.commit()           # Mas ainda envia linha por linha!

    fim = time.perf_counter()
    print(f"  2. add_all() ({N:,} registros): {(fim - inicio)*1000:.0f}ms")

with engine.connect() as conn:
    conn.execute(text("DELETE FROM transacoes"))
    conn.commit()


# ── 3. BULK INSERT — O mais rápido pelo ORM ──────────────────
with Session(engine) as session:
    inicio = time.perf_counter()

    # bulk_insert_mappings recebe lista de dicts — não cria objetos ORM
    # É muito mais rápido porque pula todo o overhead do ORM
    # ⚠️ Desvantagem: não dispara eventos do ORM nem valida com __init__
    session.bulk_insert_mappings(
        Transacao,
        [
            {"codigo": f"TRX-{i:06d}", "valor": float(i * 10.5), "status": "pendente"}
            for i in range(N)
        ]
    )
    session.commit()

    fim = time.perf_counter()
    print(f"  3. bulk_insert_mappings ({N:,} registros): {(fim - inicio)*1000:.0f}ms")

with engine.connect() as conn:
    conn.execute(text("DELETE FROM transacoes"))
    conn.commit()


# ── 4. INSERT direto via Core — O mais rápido de todos ───────
with engine.connect() as conn:
    inicio = time.perf_counter()

    # Usa execute() com insert() e lista de dicts
    # Não passa pelo ORM — vai direto para o banco
    # ✅ Máxima performance para inserção em lote
    conn.execute(
        insert(Transacao),
        [
            {"codigo": f"TRX-{i:06d}", "valor": float(i * 10.5), "status": "pendente"}
            for i in range(N)
        ]
    )
    conn.commit()

    fim = time.perf_counter()
    print(f"  4. Core INSERT execute() ({N:,} registros): {(fim - inicio)*1000:.0f}ms")


# ── 5. Bulk UPDATE em lote ────────────────────────────────────
print("\n" + "=" * 55)
print("BULK UPDATE")
print("=" * 55)

with Session(engine) as session:
    inicio = time.perf_counter()

    # Atualiza todos os status para "processado" em 1 query
    # É muito mais eficiente que buscar, modificar e commitar 1 a 1
    session.execute(
        update(Transacao)
        .where(Transacao.valor > 50000)  # Apenas os de alto valor
        .values(status="processado")
    )
    session.commit()

    fim = time.perf_counter()
    print(f"  UPDATE em lote: {(fim - inicio)*1000:.0f}ms")

    # Verificação
    from sqlalchemy import func, select
    total = session.scalar(select(func.count(Transacao.id)))
    processados = session.scalar(
        select(func.count(Transacao.id)).where(Transacao.status == "processado")
    )
    print(f"  Total: {total:,} | Processados: {processados:,}")


# ── 6. Connection Pool — visualizando o estado ───────────────
print("\n" + "=" * 55)
print("CONNECTION POOL")
print("=" * 55)

# O pool gerencia um conjunto de conexões abertas com o banco.
# Quando você precisa de uma conexão, ela é retirada do pool.
# Quando termina, é devolvida (não fechada).
# Isso evita o custo de abrir uma nova conexão a cada operação.

pool = engine.pool
print(f"  Pool Size (conexões permanentes): {engine.pool.size()}")
print(f"  Pool Timeout: 30s")
print(f"  Pool Recycle: 1800s (30 min)")

# Dicas de configuração para diferentes cenários:
print("""
  📋 Configuração recomendada por cenário:

  SQLite (dev/testes):
    pool_size=1 (SQLite não suporta múltiplas conexões simultâneas)

  PostgreSQL (pequena aplicação):
    pool_size=5, max_overflow=10

  PostgreSQL (alta carga / API):
    pool_size=20, max_overflow=40, pool_recycle=300

  Serverless / Lambda:
    use NullPool (cria/fecha conexão a cada request):
    from sqlalchemy.pool import NullPool
    engine = create_engine(url, poolclass=NullPool)
""")

print("✅ Bulk Operations e Connection Pool demonstrados!")
