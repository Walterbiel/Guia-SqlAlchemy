# Alembic — Migrations de Banco de Dados

> Alembic é o sistema de migrations oficial do SQLAlchemy.
> Ele rastreia mudanças nos seus modelos e gera scripts SQL para aplicá-las no banco.

## Por que usar Migrations?

Sem migrations, você teria que executar ALTER TABLE manualmente em cada ambiente.
Com Alembic, você versiona as mudanças como faz com o código.

```
[Modelo Python mudou] → alembic revision --autogenerate → [Script de migration] → alembic upgrade head → [Banco atualizado]
```

## Instalação e Setup Inicial

```bash
pip install alembic

# Inicializa o Alembic no projeto (cria pasta alembic/ e alembic.ini)
alembic init alembic
```

## Estrutura criada pelo Alembic

```
alembic/
├── alembic.ini          ← Configuração principal (URL do banco)
├── env.py               ← Script de ambiente (importa seus modelos)
└── versions/            ← Pasta com os scripts de migration
    └── 001_xxx.py       ← Cada migration é um arquivo aqui
```

## Configurando o alembic.ini

```ini
# alembic.ini
[alembic]
script_location = alembic

# URL do banco — ou use variável de ambiente no env.py
sqlalchemy.url = postgresql+psycopg2://user:pass@localhost/banco
```

## Configurando o env.py (passo mais importante)

```python
# alembic/env.py
from alembic import context
from sqlalchemy import engine_from_config, pool

# 👇 IMPORTE SEUS MODELOS AQUI!
from src.models import Base  # Sua declarative base

# Isso permite autogenerate detectar mudanças
target_metadata = Base.metadata

def run_migrations_online():
    ...
```

## Comandos Essenciais

```bash
# Criar uma nova migration manualmente
alembic revision -m "adiciona coluna email em usuarios"

# Criar migration AUTOMATICAMENTE detectando mudanças nos modelos
alembic revision --autogenerate -m "adiciona coluna email"

# Aplicar todas as migrations pendentes
alembic upgrade head

# Aplicar apenas 1 migration
alembic upgrade +1

# Voltar 1 migration (rollback)
alembic downgrade -1

# Voltar para o início (CUIDADO! Apaga todos os dados)
alembic downgrade base

# Ver migrations aplicadas
alembic history --verbose

# Ver migration atual do banco
alembic current

# Ver o SQL que seria executado (sem executar)
alembic upgrade head --sql
```

## Exemplo de Script de Migration

```python
# alembic/versions/001_create_usuarios.py

from alembic import op
import sqlalchemy as sa

# Identificador único desta migration
revision = '001_abc123'
down_revision = None          # None = é a primeira migration
branch_labels = None
depends_on = None

def upgrade() -> None:
    """Cria a tabela usuarios."""
    op.create_table(
        'usuarios',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('nome', sa.String(100), nullable=False),
        sa.Column('email', sa.String(150), nullable=False, unique=True),
        sa.Column('ativo', sa.Boolean(), default=True),
    )

def downgrade() -> None:
    """Desfaz: remove a tabela usuarios."""
    op.drop_table('usuarios')
```

## Boas Práticas

| Prática | Por quê |
|---------|---------|
| Sempre implementar `downgrade()` | Permite rollback em produção |
| Testar migration em banco de dev antes de prod | Evita surpresas |
| Uma migration por mudança lógica | Facilita rollback granular |
| Nunca editar uma migration já aplicada em prod | Causa inconsistências |
| Usar `--autogenerate` e revisar o resultado | Autogenerate pode errar em casos complexos |
| Commitar migrations junto com o código | Models e banco ficam sincronizados |

## Operações comuns de migration

```python
# Adicionar coluna
op.add_column('tabela', sa.Column('nova_col', sa.String(100)))

# Remover coluna
op.drop_column('tabela', 'coluna_antiga')

# Renomear coluna
op.alter_column('tabela', 'nome_antigo', new_column_name='nome_novo')

# Adicionar índice
op.create_index('idx_tabela_col', 'tabela', ['coluna'])

# Adicionar FK
op.create_foreign_key(
    'fk_pedidos_clientes', 'pedidos', 'clientes',
    ['cliente_id'], ['id']
)

# SQL puro (para casos que o op. não cobre)
op.execute("UPDATE usuarios SET ativo = true WHERE ativo IS NULL")
```
