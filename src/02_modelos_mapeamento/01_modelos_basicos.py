# ============================================================
# Modelos e Mapeamento — Construindo modelos robustos
# ============================================================
# Aqui aprendemos a criar modelos completos com:
#   - Tipos de dados corretos para cada situação
#   - Constraints (restrições) de integridade
#   - Valores padrão (defaults)
#   - Índices para performance
#   - Validações básicas
# ============================================================

from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    create_engine,
    String,
    Integer,
    Float,
    Numeric,      # Para valores monetários — mais preciso que Float
    Boolean,
    DateTime,
    Date,
    Text,         # Texto longo (sem limite de caracteres)
    JSON,         # Armazena JSON diretamente na coluna
    Enum,         # Valores permitidos são fixos (ex: status)
    Index,        # Para criar índices explicitamente
    CheckConstraint,  # Constraint com expressão SQL
    UniqueConstraint, # Uniqueness em múltiplas colunas
    func,         # Funções SQL (ex: func.now())
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    Session,
)
import enum  # Python nativo para criar Enum


# ── 1. Enum Python — tipo com valores fixos ──────────────────
# Use quando a coluna só aceita valores de uma lista definida.
# Ex: status de um pedido, tipo de usuário, etc.

class StatusPedido(enum.Enum):
    PENDENTE   = "pendente"
    CONFIRMADO = "confirmado"
    ENVIADO    = "enviado"
    ENTREGUE   = "entregue"
    CANCELADO  = "cancelado"


class TipoCliente(enum.Enum):
    PESSOA_FISICA   = "PF"
    PESSOA_JURIDICA = "PJ"


# ── 2. Base comum com campos de auditoria ────────────────────
# Uma boa prática é ter uma Base com campos que toda tabela tem:
# created_at e updated_at. Assim você não esquece de colocar.

class Base(DeclarativeBase):
    pass


class TimestampMixin:
    """
    Mixin: uma classe auxiliar para adicionar campos de auditoria.
    Qualquer model que herdar isso ganha created_at e updated_at.
    """
    # server_default=func.now() deixa o BANCO preencher a data
    # É mais confiável que o Python (evita problemas de fuso horário)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),  # Atualiza automaticamente no UPDATE
        nullable=False,
    )


# ── 3. Modelo completo de Produto ────────────────────────────
class Produto(TimestampMixin, Base):
    """
    Demonstra os principais tipos de coluna do SQLAlchemy.
    """
    __tablename__ = "produtos"

    # Integer com autoincrement
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # String com tamanho máximo e obrigatoriedade
    nome: Mapped[str] = mapped_column(String(200), nullable=False)

    # String opcional (pode ser NULL) — note o "| None"
    descricao: Mapped[str | None] = mapped_column(Text)

    # Numeric para dinheiro — Float perde precisão em operações!
    # precision=10 dígitos totais, scale=2 casas decimais
    preco: Mapped[Decimal] = mapped_column(Numeric(precision=10, scale=2), nullable=False)

    # Float para valores que não precisam de precisão exata
    peso_kg: Mapped[float | None] = mapped_column(Float)

    # Integer com valor padrão Python (default no lado da aplicação)
    estoque: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Boolean
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Enum — coluna que só aceita os valores do enum StatusPedido
    # Não é um StatusPedido de pedido, mas serve para exemplificar
    categoria: Mapped[str | None] = mapped_column(
        Enum("eletronico", "vestuario", "alimento", "outro", name="categoria_enum")
    )

    # JSON — armazena dados semi-estruturados
    # Útil para atributos variáveis por produto
    atributos: Mapped[dict | None] = mapped_column(JSON)

    # Date (sem hora) — para datas simples
    validade: Mapped[date | None] = mapped_column(Date)

    # ── Constraints de tabela (regras de negócio no banco) ───
    __table_args__ = (
        # Garante que o preço nunca seja negativo
        CheckConstraint("preco >= 0", name="check_preco_positivo"),

        # Garante que o estoque nunca seja negativo
        CheckConstraint("estoque >= 0", name="check_estoque_positivo"),

        # Índice para acelerar buscas por nome (buscas frequentes)
        Index("idx_produto_nome", "nome"),

        # Índice para filtros por ativo+categoria (queries comuns)
        Index("idx_produto_ativo_categoria", "ativo", "categoria"),
    )

    def __repr__(self) -> str:
        return f"<Produto(id={self.id}, nome='{self.nome}', preco={self.preco})>"


# ── 4. Modelo de Usuário com constraints únicos compostos ────
class Usuario(TimestampMixin, Base):
    """
    Demonstra UniqueConstraint em múltiplas colunas.
    """
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False)
    tipo: Mapped[TipoCliente] = mapped_column(
        Enum(TipoCliente),   # Usa o Enum Python que criamos
        nullable=False,
        default=TipoCliente.PESSOA_FISICA,
    )
    cpf_cnpj: Mapped[str | None] = mapped_column(String(20))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        # Email único POR TIPO — mesmo email pode existir como PF e PJ
        UniqueConstraint("email", "tipo", name="uq_email_tipo"),

        # Índice para busca por email (login)
        Index("idx_usuario_email", "email"),
    )

    def __repr__(self) -> str:
        return f"<Usuario(id={self.id}, email='{self.email}', tipo={self.tipo.value})>"


# ── 5. Testando os modelos ───────────────────────────────────
engine = create_engine("sqlite:///./dados/modelos.db", echo=True)
Base.metadata.create_all(engine)

with Session(engine) as session:
    # Criando produto com diferentes tipos de dados
    produto = Produto(
        nome="Notebook Dell XPS",
        descricao="Notebook premium para desenvolvimento",
        preco=Decimal("8999.99"),          # Use Decimal para dinheiro!
        peso_kg=1.8,
        estoque=15,
        ativo=True,
        categoria="eletronico",
        atributos={                        # JSON direto como dict Python
            "processador": "Intel i7",
            "ram": "16GB",
            "armazenamento": "512GB SSD",
        },
    )

    usuario = Usuario(
        nome="Walter Gonzaga",
        email="walter@email.com",
        tipo=TipoCliente.PESSOA_FISICA,
        cpf_cnpj="123.456.789-00",
    )

    session.add_all([produto, usuario])
    session.commit()

    print(f"\n✅ Criados: {produto} | {usuario}")
    print(f"   Atributos JSON: {produto.atributos}")
    print(f"   Tipo do usuário: {usuario.tipo.value}")  # Acessa o valor do Enum


# ── 💡 O que acontece se mudar Float por Numeric para preço? ─
# Float usa ponto flutuante binário → pode gerar imprecisões:
#   0.1 + 0.2 = 0.30000000000000004 (erro!)
# Numeric usa precisão decimal exata → seguro para dinheiro:
#   Decimal("0.1") + Decimal("0.2") = Decimal("0.3") (correto!)
# Sempre use Numeric/Decimal para valores monetários!

print("\n✅ Modelos criados com sucesso!")
