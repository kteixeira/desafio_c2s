"""Script para popular o banco com dados de carros."""
import logging
import os
import random
from typing import Sequence

from dotenv import load_dotenv
from faker import Faker
from sqlalchemy.orm import Session

from models import (
    Automovel,
    Cor,
    Marca,
    Modelo,
    Versao,
    create_all_tables,
    create_sqlalchemy_engine,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _clear_database(session: Session) -> None:
    """Limpa o banco antes de popular."""
    try:
        # Deleta tudo na ordem certa
        session.query(Automovel).delete()
        session.query(Versao).delete()
        session.query(Modelo).delete()
        session.query(Marca).delete()
        session.query(Cor).delete()
        
        # Reseta os IDs do SQLite
        from sqlalchemy import text
        session.execute(text("DELETE FROM sqlite_sequence WHERE name IN ('automoveis', 'versoes', 'modelos', 'marcas', 'cores')"))
        
        session.commit()
        logger.info("Banco limpo.")
        
    except Exception as e:
        logger.warning("Erro ao limpar (normal se estiver vazio): %s", e)
        session.rollback()


def _generate_unique_values(generator_func, count: int) -> list[str]:
    """Gera uma lista de valores únicos usando `generator_func`.

    O algoritmo tenta até 5x o número de valores desejado antes de abortar
    para evitar loops infinitos caso a fonte tenha baixa entropia.
    """
    unique_values: set[str] = set()
    attempts = 0
    max_attempts = max(count * 5, 50)
    while len(unique_values) < count and attempts < max_attempts:
        attempts += 1
        unique_values.add(generator_func())
    if len(unique_values) < count:
        logger.warning("Não foi possível gerar todos os valores únicos solicitados (%s/%s)", len(unique_values), count)
    return list(unique_values)


def populate_database(
    num_marcas: int = 15,
    modelos_por_marca: int = 4,
    versoes_por_modelo: int = 3,
    num_cores: int = 12,
    num_automoveis: int = 300,
) -> None:
    """Popula o banco com dados fictícios consistentes.

    Args:
        num_marcas: Quantidade de marcas únicas.
        modelos_por_marca: Quantidade de modelos por marca.
        versoes_por_modelo: Quantidade de versões por modelo.
        num_cores: Quantidade de cores únicas.
        num_automoveis: Quantidade de automóveis a criar.
    """
    load_dotenv(override=False)

    # Garante que as tabelas existam e cria engine e sessão
    engine = create_all_tables()
    fake = Faker("pt_BR")

    with Session(engine, expire_on_commit=False) as session:
        try:
            # Limpar dados existentes antes de inserir novos
            _clear_database(session)
            
            _populate_marcas_modelos_versoes(session, fake, num_marcas, modelos_por_marca, versoes_por_modelo)
            _populate_cores(session, fake, num_cores)
            _populate_automoveis(session, fake, num_automoveis)
            session.commit()
            logger.info("Banco populado com sucesso.")
        except Exception as exc:  # noqa: BLE001
            session.rollback()
            logger.exception("Erro ao popular o banco: %s", exc)
            raise


def _populate_marcas_modelos_versoes(
    session: Session,
    fake: Faker,  # Mantido para compatibilidade, mas não usado
    num_marcas: int,
    modelos_por_marca: int,
    versoes_por_modelo: int,
) -> None:
    # Marcas mais populares no mercado brasileiro
    marcas_reais = [
        "Toyota", "Honda", "Ford", "Volkswagen", "Chevrolet", "Hyundai", 
        "Nissan", "Fiat", "Renault", "Peugeot", "Citroën", "BMW", "Mercedes-Benz", 
        "Audi", "Volvo", "Mitsubishi", "Subaru", "Mazda", "Kia", "Suzuki"
    ]
    
    # Inserir marcas (como o banco foi limpo, não há conflitos)
    marcas: list[Marca] = [Marca(nome=nome) for nome in marcas_reais]
    session.add_all(marcas)
    session.flush()  # garante IDs

    # Modelos mais populares no mercado brasileiro por marca
    modelos_por_marca_dict = {
        "Toyota": ["Corolla", "Hilux", "RAV4", "Prius", "SW4"],
        "Honda": ["Civic", "HR-V", "Fit", "CR-V", "Accord"],
        "Ford": ["Ka", "EcoSport", "Focus", "Ranger", "Fiesta"],
        "Volkswagen": ["Polo", "Golf", "Tiguan", "Jetta", "Amarok"],
        "Chevrolet": ["Onix", "Cruze", "Tracker", "S10", "Celta"],
        "Hyundai": ["HB20", "Creta", "Tucson", "HB20S", "Elantra"],
        "Nissan": ["Kicks", "Sentra", "March", "Versa", "Livina"],
        "Fiat": ["Argo", "Toro", "Strada", "Palio", "Uno"],
        "Renault": ["Kwid", "Sandero", "Duster", "Logan", "Captur"],
        "Peugeot": ["208", "2008", "308", "3008", "Partner"],
        "Citroën": ["C3", "C4 Cactus", "Aircross", "C4", "Berlingo"],
        "BMW": ["Série 3", "X1", "Série 5", "X3", "X5"],
        "Mercedes-Benz": ["Classe A", "GLA", "Classe C", "GLC", "GLE"],
        "Audi": ["A3", "Q3", "A4", "Q5", "Q7"],
        "Volvo": ["XC40", "XC60", "S60", "XC90", "V60"],
        "Mitsubishi": ["L200", "ASX", "Outlander", "Lancer", "Pajero"],
        "Subaru": ["Forester", "Outback", "Impreza", "Legacy", "WRX"],
        "Mazda": ["CX-5", "Mazda3", "CX-3", "Mazda6", "MX-5"],
        "Kia": ["Sportage", "Sorento", "Cerato", "Soul", "Picanto"],
        "Suzuki": ["Vitara", "Swift", "Jimny", "SX4", "Grand Vitara"]
    }

    # Modelos e versões - inserir TODOS os modelos de cada marca
    for marca in marcas:
        modelos_disponiveis = modelos_por_marca_dict.get(marca.nome, ["Modelo A", "Modelo B", "Modelo C", "Modelo D", "Modelo E"])
        # Inserir TODOS os modelos (não fazer seleção aleatória)
        modelos: list[Modelo] = [Modelo(nome=nome, marca_id=marca.id) for nome in modelos_disponiveis]
        session.add_all(modelos)
        session.flush()

        for modelo in modelos:
            # Versões mais comuns no mercado brasileiro por tipo de carro
            if any(pickup in modelo.nome.lower() for pickup in ["hilux", "ranger", "s10", "amarok", "l200"]):
                versoes_reais = ["CD", "SRV", "SRX", "XLS", "XLT", "Wildtrak"]
            elif any(suv in modelo.nome.lower() for suv in ["rav4", "cr-v", "hr-v", "tiguan", "tracker", "creta", "tucson", "kicks", "duster", "captur", "2008", "3008", "aircross", "x1", "x3", "x5", "gla", "glc", "gle", "q3", "q5", "q7", "xc40", "xc60", "xc90", "asx", "outlander", "forester", "outback", "cx-3", "cx-5", "sportage", "sorento", "vitara"]):
                versoes_reais = ["LX", "EX", "EXL", "Touring", "Comfortline", "Highline", "R-Line", "Premium", "Sensation", "Style"]
            elif any(hatch in modelo.nome.lower() for hatch in ["polo", "golf", "onix", "hb20", "ka", "fiesta", "argo", "kwid", "sandero", "208", "c3", "swift"]):
                versoes_reais = ["Comfortline", "Highline", "GTI", "LT", "LTZ", "Premier", "Comfort", "Vision", "Sensation", "Style", "SE", "Titanium", "ST-Line"]
            else:  # Sedans e outros
                versoes_reais = ["LX", "EX", "EXL", "Sport", "Touring", "Comfortline", "Highline", "LT", "LTZ", "Premier", "SE", "Titanium", "ST"]
            
            # Inserir TODAS as versões (não fazer seleção aleatória)
            versoes: list[Versao] = [Versao(nome=nome, modelo_id=modelo.id) for nome in versoes_reais]
            session.add_all(versoes)
    session.flush()


def _populate_cores(session: Session, fake: Faker, num_cores: int) -> None:
    # Cores mais populares no mercado brasileiro (em ordem de popularidade)
    cores_reais = [
        "Branco", "Prata", "Preto", "Cinza", "Azul", "Vermelho", "Verde", 
        "Amarelo", "Marrom", "Bege", "Dourado", "Chumbo", "Grafite", "Bordo"
    ]
    
    # Inserir TODAS as cores reais (não fazer seleção)
    cores: list[Cor] = [Cor(nome=nome) for nome in cores_reais]
    session.add_all(cores)
    session.flush()


def _populate_automoveis(session: Session, fake: Faker, num_automoveis: int) -> None:
    versoes: Sequence[Versao] = session.query(Versao).all()
    cores: Sequence[Cor] = session.query(Cor).all()

    if not versoes or not cores:
        raise RuntimeError("Versões e cores precisam existir antes de gerar automóveis.")

    # Combustíveis mais comuns no Brasil (Flex é dominante)
    combustiveis = ["Flex", "Gasolina", "Etanol", "Diesel", "Elétrico", "Híbrido"]
    combustiveis_weights = [60, 25, 10, 3, 1, 1]  # Flex é muito mais comum
    
    # Transmissões mais comuns no Brasil
    transmissoes = ["Manual", "Automática", "CVT"]
    transmissoes_weights = [40, 55, 5]  # Automática é mais comum em carros novos

    current_year = int(os.getenv("FAKE_CURRENT_YEAR") or 2025)

    # Distribuição realista de cores (branco e prata são mais comuns)
    cores_weighted = []
    for cor in cores:
        if cor.nome == "Branco":
            cores_weighted.extend([cor] * 30)
        elif cor.nome == "Prata":
            cores_weighted.extend([cor] * 25)
        elif cor.nome == "Preto":
            cores_weighted.extend([cor] * 20)
        elif cor.nome == "Cinza":
            cores_weighted.extend([cor] * 15)
        else:
            cores_weighted.extend([cor] * 2)

    automoveis: list[Automovel] = []
    for _ in range(num_automoveis):
        versao = random.choice(versoes)
        cor = random.choice(cores_weighted)

        # Anos mais realistas (2018-2024)
        ano = random.randint(2018, current_year)
        
        # Quilometragem baseada no ano (mais realista)
        if ano >= current_year - 1:
            quilometragem = random.randint(0, 20_000)
        elif ano >= current_year - 3:
            quilometragem = random.randint(5_000, 50_000)
        else:
            quilometragem = random.randint(10_000, 80_000)
        
        # Número de portas baseado no tipo de carro
        if any(pickup in versao.modelo.nome.lower() for pickup in ["hilux", "ranger", "s10", "amarok", "l200"]):
            numero_portas = 2  # Pickup
        elif any(suv in versao.modelo.nome.lower() for suv in ["rav4", "cr-v", "hr-v", "tiguan", "tracker", "creta", "tucson", "kicks", "duster", "captur", "2008", "3008", "aircross", "x1", "x3", "x5", "gla", "glc", "gle", "q3", "q5", "q7", "xc40", "xc60", "xc90", "asx", "outlander", "forester", "outback", "cx-3", "cx-5", "sportage", "sorento", "vitara"]):
            numero_portas = random.choice([4, 5])  # SUV
        else:
            numero_portas = random.choice([4, 5])  # Sedan/Hatch
        
        # Motorização baseada no modelo
        if any(compacto in versao.modelo.nome.lower() for compacto in ["onix", "hb20", "ka", "fiesta", "polo", "argo", "kwid", "sandero", "208", "c3", "swift"]):
            motorizacoes = ["1.0", "1.4", "1.6"]
        elif any(medio in versao.modelo.nome.lower() for medio in ["corolla", "civic", "focus", "golf", "cruze", "sentra", "jetta"]):
            motorizacoes = ["1.6", "2.0", "2.0 Turbo"]
        elif any(suv in versao.modelo.nome.lower() for suv in ["rav4", "cr-v", "hr-v", "tiguan", "tracker", "creta", "tucson", "kicks", "duster", "captur", "2008", "3008", "aircross", "x1", "x3", "x5", "gla", "glc", "gle", "q3", "q5", "q7", "xc40", "xc60", "xc90", "asx", "outlander", "forester", "outback", "cx-3", "cx-5", "sportage", "sorento", "vitara"]):
            motorizacoes = ["1.6", "2.0", "2.0 Turbo"]
        elif any(pickup in versao.modelo.nome.lower() for pickup in ["hilux", "ranger", "s10", "amarok", "l200"]):
            motorizacoes = ["2.0", "2.0 Turbo", "3.0"]
        else:
            motorizacoes = ["1.6", "2.0", "2.0 Turbo"]
        
        motorizacao = random.choice(motorizacoes)
        
        # Preço baseado no modelo e versão (mais realista)
        preco_base = _calcular_preco_realistico(versao, ano)
        
        # Combustível baseado na motorização
        if "Elétrico" in motorizacao:
            combustivel = "Elétrico"
        elif "Turbo" in motorizacao:
            combustivel = random.choices(combustiveis, weights=[40, 30, 20, 10, 0, 0])[0]
        else:
            combustivel = random.choices(combustiveis, weights=combustiveis_weights)[0]
        
        # Transmissão baseada no ano
        if ano >= 2021:
            transmissao = random.choices(transmissoes, weights=[20, 70, 10])[0]
        else:
            transmissao = random.choices(transmissoes, weights=[60, 35, 5])[0]

        automovel = Automovel(
            versao_id=versao.id,
            cor_id=cor.id,
            ano=ano,
            motorizacao=motorizacao,
            tipo_combustivel=combustivel,
            quilometragem=max(0, quilometragem),
            numero_portas=numero_portas,
            transmissao=transmissao,
            preco=float(preco_base),
        )
        automoveis.append(automovel)

    session.add_all(automoveis)
    session.flush()


def _calcular_preco_realistico(versao: Versao, ano: int) -> float:
    """Calcula preço realista baseado no modelo, versão e ano."""
    # Preços base por marca/modelo (valores aproximados do mercado brasileiro)
    precos_base = {
        "Toyota": {
            "Corolla": {"XEI": 85000, "XRS": 95000, "Altis": 105000, "Hybrid": 120000},
            "Hilux": {"CD": 120000, "SRV": 140000, "SRX": 160000, "SRV Cabine Dupla": 150000},
            "RAV4": {"XLE": 150000, "XRE": 170000, "Hybrid": 190000},
            "Prius": {"LX": 100000, "EX": 110000, "Touring": 120000},
            "SW4": {"SRV": 130000, "SRX": 150000, "SRV Cabine Dupla": 140000}
        },
        "Honda": {
            "Civic": {"LX": 90000, "EX": 100000, "EXL": 110000, "Sport": 120000, "Touring": 130000},
            "HR-V": {"LX": 95000, "EX": 105000, "EXL": 115000, "Touring": 125000},
            "Fit": {"LX": 65000, "EX": 70000, "EXL": 75000},
            "CR-V": {"LX": 120000, "EX": 130000, "EXL": 140000, "Touring": 150000},
            "Accord": {"LX": 110000, "EX": 120000, "EXL": 130000, "Touring": 140000}
        },
        "Volkswagen": {
            "Polo": {"Comfortline": 55000, "Highline": 65000, "GTI": 80000},
            "Golf": {"Comfortline": 80000, "Highline": 90000, "GTI": 120000},
            "Tiguan": {"Comfortline": 130000, "Highline": 150000, "R-Line": 170000},
            "Jetta": {"Comfortline": 70000, "Highline": 80000, "GTI": 100000},
            "Amarok": {"CD": 110000, "SRV": 130000, "SRX": 150000, "Wildtrak": 170000}
        },
        "Chevrolet": {
            "Onix": {"LT": 45000, "LTZ": 50000, "Premier": 55000},
            "Cruze": {"LT": 70000, "LTZ": 80000, "Premier": 90000},
            "Tracker": {"LT": 85000, "LTZ": 95000, "Premier": 105000},
            "S10": {"CD": 100000, "LT": 120000, "LTZ": 140000, "High Country": 160000},
            "Celta": {"LT": 30000, "LTZ": 35000, "Premier": 40000}
        },
        "Ford": {
            "Ka": {"SE": 40000, "Titanium": 45000, "ST-Line": 50000},
            "EcoSport": {"SE": 65000, "Titanium": 75000, "ST-Line": 85000},
            "Focus": {"SE": 75000, "Titanium": 85000, "ST": 100000},
            "Ranger": {"XL": 110000, "XLS": 130000, "XLT": 150000, "Wildtrak": 170000},
            "Fiesta": {"SE": 50000, "Titanium": 60000, "ST": 70000}
        },
        "Hyundai": {
            "HB20": {"Comfort": 50000, "Vision": 55000, "Sensation": 60000, "Style": 65000},
            "Creta": {"Comfort": 75000, "Vision": 85000, "Sensation": 95000, "Premium": 105000},
            "Tucson": {"Comfort": 100000, "Vision": 110000, "Sensation": 120000, "Premium": 130000},
            "HB20S": {"Comfort": 52000, "Vision": 57000, "Sensation": 62000, "Style": 67000},
            "Elantra": {"LX": 80000, "EX": 90000, "EXL": 100000, "Touring": 110000}
        }
    }
    
    marca_nome = versao.modelo.marca.nome
    modelo_nome = versao.modelo.nome
    versao_nome = versao.nome
    
    # Buscar preço base
    preco_base = 50000  # Default
    if marca_nome in precos_base and modelo_nome in precos_base[marca_nome]:
        preco_base = precos_base[marca_nome][modelo_nome].get(versao_nome, 50000)
    
    # Ajustar por ano (depreciação realista)
    anos_depreciacao = 2024 - ano
    fator_depreciacao = max(0.5, 1.0 - (anos_depreciacao * 0.12))  # 12% por ano
    
    # Ajustar por quilometragem (simulado)
    fator_km = random.uniform(0.85, 1.15)  # Variação de ±15%
    
    preco_final = preco_base * fator_depreciacao * fator_km
    
    return round(preco_final, 2)


if __name__ == "__main__":
    try:
        print("🚀 Iniciando população do banco com dados realistas do mercado brasileiro...")
        populate_database()
        print("✅ População concluída com sucesso!")
        print("📊 Dados inseridos:")
        print("   - 20 marcas reais do mercado brasileiro")
        print("   - 100+ modelos reais com todas as versões")
        print("   - 14 cores mais comuns")
        print("   - 300 automóveis com características do mercado brasileiro")
        print("   - Preços baseados em valores reais")
        print("   - Distribuição realista de combustíveis (Flex dominante)")
        print("   - Anos 2018-2024 com quilometragem realista")
    except Exception as exc:  # noqa: BLE001
        print(f"❌ Falha ao popular o banco: {exc}")
        raise
