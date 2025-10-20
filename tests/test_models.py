"""Testes para os modelos SQLAlchemy."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import (
    Automovel,
    Base,
    Cor,
    Marca,
    Modelo,
    Versao,
)


@pytest.fixture
def engine():
    """Engine de teste com banco em memória."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def session(engine):
    """Sessão de teste."""
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_create_marca(session):
    """Testa criação de marca."""
    marca = Marca(nome="Toyota")
    session.add(marca)
    session.commit()
    
    assert marca.id is not None
    assert marca.nome == "Toyota"


def test_create_modelo_with_marca(session):
    """Testa criação de modelo com marca."""
    marca = Marca(nome="Toyota")
    session.add(marca)
    session.flush()
    
    modelo = Modelo(nome="Corolla", marca_id=marca.id)
    session.add(modelo)
    session.commit()
    
    assert modelo.id is not None
    assert modelo.nome == "Corolla"
    assert modelo.marca_id == marca.id
    assert modelo.marca.nome == "Toyota"


def test_create_versao_with_modelo(session):
    """Testa criação de versão com modelo."""
    marca = Marca(nome="Toyota")
    session.add(marca)
    session.flush()
    
    modelo = Modelo(nome="Corolla", marca_id=marca.id)
    session.add(modelo)
    session.flush()
    
    versao = Versao(nome="XEI", modelo_id=modelo.id)
    session.add(versao)
    session.commit()
    
    assert versao.id is not None
    assert versao.nome == "XEI"
    assert versao.modelo_id == modelo.id
    assert versao.modelo.nome == "Corolla"


def test_create_cor(session):
    """Testa criação de cor."""
    cor = Cor(nome="Branco")
    session.add(cor)
    session.commit()
    
    assert cor.id is not None
    assert cor.nome == "Branco"


def test_create_automovel_complete(session):
    """Testa criação de automóvel completo."""
    # Criar dados base
    marca = Marca(nome="Toyota")
    session.add(marca)
    session.flush()
    
    modelo = Modelo(nome="Corolla", marca_id=marca.id)
    session.add(modelo)
    session.flush()
    
    versao = Versao(nome="XEI", modelo_id=modelo.id)
    session.add(versao)
    session.flush()
    
    cor = Cor(nome="Branco")
    session.add(cor)
    session.flush()
    
    # Criar automóvel
    automovel = Automovel(
        versao_id=versao.id,
        cor_id=cor.id,
        ano=2020,
        motorizacao="2.0",
        tipo_combustivel="Flex",
        quilometragem=50000,
        numero_portas=4,
        transmissao="Automática",
        preco=85000.0
    )
    session.add(automovel)
    session.commit()
    
    assert automovel.id is not None
    assert automovel.versao.nome == "XEI"
    assert automovel.cor.nome == "Branco"
    assert automovel.versao.modelo.nome == "Corolla"
    assert automovel.versao.modelo.marca.nome == "Toyota"


def test_relationships_cascade(session):
    """Testa relacionamentos entre entidades."""
    marca = Marca(nome="Honda")
    session.add(marca)
    session.flush()
    
    modelo = Modelo(nome="Civic", marca_id=marca.id)
    session.add(modelo)
    session.flush()
    
    versao = Versao(nome="EXL", modelo_id=modelo.id)
    session.add(versao)
    session.flush()
    
    cor = Cor(nome="Prata")
    session.add(cor)
    session.flush()
    
    automovel = Automovel(
        versao_id=versao.id,
        cor_id=cor.id,
        ano=2021,
        motorizacao="1.5 Turbo",
        tipo_combustivel="Flex",
        quilometragem=30000,
        numero_portas=4,
        transmissao="CVT",
        preco=95000.0
    )
    session.add(automovel)
    session.commit()
    
    # Testar relacionamentos
    assert len(marca.modelos) == 1
    assert len(modelo.versoes) == 1
    assert len(versao.automoveis) == 1
    assert len(cor.automoveis) == 1
    
    # Verificar navegação pelos relacionamentos
    assert automovel.versao.modelo.marca.nome == "Honda"
    assert automovel.versao.modelo.nome == "Civic"
    assert automovel.versao.nome == "EXL"
    assert automovel.cor.nome == "Prata"
