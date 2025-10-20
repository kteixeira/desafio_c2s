"""Modelos do banco de dados para o sistema de carros."""
from __future__ import annotations

import logging
import os
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy import Float, ForeignKey, Integer, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

logger = logging.getLogger(__name__)


# Base para os modelos
class Base(DeclarativeBase):
    pass


class Marca(Base):
    __tablename__ = "marcas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)

    modelos: Mapped[list[Modelo]] = relationship("Modelo", back_populates="marca")


class Versao(Base):
    """Representa a versão de um modelo."""

    __tablename__ = "versoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    modelo_id: Mapped[int] = mapped_column(ForeignKey("modelos.id", ondelete="CASCADE"), nullable=False, index=True)

    modelo: Mapped["Modelo"] = relationship(back_populates="versoes", lazy="joined")
    automoveis: Mapped[list["Automovel"]] = relationship(
        back_populates="versao",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Versao id={self.id} nome={self.nome!r} modelo_id={self.modelo_id}>"


class Modelo(Base):
    """Representa um modelo de uma marca."""

    __tablename__ = "modelos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    marca_id: Mapped[int] = mapped_column(ForeignKey("marcas.id", ondelete="CASCADE"), nullable=False, index=True)

    marca: Mapped[Marca] = relationship(back_populates="modelos", lazy="joined")
    versoes: Mapped[list[Versao]] = relationship(
        back_populates="modelo",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Modelo id={self.id} nome={self.nome!r} marca_id={self.marca_id}>"


class Cor(Base):
    """Representa uma cor de automóvel."""

    __tablename__ = "cores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False, unique=True, index=True)

    automoveis: Mapped[list[Automovel]] = relationship(
        back_populates="cor",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Cor id={self.id} nome={self.nome!r}>"


class Automovel(Base):
    """Representa um automóvel disponível no sistema."""

    __tablename__ = "automoveis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    versao_id: Mapped[int] = mapped_column(ForeignKey("versoes.id", ondelete="RESTRICT"), nullable=False, index=True)
    cor_id: Mapped[int] = mapped_column(ForeignKey("cores.id", ondelete="RESTRICT"), nullable=False, index=True)

    ano: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    motorizacao: Mapped[str] = mapped_column(String(60), nullable=False)
    tipo_combustivel: Mapped[str] = mapped_column(String(40), nullable=False)
    quilometragem: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    numero_portas: Mapped[int] = mapped_column(Integer, nullable=False)
    transmissao: Mapped[str] = mapped_column(String(40), nullable=False)
    preco: Mapped[float] = mapped_column(Float(asdecimal=False), nullable=False, index=True)

    versao: Mapped[Versao] = relationship(back_populates="automoveis", lazy="joined")
    cor: Mapped[Cor] = relationship(back_populates="automoveis", lazy="joined")

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<Automovel id={self.id} ano={self.ano} cor_id={self.cor_id} versao_id={self.versao_id} "
            f"preco={self.preco}>"
        )


# ---------------------------------------------------------------------------
# Configuração do banco e utilitários
# ---------------------------------------------------------------------------
DEFAULT_DATABASE_URL = "sqlite:///./database.db"


def get_database_url(env_var: str = "DATABASE_URL", *, load_env: bool = True) -> str:
    """Obtém a URL do banco do ambiente ou retorna um padrão.

    Args:
        env_var: Nome da variável de ambiente para a URL do banco.
        load_env: Se verdadeiro, carrega variáveis do `.env` antes de ler.

    Returns:
        A URL do banco de dados.
    """
    if load_env:
        load_dotenv(override=False)
    url = os.getenv(env_var) or DEFAULT_DATABASE_URL
    if not url:
        raise RuntimeError("DATABASE_URL não configurado e nenhum padrão disponível.")
    return url


def create_sqlalchemy_engine(database_url: Optional[str] = None, *, echo: bool = False) -> Engine:
    """Cria um `Engine` do SQLAlchemy a partir de uma URL.

    Args:
        database_url: URL do banco; se None, utiliza o `.env`.
        echo: Se verdadeiro, habilita echo de SQL para depuração.

    Returns:
        Instância de `Engine` configurada.
    """
    url = database_url or get_database_url()
    # Configurações específicas para SQLite: check_same_thread para uso em multi-thread com sessões próprias
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, echo=echo, future=True, connect_args=connect_args)
    logger.info("Engine SQLAlchemy criado para %s", url)
    return engine


def create_all_tables(database_url: Optional[str] = None, *, echo: bool = False) -> Engine:
    """Cria todas as tabelas no banco de dados.

    Esta função é idempotente: criar novamente não causa efeitos colaterais.

    Args:
        database_url: URL opcional do banco. Se não fornecida, usa `.env`.
        echo: Ativa logs de SQL.

    Returns:
        O `Engine` utilizado na criação das tabelas.
    """
    engine = create_sqlalchemy_engine(database_url, echo=echo)
    Base.metadata.create_all(engine)
    logger.info("Tabelas criadas (ou já existentes) com sucesso.")
    return engine
