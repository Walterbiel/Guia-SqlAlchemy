# ============================================================
# Conexão com Bancos OLTP — SQLite, PostgreSQL, MySQL
# ============================================================
# OLTP = Online Transaction Processing
# São bancos otimizados para:
#   - Muitas transações simultâneas
#   - Operações INSERT/UPDATE/DELETE frequentes
#   - Consistência dos dados (ACID)
#   - Latência baixa por operação
#
# SQLAlchemy usa URLs de conexão padronizadas:
#   dialeto+driver://usuario:senha@host:porta/banco
# ============================================================

import os
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.pool import NullPool, StaticPool

# ============================================================
# 1. SQLite — Banco embarcado, sem servidor
# ============================================================
# Ideal para: desenvolvimento, testes, aplicações desktop,
#             protótipos, aplicações de pequeno porte

print("=" * 55)
print("1. SQLite")
print("=" * 55)

# ── Modo 1: Arquivo em disco ─────────────────────────────────
engine_sqlite_arquivo = create_engine(
    "sqlite:///./dados/meu_banco.db",   # Arquivo criado na pasta dados/
    echo=False,
    connect_args={
        "check_same_thread": False,  # Necessário para multi-threading
                                      # (ex: uso com FastAPI/Flask)
    },
)

# ── Modo 2: Banco em memória (perfeito para testes!) ─────────
engine_sqlite_memoria = create_engine(
    "sqlite:///:memory:",              # :memory: = banco temporário na RAM
    echo=False,
    connect_args={"check_same_thread": False},
    # StaticPool garante que todos os threads usam a mesma conexão
    # Necessário para SQLite em memória compartilhado
    poolclass=StaticPool,
)

with engine_sqlite_arquivo.connect() as conn:
    conn.execute(text("CREATE TABLE IF NOT EXISTS teste (id INTEGER PRIMARY KEY, nome TEXT)"))
    conn.execute(text("INSERT OR IGNORE INTO teste VALUES (1, 'SQLite funciona!')"))
    conn.commit()

    resultado = conn.execute(text("SELECT * FROM teste")).fetchone()
    print(f"  ✅ SQLite arquivo: {resultado}")

print("""
  📋 URLs SQLite:
    sqlite:///./relativo.db          → Arquivo relativo
    sqlite:////abs/caminho/banco.db  → Caminho absoluto (4 barras!)
    sqlite:///:memory:               → Em memória

  ⚙️  Limitações do SQLite:
    - Não suporta escritas simultâneas (1 writer por vez)
    - Sem types enforcement (aceita qualquer tipo em qualquer coluna)
    - Não suporta ALTER TABLE avançado (Alembic tem workarounds)
    - NÃO use em produção com múltiplos usuários simultâneos
""")


# ============================================================
# 2. PostgreSQL — O banco relacional open source mais completo
# ============================================================
# Ideal para: aplicações web/API, sistemas de médio a grande porte,
#             analytics com dados relacionais, PostGIS (geoespacial)

print("=" * 55)
print("2. PostgreSQL")
print("=" * 55)

# Carrega credenciais do .env (nunca deixar fixo no código!)
POSTGRES_URL = os.getenv(
    "POSTGRES_URL",
    "postgresql+psycopg2://postgres:senha@localhost:5432/sqlalchemy_guia"
)

def criar_engine_postgres():
    return create_engine(
        POSTGRES_URL,
        echo=False,
        # Pool configurado para aplicações web
        pool_size=10,           # 10 conexões permanentes no pool
        max_overflow=20,        # +20 extras em picos
        pool_timeout=30,        # Espera até 30s por uma conexão
        pool_recycle=1800,      # Recria conexões a cada 30 minutos
        pool_pre_ping=True,     # Testa se a conexão ainda está viva antes de usar
                                 # Evita erros de "conexão perdida" em produção!
        connect_args={
            "connect_timeout": 10,      # Timeout para conectar
            "application_name": "sqlalchemy-guia",  # Aparece no pg_stat_activity
        },
    )

print(f"""
  📋 URLs PostgreSQL:
    postgresql+psycopg2://user:pass@host:5432/banco   → Síncrono (psycopg2)
    postgresql+asyncpg://user:pass@host:5432/banco    → Assíncrono (asyncpg)
    postgresql+pg8000://user:pass@host:5432/banco     → Pure Python (pg8000)

  ⚙️  Drivers disponíveis:
    psycopg2       → O mais usado, confiável, maduro (pip install psycopg2-binary)
    asyncpg        → Para SQLAlchemy async (pip install asyncpg)
    pg8000         → Pure Python, sem compilação C (mais lento)

  ✅ Vantagens do PostgreSQL:
    - ACID completo com alta performance
    - Tipos avançados: JSONB, Arrays, UUID, HSTORE
    - Full-text search nativo
    - Extensões: PostGIS, TimescaleDB, pgvector
    - COPY para importação em massa ultra-rápida
    - Explain Analyze para debug de queries
""")


# ============================================================
# 3. MySQL / MariaDB
# ============================================================
# Ideal para: CMS (WordPress, Drupal), e-commerce legado,
#             aplicações com ecossistema LAMP

print("=" * 55)
print("3. MySQL / MariaDB")
print("=" * 55)

MYSQL_URL = os.getenv(
    "MYSQL_URL",
    "mysql+pymysql://root:senha@localhost:3306/sqlalchemy_guia"
)

def criar_engine_mysql():
    return create_engine(
        MYSQL_URL,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_recycle=3600,      # MySQL fecha conexões ociosas — recicle!
        pool_pre_ping=True,     # MUITO IMPORTANTE no MySQL! Evita OperationalError
        connect_args={
            "connect_timeout": 10,
            "charset": "utf8mb4",   # Suporte completo a emojis e Unicode
        },
    )

print("""
  📋 URLs MySQL:
    mysql+pymysql://user:pass@host:3306/banco         → PyMySQL (pure Python)
    mysql+mysqlconnector://user:pass@host:3306/banco  → Conector oficial MySQL
    mysql+aiomysql://user:pass@host:3306/banco        → Async

  ⚙️  Configurações importantes MySQL:
    charset=utf8mb4   → Necessário para suporte completo a Unicode/Emoji
    pool_pre_ping=True → MySQL fecha conexões ociosas após wait_timeout
                          pool_pre_ping detecta e reconecta automaticamente

  ⚠️  Diferenças MySQL vs PostgreSQL no SQLAlchemy:
    - MySQL tem TINYINT(1) para Boolean (não boolean nativo)
    - MySQL tem AUTO_INCREMENT (não SEQUENCE)
    - MySQL tem comportamento diferente para NULL em UNIQUE
    - Prefer PostgreSQL para novos projetos
""")


# ============================================================
# 4. Boas práticas para conexões em produção
# ============================================================
print("=" * 55)
print("4. BOAS PRÁTICAS EM PRODUÇÃO")
print("=" * 55)

print("""
  🔐 Segurança:
    ✅ Sempre use variáveis de ambiente para credenciais
    ✅ Nunca commite .env com dados reais (use .env.example)
    ✅ Use usuários com permissões mínimas necessárias
    ✅ Habilite SSL/TLS para conexões remotas

  ⚡ Performance:
    ✅ pool_pre_ping=True → Evita erros de conexão perdida
    ✅ pool_recycle → Recria conexões antigas (evita timeouts)
    ✅ Dimensione pool_size de acordo com workers da API
    ✅ Use NullPool em ambientes serverless (Lambda, Cloud Functions)

  🔍 Monitoramento:
    ✅ Ative query logging em desenvolvimento (echo=True)
    ✅ Em produção, use logging do Python com level=WARNING
    ✅ Use pg_stat_activity (PostgreSQL) ou SHOW PROCESSLIST (MySQL)
       para ver queries ativas em tempo real

  📋 Checklist de configuração:
    [ ] URL de conexão em variável de ambiente
    [ ] pool_pre_ping=True
    [ ] pool_recycle configurado
    [ ] Timeout de conexão definido
    [ ] Charset UTF-8 (MySQL)
    [ ] SSL em produção
""")

# ── Exemplo: Factory function para criar engines ─────────────
def criar_engine(banco: str = "sqlite") -> object:
    """
    Factory que cria a engine correta baseada no banco escolhido.
    Útil para alternar entre ambientes (dev/test/prod).
    """
    configs = {
        "sqlite": {
            "url": "sqlite:///./dados/banco.db",
            "echo": True,
            "connect_args": {"check_same_thread": False},
        },
        "postgres": {
            "url": os.getenv("POSTGRES_URL", ""),
            "echo": False,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 1800,
        },
        "mysql": {
            "url": os.getenv("MYSQL_URL", ""),
            "echo": False,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 3600,
        },
    }

    if banco not in configs:
        raise ValueError(f"Banco '{banco}' não suportado. Use: {list(configs.keys())}")

    config = configs[banco]
    url = config.pop("url")
    return create_engine(url, **config)


print("✅ Conexões com bancos OLTP demonstradas!")
