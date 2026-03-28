# ============================================================
# Queries Avançadas — Filtros, JOINs, agregações e subqueries
# ============================================================
# Cobrimos aqui as operações mais comuns e poderosas do ORM:
#   - Filtros compostos (AND, OR, NOT, IN, LIKE, BETWEEN)
#   - ORDER BY, LIMIT, OFFSET (paginação)
#   - JOINs (inner, left, outer)
#   - Agregações (COUNT, SUM, AVG, MAX, MIN) com GROUP BY
#   - Subqueries e EXISTS
#   - Window Functions
# ============================================================

from decimal import Decimal
from sqlalchemy import (
    create_engine, String, Integer, Numeric, Float, ForeignKey,
    select, func, and_, or_, not_,   # Operadores lógicos
    desc, asc,                        # Ordenação
    exists,                           # Subquery EXISTS
    case,                             # CASE WHEN
    over,                             # Window Functions
    literal_column,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session


class Base(DeclarativeBase):
    pass


class Departamento(Base):
    __tablename__ = "departamentos"
    id:   Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    funcionarios: Mapped[list["Funcionario"]] = relationship("Funcionario", back_populates="depto")

class Funcionario(Base):
    __tablename__ = "funcionarios"
    id:           Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:         Mapped[str]   = mapped_column(String(100), nullable=False)
    cargo:        Mapped[str]   = mapped_column(String(100), nullable=False)
    salario:      Mapped[float] = mapped_column(Float, nullable=False)
    depto_id:     Mapped[int]   = mapped_column(ForeignKey("departamentos.id"), nullable=False)
    depto: Mapped["Departamento"] = relationship("Departamento", back_populates="funcionarios")

    def __repr__(self) -> str:
        return f"<Func(nome='{self.nome}', cargo='{self.cargo}', salario={self.salario})>"


# ── Setup com dados de exemplo ────────────────────────────────
engine = create_engine("sqlite:///./dados/queries.db", echo=False)
Base.metadata.create_all(engine)

with Session(engine) as session:
    ti  = Departamento(nome="TI")
    fin = Departamento(nome="Financeiro")
    rh  = Departamento(nome="RH")

    funcionarios = [
        Funcionario(nome="Alice",   cargo="Dev Senior",   salario=15000, depto=ti),
        Funcionario(nome="Bruno",   cargo="Dev Junior",   salario=6000,  depto=ti),
        Funcionario(nome="Carla",   cargo="Dev Senior",   salario=14000, depto=ti),
        Funcionario(nome="Diego",   cargo="Analista",     salario=9000,  depto=fin),
        Funcionario(nome="Eva",     cargo="Analista",     salario=8500,  depto=fin),
        Funcionario(nome="Felipe",  cargo="Gerente",      salario=22000, depto=fin),
        Funcionario(nome="Gabi",    cargo="Recrutadora",  salario=7000,  depto=rh),
        Funcionario(nome="Henrique",cargo="Coordenador",  salario=12000, depto=rh),
    ]
    session.add_all([ti, fin, rh] + funcionarios)
    session.commit()
    print("✅ Dados de exemplo criados!")


# ── 1. Filtros Compostos ──────────────────────────────────────
print("\n" + "=" * 55)
print("1. FILTROS COMPOSTOS")
print("=" * 55)

with Session(engine) as session:

    # AND implícito — múltiplos .where() são combinados com AND
    seniors_ti = session.scalars(
        select(Funcionario)
        .where(Funcionario.cargo == "Dev Senior")
        .where(Funcionario.depto_id == 1)
    ).all()
    print(f"Dev Seniors no TI: {[f.nome for f in seniors_ti]}")

    # AND explícito — mais claro quando há muitas condições
    resultado_and = session.scalars(
        select(Funcionario).where(
            and_(
                Funcionario.salario > 10000,
                Funcionario.cargo.like("%Senior%"),  # LIKE — contém "Senior"
            )
        )
    ).all()
    print(f"Salário>10k E Senior: {[f.nome for f in resultado_and]}")

    # OR — qualquer uma das condições
    resultado_or = session.scalars(
        select(Funcionario).where(
            or_(
                Funcionario.cargo == "Gerente",
                Funcionario.salario > 13000,
            )
        )
    ).all()
    print(f"Gerentes OU salário>13k: {[f.nome for f in resultado_or]}")

    # IN — valor em uma lista
    nomes_especificos = session.scalars(
        select(Funcionario).where(
            Funcionario.nome.in_(["Alice", "Bruno", "Felipe"])
        )
    ).all()
    print(f"Nomes específicos: {[f.nome for f in nomes_especificos]}")

    # NOT IN
    nao_ti = session.scalars(
        select(Funcionario).where(
            Funcionario.depto_id.not_in([1])  # Não é do TI (id=1)
        )
    ).all()
    print(f"Fora do TI: {[f.nome for f in nao_ti]}")

    # BETWEEN — intervalo de valores
    faixa_salarial = session.scalars(
        select(Funcionario).where(
            Funcionario.salario.between(8000, 12000)
        )
    ).all()
    print(f"Salário entre 8k-12k: {[f.nome for f in faixa_salarial]}")

    # IS NULL / IS NOT NULL
    sem_cargo = session.scalars(
        select(Funcionario).where(Funcionario.cargo.is_(None))
    ).all()
    print(f"Sem cargo: {len(sem_cargo)} (esperado: 0)")


# ── 2. Ordenação e Paginação ──────────────────────────────────
print("\n" + "=" * 55)
print("2. ORDENAÇÃO E PAGINAÇÃO")
print("=" * 55)

with Session(engine) as session:

    # ORDER BY simples
    por_salario = session.scalars(
        select(Funcionario)
        .order_by(desc(Funcionario.salario))  # Maior salário primeiro
    ).all()
    print("Top 3 maiores salários:")
    for f in por_salario[:3]:
        print(f"  {f.nome}: R$ {f.salario:,.2f}")

    # Ordenação múltipla
    por_depto_salario = session.scalars(
        select(Funcionario)
        .order_by(
            asc(Funcionario.depto_id),       # Primeiro por depto
            desc(Funcionario.salario),        # Depois por salário desc
        )
    ).all()

    # Paginação com LIMIT e OFFSET
    pagina = 1
    tamanho = 3
    paginado = session.scalars(
        select(Funcionario)
        .order_by(Funcionario.id)
        .limit(tamanho)
        .offset((pagina - 1) * tamanho)  # Fórmula: (página - 1) * tamanho
    ).all()
    print(f"\nPágina {pagina} ({tamanho} por página): {[f.nome for f in paginado]}")


# ── 3. JOINs ─────────────────────────────────────────────────
print("\n" + "=" * 55)
print("3. JOINs")
print("=" * 55)

with Session(engine) as session:

    # INNER JOIN — SQLAlchemy detecta a FK automaticamente!
    resultado_join = session.execute(
        select(
            Funcionario.nome,
            Funcionario.salario,
            Departamento.nome.label("departamento"),  # .label() renomeia a coluna
        )
        .join(Funcionario.depto)  # Usa o relationship — SQLAlchemy monta o JOIN
        .order_by(Departamento.nome, desc(Funcionario.salario))
    ).all()

    print("Funcionários com departamento:")
    for linha in resultado_join:
        print(f"  {linha.nome} | {linha.departamento} | R$ {linha.salario:,.2f}")

    # LEFT JOIN — inclui departamentos SEM funcionários
    depto_count = session.execute(
        select(
            Departamento.nome.label("departamento"),
            func.count(Funcionario.id).label("total"),
        )
        .outerjoin(Funcionario, Funcionario.depto_id == Departamento.id)
        .group_by(Departamento.id)
        .order_by(desc("total"))
    ).all()

    print("\nFuncionários por departamento:")
    for linha in depto_count:
        print(f"  {linha.departamento}: {linha.total} funcionário(s)")


# ── 4. Agregações — GROUP BY e HAVING ────────────────────────
print("\n" + "=" * 55)
print("4. AGREGAÇÕES")
print("=" * 55)

with Session(engine) as session:

    resultado_agg = session.execute(
        select(
            Departamento.nome.label("departamento"),
            func.count(Funcionario.id).label("qtd_funcionarios"),
            func.avg(Funcionario.salario).label("media_salarial"),
            func.max(Funcionario.salario).label("maior_salario"),
            func.min(Funcionario.salario).label("menor_salario"),
            func.sum(Funcionario.salario).label("folha_total"),
        )
        .join(Funcionario.depto)
        .group_by(Departamento.id)
        .having(func.avg(Funcionario.salario) > 8000)  # HAVING filtra após agregação
        .order_by(desc("media_salarial"))
    ).all()

    print("Departamentos com média salarial > R$ 8.000:")
    for linha in resultado_agg:
        print(f"  {linha.departamento}:")
        print(f"    Funcionários: {linha.qtd_funcionarios}")
        print(f"    Média: R$ {linha.media_salarial:,.2f}")
        print(f"    Folha: R$ {linha.folha_total:,.2f}")


# ── 5. Subquery e EXISTS ──────────────────────────────────────
print("\n" + "=" * 55)
print("5. SUBQUERY E EXISTS")
print("=" * 55)

with Session(engine) as session:

    # EXISTS — verifica se existe algum registro correspondente
    # "Departamentos que têm pelo menos um funcionário com salário > 10k"
    subq = (
        select(Funcionario.id)
        .where(
            and_(
                Funcionario.depto_id == Departamento.id,
                Funcionario.salario > 10000,
            )
        )
        .correlate(Departamento)  # Correlaciona com a query principal
    )

    deptos_com_seniors = session.scalars(
        select(Departamento).where(exists(subq))
    ).all()
    print(f"Deptos com alguém ganhando >10k: {[d.nome for d in deptos_com_seniors]}")

    # Subquery escalar — retorna um único valor
    media_geral = select(func.avg(Funcionario.salario)).scalar_subquery()
    acima_media = session.scalars(
        select(Funcionario).where(Funcionario.salario > media_geral)
    ).all()
    print(f"Funcionários acima da média: {[f.nome for f in acima_media]}")


# ── 6. CASE WHEN ─────────────────────────────────────────────
print("\n" + "=" * 55)
print("6. CASE WHEN — CLASSIFICAÇÃO")
print("=" * 55)

with Session(engine) as session:

    faixa = case(
        (Funcionario.salario >= 15000, "Sênior A"),
        (Funcionario.salario >= 10000, "Sênior B"),
        (Funcionario.salario >= 7000,  "Pleno"),
        else_="Júnior",
    ).label("faixa_salarial")

    resultado_case = session.execute(
        select(Funcionario.nome, Funcionario.salario, faixa)
        .order_by(desc(Funcionario.salario))
    ).all()

    print("Classificação por faixa salarial:")
    for linha in resultado_case:
        print(f"  {linha.nome}: R$ {linha.salario:,.2f} → {linha.faixa_salarial}")


print("\n✅ Queries avançadas demonstradas!")
