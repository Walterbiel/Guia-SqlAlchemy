# ============================================================
# Exercícios — Nível Avançado
# ============================================================
# Contexto: Plataforma de streaming "StreamData"
# Desafios:
#   1. Pipeline ETL com Pandas + SQLAlchemy + DuckDB
#   2. Sistema de auditoria com eventos do SQLAlchemy
#   3. Query analytics com window functions e CTE
# ============================================================

import asyncio
from datetime import date, timedelta
from decimal import Decimal
import random
import pandas as pd
from sqlalchemy import (
    create_engine, String, Integer, Float, Boolean, DateTime,
    ForeignKey, select, func, text, event, Index,
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship,
    Session, selectinload, sessionmaker,
)
from datetime import datetime


random.seed(42)

engine = create_engine("sqlite:///./dados/exercicios_avancado.db", echo=False)
engine_duck = create_engine("duckdb:///./dados/exercicios_avancado_analytics.duckdb", echo=False)


class Base(DeclarativeBase):
    pass


# ── Modelos da plataforma ─────────────────────────────────────
class Usuario(Base):
    __tablename__ = "usuarios"
    id:           Mapped[int]  = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome:         Mapped[str]  = mapped_column(String(100), nullable=False)
    plano:        Mapped[str]  = mapped_column(String(20), nullable=False)  # free, basic, premium
    pais:         Mapped[str]  = mapped_column(String(50), nullable=False)
    criado_em:    Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    assinaturas: Mapped[list["Assinatura"]] = relationship("Assinatura", back_populates="usuario")
    reproducoes: Mapped[list["Reproducao"]] = relationship("Reproducao", back_populates="usuario")

class Conteudo(Base):
    __tablename__ = "conteudos"
    id:        Mapped[int]   = mapped_column(Integer, primary_key=True, autoincrement=True)
    titulo:    Mapped[str]   = mapped_column(String(200), nullable=False)
    tipo:      Mapped[str]   = mapped_column(String(20), nullable=False)   # filme, serie, doc
    genero:    Mapped[str]   = mapped_column(String(50), nullable=False)
    duracao:   Mapped[int]   = mapped_column(Integer, nullable=False)       # minutos
    reproducoes: Mapped[list["Reproducao"]] = relationship("Reproducao", back_populates="conteudo")

class Assinatura(Base):
    __tablename__ = "assinaturas"
    id:          Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id:  Mapped[int]     = mapped_column(ForeignKey("usuarios.id"), nullable=False)
    plano:       Mapped[str]     = mapped_column(String(20), nullable=False)
    valor:       Mapped[float]   = mapped_column(Float, nullable=False)
    inicio:      Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ativo:       Mapped[bool]    = mapped_column(Boolean, default=True)
    usuario:     Mapped["Usuario"] = relationship("Usuario", back_populates="assinaturas")

class Reproducao(Base):
    __tablename__ = "reproducoes"
    id:           Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id:   Mapped[int] = mapped_column(ForeignKey("usuarios.id"),   nullable=False)
    conteudo_id:  Mapped[int] = mapped_column(ForeignKey("conteudos.id"),  nullable=False)
    inicio:       Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duracao_mins: Mapped[int] = mapped_column(Integer, nullable=False)      # quanto assistiu
    completou:    Mapped[bool]= mapped_column(Boolean, default=False)
    usuario:      Mapped["Usuario"]   = relationship("Usuario",   back_populates="reproducoes")
    conteudo:     Mapped["Conteudo"]  = relationship("Conteudo",  back_populates="reproducoes")

    __table_args__ = (
        Index("idx_reprod_usuario_data", "usuario_id", "inicio"),
        Index("idx_reprod_conteudo",     "conteudo_id"),
    )


Base.metadata.create_all(engine)


# ── Popular banco com dados de streaming ─────────────────────
def popular_streaming():
    with Session(engine) as session:
        if session.scalar(select(func.count(Usuario.id))) > 0:
            return

        planos = ["free", "basic", "premium"]
        paises = ["Brasil", "Argentina", "México", "Chile", "Colômbia"]
        valores = {"free": 0, "basic": 19.90, "premium": 39.90}

        usuarios = [
            Usuario(nome=f"User {i}", plano=random.choice(planos), pais=random.choice(paises))
            for i in range(100)
        ]
        session.add_all(usuarios)
        session.flush()

        conteudos = [
            Conteudo(titulo=f"Filme {i}",        tipo="filme",  genero=random.choice(["ação","drama","comédia"]), duracao=random.randint(80,150))
            for i in range(20)
        ] + [
            Conteudo(titulo=f"Série {i} T1E{j}", tipo="serie",  genero=random.choice(["drama","thriller"]),       duracao=random.randint(25,55))
            for i in range(5) for j in range(1, 11)
        ] + [
            Conteudo(titulo=f"Doc {i}",           tipo="doc",    genero="documentário",                            duracao=random.randint(40,90))
            for i in range(10)
        ]
        session.add_all(conteudos)
        session.flush()

        assinaturas = []
        reproducoes = []
        base = datetime(2024, 1, 1)
        for u in usuarios:
            if u.plano != "free":
                assinaturas.append(Assinatura(
                    usuario_id=u.id,
                    plano=u.plano,
                    valor=valores[u.plano],
                    inicio=base + timedelta(days=random.randint(0, 30)),
                ))
            qtd = random.randint(5, 80)
            for _ in range(qtd):
                c = random.choice(conteudos)
                dur_assistida = random.randint(1, c.duracao)
                reproducoes.append(Reproducao(
                    usuario_id=u.id,
                    conteudo_id=c.id,
                    inicio=base + timedelta(days=random.randint(0, 364), hours=random.randint(0, 23)),
                    duracao_mins=dur_assistida,
                    completou=dur_assistida >= c.duracao * 0.9,
                ))

        session.bulk_save_objects(assinaturas + reproducoes)
        session.commit()
        print(f"✅ {len(usuarios)} usuários, {len(conteudos)} conteúdos, {len(reproducoes)} reproduções criadas!")

popular_streaming()


# ============================================================
# EXERCÍCIO 1 — Pipeline ETL Analytics com DuckDB
# ============================================================
# Implemente um pipeline que:
#   a) Leia os dados do SQLite (OLTP) com Pandas
#   b) Calcule métricas de engajamento:
#       - Taxa de conclusão por tipo de conteúdo
#       - Tempo médio assistido por plano de usuário
#       - Top 10 conteúdos mais assistidos
#   c) Salve as métricas no DuckDB (OLAP) para consultas futuras
#
# TODO: implemente abaixo
# ============================================================

def pipeline_etl_analytics():
    """Pipeline ETL: SQLite → Pandas → DuckDB."""
    pass  # TODO


# ============================================================
# EXERCÍCIO 2 — Sistema de Auditoria com Eventos
# ============================================================
# SQLAlchemy tem um sistema de eventos que permite executar
# funções automaticamente quando algo acontece.
#
# Implemente um log automático que:
#   - Registra TODA modificação de plano de usuário
#   - Guarda: usuario_id, plano_antigo, plano_novo, timestamp
#   - Use @event.listens_for(Session, "before_flush")
#
# TODO: implemente abaixo
# ============================================================

class LogAlteracaoPlano(Base):
    __tablename__ = "log_alteracao_plano"
    id:          Mapped[int]     = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id:  Mapped[int]     = mapped_column(Integer, nullable=False)
    plano_antigo: Mapped[str]    = mapped_column(String(20), nullable=False)
    plano_novo:   Mapped[str]    = mapped_column(String(20), nullable=False)
    alterado_em:  Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

Base.metadata.create_all(engine)

# TODO: registre o evento de auditoria aqui
# @event.listens_for(Session, "before_flush")
# def auditar_mudanca_plano(session, flush_context, instances):
#     pass


# ============================================================
# GABARITOS
# ============================================================

def gabarito_pipeline_etl():
    """Gabarito do Exercício 1 — Pipeline ETL completo."""

    with engine.connect() as conn_oltp:
        # EXTRACT — Lê dados do SQLite
        df_reprod = pd.read_sql("""
            SELECT
                r.id,
                r.usuario_id,
                r.conteudo_id,
                r.duracao_mins,
                r.completou,
                strftime('%Y-%m', r.inicio) AS ano_mes,
                u.plano,
                u.pais,
                c.tipo,
                c.genero,
                c.duracao AS duracao_total
            FROM reproducoes r
            JOIN usuarios u   ON u.id = r.usuario_id
            JOIN conteudos c  ON c.id = r.conteudo_id
        """, con=conn_oltp)

        print(f"  [E] Extraídos: {len(df_reprod):,} registros")

    # TRANSFORM — métricas de engajamento
    # 1. Taxa de conclusão por tipo
    conclusao_tipo = (
        df_reprod.groupby("tipo")
        .agg(total=("id", "count"), concluidos=("completou", "sum"))
        .assign(taxa_conclusao=lambda x: (x["concluidos"] / x["total"] * 100).round(1))
        .reset_index()
    )

    # 2. Tempo médio por plano
    tempo_plano = (
        df_reprod.groupby("plano")["duracao_mins"]
        .agg(["mean", "sum", "count"])
        .rename(columns={"mean": "media_mins", "sum": "total_mins", "count": "sessoes"})
        .round(1)
        .reset_index()
    )

    # 3. Top 10 conteúdos
    top_conteudos = (
        df_reprod.groupby(["conteudo_id", "tipo", "genero"])
        .agg(reproducoes=("id", "count"), taxa_conclusao=("completou", "mean"))
        .sort_values("reproducoes", ascending=False)
        .head(10)
        .reset_index()
    )

    print(f"  [T] Métricas calculadas!")
    print(f"\n  📊 Taxa de conclusão por tipo:")
    print(conclusao_tipo.to_string(index=False))

    print(f"\n  📊 Tempo médio por plano (minutos):")
    print(tempo_plano.to_string(index=False))

    # LOAD — Salva no DuckDB
    from sqlalchemy.pool import NullPool
    engine_duckdb = create_engine("duckdb:///./dados/analytics_streaming.duckdb", poolclass=NullPool)

    with engine_duckdb.connect() as conn_olap:
        conclusao_tipo.to_sql("metricas_conclusao_tipo", con=conn_olap, if_exists="replace", index=False)
        tempo_plano.to_sql("metricas_tempo_plano",       con=conn_olap, if_exists="replace", index=False)
        top_conteudos.to_sql("top_conteudos",            con=conn_olap, if_exists="replace", index=False)
        conn_olap.commit()

    print(f"\n  [L] 3 tabelas de métricas salvas no DuckDB!")
    return conclusao_tipo, tempo_plano, top_conteudos


def gabarito_auditoria():
    """Gabarito do Exercício 2 — Auditoria com eventos."""

    # Registra o listener de auditoria
    @event.listens_for(Session, "before_flush")
    def auditar_mudanca_plano(session, flush_context, instances):
        """
        Executado automaticamente antes de cada flush().
        session.dirty contém objetos modificados mas ainda não salvos.
        """
        for obj in session.dirty:
            if isinstance(obj, Usuario):
                # Obtém o estado antigo do objeto (antes da modificação)
                history = session.inspect(obj).attrs.plano.history
                if history.deleted:  # Se o plano foi alterado
                    plano_antigo = history.deleted[0]
                    plano_novo   = obj.plano
                    if plano_antigo != plano_novo:
                        log = LogAlteracaoPlano(
                            usuario_id=obj.id,
                            plano_antigo=plano_antigo,
                            plano_novo=plano_novo,
                        )
                        session.add(log)

    # Testa o sistema de auditoria
    with Session(engine) as session:
        usuario = session.scalars(select(Usuario)).first()
        plano_original = usuario.plano
        novo_plano = "premium" if plano_original != "premium" else "basic"

        print(f"\n  Alterando plano de {usuario.nome}: {plano_original} → {novo_plano}")
        usuario.plano = novo_plano
        session.commit()

        # Verifica se o log foi criado
        log = session.scalars(
            select(LogAlteracaoPlano)
            .where(LogAlteracaoPlano.usuario_id == usuario.id)
            .order_by(LogAlteracaoPlano.alterado_em.desc())
        ).first()

        if log:
            print(f"  ✅ Log criado: {log.plano_antigo} → {log.plano_novo} em {log.alterado_em}")
        else:
            print("  ⚠️  Log não criado — verifique o listener")


if __name__ == "__main__":
    print("=" * 55)
    print("GABARITO — EXERCÍCIO 1: Pipeline ETL")
    print("=" * 55)
    gabarito_pipeline_etl()

    print("\n" + "=" * 55)
    print("GABARITO — EXERCÍCIO 2: Auditoria")
    print("=" * 55)
    gabarito_auditoria()
