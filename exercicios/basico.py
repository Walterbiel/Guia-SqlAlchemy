# ============================================================
# Exercícios — Nível Básico
# ============================================================
# Contexto: Você foi contratado pela livraria "Páginas & Cia"
# para criar o sistema de gestão de livros e clientes.
#
# Estes exercícios cobrem:
#   - Criação de modelos ORM
#   - Operações CRUD básicas
#   - Queries simples com filtros
# ============================================================

from sqlalchemy import create_engine, String, Integer, Float, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session

engine = create_engine("sqlite:///./dados/exercicios_basico.db", echo=False)


class Base(DeclarativeBase):
    pass


# ============================================================
# EXERCÍCIO 1 — Criar modelos ORM
# ============================================================
# A livraria precisa de um sistema com as seguintes tabelas:
#
# Tabela AUTOR:
#   - id (inteiro, chave primária, autoincrement)
#   - nome (texto, obrigatório, máx 150 chars)
#   - nacionalidade (texto, opcional)
#
# Tabela LIVRO:
#   - id (inteiro, chave primária, autoincrement)
#   - titulo (texto, obrigatório, máx 200 chars)
#   - preco (float, obrigatório)
#   - paginas (inteiro, obrigatório)
#   - autor_id (chave estrangeira para Autor)
#   - Relacionamento: cada livro tem um autor
#                     cada autor pode ter vários livros
#
# TODO: Implemente os modelos abaixo
# ============================================================

class Autor(Base):
    __tablename__ = "autores"
    # TODO: adicione os campos aqui

    def __repr__(self) -> str:
        return f"<Autor(nome='{self.nome}')>"


class Livro(Base):
    __tablename__ = "livros"
    # TODO: adicione os campos e relacionamentos aqui

    def __repr__(self) -> str:
        return f"<Livro(titulo='{self.titulo}', preco={self.preco})>"


Base.metadata.create_all(engine)


# ============================================================
# EXERCÍCIO 2 — Inserir dados com ORM
# ============================================================
# Insira os seguintes autores e livros:
#
# Autores:
#   - "Machado de Assis", brasileiro
#   - "Clarice Lispector", brasileira
#   - "Gabriel García Márquez", colombiano
#
# Livros (cada um com seu autor correto):
#   - "Dom Casmurro"          → Machado, R$ 39,90, 256 págs
#   - "Memórias Póstumas"     → Machado, R$ 44,90, 208 págs
#   - "A Hora da Estrela"     → Clarice, R$ 34,90, 96 págs
#   - "Perto do Coração Selvagem" → Clarice, R$ 38,90, 208 págs
#   - "Cem Anos de Solidão"   → García Márquez, R$ 59,90, 432 págs
#
# TODO: Implemente a inserção abaixo
# ============================================================

def inserir_dados():
    with Session(engine) as session:
        pass  # TODO: implemente aqui

# inserir_dados()


# ============================================================
# EXERCÍCIO 3 — Queries com filtros
# ============================================================
# Implemente as consultas abaixo usando SQLAlchemy ORM:
#
# 3a) Listar todos os livros em ordem de preço (mais caro primeiro)
# 3b) Buscar todos os livros do autor "Machado de Assis"
# 3c) Buscar livros com mais de 200 páginas
# 3d) Encontrar o livro mais barato da livraria
# 3e) Contar quantos livros cada autor tem
#
# TODO: Implemente as funções abaixo
# ============================================================

def livros_por_preco():
    """3a: Todos os livros ordenados por preço (mais caro primeiro)."""
    with Session(engine) as session:
        pass  # TODO


def livros_de_machado():
    """3b: Livros do Machado de Assis."""
    with Session(engine) as session:
        pass  # TODO


def livros_longos():
    """3c: Livros com mais de 200 páginas."""
    with Session(engine) as session:
        pass  # TODO


# ============================================================
# GABARITO — Exercício 1
# ============================================================

class AutorGabarito(Base):
    __tablename__ = "autores_gabarito"

    id:            Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:          Mapped[str]      = mapped_column(String(150), nullable=False)
    nacionalidade: Mapped[str|None] = mapped_column(String(100))

    # Um autor tem muitos livros
    livros: Mapped[list["LivroGabarito"]] = relationship(
        "LivroGabarito",
        back_populates="autor",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Autor(nome='{self.nome}', nacionalidade='{self.nacionalidade}')>"


class LivroGabarito(Base):
    __tablename__ = "livros_gabarito"

    id:        Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    titulo:    Mapped[str]   = mapped_column(String(200), nullable=False)
    preco:     Mapped[float] = mapped_column(Float, nullable=False)
    paginas:   Mapped[int]   = mapped_column(Integer, nullable=False)
    autor_id:  Mapped[int]   = mapped_column(ForeignKey("autores_gabarito.id"), nullable=False)

    autor: Mapped["AutorGabarito"] = relationship("AutorGabarito", back_populates="livros")

    def __repr__(self) -> str:
        return f"<Livro(titulo='{self.titulo}', preco={self.preco})>"


# ============================================================
# GABARITO — Exercício 2
# ============================================================

def gabarito_inserir_dados():
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        # Cria autores
        machado = AutorGabarito(nome="Machado de Assis",        nacionalidade="brasileiro")
        clarice = AutorGabarito(nome="Clarice Lispector",       nacionalidade="brasileira")
        garcia  = AutorGabarito(nome="Gabriel García Márquez",  nacionalidade="colombiano")

        # Cria livros associando ao autor (forma elegante!)
        machado.livros = [
            LivroGabarito(titulo="Dom Casmurro",      preco=39.90, paginas=256),
            LivroGabarito(titulo="Memórias Póstumas",  preco=44.90, paginas=208),
        ]
        clarice.livros = [
            LivroGabarito(titulo="A Hora da Estrela",            preco=34.90, paginas=96),
            LivroGabarito(titulo="Perto do Coração Selvagem",    preco=38.90, paginas=208),
        ]
        garcia.livros = [
            LivroGabarito(titulo="Cem Anos de Solidão", preco=59.90, paginas=432),
        ]

        session.add_all([machado, clarice, garcia])
        session.commit()
        print("✅ [Gabarito] Dados inseridos!")


# ============================================================
# GABARITO — Exercício 3
# ============================================================

def gabarito_livros_por_preco():
    """3a: Todos os livros ordenados por preço (mais caro primeiro)."""
    with Session(engine) as session:
        from sqlalchemy import desc
        livros = session.scalars(
            select(LivroGabarito).order_by(desc(LivroGabarito.preco))
        ).all()
        print("\n[3a] Livros por preço (mais caro primeiro):")
        for livro in livros:
            print(f"  R$ {livro.preco:.2f} — {livro.titulo}")


def gabarito_livros_de_machado():
    """3b: Livros do Machado de Assis."""
    with Session(engine) as session:
        autor = session.scalars(
            select(AutorGabarito).where(AutorGabarito.nome == "Machado de Assis")
        ).first()
        print(f"\n[3b] Livros de {autor.nome}:")
        for livro in autor.livros:
            print(f"  {livro.titulo}")


def gabarito_livros_longos():
    """3c: Livros com mais de 200 páginas."""
    with Session(engine) as session:
        livros = session.scalars(
            select(LivroGabarito).where(LivroGabarito.paginas > 200)
        ).all()
        print(f"\n[3c] Livros com mais de 200 páginas:")
        for livro in livros:
            print(f"  {livro.titulo} ({livro.paginas} págs)")


def gabarito_livro_mais_barato():
    """3d: Livro mais barato."""
    from sqlalchemy import func
    with Session(engine) as session:
        min_preco = session.scalar(select(func.min(LivroGabarito.preco)))
        livro = session.scalars(
            select(LivroGabarito).where(LivroGabarito.preco == min_preco)
        ).first()
        print(f"\n[3d] Livro mais barato: '{livro.titulo}' — R$ {livro.preco:.2f}")


def gabarito_livros_por_autor():
    """3e: Quantos livros cada autor tem."""
    from sqlalchemy import func
    with Session(engine) as session:
        resultado = session.execute(
            select(
                AutorGabarito.nome,
                func.count(LivroGabarito.id).label("total")
            )
            .join(LivroGabarito, LivroGabarito.autor_id == AutorGabarito.id)
            .group_by(AutorGabarito.id)
            .order_by(func.count(LivroGabarito.id).desc())
        ).all()
        print("\n[3e] Livros por autor:")
        for linha in resultado:
            print(f"  {linha.nome}: {linha.total} livro(s)")


# ── Executando o gabarito ─────────────────────────────────────
if __name__ == "__main__":
    gabarito_inserir_dados()
    gabarito_livros_por_preco()
    gabarito_livros_de_machado()
    gabarito_livros_longos()
    gabarito_livro_mais_barato()
    gabarito_livros_por_autor()
