# ============================================================
# Async SQLAlchemy — SQLAlchemy assíncrono com asyncio
# ============================================================
# SQLAlchemy 2.0 suporta operações assíncronas nativas.
# Use quando seu servidor já é async (FastAPI, aiohttp, etc.)
# para não bloquear o event loop durante queries ao banco.
#
# Diferenças chave:
#   Síncrono:  Session    → engine = create_engine()
#   Assíncrono: AsyncSession → engine = create_async_engine()
#
# Drivers async necessários:
#   SQLite    → aiosqlite    (pip install aiosqlite)
#   PostgreSQL → asyncpg     (pip install asyncpg)
#   MySQL     → aiomysql     (pip install aiomysql)
# ============================================================

import asyncio
import os
from decimal import Decimal
from sqlalchemy import String, Integer, Numeric, ForeignKey, select
from sqlalchemy.ext.asyncio import (
    create_async_engine,   # Engine assíncrona
    AsyncSession,           # Session assíncrona
    async_sessionmaker,     # Fábrica de sessions async
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    selectinload,
)


class Base(DeclarativeBase):
    pass


class Produto(Base):
    __tablename__ = "produtos_async"
    id:       Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:     Mapped[str]     = mapped_column(String(100), nullable=False)
    preco:    Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    pedidos:  Mapped[list["Pedido"]] = relationship("Pedido", back_populates="produto")

class Pedido(Base):
    __tablename__ = "pedidos_async"
    id:          Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo:      Mapped[str]     = mapped_column(String(20), nullable=False)
    produto_id:  Mapped[int]     = mapped_column(ForeignKey("produtos_async.id"))
    produto:     Mapped["Produto"] = relationship("Produto", back_populates="pedidos")


# ── 1. Criando engine e session assíncronas ──────────────────

# URL com +aiosqlite para driver async do SQLite
ASYNC_SQLITE_URL = "sqlite+aiosqlite:///./dados/async_banco.db"

# Para PostgreSQL async seria:
# ASYNC_POSTGRES_URL = "postgresql+asyncpg://user:pass@host:5432/banco"
# ASYNC_POSTGRES_URL = os.getenv("POSTGRES_ASYNC_URL")

async_engine = create_async_engine(
    ASYNC_SQLITE_URL,
    echo=False,
    future=True,
)

# Fábrica de sessions async — equivalente ao sessionmaker síncrono
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,  # IMPORTANTE: objetos não expiram após commit async
                              # (não há lazy loading em contextos async)
)


# ── 2. Criando tabelas de forma assíncrona ───────────────────
async def criar_tabelas():
    """Cria as tabelas no banco de forma assíncrona."""
    async with async_engine.begin() as conn:
        # run_sync é necessário para operações DDL que ainda são síncronas
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tabelas criadas de forma assíncrona!")


# ── 3. Inserindo dados ───────────────────────────────────────
async def inserir_dados():
    """Insere produtos e pedidos usando AsyncSession."""
    async with AsyncSessionLocal() as session:

        produtos = [
            Produto(nome="Notebook Pro",  preco=Decimal("7500.00")),
            Produto(nome="Mouse Gamer",   preco=Decimal("280.00")),
            Produto(nome="Headset RGB",   preco=Decimal("450.00")),
        ]
        session.add_all(produtos)
        await session.flush()   # await é necessário em todas operações I/O!

        pedidos = [
            Pedido(codigo="PED-001", produto_id=produtos[0].id),
            Pedido(codigo="PED-002", produto_id=produtos[0].id),
            Pedido(codigo="PED-003", produto_id=produtos[1].id),
        ]
        session.add_all(pedidos)
        await session.commit()  # await no commit também!

        print(f"✅ {len(produtos)} produtos e {len(pedidos)} pedidos inseridos!")


# ── 4. Consultando dados de forma assíncrona ─────────────────
async def consultar_dados():
    """Consulta com relacionamentos usando async."""
    async with AsyncSessionLocal() as session:

        # selectinload funciona igual no async!
        stmt = (
            select(Produto)
            .options(selectinload(Produto.pedidos))  # Carrega pedidos junto
            .order_by(Produto.preco.desc())
        )

        # execute() é async — precisa de await
        resultado = await session.execute(stmt)
        produtos = resultado.scalars().all()  # ou .unique().all() se joinedload

        print("\n📋 Produtos e pedidos:")
        for p in produtos:
            qtd_pedidos = len(p.pedidos)
            print(f"  {p.nome}: R$ {p.preco:.2f} ({qtd_pedidos} pedido(s))")


# ── 5. Transação assíncrona ───────────────────────────────────
async def transacao_async():
    """Demonstra transações com AsyncSession."""
    async with AsyncSessionLocal() as session:
        async with session.begin():  # Contexto de transação explícita

            # Busca o notebook
            stmt = select(Produto).where(Produto.nome == "Notebook Pro")
            resultado = await session.execute(stmt)
            notebook = resultado.scalar_one_or_none()

            if notebook:
                preco_antigo = notebook.preco
                notebook.preco = Decimal("6999.00")  # Promoção!
                # commit é automático ao sair do session.begin()
                print(f"\n✅ Preço do Notebook: R$ {preco_antigo} → R$ {notebook.preco}")


# ── 6. Operações paralelas (poder real do async!) ─────────────
async def buscar_produto(session: AsyncSession, nome: str) -> Produto | None:
    """Busca um produto pelo nome."""
    resultado = await session.execute(
        select(Produto).where(Produto.nome == nome)
    )
    return resultado.scalar_one_or_none()


async def consultas_paralelas():
    """
    Executa múltiplas queries ao mesmo tempo com asyncio.gather().
    No código síncrono isso seria sequencial — aqui é simultâneo!
    """
    async with AsyncSessionLocal() as session:
        # asyncio.gather() executa coroutines em paralelo
        # Isso pode ser útil para buscar dados de várias fontes ao mesmo tempo
        # ⚠️ No SQLite isso não ajuda muito (single-writer),
        # mas com PostgreSQL há ganho real de performance!
        resultados = await asyncio.gather(
            buscar_produto(session, "Notebook Pro"),
            buscar_produto(session, "Mouse Gamer"),
            buscar_produto(session, "Headset RGB"),
        )

        print("\n📋 Consultas paralelas:")
        for produto in resultados:
            if produto:
                print(f"  {produto.nome}: R$ {produto.preco:.2f}")


# ── 7. Padrão FastAPI — dependency injection ─────────────────
async def get_async_session():
    """
    Gerador de session para FastAPI Depends().

    Uso no FastAPI:
        @app.get("/produtos")
        async def listar(db: AsyncSession = Depends(get_async_session)):
            resultado = await db.execute(select(Produto))
            return resultado.scalars().all()
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Executando tudo ───────────────────────────────────────────
async def main():
    """Ponto de entrada — executa todas as demonstrações."""
    print("=" * 55)
    print("ASYNC SQLALCHEMY")
    print("=" * 55)

    await criar_tabelas()
    await inserir_dados()
    await consultar_dados()
    await transacao_async()
    await consultas_paralelas()

    print("""
  📋 Quando usar SQLAlchemy Async:
    ✅ API com FastAPI ou aiohttp (já são async)
    ✅ Muitas conexões simultâneas com operações de I/O
    ✅ Microserviços que fazem múltiplas chamadas ao banco

  ⚠️  Cuidados com Async:
    - Não há lazy loading em contextos async!
      Sempre use selectinload/joinedload explicitamente.
    - expire_on_commit=False na AsyncSession para evitar
      erros ao acessar objetos após o commit.
    - SQLite async com aiosqlite não traz ganho real de
      performance (SQLite é single-writer). Use PostgreSQL+asyncpg.
    """)

    # Fecha a engine ao terminar
    await async_engine.dispose()
    print("✅ Async SQLAlchemy demonstrado!")


if __name__ == "__main__":
    asyncio.run(main())
