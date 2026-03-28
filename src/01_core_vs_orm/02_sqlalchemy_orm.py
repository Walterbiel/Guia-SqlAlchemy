# ============================================================
# SQLAlchemy ORM — Camada de alto nível
# ============================================================
# No ORM você trabalha com CLASSES Python em vez de tabelas.
# Cada classe representa uma tabela, cada instância é uma linha.
#
# Vantagens do ORM sobre o Core:
#   ✅ Mais pythônico e legível
#   ✅ Relacionamentos automáticos entre objetos
#   ✅ Validação e lógica de negócio nas classes
#   ✅ Migrations com Alembic funcionam melhor com ORM
#
# Quando preferir o Core:
#   ✅ Queries muito complexas com muitos JOINs
#   ✅ Operações em lote de alto desempenho
#   ✅ Quando você já sabe exatamente o SQL que quer
# ============================================================

from sqlalchemy import create_engine, String, Integer, Float, ForeignKey
from sqlalchemy.orm import (
    DeclarativeBase,   # Classe base moderna (SQLAlchemy 2.0+)
    Mapped,            # Tipo que diz "este atributo é mapeado para uma coluna"
    mapped_column,     # Define uma coluna no ORM moderno
    relationship,      # Define relacionamento entre tabelas
    Session,           # Sessão — é como uma "transação" do ORM
)


# ── 1. Definindo a Base ──────────────────────────────────────
# Toda model (classe) precisa herdar de uma base comum.
# A Base registra todas as classes e sabe construir as tabelas.

class Base(DeclarativeBase):
    pass  # Apenas herda — a mágica está no DeclarativeBase


# ── 2. Definindo os Modelos (classes que viram tabelas) ──────

class Cliente(Base):
    """
    Representa a tabela 'clientes' no banco de dados.
    Cada instância de Cliente = uma linha na tabela.
    """
    __tablename__ = "clientes"  # Nome real da tabela no banco

    # Mapped[int] diz que 'id' é um inteiro mapeado para uma coluna
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    cidade: Mapped[str | None] = mapped_column(String(80))  # None = aceita NULL

    # Relacionamento: um cliente tem muitos pedidos
    # back_populates conecta os dois lados do relacionamento
    pedidos: Mapped[list["Pedido"]] = relationship("Pedido", back_populates="cliente")

    def __repr__(self) -> str:
        """Representação legível do objeto — aparece no print()"""
        return f"<Cliente(id={self.id}, nome='{self.nome}', cidade='{self.cidade}')>"


class Pedido(Base):
    """
    Representa a tabela 'pedidos'.
    Cada pedido pertence a um cliente (relacionamento many-to-one).
    """
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    produto: Mapped[str] = mapped_column(String(200), nullable=False)
    valor: Mapped[float] = mapped_column(Float, nullable=False)

    # Chave estrangeira — liga pedido ao cliente
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), nullable=False)

    # Relacionamento inverso: cada pedido tem um cliente
    cliente: Mapped["Cliente"] = relationship("Cliente", back_populates="pedidos")

    def __repr__(self) -> str:
        return f"<Pedido(id={self.id}, produto='{self.produto}', valor={self.valor})>"


# ── 3. Criando engine e tabelas ──────────────────────────────
engine = create_engine(
    "sqlite:///./dados/orm_exemplo.db",
    echo=True,   # Mostra o SQL gerado — ótimo para estudo
    future=True,
)

# Cria todas as tabelas registradas na Base
Base.metadata.create_all(engine)
print("✅ Tabelas criadas!")


# ── 4. Sessão — a forma de interagir com o banco no ORM ─────
# A Session é o coração do ORM.
# Ela rastreia todos os objetos que você cria ou modifica
# e só envia as mudanças para o banco quando você faz commit.

with Session(engine) as session:

    # ── INSERT: criando objetos Python e salvando no banco ───
    # No ORM você NÃO escreve INSERT — você cria objetos!

    alice = Cliente(nome="Alice Souza", email="alice@email.com", cidade="São Paulo")
    bruno = Cliente(nome="Bruno Lima",  email="bruno@email.com",  cidade="Rio de Janeiro")
    carla = Cliente(nome="Carla Dias",  email="carla@email.com",  cidade="Belo Horizonte")

    # add() diz para a session rastrear esses objetos
    session.add(alice)
    session.add(bruno)
    session.add(carla)

    # Você também pode adicionar vários de uma vez
    # session.add_all([alice, bruno, carla])

    # flush() envia as mudanças para o banco SEM commitar
    # Útil quando você precisa dos IDs gerados antes do commit
    session.flush()

    print(f"\n✅ Alice recebeu ID automático: {alice.id}")

    # Agora criamos pedidos linkados aos clientes
    pedido1 = Pedido(produto="Notebook",  valor=4500.00, cliente_id=alice.id)
    pedido2 = Pedido(produto="Mouse",     valor=120.00,  cliente_id=alice.id)
    pedido3 = Pedido(produto="Monitor",   valor=1800.00, cliente_id=bruno.id)

    session.add_all([pedido1, pedido2, pedido3])

    # commit() confirma TUDO que está na session para o banco
    session.commit()
    print("✅ Todos os dados salvos com commit!")


# ── 5. SELECT com ORM — scalars() e all() ───────────────────
with Session(engine) as session:

    # Busca todos os clientes
    # select(Cliente) gera: SELECT * FROM clientes
    from sqlalchemy import select

    stmt = select(Cliente)
    clientes = session.scalars(stmt).all()
    # scalars() retorna os objetos Python (não tuplas cruas)

    print("\n📋 Todos os clientes:")
    for c in clientes:
        print(f"  {c}")  # Usa o __repr__ que definimos

    # Filtrando com WHERE
    stmt_sp = select(Cliente).where(Cliente.cidade == "São Paulo")
    clientes_sp = session.scalars(stmt_sp).all()

    print("\n📋 Clientes de São Paulo:")
    for c in clientes_sp:
        print(f"  {c.nome} → {c.email}")

    # Buscando um único objeto por chave primária
    # get() é mais eficiente que filter para busca por ID
    cliente_id_1 = session.get(Cliente, 1)
    print(f"\n🔍 Cliente com ID 1: {cliente_id_1}")

    # Acessando o relacionamento
    # Isso faz um SELECT adicional nos pedidos (lazy loading)
    if cliente_id_1:
        print(f"  Pedidos de {cliente_id_1.nome}:")
        for pedido in cliente_id_1.pedidos:
            print(f"    → {pedido.produto}: R$ {pedido.valor:.2f}")


# ── 6. UPDATE com ORM ────────────────────────────────────────
with Session(engine) as session:

    # Busca o objeto e modifica o atributo diretamente
    cliente = session.scalars(
        select(Cliente).where(Cliente.nome == "Alice Souza")
    ).first()

    if cliente:
        cliente.cidade = "Campinas"  # Apenas muda o atributo Python
        session.commit()             # ORM detecta a mudança e faz UPDATE
        print(f"\n✅ Cidade de Alice atualizada: {cliente.cidade}")


# ── 7. DELETE com ORM ────────────────────────────────────────
with Session(engine) as session:

    cliente = session.scalars(
        select(Cliente).where(Cliente.email == "carla@email.com")
    ).first()

    if cliente:
        session.delete(cliente)  # Marca para deleção
        session.commit()          # Executa o DELETE
        print("✅ Carla removida do banco")


# ── 💡 O que acontece se mudar Session por sessionmaker? ─────
# sessionmaker() cria uma "fábrica de sessions" configurada.
# Útil quando você usa a mesma config em múltiplos lugares.
#
# Exemplo:
#   from sqlalchemy.orm import sessionmaker
#   SessionLocal = sessionmaker(bind=engine, autocommit=False)
#   with SessionLocal() as session:
#       ...
#
# É o padrão usado em APIs (FastAPI, Flask).

print("\n✅ Exemplo ORM concluído!")
print("💡 Dica: Compare o SQL gerado com o do arquivo 01_sqlalchemy_core.py")
print("   O ORM gerou o mesmo SQL — mas você escreveu apenas Python!")
