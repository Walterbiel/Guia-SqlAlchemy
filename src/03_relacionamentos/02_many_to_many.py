# ============================================================
# Relacionamentos — Many-to-Many (Muitos para Muitos)
# ============================================================
# Um PRODUTO pode aparecer em MUITOS PEDIDOS.
# Um PEDIDO pode conter MUITOS PRODUTOS.
#
# Solução: tabela intermediária (associação / pivot table)
# que conecta as duas tabelas com duas chaves estrangeiras.
#
# Exemplo do mundo real:
#   produto_id | pedido_id | quantidade | preco_unitario
#   -----------+-----------+------------+----------------
#        1     |     5     |     2      |    150.00
#        3     |     5     |     1      |    800.00
# ============================================================

from decimal import Decimal
from sqlalchemy import (
    create_engine, String, Integer, Numeric, ForeignKey,
    Table, Column, select,
)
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


# ── Abordagem 1: Tabela de Associação Simples ────────────────
# Use quando a tabela intermediária não tem dados extras.
# É apenas um link entre as duas tabelas.

# A tabela de associação é criada com Table() puro (não uma classe)
# porque ela não tem "identidade própria" — só conecta.
produto_tag = Table(
    "produto_tag",               # Nome da tabela de junção
    Base.metadata,
    Column("produto_id", Integer, ForeignKey("produtos.id"), primary_key=True),
    Column("tag_id",     Integer, ForeignKey("tags.id"),     primary_key=True),
    # Primary key composta: garante que a combinação produto+tag é única
)


class Tag(Base):
    __tablename__ = "tags"

    id:   Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    # Lado inverso do M2M
    produtos: Mapped[list["Produto"]] = relationship(
        "Produto",
        secondary=produto_tag,        # A tabela de junção fica aqui!
        back_populates="tags",
    )

    def __repr__(self) -> str:
        return f"<Tag(nome='{self.nome}')>"


class Produto(Base):
    __tablename__ = "produtos"

    id:   Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # secondary=produto_tag diz qual tabela intermediária usar
    tags: Mapped[list["Tag"]] = relationship(
        "Tag",
        secondary=produto_tag,        # A tabela de junção
        back_populates="produtos",
        lazy="selectin",              # Carrega tags automaticamente
    )

    def __repr__(self) -> str:
        return f"<Produto(nome='{self.nome}')>"


# ── Abordagem 2: Tabela de Associação com Dados Extras ───────
# Use quando a relação em si tem informações.
# Ex: item de pedido tem quantidade e preço unitário.
# Nesse caso, a tabela intermediária vira uma classe ORM.

class Pedido(Base):
    __tablename__ = "pedidos"

    id:       Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    numero:   Mapped[str] = mapped_column(String(20), nullable=False, unique=True)

    # relationship para os itens (não para produtos diretamente)
    itens: Mapped[list["ItemPedido"]] = relationship(
        "ItemPedido",
        back_populates="pedido",
        cascade="all, delete-orphan",
    )

    @property
    def total(self) -> Decimal:
        return sum(item.subtotal for item in self.itens)

    def __repr__(self) -> str:
        return f"<Pedido(numero='{self.numero}')>"


class ItemPedido(Base):
    """
    Tabela de associação COM DADOS EXTRAS.
    Representa um produto dentro de um pedido,
    com quantidade e preço unitário no momento da compra.
    """
    __tablename__ = "itens_pedido"

    # Chave primária composta — a combinação deve ser única
    pedido_id:  Mapped[int] = mapped_column(ForeignKey("pedidos.id"),  primary_key=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id"), primary_key=True)

    # Dados da relação — é por isso que viramos classe e não Table simples
    quantidade:     Mapped[int]     = mapped_column(Integer, nullable=False, default=1)
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Relacionamentos para navegar até os objetos
    pedido:  Mapped["Pedido"]  = relationship("Pedido",  back_populates="itens")
    produto: Mapped["Produto"] = relationship("Produto")

    @property
    def subtotal(self) -> Decimal:
        return self.quantidade * self.preco_unitario

    def __repr__(self) -> str:
        return f"<ItemPedido(produto_id={self.produto_id}, qtd={self.quantidade})>"


# ── Setup ────────────────────────────────────────────────────
engine = create_engine("sqlite:///./dados/many_to_many.db", echo=False)
Base.metadata.create_all(engine)


# ── Testando Abordagem 1: Produto + Tags ─────────────────────
with Session(engine) as session:

    # Criando tags
    tag_eletronico = Tag(nome="Eletrônico")
    tag_premium    = Tag(nome="Premium")
    tag_oferta     = Tag(nome="Oferta")

    # Criando produtos com tags
    notebook = Produto(
        nome="Notebook Dell",
        preco=Decimal("8999.99"),
        tags=[tag_eletronico, tag_premium],   # Adiciona tags diretamente!
    )
    mouse = Produto(
        nome="Mouse Logitech",
        preco=Decimal("180.00"),
        tags=[tag_eletronico, tag_oferta],
    )

    session.add_all([notebook, mouse])
    session.commit()
    print("✅ Produtos e tags criados!")

    # Consultando
    produtos = session.scalars(select(Produto)).all()
    print("\n📋 Produtos com suas tags:")
    for p in produtos:
        tags_nomes = [t.nome for t in p.tags]
        print(f"  {p.nome}: {', '.join(tags_nomes)}")

    # Consultando na direção inversa
    eletronicos = session.scalars(
        select(Produto).where(Produto.tags.any(Tag.nome == "Eletrônico"))
    ).all()
    print(f"\n  📦 Eletrônicos: {[p.nome for p in eletronicos]}")


# ── Testando Abordagem 2: Pedido com Itens ───────────────────
with Session(engine) as session:

    # Busca os produtos criados anteriormente
    notebook = session.scalars(select(Produto).where(Produto.nome == "Notebook Dell")).first()
    mouse    = session.scalars(select(Produto).where(Produto.nome == "Mouse Logitech")).first()

    pedido = Pedido(numero="PED-001")

    # Adiciona itens ao pedido com quantidade e preço
    item1 = ItemPedido(
        pedido=pedido,
        produto=notebook,
        quantidade=1,
        preco_unitario=notebook.preco,
    )
    item2 = ItemPedido(
        pedido=pedido,
        produto=mouse,
        quantidade=2,
        preco_unitario=mouse.preco,
    )

    session.add_all([pedido, item1, item2])
    session.commit()
    print("\n✅ Pedido com itens criado!")

    # Consultando o pedido e seus itens
    p = session.scalars(
        select(Pedido)
        .options(selectinload(Pedido.itens).selectinload(ItemPedido.produto))
    ).first()

    print(f"\n📦 Pedido: {p.numero}")
    for item in p.itens:
        print(f"  → {item.produto.nome} x{item.quantidade} = R$ {item.subtotal:.2f}")
    print(f"  💰 Total: R$ {p.total:.2f}")


# ── 💡 O que acontece se mudar secondary= para uma classe? ───
# A Abordagem 1 (secondary=tabela) é mais simples, mas você
# não tem acesso aos dados extras (quantidade, preço histórico).
# A Abordagem 2 (classe ORM) é mais flexível e é o padrão
# em sistemas de e-commerce, ERPs, etc.
# Regra: se a tabela de junção tem só as 2 FKs → use secondary
#        se tem dados extras → vire uma classe ORM completa

print("\n✅ Many-to-Many demonstrado!")
