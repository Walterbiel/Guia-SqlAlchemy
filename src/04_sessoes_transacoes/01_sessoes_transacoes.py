# ============================================================
# Sessões e Transações — O coração do ORM
# ============================================================
# A Session é o mecanismo central do SQLAlchemy ORM.
# Ela funciona como uma "unidade de trabalho":
#   1. Você faz mudanças nos objetos Python
#   2. A Session rastreia tudo
#   3. No commit(), ela envia tudo para o banco de uma vez
#
# Ciclo de vida de um objeto na Session:
#   Transient → Pending → Persistent → Detached → Deleted
# ============================================================

from decimal import Decimal
from sqlalchemy import create_engine, String, Integer, Numeric, ForeignKey, select, text
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    Session,
    sessionmaker,    # Fábrica de sessions
)
from sqlalchemy.exc import IntegrityError  # Erro de constraint violada


class Base(DeclarativeBase):
    pass


class Conta(Base):
    __tablename__ = "contas"

    id:    Mapped[int]      = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:  Mapped[str]      = mapped_column(String(100), nullable=False)
    saldo: Mapped[Decimal]  = mapped_column(Numeric(12, 2), nullable=False, default=0)

    def __repr__(self) -> str:
        return f"<Conta(nome='{self.nome}', saldo={self.saldo})>"


engine = create_engine("sqlite:///./dados/sessoes.db", echo=False)
Base.metadata.create_all(engine)


# ── 1. Ciclo de vida de um objeto na Session ─────────────────
print("=" * 55)
print("1. CICLO DE VIDA DOS OBJETOS")
print("=" * 55)

with Session(engine) as session:

    # Estado: TRANSIENT — objeto criado mas não rastreado
    conta = Conta(nome="Alice", saldo=Decimal("1000.00"))
    print(f"Transient? {conta not in session}")  # True — não está na session

    # Estado: PENDING — adicionado à session, aguardando commit
    session.add(conta)
    print(f"Pending? {conta in session}")  # True — na session, sem ID ainda

    # flush() envia para o banco (em transação aberta) — ID é gerado
    session.flush()
    print(f"Persistent? ID={conta.id}")  # Tem ID — está no banco (não commitado)

    # commit() confirma a transação
    session.commit()
    print(f"Após commit: {conta}")

    # Estado: DETACHED — objeto fora de qualquer session
    session.expunge(conta)  # Remove da session explicitamente
    print(f"Detached? {conta not in session}")  # True


# ── 2. Rollback — desfazendo mudanças ────────────────────────
print("\n" + "=" * 55)
print("2. ROLLBACK")
print("=" * 55)

with Session(engine) as session:

    # Busca Alice
    alice = session.scalars(select(Conta).where(Conta.nome == "Alice")).first()
    saldo_original = alice.saldo
    print(f"Saldo original de Alice: R$ {saldo_original:.2f}")

    # Simula uma operação que vai falhar
    alice.saldo = Decimal("9999.99")
    print(f"Saldo modificado (ainda não commitado): R$ {alice.saldo:.2f}")

    # Desfaz TODAS as mudanças da session atual
    session.rollback()
    print(f"Após rollback: R$ {alice.saldo:.2f}")  # Voltou ao valor original!

    # OBS: após rollback, os objetos são "refrescados" do banco
    session.refresh(alice)  # Garante que está com os dados mais recentes
    print(f"Após refresh: R$ {alice.saldo:.2f}")


# ── 3. Transação atômica — tudo ou nada ──────────────────────
print("\n" + "=" * 55)
print("3. TRANSAÇÃO ATÔMICA — TRANSFERÊNCIA BANCÁRIA")
print("=" * 55)

def transferir(session: Session, de_nome: str, para_nome: str, valor: Decimal) -> None:
    """
    Transfere valor entre contas de forma atômica.
    Se qualquer passo falhar, a transação inteira é desfeita.
    """
    conta_origem  = session.scalars(select(Conta).where(Conta.nome == de_nome)).first()
    conta_destino = session.scalars(select(Conta).where(Conta.nome == para_nome)).first()

    if not conta_origem or not conta_destino:
        raise ValueError("Conta não encontrada")

    if conta_origem.saldo < valor:
        raise ValueError(f"Saldo insuficiente: {conta_origem.saldo} < {valor}")

    # Os dois débito/crédito são feitos dentro da mesma transação
    conta_origem.saldo  -= valor
    conta_destino.saldo += valor

    print(f"  Transferindo R$ {valor:.2f} de {de_nome} para {para_nome}")
    print(f"  Novo saldo {de_nome}: R$ {conta_origem.saldo:.2f}")
    print(f"  Novo saldo {para_nome}: R$ {conta_destino.saldo:.2f}")


with Session(engine) as session:
    # Cria uma segunda conta para a transferência
    bruno = Conta(nome="Bruno", saldo=Decimal("500.00"))
    session.add(bruno)
    session.commit()

    # Transferência bem-sucedida
    try:
        transferir(session, "Alice", "Bruno", Decimal("200.00"))
        session.commit()
        print("✅ Transferência confirmada!")
    except ValueError as e:
        session.rollback()
        print(f"❌ Transferência revertida: {e}")

    # Transferência que falha (saldo insuficiente)
    try:
        transferir(session, "Bruno", "Alice", Decimal("99999.00"))
        session.commit()
    except ValueError as e:
        session.rollback()
        print(f"❌ Transferência revertida: {e}")


# ── 4. sessionmaker — padrão para APIs ───────────────────────
print("\n" + "=" * 55)
print("4. SESSIONMAKER — PADRÃO PARA APIs")
print("=" * 55)

# sessionmaker cria uma fábrica configurada de sessions.
# Em vez de Session(engine) toda hora, você usa a fábrica.
# Esse é o padrão usado em FastAPI e Flask.

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,   # Nunca commita automaticamente
    autoflush=True,     # Faz flush automático antes de queries
    expire_on_commit=True,  # Objetos expiram após commit (recarregam do banco)
)


def get_session():
    """
    Gerador de session — padrão de dependency injection em APIs.
    Garante que a session é sempre fechada ao final.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


# Usando a fábrica
with SessionLocal() as session:
    contas = session.scalars(select(Conta)).all()
    print("📋 Contas existentes:")
    for c in contas:
        print(f"  {c}")


# ── 5. Nested Transactions — savepoints ──────────────────────
print("\n" + "=" * 55)
print("5. SAVEPOINTS (transações aninhadas)")
print("=" * 55)

with Session(engine) as session:
    with session.begin():  # Abre a transação principal

        alice = session.scalars(select(Conta).where(Conta.nome == "Alice")).first()
        saldo_antes = alice.saldo

        # begin_nested() cria um SAVEPOINT — ponto de restauração
        # dentro da transação principal
        try:
            with session.begin_nested():
                alice.saldo = Decimal("0.00")  # Zera o saldo (operação perigosa!)
                session.flush()
                print(f"  Saldo zerado temporariamente: {alice.saldo}")
                raise ValueError("Simula erro no meio da operação")

        except ValueError as e:
            # O rollback aqui volta apenas ao savepoint, não ao início
            print(f"  Erro capturado: {e}")
            print(f"  Rollback ao savepoint — saldo restaurado: {alice.saldo}")

        # A transação PRINCIPAL continua válida
        print(f"  Saldo após savepoint rollback: {alice.saldo}")
        # Não precisa de commit — o begin() cuida disso


# ── 💡 O que acontece se não usar context manager (with)? ────
# Você precisa chamar session.close() manualmente.
# Se ocorrer um erro antes do close(), a conexão fica aberta
# e pode esgotar o pool de conexões em produção.
# Sempre use "with Session(engine) as session:" ou
# try/finally com session.close() explícito.

print("\n✅ Sessões e Transações demonstradas!")
