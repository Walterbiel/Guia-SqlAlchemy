# ============================================================
# Performance — N+1 Problem e Estratégias de Loading
# ============================================================
# O problema N+1 é o erro de performance mais comum no ORM.
#
# Exemplo do N+1:
#   - 1 query para buscar 100 clientes
#   - 100 queries para buscar os pedidos de cada cliente
#   = 101 queries no total!
#
# Estratégias de loading:
#   lazy   → busca dados só quando você acessa o atributo
#   eager  → busca dados junto com o objeto principal
#   selectin → 1 query extra para todos os relacionados (melhor!)
#   joined  → JOIN na mesma query (bom para to-one)
#   noload  → nunca carrega (retorna lista vazia)
# ============================================================

import time
from sqlalchemy import create_engine, String, Integer, Float, ForeignKey, select, event
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship,
    Session, selectinload, joinedload, lazyload, noload,
)


class Base(DeclarativeBase):
    pass

class Depto(Base):
    __tablename__ = "deptos"
    id:   Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    funcs: Mapped[list["Func"]] = relationship("Func", back_populates="depto", lazy="select")

class Func(Base):
    __tablename__ = "funcs"
    id:       Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:     Mapped[str]   = mapped_column(String(100), nullable=False)
    salario:  Mapped[float] = mapped_column(Float, nullable=False)
    depto_id: Mapped[int]   = mapped_column(ForeignKey("deptos.id"), nullable=False)
    depto:    Mapped["Depto"] = relationship("Depto", back_populates="funcs")

engine = create_engine("sqlite:///./dados/performance.db", echo=False)
Base.metadata.create_all(engine)


# ── Contador de queries (para demonstrar o N+1) ───────────────
query_count = 0

@event.listens_for(engine, "before_cursor_execute")
def contar_queries(conn, cursor, statement, parameters, context, executemany):
    """
    Hook do SQLAlchemy que é chamado antes de cada query.
    Usamos para contar quantas queries estão sendo feitas.
    """
    global query_count
    query_count += 1


def resetar_contador():
    global query_count
    query_count = 0


# ── Criando dados de teste ────────────────────────────────────
with Session(engine) as session:
    deptos = [Depto(nome=f"Depto {i}") for i in range(1, 6)]  # 5 departamentos

    funcs = []
    for i, depto in enumerate(deptos):
        for j in range(1, 11):  # 10 funcionários por depto = 50 total
            funcs.append(Func(nome=f"Func {i*10+j}", salario=5000 + j * 1000, depto=depto))

    session.add_all(deptos + funcs)
    session.commit()
    print(f"✅ {len(deptos)} departamentos e {len(funcs)} funcionários criados!")


# ── 1. PROBLEMA N+1 — Lazy Loading sem cuidado ───────────────
print("\n" + "=" * 55)
print("1. PROBLEMA N+1 — LAZY LOADING INGÊNUO")
print("=" * 55)

with Session(engine) as session:
    resetar_contador()
    inicio = time.perf_counter()

    # 1 query para buscar os departamentos
    deptos = session.scalars(select(Depto)).all()

    # Para cada departamento: +1 query para buscar os funcionários
    # 5 deptos = 5 queries extras = 6 queries no total!
    for depto in deptos:
        total_salario = sum(f.salario for f in depto.funcs)  # Dispara 1 query!

    fim = time.perf_counter()
    print(f"  ❌ Queries executadas: {query_count}")
    print(f"  ⏱️  Tempo: {(fim - inicio)*1000:.2f}ms")
    print(f"  💡 Com 1000 deptos seriam {1 + 1000} queries!")


# ── 2. SOLUÇÃO: selectinload ──────────────────────────────────
print("\n" + "=" * 55)
print("2. SOLUÇÃO: selectinload")
print("=" * 55)

with Session(engine) as session:
    resetar_contador()
    inicio = time.perf_counter()

    # selectinload faz APENAS 2 queries:
    # Query 1: SELECT * FROM deptos
    # Query 2: SELECT * FROM funcs WHERE depto_id IN (1,2,3,4,5)
    deptos = session.scalars(
        select(Depto).options(selectinload(Depto.funcs))
    ).all()

    for depto in deptos:
        total_salario = sum(f.salario for f in depto.funcs)  # Sem query extra!

    fim = time.perf_counter()
    print(f"  ✅ Queries executadas: {query_count}")  # Apenas 2!
    print(f"  ⏱️  Tempo: {(fim - inicio)*1000:.2f}ms")
    print(f"  💡 Com 1000 deptos: ainda só 2 queries!")


# ── 3. joinedload — tudo em uma query só ─────────────────────
print("\n" + "=" * 55)
print("3. joinedload — JOIN em uma query")
print("=" * 55)

with Session(engine) as session:
    resetar_contador()
    inicio = time.perf_counter()

    # joinedload faz 1 query com JOIN:
    # SELECT deptos.*, funcs.* FROM deptos JOIN funcs ON ...
    # ⚠️ Cuidado: pode ser mais lento que selectinload
    # quando há muitos registros filhos (duplica as linhas do pai!)
    deptos = session.scalars(
        select(Depto).options(joinedload(Depto.funcs))
    ).unique().all()  # .unique() é necessário com joinedload!

    for depto in deptos:
        total_salario = sum(f.salario for f in depto.funcs)

    fim = time.perf_counter()
    print(f"  ✅ Queries executadas: {query_count}")  # Apenas 1!
    print(f"  ⏱️  Tempo: {(fim - inicio)*1000:.2f}ms")
    print(f"  ⚠️  Cuidado: joinedload duplica linhas do pai no resultado")
    print(f"  💡 Melhor para many-to-one (Func → Depto), não para one-to-many!")


# ── 4. Carregando many-to-one com joinedload (caso ideal) ────
print("\n" + "=" * 55)
print("4. joinedload — caso ideal (many-to-one)")
print("=" * 55)

with Session(engine) as session:
    resetar_contador()
    inicio = time.perf_counter()

    # Para many-to-one (cada Func tem 1 Depto), joinedload é perfeito
    # Não há duplicação de linhas porque é só 1 depto por func
    funcs = session.scalars(
        select(Func).options(joinedload(Func.depto))
    ).all()

    for f in funcs:
        _ = f.depto.nome  # Sem query extra!

    fim = time.perf_counter()
    print(f"  ✅ Queries para 50 funcs + deptos: {query_count}")
    print(f"  ⏱️  Tempo: {(fim - inicio)*1000:.2f}ms")


# ── 5. noload — nunca carrega o relacionamento ────────────────
print("\n" + "=" * 55)
print("5. noload — desabilitar carregamento")
print("=" * 55)

with Session(engine) as session:
    resetar_contador()

    # Útil quando você quer os dados do pai mas nunca dos filhos
    # Acesso a depto.funcs retorna [] sem query
    deptos = session.scalars(
        select(Depto).options(noload(Depto.funcs))
    ).all()

    print(f"  Queries: {query_count}")
    print(f"  Funcs do primeiro depto (noload): {deptos[0].funcs}")  # []
    print(f"  💡 noload é útil para serialização em APIs")


# ── 6. Resumo das estratégias ─────────────────────────────────
print("\n" + "=" * 55)
print("6. RESUMO — QUANDO USAR CADA ESTRATÉGIA")
print("=" * 55)
print("""
  lazy (select)  → Padrão. Use quando raramente acessa o relacionamento.

  selectinload   → ✅ MELHOR ESCOLHA para one-to-many em listas.
                   Faz apenas 2 queries independente do tamanho.

  joinedload     → ✅ MELHOR para many-to-one (ex: Pedido → Cliente).
                   1 query com JOIN. Cuidado com one-to-many (duplicação).

  noload         → Quando você NUNCA vai precisar do relacionamento.
                   Ex: serialização JSON onde o campo não aparece.

  raiseload      → Para desenvolvimento: levanta erro se tentar lazy load.
                   Detecta N+1 problems em testes!
""")

print("✅ Performance — Loading Strategies demonstrada!")
