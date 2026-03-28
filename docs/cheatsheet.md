# SQLAlchemy — Cheatsheet de Referência Rápida

## Engine e Conexão

```python
from sqlalchemy import create_engine

# SQLite
engine = create_engine("sqlite:///banco.db", echo=True)
engine = create_engine("sqlite:///:memory:")  # Em memória

# PostgreSQL
engine = create_engine("postgresql+psycopg2://user:pass@host:5432/db",
    pool_size=10, max_overflow=20, pool_pre_ping=True)

# MySQL
engine = create_engine("mysql+pymysql://user:pass@host:3306/db",
    pool_recycle=3600, pool_pre_ping=True)

# DuckDB (analytics)
engine = create_engine("duckdb:///analytics.duckdb")

# Async
from sqlalchemy.ext.asyncio import create_async_engine
engine = create_async_engine("sqlite+aiosqlite:///banco.db")
engine = create_async_engine("postgresql+asyncpg://user:pass@host/db")
```

## Modelos ORM

```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Float, Numeric, Boolean, DateTime, ForeignKey

class Base(DeclarativeBase):
    pass

class Modelo(Base):
    __tablename__ = "tabela"

    id:     Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:   Mapped[str]      = mapped_column(String(100), nullable=False)
    preco:  Mapped[Decimal]  = mapped_column(Numeric(10, 2))
    ativo:  Mapped[bool]     = mapped_column(Boolean, default=True)
    campo_opcional: Mapped[str | None] = mapped_column(String(50))  # NULL permitido

    # Relacionamentos
    filhos: Mapped[list["Filho"]] = relationship("Filho", back_populates="pai", cascade="all, delete-orphan")

Base.metadata.create_all(engine)  # Cria tabelas
```

## CRUD com Session

```python
from sqlalchemy.orm import Session

with Session(engine) as session:
    # CREATE
    obj = Modelo(nome="Teste", preco=Decimal("99.99"))
    session.add(obj)
    session.add_all([obj1, obj2, obj3])
    session.commit()

    # READ
    todos = session.scalars(select(Modelo)).all()
    um = session.scalars(select(Modelo).where(Modelo.id == 1)).first()
    por_pk = session.get(Modelo, 1)

    # UPDATE
    obj.nome = "Novo Nome"  # Modifica o atributo
    session.commit()        # ORM detecta e faz UPDATE

    # DELETE
    session.delete(obj)
    session.commit()
```

## Queries

```python
from sqlalchemy import select, func, and_, or_, desc, asc

# SELECT básico
stmt = select(Modelo)
stmt = select(Modelo.nome, Modelo.preco)

# WHERE
stmt = select(Modelo).where(Modelo.nome == "X")
stmt = select(Modelo).where(Modelo.preco > 100)
stmt = select(Modelo).where(Modelo.nome.like("%tes%"))
stmt = select(Modelo).where(Modelo.nome.in_(["A", "B"]))
stmt = select(Modelo).where(Modelo.campo.is_(None))
stmt = select(Modelo).where(Modelo.preco.between(50, 200))

# AND / OR
stmt = select(Modelo).where(and_(Modelo.ativo == True, Modelo.preco > 100))
stmt = select(Modelo).where(or_(Modelo.nome == "A", Modelo.nome == "B"))

# ORDER / LIMIT / OFFSET
stmt = select(Modelo).order_by(desc(Modelo.preco)).limit(10).offset(20)

# JOIN
stmt = select(Pai, Filho).join(Filho, Filho.pai_id == Pai.id)
stmt = select(Pai).join(Pai.filhos)  # Usando relationship

# AGREGAÇÕES
stmt = select(func.count(Modelo.id), func.sum(Modelo.preco), func.avg(Modelo.preco))

# GROUP BY / HAVING
stmt = (
    select(Modelo.categoria, func.count().label("total"))
    .group_by(Modelo.categoria)
    .having(func.count() > 5)
)

# Paginação
pagina, tamanho = 2, 10
stmt = select(Modelo).limit(tamanho).offset((pagina - 1) * tamanho)
```

## Loading Strategies

```python
from sqlalchemy.orm import selectinload, joinedload, noload

# selectinload → ✅ one-to-many (1 query extra para todos os filhos)
stmt = select(Pai).options(selectinload(Pai.filhos))

# joinedload → ✅ many-to-one (JOIN na query principal)
stmt = select(Filho).options(joinedload(Filho.pai))

# Encadeado (filhos de filhos)
stmt = select(A).options(selectinload(A.bs).selectinload(B.cs))

# noload → nunca carrega
stmt = select(Pai).options(noload(Pai.filhos))
```

## Bulk Operations

```python
# Mais rápido — sem overhead do ORM
session.bulk_insert_mappings(Modelo, [{"campo": "valor"}, ...])

# Core — mais rápido ainda
from sqlalchemy import insert, update, delete
conn.execute(insert(Modelo), [{"campo": "valor"}, ...])
session.execute(update(Modelo).where(Modelo.ativo == True).values(preco=0))
session.execute(delete(Modelo).where(Modelo.id.in_([1, 2, 3])))
```

## Async

```python
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

engine = create_async_engine("sqlite+aiosqlite:///banco.db")
AsyncSession = async_sessionmaker(engine, expire_on_commit=False)

async def exemplo():
    async with AsyncSession() as session:
        resultado = await session.execute(select(Modelo))
        objetos = resultado.scalars().all()
        session.add(Modelo(nome="Teste"))
        await session.commit()

asyncio.run(exemplo())
```

## Pandas

```python
import pandas as pd

# Banco → DataFrame
with engine.connect() as conn:
    df = pd.read_sql("SELECT * FROM tabela", con=conn, parse_dates=["data"])
    df = pd.read_sql(select(Modelo), con=conn)

# DataFrame → Banco
df.to_sql("tabela", con=engine, if_exists="replace", index=False, chunksize=500)
```

## Alembic (CLI)

```bash
alembic init alembic                          # Setup inicial
alembic revision --autogenerate -m "msg"      # Nova migration auto
alembic revision -m "msg"                     # Nova migration manual
alembic upgrade head                          # Aplica todas
alembic upgrade +1                            # Aplica próxima
alembic downgrade -1                          # Reverte última
alembic downgrade base                        # Reverte tudo
alembic history --verbose                     # Histórico
alembic current                               # Estado atual
alembic upgrade head --sql                    # Mostra SQL sem executar
```

## Connection Pool

```python
engine = create_engine(url,
    pool_size=10,           # Conexões permanentes
    max_overflow=20,        # Extras em picos
    pool_timeout=30,        # Espera max por conexão
    pool_recycle=1800,      # Recria conexões antigas
    pool_pre_ping=True,     # Testa conexão antes de usar ← SEMPRE ATIVE
)

# Serverless (Lambda, Cloud Functions)
from sqlalchemy.pool import NullPool
engine = create_engine(url, poolclass=NullPool)
```
