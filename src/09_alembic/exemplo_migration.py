# ============================================================
# Alembic — Exemplo Completo de Migrations
# ============================================================
# Este arquivo simula o fluxo completo do Alembic:
#   1. Modelos ORM (estado inicial)
#   2. Configuração do Alembic
#   3. Criação de migrations via código (sem CLI)
#   4. Aplicação de upgrade e downgrade
#
# Em projetos reais você usaria a CLI:
#   alembic revision --autogenerate -m "descricao"
#   alembic upgrade head
# ============================================================

from sqlalchemy import create_engine, String, Integer, Boolean, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# ── Importar Alembic ─────────────────────────────────────────
from alembic import op
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.operations import Operations


class Base(DeclarativeBase):
    pass


# ── Estado INICIAL dos modelos (v1) ──────────────────────────
class UsuarioV1(Base):
    """
    Versão 1 do modelo Usuario.
    Campos iniciais: id, nome, email
    """
    __tablename__ = "usuarios"

    id:    Mapped[int] = mapped_column(Integer, primary_key=True)
    nome:  Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)


# ── Engine para demonstração ─────────────────────────────────
engine = create_engine("sqlite:///./dados/alembic_demo.db", echo=False)
Base.metadata.create_all(engine)  # Cria tabela com estado v1

print("=" * 55)
print("DEMONSTRAÇÃO — ALEMBIC MIGRATIONS")
print("=" * 55)
print("✅ Tabela 'usuarios' criada (v1: id, nome, email)")


# ── Aplicando migration via código ───────────────────────────
# Em projetos reais, você roda: alembic upgrade head
# Aqui demonstramos o mesmo processo via código Python

with engine.connect() as conn:
    ctx = MigrationContext.configure(conn)
    operations = Operations(ctx)

    # ── Migration 1: Adicionar coluna 'ativo' ────────────────
    print("\n🔄 Aplicando Migration 1: adicionar coluna 'ativo'")
    try:
        operations.add_column(
            "usuarios",
            # Coluna nova com valor padrão TRUE para registros existentes
            __import__("sqlalchemy").Column(
                "ativo",
                Boolean(),
                server_default="1",  # SQLite usa 1/0 para boolean
                nullable=False,
            )
        )
        print("  ✅ Coluna 'ativo' adicionada!")
    except Exception as e:
        print(f"  ⚠️  Coluna já existe: {e}")

    # ── Migration 2: Adicionar índice de performance ──────────
    print("\n🔄 Aplicando Migration 2: criar índice em 'email'")
    try:
        operations.create_index(
            "idx_usuarios_email",  # Nome do índice
            "usuarios",             # Tabela
            ["email"],             # Colunas
            unique=True,           # Índice único
        )
        print("  ✅ Índice 'idx_usuarios_email' criado!")
    except Exception as e:
        print(f"  ⚠️  Índice já existe: {e}")

    conn.commit()


# ── Inserindo dados de teste ──────────────────────────────────
with engine.connect() as conn:
    try:
        conn.execute(text(
            "INSERT INTO usuarios (nome, email, ativo) VALUES "
            "('Alice', 'alice@email.com', 1),"
            "('Bruno', 'bruno@email.com', 1),"
            "('Carla', 'carla@email.com', 0)"
        ))
        conn.commit()
        print("\n✅ Dados inseridos!")
    except Exception:
        pass  # Já existem

    resultado = conn.execute(text("SELECT * FROM usuarios")).fetchall()
    print("\n📋 Estado atual da tabela:")
    for linha in resultado:
        print(f"  {linha}")


# ── Script de migration completo para uso real ───────────────
EXEMPLO_MIGRATION_REAL = '''
# ============================================================
# alembic/versions/20240101_adiciona_perfil_usuario.py
# ============================================================
# Gerado por: alembic revision --autogenerate -m "adiciona perfil"
# ============================================================

from alembic import op
import sqlalchemy as sa

revision = 'abc123def456'
down_revision = 'previous_revision_id'  # ID da migration anterior
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Mudanças que vão para frente (aplicar).
    Rodado por: alembic upgrade head
    """
    # Adiciona tabela de perfis
    op.create_table(
        'perfis_usuario',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('usuario_id', sa.Integer(), sa.ForeignKey('usuarios.id'), nullable=False),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('avatar_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('idx_perfil_usuario', 'perfis_usuario', ['usuario_id'])

    # Adiciona coluna na tabela existente
    op.add_column('usuarios', sa.Column('ultimo_login', sa.DateTime(), nullable=True))

    # Migração de dados (backfill)
    op.execute("UPDATE usuarios SET ativo = true WHERE ativo IS NULL")


def downgrade() -> None:
    """
    Desfaz as mudanças (rollback).
    Rodado por: alembic downgrade -1
    """
    op.drop_column('usuarios', 'ultimo_login')
    op.drop_index('idx_perfil_usuario', 'perfis_usuario')
    op.drop_table('perfis_usuario')
'''

print("\n📝 Exemplo de script real de migration:")
print(EXEMPLO_MIGRATION_REAL)

print("\n✅ Exemplo Alembic concluído!")
print("💡 Em projetos reais, use a CLI:")
print("   alembic revision --autogenerate -m 'descricao'")
print("   alembic upgrade head")
