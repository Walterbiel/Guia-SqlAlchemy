# ============================================================
# Exercícios — Nível Intermediário
# ============================================================
# Contexto: Sistema de e-commerce "MercadoTech"
# O sistema já tem dados. Você precisa:
#   - Implementar queries complexas (JOINs, agregações)
#   - Resolver problemas de N+1
#   - Implementar transações corretas
#   - Trabalhar com relacionamentos many-to-many
# ============================================================

from decimal import Decimal
from sqlalchemy import (
    create_engine, String, Integer, Numeric, Float, Boolean,
    ForeignKey, Table, Column, select, func, and_, or_, desc,
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship,
    Session, selectinload, joinedload,
)

engine = create_engine("sqlite:///./dados/exercicios_intermediario.db", echo=False)


class Base(DeclarativeBase):
    pass


# ── Modelos do e-commerce ─────────────────────────────────────
categoria_produto = Table(
    "categoria_produto", Base.metadata,
    Column("categoria_id", Integer, ForeignKey("categorias.id"), primary_key=True),
    Column("produto_id",   Integer, ForeignKey("produtos.id"),   primary_key=True),
)

class Categoria(Base):
    __tablename__ = "categorias"
    id:   Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    produtos: Mapped[list["Produto"]] = relationship("Produto", secondary=categoria_produto, back_populates="categorias")

class Cliente(Base):
    __tablename__ = "clientes"
    id:     Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:   Mapped[str]  = mapped_column(String(100), nullable=False)
    email:  Mapped[str]  = mapped_column(String(150), nullable=False, unique=True)
    vip:    Mapped[bool] = mapped_column(Boolean, default=False)
    pedidos: Mapped[list["Pedido"]] = relationship("Pedido", back_populates="cliente")

class Produto(Base):
    __tablename__ = "produtos"
    id:       Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:     Mapped[str]     = mapped_column(String(200), nullable=False)
    preco:    Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    estoque:  Mapped[int]     = mapped_column(Integer, default=0)
    ativo:    Mapped[bool]    = mapped_column(Boolean, default=True)
    categorias: Mapped[list["Categoria"]] = relationship("Categoria", secondary=categoria_produto, back_populates="produtos")
    itens:    Mapped[list["ItemPedido"]]  = relationship("ItemPedido", back_populates="produto")

class Pedido(Base):
    __tablename__ = "pedidos"
    id:         Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    numero:     Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    status:     Mapped[str] = mapped_column(String(20), nullable=False, default="pendente")
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), nullable=False)
    cliente:    Mapped["Cliente"]       = relationship("Cliente", back_populates="pedidos")
    itens:      Mapped[list["ItemPedido"]] = relationship("ItemPedido", back_populates="pedido", cascade="all, delete-orphan")

    @property
    def total(self) -> Decimal:
        return sum(i.subtotal for i in self.itens)

class ItemPedido(Base):
    __tablename__ = "itens_pedido"
    pedido_id:  Mapped[int]     = mapped_column(ForeignKey("pedidos.id"),   primary_key=True)
    produto_id: Mapped[int]     = mapped_column(ForeignKey("produtos.id"),  primary_key=True)
    quantidade: Mapped[int]     = mapped_column(Integer, nullable=False)
    preco_unit: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pedido:     Mapped["Pedido"]  = relationship("Pedido",  back_populates="itens")
    produto:    Mapped["Produto"] = relationship("Produto", back_populates="itens")

    @property
    def subtotal(self) -> Decimal:
        return self.quantidade * self.preco_unit


Base.metadata.create_all(engine)


# ── Dados de exemplo ──────────────────────────────────────────
def popular_banco():
    with Session(engine) as session:
        if session.scalar(select(func.count(Cliente.id))) > 0:
            return  # Já populado

        eletronicos = Categoria(nome="Eletrônicos")
        vestuario   = Categoria(nome="Vestuário")

        notebook = Produto(nome="Notebook",    preco=Decimal("5500.00"), estoque=20, categorias=[eletronicos])
        mouse    = Produto(nome="Mouse Gamer", preco=Decimal("250.00"),  estoque=50, categorias=[eletronicos])
        camiseta = Produto(nome="Camiseta",    preco=Decimal("89.90"),   estoque=100, categorias=[vestuario])
        fone     = Produto(nome="Fone BT",     preco=Decimal("380.00"),  estoque=30, categorias=[eletronicos])

        clientes = [
            Cliente(nome="Alice",  email="alice@m.com",  vip=True),
            Cliente(nome="Bruno",  email="bruno@m.com",  vip=False),
            Cliente(nome="Carla",  email="carla@m.com",  vip=True),
            Cliente(nome="Diego",  email="diego@m.com",  vip=False),
        ]
        session.add_all(clientes)
        session.flush()

        pedido1 = Pedido(numero="P001", status="entregue", cliente=clientes[0],
            itens=[ItemPedido(produto=notebook, quantidade=1, preco_unit=notebook.preco),
                   ItemPedido(produto=mouse,    quantidade=2, preco_unit=mouse.preco)])
        pedido2 = Pedido(numero="P002", status="entregue", cliente=clientes[0],
            itens=[ItemPedido(produto=fone, quantidade=1, preco_unit=fone.preco)])
        pedido3 = Pedido(numero="P003", status="pendente", cliente=clientes[1],
            itens=[ItemPedido(produto=mouse,    quantidade=1, preco_unit=mouse.preco)])
        pedido4 = Pedido(numero="P004", status="entregue", cliente=clientes[2],
            itens=[ItemPedido(produto=notebook, quantidade=2, preco_unit=notebook.preco),
                   ItemPedido(produto=camiseta, quantidade=3, preco_unit=camiseta.preco)])
        pedido5 = Pedido(numero="P005", status="cancelado", cliente=clientes[3],
            itens=[ItemPedido(produto=camiseta, quantidade=5, preco_unit=camiseta.preco)])

        session.add_all([pedido1, pedido2, pedido3, pedido4, pedido5])
        session.commit()
        print("✅ Banco populado!")

popular_banco()


# ============================================================
# EXERCÍCIO 1 — Relatório de vendas por cliente
# ============================================================
# Crie uma query que retorne, para cada cliente:
#   - nome do cliente
#   - se é VIP (True/False)
#   - total de pedidos realizados
#   - valor total gasto (apenas pedidos "entregue")
#   - valor médio por pedido
# Ordene pelo maior valor total gasto primeiro.
#
# TODO: implemente abaixo
# ============================================================

def relatorio_clientes():
    with Session(engine) as session:
        pass  # TODO


# ============================================================
# EXERCÍCIO 2 — Resolver N+1 Problem
# ============================================================
# O código abaixo tem um problema N+1.
# Identifique o problema e corrija-o.
#
# TODO: corrija o código abaixo
# ============================================================

def listar_pedidos_com_itens_PROBLEMA():
    """⚠️  Esta função tem N+1 problem — NÃO use em produção."""
    with Session(engine) as session:
        pedidos = session.scalars(select(Pedido)).all()
        for p in pedidos:
            # PROBLEMA: Para cada pedido, faz 1 query para itens
            # e mais 1 para cada produto de cada item!
            for item in p.itens:
                _ = item.produto.nome  # N queries!


def listar_pedidos_com_itens_CORRIGIDO():
    """✅  Versão corrigida — sem N+1."""
    with Session(engine) as session:
        pass  # TODO: use selectinload corretamente


# ============================================================
# EXERCÍCIO 3 — Transação: Processar pedido
# ============================================================
# Implemente a função processar_pedido() que:
#   1. Busca o pedido pelo número
#   2. Verifica se o status é "pendente"
#   3. Para cada item, verifica se há estoque suficiente
#   4. Se tudo ok: desconta do estoque e muda status para "confirmado"
#   5. Se qualquer item não tiver estoque: faz ROLLBACK e retorna erro
# Use transação para garantir atomicidade!
#
# TODO: implemente abaixo
# ============================================================

def processar_pedido(numero: str) -> bool:
    """Retorna True se processado com sucesso, False se falhou."""
    with Session(engine) as session:
        pass  # TODO


# ============================================================
# GABARITOS
# ============================================================

def gabarito_relatorio_clientes():
    """Gabarito do Exercício 1."""
    with Session(engine) as session:
        resultado = session.execute(
            select(
                Cliente.nome,
                Cliente.vip,
                func.count(Pedido.id.distinct()).label("total_pedidos"),
                func.coalesce(
                    func.sum(
                        func.case(
                            (Pedido.status == "entregue",
                             ItemPedido.quantidade * ItemPedido.preco_unit),
                            else_=0
                        )
                    ), 0
                ).label("valor_total"),
            )
            .outerjoin(Pedido,     Pedido.cliente_id  == Cliente.id)
            .outerjoin(ItemPedido, ItemPedido.pedido_id == Pedido.id)
            .group_by(Cliente.id)
            .order_by(desc("valor_total"))
        ).all()

        print("\n[Gabarito 1] Relatório por cliente:")
        for linha in resultado:
            vip = "⭐ VIP" if linha.vip else "   "
            print(f"  {vip} {linha.nome:8s} | {linha.total_pedidos} pedidos | R$ {float(linha.valor_total):>10,.2f}")


def gabarito_pedidos_corrigido():
    """Gabarito do Exercício 2 — sem N+1."""
    with Session(engine) as session:
        pedidos = session.scalars(
            select(Pedido)
            .options(
                selectinload(Pedido.itens)
                .selectinload(ItemPedido.produto)  # Carrega itens E produtos de uma vez
            )
        ).all()

        print("\n[Gabarito 2] Pedidos com itens (sem N+1):")
        for p in pedidos:
            print(f"  Pedido {p.numero} | {p.status}")
            for item in p.itens:
                print(f"    → {item.produto.nome} x{item.quantidade} = R$ {item.subtotal:.2f}")


def gabarito_processar_pedido(numero: str) -> bool:
    """Gabarito do Exercício 3 — transação atômica."""
    with Session(engine) as session:
        try:
            pedido = session.scalars(
                select(Pedido)
                .where(Pedido.numero == numero)
                .options(
                    selectinload(Pedido.itens)
                    .joinedload(ItemPedido.produto)
                )
            ).first()

            if not pedido:
                print(f"  ❌ Pedido {numero} não encontrado")
                return False

            if pedido.status != "pendente":
                print(f"  ❌ Pedido {numero} não está pendente (status: {pedido.status})")
                return False

            # Verifica estoque de todos os itens ANTES de descontar
            for item in pedido.itens:
                if item.produto.estoque < item.quantidade:
                    raise ValueError(
                        f"Estoque insuficiente para '{item.produto.nome}': "
                        f"disponível={item.produto.estoque}, pedido={item.quantidade}"
                    )

            # Desconta estoque e confirma pedido (tudo ou nada!)
            for item in pedido.itens:
                item.produto.estoque -= item.quantidade
            pedido.status = "confirmado"

            session.commit()
            print(f"  ✅ Pedido {numero} confirmado!")
            return True

        except ValueError as e:
            session.rollback()
            print(f"  ❌ Falha ao processar {numero}: {e}")
            return False


if __name__ == "__main__":
    gabarito_relatorio_clientes()
    gabarito_pedidos_corrigido()

    print("\n[Gabarito 3] Processando pedidos:")
    gabarito_processar_pedido("P003")  # Deve funcionar
    gabarito_processar_pedido("P001")  # Já entregue — deve falhar
