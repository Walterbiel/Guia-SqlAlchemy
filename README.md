# SQLAlchemy — Guia Completo

> Do zero ao avançado: ORM, Core, relacionamentos, performance, bancos OLTP e analytics, migrations com Alembic, async e integração com Pandas.

**🛠️ Tecnologia:** Python + SQLAlchemy 2.0
**👥 Nível:** Iniciante ao Avançado
**🗄️ Bancos:** SQLite · PostgreSQL · MySQL · DuckDB · BigQuery · Redshift

---

## Sumário

- [Visão Geral](#visão-geral)
- [O que você vai aprender](#o-que-você-vai-aprender)
- [Arquitetura do Projeto](#arquitetura-do-projeto)
- [Estrutura de Pastas](#estrutura-de-pastas)
- [Tecnologias Utilizadas](#tecnologias-utilizadas)
- [Pré-requisitos](#pré-requisitos)
- [Como Instalar](#como-instalar)
- [Como Executar](#como-executar)
- [Módulos do Guia](#módulos-do-guia)
- [Exercícios](#exercícios)
- [Cheatsheet](#cheatsheet)
- [Boas Práticas Aplicadas](#boas-práticas-aplicadas)
- [Possíveis Melhorias](#possíveis-melhorias)
- [Autor](#autor)

---

## Visão Geral

**SQLAlchemy** é a biblioteca de acesso a banco de dados mais popular do ecossistema Python.
Ela oferece duas formas de trabalhar:

| Camada | O que é | Quando usar |
|--------|---------|-------------|
| **ORM** | Mapeia classes Python para tabelas | Aplicações web, APIs, sistemas com lógica de negócio |
| **Core** | Construtores SQL em Python | Queries complexas, operações em lote, performance máxima |

Este repositório é um guia prático e progressivo que cobre desde a criação do primeiro modelo até padrões de produção como async, bulk operations e pipelines analytics.

---

## O que você vai aprender

```
✅ Diferença entre SQLAlchemy Core e ORM
✅ Criar modelos com tipos de dados corretos (Numeric vs Float!)
✅ Relacionamentos: One-to-Many, Many-to-Many, Self-Referential
✅ Sessões e transações — commit, rollback, savepoints
✅ Queries avançadas: JOINs, agregações, subqueries, CASE WHEN
✅ Resolver o problema N+1 com selectinload e joinedload
✅ Bulk operations para inserção/atualização de grandes volumes
✅ Connection Pool — configuração para desenvolvimento e produção
✅ Conectar SQLite, PostgreSQL e MySQL
✅ Analytics com DuckDB, BigQuery e Redshift
✅ Migrations com Alembic — versionar o schema do banco
✅ SQLAlchemy Async — para aplicações FastAPI e aiohttp
✅ Integração com Pandas — banco ↔ DataFrame ↔ banco
```

---

## Arquitetura do Projeto

```
[Modelo Python] ──► [Session/Engine] ──► [Banco OLTP]
     ORM                                 SQLite / PostgreSQL / MySQL
                         │
                         ▼
                   [Pandas DataFrame]
                         │
                         ▼
                   [Banco Analytics]
                  DuckDB / BigQuery / Redshift
```

**Fluxo típico:**
1. Definir modelos ORM (classes Python)
2. Criar engine com URL do banco
3. Usar Session para CRUD e queries
4. Exportar para Pandas para análise
5. Salvar métricas em banco analítico

---

## Estrutura de Pastas

```
sqlalchemy-guia-completo/
│
├── README.md                          ← Este arquivo
├── requirements.txt                   ← Dependências
├── .gitignore                         ← Arquivos ignorados
├── .env.example                       ← Variáveis de ambiente (modelo)
│
├── src/                               ← Código dos módulos
│   ├── 01_core_vs_orm/
│   │   ├── 01_sqlalchemy_core.py      ← Engine, MetaData, Table, CRUD sem ORM
│   │   └── 02_sqlalchemy_orm.py       ← DeclarativeBase, Session, CRUD com ORM
│   │
│   ├── 02_modelos_mapeamento/
│   │   └── 01_modelos_basicos.py      ← Tipos de dados, Enum, constraints, índices
│   │
│   ├── 03_relacionamentos/
│   │   ├── 01_one_to_many.py          ← Um para Muitos + cascade
│   │   ├── 02_many_to_many.py         ← Muitos para Muitos (simples e com dados)
│   │   └── 03_self_referential.py     ← Auto-relacionamento (hierarquias)
│   │
│   ├── 04_sessoes_transacoes/
│   │   └── 01_sessoes_transacoes.py   ← Ciclo de vida, rollback, savepoints
│   │
│   ├── 05_queries/
│   │   └── 01_queries_avancadas.py    ← Filtros, JOINs, GROUP BY, EXISTS, CASE WHEN
│   │
│   ├── 06_performance/
│   │   ├── 01_n_plus_1_e_loading.py   ← Lazy/Eager loading, selectinload, joinedload
│   │   └── 02_bulk_operations.py      ← bulk_insert, Core INSERT, Connection Pool
│   │
│   ├── 07_bancos_oltp/
│   │   └── 01_sqlite_postgresql_mysql.py ← URLs, drivers, configurações de produção
│   │
│   ├── 08_analytics/
│   │   └── 01_duckdb_analytics.py     ← DuckDB, window functions, BigQuery, Redshift
│   │
│   ├── 09_alembic/
│   │   ├── README_alembic.md          ← Guia completo de migrations
│   │   └── exemplo_migration.py       ← Demonstração de migration via código
│   │
│   ├── 10_async/
│   │   └── 01_async_sqlalchemy.py     ← AsyncSession, await, padrão FastAPI
│   │
│   └── 11_pandas_integracao/
│       └── 01_pandas_sqlalchemy.py    ← read_sql, to_sql, pipeline ETL completo
│
├── exercicios/
│   ├── basico.py                      ← CRUD, modelos, queries simples (com gabarito)
│   ├── intermediario.py               ← N+1, transações, relatórios com JOIN
│   └── avancado.py                    ← ETL, auditoria com eventos (com gabarito)
│
└── docs/
    └── cheatsheet.md                  ← Referência rápida de todos os padrões
```

---

## Tecnologias Utilizadas

| Tecnologia | Papel no Projeto |
|------------|-----------------|
| **SQLAlchemy 2.0** | ORM + Core — acesso ao banco |
| **Alembic** | Migrations — versionar o schema |
| **SQLite** | Banco de desenvolvimento (sem instalação) |
| **PostgreSQL** | Banco OLTP de produção |
| **MySQL** | Banco OLTP alternativo |
| **DuckDB** | Banco analítico embarcado (sem servidor) |
| **Pandas** | Manipulação de dados + integração banco↔DataFrame |
| **asyncpg / aiosqlite** | Drivers assíncronos para SQLAlchemy async |
| **python-dotenv** | Carregamento de variáveis de ambiente |

---

## Pré-requisitos

- Python 3.11+
- pip ou uv
- Git

Para módulos específicos (opcional):
- PostgreSQL instalado (módulos 07 e 10 com Postgres)
- MySQL instalado (módulo 07 com MySQL)

---

## Como Instalar

```bash
# 1. Clone o repositório
git clone https://github.com/Walterbiel/sqlalchemy-guia-completo.git
cd sqlalchemy-guia-completo

# 2. Crie um ambiente virtual
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / Mac
source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente (opcional — só para PostgreSQL/MySQL)
cp .env.example .env
# Edite o .env com suas credenciais
```

> **Nota:** Os exemplos com SQLite e DuckDB funcionam sem nenhuma configuração extra.
> PostgreSQL e MySQL requerem um banco rodando localmente.

---

## Como Executar

Crie a pasta de dados e execute os módulos na ordem desejada:

```bash
# Cria a pasta onde os bancos SQLite/DuckDB serão gerados
mkdir -p dados

# Módulo 1 — Core vs ORM (comece aqui!)
python src/01_core_vs_orm/01_sqlalchemy_core.py
python src/01_core_vs_orm/02_sqlalchemy_orm.py

# Módulo 2 — Modelos
python src/02_modelos_mapeamento/01_modelos_basicos.py

# Módulo 3 — Relacionamentos
python src/03_relacionamentos/01_one_to_many.py
python src/03_relacionamentos/02_many_to_many.py
python src/03_relacionamentos/03_self_referential.py

# Módulo 4 — Sessões
python src/04_sessoes_transacoes/01_sessoes_transacoes.py

# Módulo 5 — Queries avançadas
python src/05_queries/01_queries_avancadas.py

# Módulo 6 — Performance (N+1 e Bulk)
python src/06_performance/01_n_plus_1_e_loading.py
python src/06_performance/02_bulk_operations.py

# Módulo 7 — Bancos OLTP
python src/07_bancos_oltp/01_sqlite_postgresql_mysql.py

# Módulo 8 — Analytics com DuckDB
python src/08_analytics/01_duckdb_analytics.py

# Módulo 9 — Alembic (migrations)
python src/09_alembic/exemplo_migration.py

# Módulo 10 — Async
python src/10_async/01_async_sqlalchemy.py

# Módulo 11 — Pandas
python src/11_pandas_integracao/01_pandas_sqlalchemy.py
```

---

## Módulos do Guia

### Módulo 1 — Core vs ORM

O SQLAlchemy tem duas camadas. O **Core** é mais próximo do SQL — você monta queries com Python mas ainda controla cada detalhe. O **ORM** mapeia classes Python para tabelas automaticamente.

```python
# Core — você controla tudo
engine = create_engine("sqlite:///banco.db", echo=True)
tabela = Table("clientes", metadata, Column("id", Integer, primary_key=True), ...)
conn.execute(insert(tabela).values(nome="Alice"))

# ORM — mais pythônico, menos código
class Cliente(Base):
    __tablename__ = "clientes"
    id:   Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))

with Session(engine) as session:
    session.add(Cliente(nome="Alice"))
    session.commit()
```

### Módulo 2 — Modelos e Tipos de Dados

Como escolher o tipo certo para cada situação:

```python
# ❌ Float perde precisão para dinheiro
preco: Mapped[float] = mapped_column(Float)

# ✅ Numeric é exato para valores monetários
preco: Mapped[Decimal] = mapped_column(Numeric(10, 2))

# Timestamp automático
criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
```

### Módulo 3 — Relacionamentos

```python
# One-to-Many
pedidos: Mapped[list["Pedido"]] = relationship("Pedido", back_populates="cliente")

# Many-to-Many com dados na tabela de junção
class ItemPedido(Base):  # Tabela intermediária com campos extras
    pedido_id:  Mapped[int] = mapped_column(ForeignKey("pedidos.id"),   primary_key=True)
    produto_id: Mapped[int] = mapped_column(ForeignKey("produtos.id"),  primary_key=True)
    quantidade: Mapped[int] = mapped_column(Integer)  # dado extra!

# Self-Referential (hierarquia de categorias)
filhas: Mapped[list["Categoria"]] = relationship("Categoria", foreign_keys=[pai_id])
```

### Módulo 6 — Performance

```python
# ❌ N+1 — 1 query para deptos + 1 query por depto para funcs
deptos = session.scalars(select(Depto)).all()
for d in deptos:
    print(d.funcs)  # dispara query!

# ✅ selectinload — sempre 2 queries independente do tamanho
deptos = session.scalars(
    select(Depto).options(selectinload(Depto.funcs))
).all()

# ✅ Bulk insert — muito mais rápido que add() em loop
session.bulk_insert_mappings(Modelo, [{"campo": "valor"}, ...])
```

### Módulo 10 — Async (FastAPI pattern)

```python
engine = create_async_engine("postgresql+asyncpg://user:pass@host/db")
AsyncSession = async_sessionmaker(engine, expire_on_commit=False)

async def get_session():  # Dependency Injection para FastAPI
    async with AsyncSession() as session:
        yield session

async def listar():
    async with AsyncSession() as session:
        resultado = await session.execute(select(Cliente))
        return resultado.scalars().all()
```

---

## Exercícios

Todos os exercícios têm gabarito comentado — tente resolver antes de olhar!

| Nível | Arquivo | O que pratica |
|-------|---------|--------------|
| 🟢 Básico | `exercicios/basico.py` | Criar modelos · CRUD · Filtros · ORDER BY |
| 🟡 Intermediário | `exercicios/intermediario.py` | N+1 · Transações atômicas · JOINs · Agregações |
| 🔴 Avançado | `exercicios/avancado.py` | Pipeline ETL · Eventos de auditoria · Analytics |

```bash
python exercicios/basico.py       # Roda os gabaritos para verificar
python exercicios/intermediario.py
python exercicios/avancado.py
```

---

## Cheatsheet

Referência rápida de todos os padrões em um único arquivo: [docs/cheatsheet.md](docs/cheatsheet.md)

Inclui: URLs de conexão · Tipos de coluna · CRUD · Filtros · Loading strategies · Bulk operations · Async · Pandas · Alembic CLI

---

## Boas Práticas Aplicadas

| Prática | Onde ver |
|---------|----------|
| `Numeric` para dinheiro (não `Float`) | `src/02_modelos_mapeamento/` |
| `pool_pre_ping=True` em produção | `src/07_bancos_oltp/` |
| `selectinload` para evitar N+1 | `src/06_performance/` |
| Credenciais em `.env` (nunca no código) | `.env.example` |
| Cascade correto em relacionamentos | `src/03_relacionamentos/` |
| `expire_on_commit=False` no async | `src/10_async/` |
| `chunksize` para grandes DataFrames | `src/11_pandas_integracao/` |
| Transações atômicas para operações críticas | `src/04_sessoes_transacoes/` |

---

## Possíveis Melhorias

- [ ] Testes unitários com pytest e banco SQLite em memória
- [ ] Exemplo completo de API FastAPI + SQLAlchemy Async
- [ ] Módulo sobre índices avançados do PostgreSQL (GIN, BRIN, partial index)
- [ ] Integração com Pydantic v2 para validação de modelos
- [ ] Exemplos com pgvector para busca semântica (AI/RAG)
- [ ] Pipeline de dados com Prefect ou Airflow usando SQLAlchemy

---

## Autor

**Walter Gonzaga**

| Canal | Link |
|-------|------|
| YouTube | [@gonzagadosdados](https://www.youtube.com/@gonzagadosdados) |
| Instagram | [@walter.codadados](https://www.instagram.com/walter.codadados) |
| LinkedIn | [walter-gonzaga](https://www.linkedin.com/in/walter-gonzaga) |
| GitHub | [Walterbiel](https://github.com/Walterbiel) |

---

<div align="center">

Se este repositório foi útil, deixe uma ⭐ no GitHub!

</div>
