"""Testes para o servidor MCP."""
import json
import pytest
from unittest.mock import Mock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models import Base, Marca, Modelo, Versao, Cor, Automovel
from mcp_server import MCPServer


@pytest.fixture
def test_engine():
    """Engine de teste com banco em memória."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def test_session(test_engine):
    """Sessão de teste."""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def sample_data(test_session):
    """Dados de exemplo para testes."""
    # Criar marca
    marca = Marca(nome="Toyota")
    test_session.add(marca)
    test_session.flush()
    
    # Criar modelo
    modelo = Modelo(nome="Corolla", marca_id=marca.id)
    test_session.add(modelo)
    test_session.flush()
    
    # Criar versão
    versao = Versao(nome="XEI", modelo_id=modelo.id)
    test_session.add(versao)
    test_session.flush()
    
    # Criar cor
    cor = Cor(nome="Branco")
    test_session.add(cor)
    test_session.flush()
    
    # Criar automóveis
    automoveis = [
        Automovel(
            versao_id=versao.id,
            cor_id=cor.id,
            ano=2020,
            motorizacao="2.0",
            tipo_combustivel="Flex",
            quilometragem=50000,
            numero_portas=4,
            transmissao="Automática",
            preco=85000.0
        ),
        Automovel(
            versao_id=versao.id,
            cor_id=cor.id,
            ano=2021,
            motorizacao="2.0",
            tipo_combustivel="Flex",
            quilometragem=30000,
            numero_portas=4,
            transmissao="Automática",
            preco=90000.0
        )
    ]
    test_session.add_all(automoveis)
    test_session.commit()
    
    return {
        'marca': marca,
        'modelo': modelo,
        'versao': versao,
        'cor': cor,
        'automoveis': automoveis
    }


@pytest.fixture
def mcp_server(test_engine):
    """Servidor MCP de teste."""
    with patch('mcp_server.create_sqlalchemy_engine', return_value=test_engine):
        server = MCPServer()
        return server


def test_build_search_query_no_filters(mcp_server, test_session, sample_data):
    """Testa query sem filtros."""
    results = mcp_server._build_search_query(test_session, {})
    
    assert len(results) == 2
    assert all('marca' in result for result in results)
    assert all('modelo' in result for result in results)
    assert all('versao' in result for result in results)
    assert all('cor' in result for result in results)


def test_build_search_query_marca_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de marca."""
    results = mcp_server._build_search_query(test_session, {'marca': 'Toyota'})
    
    assert len(results) == 2
    assert all(result['marca'] == 'Toyota' for result in results)


def test_build_search_query_marca_filter_partial(mcp_server, test_session, sample_data):
    """Testa query com filtro parcial de marca."""
    results = mcp_server._build_search_query(test_session, {'marca': 'Toy'})
    
    assert len(results) == 2
    assert all('Toyota' in result['marca'] for result in results)


def test_build_search_query_ano_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de ano."""
    results = mcp_server._build_search_query(test_session, {'ano': 2020})
    
    assert len(results) == 1
    assert results[0]['ano'] == 2020


def test_build_search_query_ano_range_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de faixa de ano."""
    results = mcp_server._build_search_query(test_session, {'ano': {'min': 2020, 'max': 2021}})
    
    assert len(results) == 2
    assert all(2020 <= result['ano'] <= 2021 for result in results)


def test_build_search_query_preco_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de preço."""
    results = mcp_server._build_search_query(test_session, {'preco': {'max': 87000}})
    
    assert len(results) == 1
    assert results[0]['preco'] == 85000.0


def test_build_search_query_multiple_filters(mcp_server, test_session, sample_data):
    """Testa query com múltiplos filtros."""
    results = mcp_server._build_search_query(test_session, {
        'marca': 'Toyota',
        'ano': 2020,
        'preco': {'max': 90000}
    })
    
    assert len(results) == 1
    assert results[0]['marca'] == 'Toyota'
    assert results[0]['ano'] == 2020
    assert results[0]['preco'] == 85000.0


def test_build_search_query_no_results(mcp_server, test_session, sample_data):
    """Testa query que não retorna resultados."""
    results = mcp_server._build_search_query(test_session, {'marca': 'Honda'})
    
    assert len(results) == 0


def test_build_search_query_cor_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de cor."""
    results = mcp_server._build_search_query(test_session, {'cor': 'Branco'})
    
    assert len(results) == 2
    assert all(result['cor'] == 'Branco' for result in results)


def test_build_search_query_motorizacao_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de motorização."""
    results = mcp_server._build_search_query(test_session, {'motorizacao': '2.0'})
    
    assert len(results) == 2
    assert all(result['motorizacao'] == '2.0' for result in results)


def test_build_search_query_combustivel_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de combustível."""
    results = mcp_server._build_search_query(test_session, {'tipo_combustivel': 'Flex'})
    
    assert len(results) == 2
    assert all(result['tipo_combustivel'] == 'Flex' for result in results)


def test_build_search_query_transmissao_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de transmissão."""
    results = mcp_server._build_search_query(test_session, {'transmissao': 'Automática'})
    
    assert len(results) == 2
    assert all(result['transmissao'] == 'Automática' for result in results)


def test_build_search_query_portas_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de número de portas."""
    results = mcp_server._build_search_query(test_session, {'numero_portas': 4})
    
    assert len(results) == 2
    assert all(result['numero_portas'] == 4 for result in results)


def test_build_search_query_quilometragem_filter(mcp_server, test_session, sample_data):
    """Testa query com filtro de quilometragem."""
    results = mcp_server._build_search_query(test_session, {'quilometragem': {'max': 40000}})
    
    assert len(results) == 1
    assert results[0]['quilometragem'] == 30000


def test_build_search_query_list_filters(mcp_server, test_session, sample_data):
    """Testa query com filtros em lista."""
    # Adicionar mais dados para teste
    marca2 = Marca(nome="Honda")
    test_session.add(marca2)
    test_session.flush()
    
    modelo2 = Modelo(nome="Civic", marca_id=marca2.id)
    test_session.add(modelo2)
    test_session.flush()
    
    versao2 = Versao(nome="EXL", modelo_id=modelo2.id)
    test_session.add(versao2)
    test_session.flush()
    
    cor2 = Cor(nome="Prata")
    test_session.add(cor2)
    test_session.flush()
    
    automovel3 = Automovel(
        versao_id=versao2.id,
        cor_id=cor2.id,
        ano=2022,
        motorizacao="1.5 Turbo",
        tipo_combustivel="Flex",
        quilometragem=20000,
        numero_portas=4,
        transmissao="CVT",
        preco=95000.0
    )
    test_session.add(automovel3)
    test_session.commit()
    
    # Testar filtro com lista
    results = mcp_server._build_search_query(test_session, {'marca': ['Toyota', 'Honda']})
    
    assert len(results) == 3
    marcas = {result['marca'] for result in results}
    assert marcas == {'Toyota', 'Honda'}
