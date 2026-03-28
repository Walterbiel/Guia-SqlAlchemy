# ============================================================
# SQLAlchemy CORE — Camada de baixo nível
# ============================================================
# O SQLAlchemy tem duas formas de trabalhar com banco de dados:
#
#   CORE  → Você escreve SQL de forma estruturada com Python,
#            mas ainda controla cada detalhe da query.
#            É mais próximo do SQL puro.
#
#   ORM   → Você trabalha com classes Python (modelos) e o
#            SQLAlchemy gera o SQL automaticamente.
#
# Este arquivo demonstra o uso do CORE.
# ============================================================

from sqlalchemy import (
    create_engine,   # Cria a conexão com o banco
    MetaData,        # Guarda o "mapa" das tabelas
    Table,           # Define uma tabela
    Column,          # Define uma coluna
    Integer,         # Tipo de dado inteiro
    String,          # Tipo de dado texto
    Float,           # Tipo de dado decimal
    insert,          # Operação INSERT
    select,          # Operação SELECT
    update,          # Operação UPDATE
    delete,          # Operação DELETE
    text,            # SQL puro como texto
)

# ── 1. Criando a engine (conexão com o banco) ────────────────
# A engine é o ponto central do SQLAlchemy.
# Ela sabe como falar com cada tipo de banco.
#
# Formato da URL: dialeto+driver://usuario:senha@host:porta/banco
# Para SQLite em memória usamos ":memory:" — perfeito para testes!

engine = create_engine(
    "sqlite:///./dados/core_exemplo.db",  # SQLite em arquivo local
    echo=True,    # echo=True imprime o SQL gerado no terminal — ótimo para aprender!
    future=True,  # Usa a API moderna do SQLAlchemy 2.0
)

# ── 2. Definindo tabelas com MetaData ────────────────────────
# O MetaData é como um "dicionário" que guarda a estrutura
# de todas as suas tabelas em memória.

metadata = MetaData()

# Definindo a tabela "clientes" usando a abordagem Core
# Aqui você escreve explicitamente cada coluna e seu tipo.
tabela_clientes = Table(
    "clientes",      # Nome da tabela no banco
    metadata,        # Associa ao nosso MetaData
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("nome", String(100), nullable=False),
    Column("email", String(150), nullable=False, unique=True),
    Column("cidade", String(80)),
)

tabela_pedidos = Table(
    "pedidos",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cliente_id", Integer, nullable=False),  # Chave estrangeira manual
    Column("produto", String(200), nullable=False),
    Column("valor", Float, nullable=False),
)

# Cria fisicamente as tabelas no banco (se não existirem)
# checkfirst=True evita erro caso a tabela já exista
metadata.create_all(engine, checkfirst=True)
print("✅ Tabelas criadas com sucesso!")


# ── 3. INSERT — Inserindo dados ──────────────────────────────
# No Core, usamos o construtor insert() para montar a query.

with engine.connect() as conn:
    # Insere um único registro
    stmt_insert = insert(tabela_clientes).values(
        nome="Alice Souza",
        email="alice@email.com",
        cidade="São Paulo",
    )
    conn.execute(stmt_insert)

    # Insere múltiplos registros de uma vez (mais eficiente!)
    conn.execute(
        insert(tabela_clientes),
        [
            {"nome": "Bruno Lima",   "email": "bruno@email.com",  "cidade": "Rio de Janeiro"},
            {"nome": "Carla Dias",   "email": "carla@email.com",  "cidade": "Belo Horizonte"},
            {"nome": "Diego Ramos",  "email": "diego@email.com",  "cidade": "São Paulo"},
        ],
    )

    # Insere pedidos para os clientes
    conn.execute(
        insert(tabela_pedidos),
        [
            {"cliente_id": 1, "produto": "Notebook",  "valor": 4500.00},
            {"cliente_id": 1, "produto": "Mouse",     "valor": 120.00},
            {"cliente_id": 2, "produto": "Monitor",   "valor": 1800.00},
            {"cliente_id": 3, "produto": "Teclado",   "valor": 350.00},
        ],
    )

    # IMPORTANTE: No SQLAlchemy 2.0, você precisa fazer commit explicitamente
    conn.commit()
    print("✅ Dados inseridos!")


# ── 4. SELECT — Consultando dados ───────────────────────────
with engine.connect() as conn:

    # Selecionando todos os clientes
    stmt_select = select(tabela_clientes)
    resultado = conn.execute(stmt_select)

    print("\n📋 Todos os clientes:")
    for linha in resultado:
        print(f"  ID: {linha.id} | Nome: {linha.nome} | Cidade: {linha.cidade}")

    # Filtrando com WHERE
    stmt_sp = select(tabela_clientes).where(
        tabela_clientes.c.cidade == "São Paulo"  # .c = acessar colunas da tabela
    )
    resultado_sp = conn.execute(stmt_sp)

    print("\n📋 Clientes de São Paulo:")
    for linha in resultado_sp:
        print(f"  {linha.nome} — {linha.email}")

    # Selecionando colunas específicas
    stmt_cols = select(
        tabela_clientes.c.nome,
        tabela_clientes.c.email,
    ).order_by(tabela_clientes.c.nome)  # Ordenando por nome

    resultado_cols = conn.execute(stmt_cols)
    print("\n📋 Apenas nome e email (ordenado):")
    for linha in resultado_cols:
        print(f"  {linha.nome} → {linha.email}")


# ── 5. UPDATE — Atualizando dados ────────────────────────────
with engine.connect() as conn:

    stmt_update = (
        update(tabela_clientes)
        .where(tabela_clientes.c.nome == "Alice Souza")
        .values(cidade="Campinas")
    )
    conn.execute(stmt_update)
    conn.commit()
    print("\n✅ Cidade de Alice atualizada para Campinas")


# ── 6. DELETE — Removendo dados ──────────────────────────────
with engine.connect() as conn:

    stmt_delete = delete(tabela_clientes).where(
        tabela_clientes.c.email == "diego@email.com"
    )
    conn.execute(stmt_delete)
    conn.commit()
    print("✅ Diego removido com sucesso")


# ── 7. SQL puro com text() ───────────────────────────────────
# Quando precisar de SQL que o Core não suporta diretamente,
# use text() para escrever SQL como string — mas com parâmetros
# seguros (nunca concatene strings! Isso causa SQL Injection).

with engine.connect() as conn:

    stmt_raw = text(
        "SELECT nome, cidade FROM clientes WHERE cidade = :cidade"
    )
    # O :cidade é um parâmetro seguro — nunca concatene strings!
    resultado_raw = conn.execute(stmt_raw, {"cidade": "São Paulo"})

    print("\n📋 Clientes de SP via SQL puro:")
    for linha in resultado_raw:
        print(f"  {linha.nome} — {linha.cidade}")


# ── 💡 O que acontece se mudar echo=True para echo=False? ────
# Você deixa de ver o SQL gerado no terminal.
# Em produção, sempre use echo=False para não poluir os logs.
# Em desenvolvimento/estudo, echo=True é essencial para aprender
# o que o SQLAlchemy está fazendo por baixo dos panos.

print("\n✅ Exemplo CORE concluído!")
print("💡 Dica: Olhe o SQL impresso acima — é exatamente o que vai para o banco!")
