"""Testes do agente."""
import pytest
from unittest.mock import Mock, patch

from agent_app import AutomovelAgent


@pytest.fixture
def agent():
    """Cria um agente para testar."""
    agent = AutomovelAgent()
    
    # Mock do banco pra não precisar conectar
    agent._get_marcas_from_db = lambda: ["toyota", "honda", "ford", "volkswagen", "chevrolet", "hyundai", "nissan", "fiat", "renault", "peugeot", "citroën", "bmw", "mercedes-benz", "audi", "volvo", "mitsubishi", "subaru", "mazda", "kia", "suzuki"]
    agent._get_modelos_from_db = lambda: ["corolla", "civic", "focus", "golf", "cruze", "hb20", "versa", "palio", "sandero", "208", "c3", "x1", "classe a", "a3", "xc40", "lancer", "impreza", "mazda3", "cerato", "swift"]
    
    return agent


def test_extract_filters_marca(agent):
    """Testa se pega a marca certa."""
    filters = agent._extract_filters_from_input("Quero um Toyota")
    assert filters['marca'] == "Toyota"
    
    filters = agent._extract_filters_from_input("marca: Honda")
    assert filters['marca'] == "Honda"


def test_extract_filters_modelo(agent):
    """Testa extração de filtro de modelo."""
    filters = agent._extract_filters_from_input("modelo: Corolla")
    assert filters['modelo'] == "Corolla"
    
    filters = agent._extract_filters_from_input("Civic modelo")
    assert filters['modelo'] == "Civic"


def test_extract_filters_ano(agent):
    """Testa extração de filtro de ano."""
    filters = agent._extract_filters_from_input("ano: 2020")
    assert filters['ano'] == 2020
    
    filters = agent._extract_filters_from_input("2021 ano")
    assert filters['ano'] == 2021
    
    filters = agent._extract_filters_from_input("de 2020")
    assert filters['ano'] == 2020


def test_extract_filters_ano_range(agent):
    """Testa extração de filtro de faixa de ano."""
    filters = agent._extract_filters_from_input("entre 2018 e 2022 ano")
    assert filters['ano']['min'] == 2018
    assert filters['ano']['max'] == 2022


def test_extract_filters_cor(agent):
    """Testa extração de filtro de cor."""
    cores = ['branco', 'preto', 'prata', 'azul', 'vermelho']
    for cor in cores:
        filters = agent._extract_filters_from_input(f"carro {cor}")
        assert filters['cor'] == cor.title()


def test_extract_filters_preco(agent):
    """Testa extração de filtro de preço."""
    filters = agent._extract_filters_from_input("até 50 mil")
    assert filters['preco']['max'] == 50000
    
    filters = agent._extract_filters_from_input("máximo 30k")
    assert filters['preco']['max'] == 30000
    
    filters = agent._extract_filters_from_input("preço: 40 mil")
    assert filters['preco']['max'] == 40000


def test_extract_filters_preco_range(agent):
    """Testa extração de filtro de faixa de preço."""
    filters = agent._extract_filters_from_input("entre 30 e 60 mil")
    assert filters['preco']['min'] == 30000
    assert filters['preco']['max'] == 60000


def test_extract_filters_motorizacao(agent):
    """Testa extração de filtro de motorização."""
    filters = agent._extract_filters_from_input("motor 2.0")
    assert filters['motorizacao'] == "2.0"
    
    filters = agent._extract_filters_from_input("motorização: 1.6")
    assert filters['motorizacao'] == "1.6"


def test_extract_filters_combustivel(agent):
    """Testa extração de filtro de combustível."""
    combustiveis = ['gasolina', 'etanol', 'flex', 'diesel', 'elétrico', 'híbrido']
    for combustivel in combustiveis:
        filters = agent._extract_filters_from_input(f"carro {combustivel}")
        assert filters['tipo_combustivel'] == combustivel.title()


def test_extract_filters_transmissao(agent):
    """Testa extração de filtro de transmissão."""
    transmissoes = ['manual', 'automática', 'cvt', 'automatizada']
    for transmissao in transmissoes:
        filters = agent._extract_filters_from_input(f"carro {transmissao}")
        assert filters['transmissao'] == transmissao.title()


def test_extract_filters_portas(agent):
    """Testa extração de filtro de número de portas."""
    filters = agent._extract_filters_from_input("4 portas")
    assert filters['numero_portas'] == 4
    
    filters = agent._extract_filters_from_input("portas: 2")
    assert filters['numero_portas'] == 2


def test_extract_filters_multiple(agent):
    """Testa extração de múltiplos filtros."""
    filters = agent._extract_filters_from_input("Toyota Corolla 2020 branco até 50 mil")
    
    assert filters['marca'] == "Toyota"
    assert filters['modelo'] == "Corolla"
    assert filters['ano'] == 2020
    assert filters['cor'] == "Branco"
    assert filters['preco']['max'] == 50000


def test_format_automovel(agent):
    """Testa formatação de automóvel."""
    auto = {
        'marca': 'Toyota',
        'modelo': 'Corolla',
        'versao': 'XEI',
        'ano': 2020,
        'cor': 'Branco',
        'motorizacao': '2.0',
        'tipo_combustivel': 'Flex',
        'numero_portas': 4,
        'transmissao': 'Automática',
        'quilometragem': 50000,
        'preco': 85000.0
    }
    
    formatted = agent._format_automovel(auto)
    
    assert 'Toyota Corolla XEI' in formatted
    assert '2020' in formatted
    assert 'Branco' in formatted
    assert '2.0' in formatted
    assert 'Flex' in formatted
    assert '4' in formatted
    assert 'Automática' in formatted
    assert '50,000' in formatted
    assert '85,000.00' in formatted


@patch('agent_app.send_mcp_request')
def test_search_automoveis_success(mock_send_request, agent):
    """Testa busca bem-sucedida."""
    mock_response = {
        'status': 'success',
        'data': [
            {
                'marca': 'Toyota',
                'modelo': 'Corolla',
                'versao': 'XEI',
                'ano': 2020,
                'cor': 'Branco',
                'motorizacao': '2.0',
                'tipo_combustivel': 'Flex',
                'numero_portas': 4,
                'transmissao': 'Automática',
                'quilometragem': 50000,
                'preco': 85000.0
            }
        ]
    }
    mock_send_request.return_value = mock_response
    
    agent.filters = {'marca': 'Toyota'}
    
    # Capturar output
    import io
    import sys
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._search_automoveis()
    
    output = f.getvalue()
    assert 'Encontrei 1 automóvel' in output
    assert 'Toyota Corolla XEI' in output


@patch('agent_app.send_mcp_request')
def test_search_automoveis_no_results(mock_send_request, agent):
    """Testa busca sem resultados."""
    mock_response = {
        'status': 'success',
        'data': []
    }
    mock_send_request.return_value = mock_response
    
    agent.filters = {'marca': 'Inexistente'}
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._search_automoveis()
    
    output = f.getvalue()
    assert 'Nenhum automóvel encontrado' in output


@patch('agent_app.send_mcp_request')
def test_search_automoveis_error(mock_send_request, agent):
    """Testa busca com erro."""
    mock_response = {
        'status': 'error',
        'message': 'Erro de conexão'
    }
    mock_send_request.return_value = mock_response
    
    agent.filters = {'marca': 'Toyota'}
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._search_automoveis()
    
    output = f.getvalue()
    assert 'Erro na busca' in output
    assert 'Erro de conexão' in output


@patch('agent_app.send_mcp_request')
def test_search_automoveis_exception(mock_send_request, agent):
    """Testa busca com exceção."""
    mock_send_request.side_effect = Exception("Erro de rede")
    
    agent.filters = {'marca': 'Toyota'}
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._search_automoveis()
    
    output = f.getvalue()
    assert 'Erro de conexão' in output
    assert 'Erro de rede' in output


def test_show_filters_summary(agent):
    """Testa exibição de resumo de filtros."""
    agent.filters = {
        'marca': 'Toyota',
        'ano': 2020,
        'preco': {'max': 50000}
    }
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._show_filters_summary()
    
    output = f.getvalue()
    assert 'Filtros aplicados' in output
    assert 'marca: Toyota' in output
    assert 'ano: 2020' in output
    assert 'preco: até 50000' in output


def test_show_filters_summary_range(agent):
    """Testa exibição de resumo com faixas."""
    agent.filters = {
        'ano': {'min': 2018, 'max': 2022},
        'preco': {'min': 30000, 'max': 60000}
    }
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._show_filters_summary()
    
    output = f.getvalue()
    assert 'ano: entre 2018 e 2022' in output
    assert 'preco: entre 30000 e 60000' in output


def test_show_filters_summary_empty(agent):
    """Testa exibição de resumo vazio."""
    agent.filters = {}
    
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        agent._show_filters_summary()
    
    output = f.getvalue()
    assert output == ""
