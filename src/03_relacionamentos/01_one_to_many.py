# ============================================================
# Relacionamentos — One-to-Many (Um para Muitos)
# ============================================================
# Um CLIENTE pode ter MUITOS PEDIDOS.
# Um PEDIDO pertence a apenas UM CLIENTE.
#
# No banco: tabela filha tem uma coluna com o ID da tabela pai
#           (chave estrangeira = ForeignKey)
#
# No ORM: usamos relationship() para navegar entre os objetos
# ============================================================

from decimal import Decimal
from sqlalchemy import create_engine, String, Integer, Numeric, ForeignKey, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    Session,
    selectinload,   # Estratégia de carregamento eficiente
    joinedload,     # Outra estratégia — veremos na seção de performance
)


class Base(DeclarativeBase):
    pass


# ── 1. Lado "Um" — Cliente ───────────────────────────────────
class Cliente(Base):
    __tablename__ = "clientes"

    id:    Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:  Mapped[str]      = mapped_column(String(100), nullable=False)
    email: Mapped[str]      = mapped_column(String(150), nullable=False, unique=True)

    # relationship() cria o atributo "pedidos" no objeto Cliente.
    # Quando você acessa cliente.pedidos, o ORM busca os pedidos no banco.
    #
    # back_populates="cliente" diz que o outro lado do relacionamento
    # está no atributo "cliente" da classe Pedido.
    #
    # cascade="all, delete-orphan" significa:
    #   - Se deletar o cliente, deleta os pedidos também
    #   - Se remover um pedido da lista, deleta-o do banco
    pedidos: Mapped[list["Pedido"]] = relationship(
        "Pedido",
        back_populates="cliente",
        cascade="all, delete-orphan",  # Deleção em cascata
        lazy="select",                 # Carrega pedidos só quando acessados
    )

    @property
    def total_gasto(self) -> Decimal:
        """Soma o valor de todos os pedidos do cliente."""
        return sum(p.valor for p in self.pedidos)

    def __repr__(self) -> str:
        return f"<Cliente(id={self.id}, nome='{self.nome}')>"


# ── 2. Lado "Muitos" — Pedido ────────────────────────────────
class Pedido(Base):
    __tablename__ = "pedidos"

    id:         Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    produto:    Mapped[str]     = mapped_column(String(200), nullable=False)
    valor:      Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # ForeignKey aponta para a coluna id da tabela clientes
    # Isso é o que o BANCO conhece — o relationship() é só para o Python
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), nullable=False)

    # Lado inverso do relacionamento
    # Um pedido tem UM cliente (many-to-one na direção inversa)
    cliente: Mapped["Cliente"] = relationship("Cliente", back_populates="pedidos")

    def __repr__(self) -> str:
        return f"<Pedido(id={self.id}, produto='{self.produto}', valor={self.valor})>"


# ── Setup ────────────────────────────────────────────────────
engine = create_engine("sqlite:///./dados/one_to_many.db", echo=False)
Base.metadata.create_all(engine)


# ── 3. Criando dados via relacionamento ──────────────────────
with Session(engine) as session:

    # Forma 1: Criar pedidos dentro do objeto cliente
    # O ORM preenche cliente_id automaticamente!
    cliente1 = Cliente(
        nome="Alice Souza",
        email="alice@email.com",
        pedidos=[                        # Lista de pedidos diretamente!
            Pedido(produto="Notebook",  valor=Decimal("4500.00")),
            Pedido(produto="Mouse",     valor=Decimal("120.00")),
            Pedido(produto="Teclado",   valor=Decimal("350.00")),
        ],
    )

    # Forma 2: Adicionar pedidos depois de criar o cliente
    cliente2 = Cliente(nome="Bruno Lima", email="bruno@email.com")
    session.add(cliente2)
    session.flush()  # Gera o ID do cliente2 antes de criar os pedidos

    pedido_bruno = Pedido(produto="Monitor", valor=Decimal("1800.00"))
    cliente2.pedidos.append(pedido_bruno)  # Adiciona na lista do cliente

    session.add(cliente1)
    session.commit()
    print("✅ Dados criados!")


# ── 4. Navegando pelo relacionamento ─────────────────────────
with Session(engine) as session:

    # Busca cliente e depois acessa os pedidos (lazy loading)
    # Isso faz 2 queries: uma para o cliente, outra para os pedidos
    stmt = select(Cliente).where(Cliente.nome == "Alice Souza")
    alice = session.scalars(stmt).first()

    print(f"\n📋 Pedidos de {alice.nome}:")
    for pedido in alice.pedidos:    # Aqui o ORM vai ao banco buscar os pedidos
        print(f"  → {pedido.produto}: R$ {pedido.valor:.2f}")
    print(f"  💰 Total gasto: R$ {alice.total_gasto:.2f}")


# ── 5. selectinload — carregando tudo de uma vez ─────────────
# O problema do lazy loading: se você tem 100 clientes,
# vai fazer 100 queries extras para buscar pedidos!
# Isso é o famoso problema N+1.
#
# selectinload carrega os pedidos em UMA query extra,
# independente de quantos clientes você tenha.

with Session(engine) as session:

    stmt = (
        select(Cliente)
        .options(selectinload(Cliente.pedidos))  # Carrega pedidos junto!
    )
    clientes = session.scalars(stmt).all()

    print("\n📋 Todos os clientes com seus pedidos (1 query só!):")
    for cliente in clientes:
        print(f"\n  👤 {cliente.nome}:")
        for pedido in cliente.pedidos:
            print(f"     → {pedido.produto}: R$ {pedido.valor:.2f}")


# ── 6. Deleção em cascata ────────────────────────────────────
with Session(engine) as session:

    stmt = select(Cliente).where(Cliente.nome == "Bruno Lima")
    bruno = session.scalars(stmt).first()

    if bruno:
        print(f"\n🗑️  Deletando {bruno.nome} e seus {len(bruno.pedidos)} pedido(s)...")
        session.delete(bruno)
        session.commit()
        print("✅ Cliente e pedidos deletados em cascata!")


# ── 💡 O que acontece se remover cascade="all, delete-orphan"?
# Sem cascade, ao tentar deletar um cliente que tem pedidos,
# o banco lança IntegrityError (violação de chave estrangeira).
# Você precisaria deletar os pedidos manualmente antes do cliente.
# A cascata automatiza esse processo.

print("\n✅ Relacionamento One-to-Many demonstrado!")
