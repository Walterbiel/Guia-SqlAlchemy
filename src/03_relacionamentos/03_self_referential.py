# ============================================================
# Relacionamentos — Self-Referential (Auto-relacionamento)
# ============================================================
# Uma tabela que referencia ela mesma.
# Casos de uso clássicos:
#   - Hierarquia de categorias (categoria → subcategoria)
#   - Organograma (gerente → subordinado)
#   - Comentários com respostas
#   - Árvore de departamentos
# ============================================================

from sqlalchemy import create_engine, String, Integer, ForeignKey, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    Session,
    selectinload,
)


class Base(DeclarativeBase):
    pass


# ── 1. Hierarquia de Categorias ──────────────────────────────
class Categoria(Base):
    """
    Uma categoria pode ter uma categoria pai (parent)
    e várias categorias filhas (subcategorias).

    Estrutura:
      Eletrônicos
        └── Computadores
              ├── Notebooks
              └── Desktops
        └── Smartphones
    """
    __tablename__ = "categorias"

    id:   Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str]      = mapped_column(String(100), nullable=False)

    # A FK aponta para a própria tabela!
    # nullable=True porque a raiz não tem pai
    pai_id: Mapped[int | None] = mapped_column(ForeignKey("categorias.id"), nullable=True)

    # Relacionamento para o pai (muitos-para-um com a própria tabela)
    # remote_side=[id] diz: "o lado 'distante' deste relacionamento é o id"
    pai: Mapped["Categoria | None"] = relationship(
        "Categoria",
        back_populates="filhas",
        remote_side="Categoria.id",  # O "um" é o id desta mesma tabela
        foreign_keys=[pai_id],
    )

    # Relacionamento para as filhas (um-para-muitos com a própria tabela)
    filhas: Mapped[list["Categoria"]] = relationship(
        "Categoria",
        back_populates="pai",
        foreign_keys=[pai_id],         # Qual FK define esse relacionamento
        cascade="all, delete-orphan",
    )

    @property
    def nivel(self) -> int:
        """Conta quantos níveis acima desta categoria existem."""
        nivel = 0
        atual = self
        while atual.pai is not None:
            nivel += 1
            atual = atual.pai
        return nivel

    def __repr__(self) -> str:
        return f"<Categoria(id={self.id}, nome='{self.nome}', pai_id={self.pai_id})>"


# ── 2. Organograma de Funcionários ───────────────────────────
class Funcionario(Base):
    """
    Um funcionário pode ter um gerente (que também é funcionário)
    e pode ser gerente de outros funcionários.
    """
    __tablename__ = "funcionarios"

    id:     Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:   Mapped[str]      = mapped_column(String(100), nullable=False)
    cargo:  Mapped[str]      = mapped_column(String(100), nullable=False)
    salario: Mapped[float]   = mapped_column(nullable=False)

    # FK para o gerente (que também é um funcionário)
    gerente_id: Mapped[int | None] = mapped_column(
        ForeignKey("funcionarios.id"),
        nullable=True,  # CEO não tem gerente
    )

    # Navegação para o gerente
    gerente: Mapped["Funcionario | None"] = relationship(
        "Funcionario",
        back_populates="subordinados",
        remote_side="Funcionario.id",
        foreign_keys=[gerente_id],
    )

    # Navegação para os subordinados
    subordinados: Mapped[list["Funcionario"]] = relationship(
        "Funcionario",
        back_populates="gerente",
        foreign_keys=[gerente_id],
    )

    def __repr__(self) -> str:
        return f"<Funcionario(nome='{self.nome}', cargo='{self.cargo}')>"


# ── Setup ────────────────────────────────────────────────────
engine = create_engine("sqlite:///./dados/self_referential.db", echo=False)
Base.metadata.create_all(engine)


# ── Criando hierarquia de categorias ─────────────────────────
with Session(engine) as session:

    # Categorias raiz (sem pai)
    eletronicos = Categoria(nome="Eletrônicos")
    moda        = Categoria(nome="Moda")

    # Subcategorias de Eletrônicos
    computadores  = Categoria(nome="Computadores", pai=eletronicos)
    smartphones   = Categoria(nome="Smartphones",  pai=eletronicos)

    # Sub-subcategorias de Computadores
    notebooks = Categoria(nome="Notebooks", pai=computadores)
    desktops  = Categoria(nome="Desktops",  pai=computadores)

    # Subcategorias de Moda
    masculino = Categoria(nome="Masculino", pai=moda)
    feminino  = Categoria(nome="Feminino",  pai=moda)

    session.add_all([eletronicos, moda])
    session.commit()
    print("✅ Hierarquia de categorias criada!")


# ── Navegando na hierarquia ───────────────────────────────────
def imprimir_arvore(categoria: Categoria, nivel: int = 0) -> None:
    """Imprime a árvore de categorias de forma visual."""
    prefixo = "  " * nivel + ("└── " if nivel > 0 else "")
    print(f"{prefixo}{categoria.nome}")
    for filha in categoria.filhas:
        imprimir_arvore(filha, nivel + 1)


with Session(engine) as session:
    # Carrega as categorias raiz com todas as filhas de uma vez
    stmt = (
        select(Categoria)
        .where(Categoria.pai_id.is_(None))  # Apenas as raízes
        .options(
            selectinload(Categoria.filhas)
            .selectinload(Categoria.filhas)  # Dois níveis de profundidade
            .selectinload(Categoria.filhas)  # Três níveis
        )
    )
    raizes = session.scalars(stmt).all()

    print("\n🌳 Árvore de Categorias:")
    for raiz in raizes:
        imprimir_arvore(raiz)

    # Navegando para cima (filho → pai → avô)
    notebooks_db = session.scalars(
        select(Categoria).where(Categoria.nome == "Notebooks")
        .options(
            selectinload(Categoria.pai).selectinload(Categoria.pai)
        )
    ).first()

    if notebooks_db:
        print(f"\n🔍 Caminho de '{notebooks_db.nome}':")
        atual = notebooks_db
        caminho = []
        while atual is not None:
            caminho.append(atual.nome)
            atual = atual.pai
        print(" → ".join(reversed(caminho)))


# ── Criando organograma ───────────────────────────────────────
with Session(engine) as session:

    ceo = Funcionario(nome="Maria Silva",   cargo="CEO",              salario=50000)
    cto = Funcionario(nome="João Santos",   cargo="CTO",              salario=35000, gerente=ceo)
    cfo = Funcionario(nome="Ana Pereira",   cargo="CFO",              salario=35000, gerente=ceo)
    dev1 = Funcionario(nome="Carlos Dev",  cargo="Dev Senior",        salario=15000, gerente=cto)
    dev2 = Funcionario(nome="Lucia Dev",   cargo="Dev Junior",        salario=8000,  gerente=cto)

    session.add(ceo)
    session.commit()
    print("\n✅ Organograma criado!")

    # Consultando subordinados do CTO
    cto_db = session.scalars(
        select(Funcionario)
        .where(Funcionario.cargo == "CTO")
        .options(selectinload(Funcionario.subordinados))
    ).first()

    if cto_db:
        print(f"\n👤 Gerente: {cto_db.nome} ({cto_db.cargo})")
        print(f"   Gerente do {cto_db.nome}: {cto_db.gerente.nome}")
        print(f"   Subordinados diretos:")
        for sub in cto_db.subordinados:
            print(f"     → {sub.nome} ({sub.cargo}) — R$ {sub.salario:,.2f}")


# ── 💡 O que acontece se esquecer remote_side? ───────────────
# O SQLAlchemy não sabe qual é o "lado um" e o "lado muitos"
# quando a FK aponta para a própria tabela.
# remote_side=[id] resolve a ambiguidade dizendo:
# "o id É o lado remoto (pai) — o pai_id é o lado local (filho)"
# Sem isso, você recebe: AmbiguousForeignKeysError

print("\n✅ Self-Referential demonstrado!")
