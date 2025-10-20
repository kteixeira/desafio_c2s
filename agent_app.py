"""Agente virtual interativo para busca de automóveis.

Interface de linha de comando que permite ao usuário buscar automóveis
usando linguagem natural e filtros dinâmicos via MCP.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from mcp_client import send_mcp_request
from sqlalchemy.orm import sessionmaker


logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


class AutomovelAgent:
    """Agente virtual para busca de automóveis."""

    def __init__(self):
        """Inicializa o agente."""
        self.filters: Dict[str, Any] = {}
        self.conversation_active = True
        # Cache para marcas e modelos do banco
        self._marcas_cache: Optional[List[str]] = None
        self._modelos_cache: Optional[List[str]] = None

    def _extract_filters_from_input(self, user_input: str) -> Dict[str, Any]:
        """Extrai filtros da entrada do usuário usando regex e palavras-chave.

        Args:
            user_input: Texto de entrada do usuário.

        Returns:
            Dicionário com filtros extraídos.
        """
        filters = {}
        input_lower = user_input.lower()

        # Buscar marcas e modelos reais do banco de dados
        marcas_validas = self._get_marcas_from_db()
        modelos_validos = self._get_modelos_from_db()
        
        # Extrair marca - validar contra dados reais do banco
        marca_encontrada = self._find_marca_in_input(input_lower, marcas_validas)
        if marca_encontrada:
            filters['marca'] = marca_encontrada

        # Extrair modelo - validar contra dados reais do banco
        modelo_encontrado = self._find_modelo_in_input(input_lower, modelos_validos)
        if modelo_encontrado:
            filters['modelo'] = modelo_encontrado

        # Extrair ano
        ano_patterns = [
            r'ano[:\s]+(\d{4})',
            r'(\d{4})\s+ano',
            r'de\s+(\d{4})',
            r'(\d{4})\s+para\s+cima',
            r'\b(\d{4})\b',  # Qualquer ano de 4 dígitos
        ]
        for pattern in ano_patterns:
            match = re.search(pattern, input_lower)
            if match:
                ano = int(match.group(1))
                if 1990 <= ano <= 2030:  # Validação básica
                    filters['ano'] = ano
                    break

        # Extrair faixa de ano
        if 'entre' in input_lower and 'ano' in input_lower:
            range_match = re.search(r'entre\s+(\d{4})\s+e\s+(\d{4})', input_lower)
            if range_match:
                ano_min = int(range_match.group(1))
                ano_max = int(range_match.group(2))
                if 1990 <= ano_min <= ano_max <= 2030:
                    filters['ano'] = {'min': ano_min, 'max': ano_max}

        # Extrair cor
        cores_conhecidas = [
            'branco', 'preto', 'prata', 'cinza', 'azul', 'vermelho', 
            'verde', 'amarelo', 'marrom', 'bege', 'dourado'
        ]
        for cor in cores_conhecidas:
            if cor in input_lower:
                filters['cor'] = cor.title()
                break

        # Extrair preço
        preco_patterns = [
            r'até\s+(\d+(?:\.\d+)?)\s*(?:mil|k|reais)?',
            r'máximo\s+(\d+(?:\.\d+)?)\s*(?:mil|k|reais)?',
            r'preço[:\s]+(\d+(?:\.\d+)?)\s*(?:mil|k|reais)?',
        ]
        for pattern in preco_patterns:
            match = re.search(pattern, input_lower)
            if match:
                preco = float(match.group(1))
                # Converter mil para reais se necessário
                if 'mil' in input_lower or 'k' in input_lower:
                    preco *= 1000
                filters['preco'] = {'max': preco}
                break

        # Extrair faixa de preço
        if 'entre' in input_lower:
            range_match = re.search(r'entre\s+(\d+(?:\.\d+)?)\s*e\s+(\d+(?:\.\d+)?)', input_lower)
            if range_match:
                preco_min = float(range_match.group(1))
                preco_max = float(range_match.group(2))
                if 'mil' in input_lower or 'k' in input_lower:
                    preco_min *= 1000
                    preco_max *= 1000
                filters['preco'] = {'min': preco_min, 'max': preco_max}

        # Extrair motorização
        motor_patterns = [
            r'(\d+\.\d+)\s*(?:motor|motorização)',
            r'motor[:\s]+(\d+\.\d+)',
            r'motorização[:\s]+(\d+\.\d+)',
        ]
        for pattern in motor_patterns:
            match = re.search(pattern, input_lower)
            if match:
                motor = match.group(1)
                filters['motorizacao'] = motor
                break
        
        # Se não encontrou com palavras-chave, procurar números sozinhos
        if 'motorizacao' not in filters:
            # Procurar por padrões como "1.6", "2.0" em contextos de carro
            standalone_motor = re.search(r'\b(\d+\.\d+)\b', input_lower)
            if standalone_motor:
                motor = standalone_motor.group(1)
                # Validar se é uma motorização comum (1.0 a 6.0)
                try:
                    motor_float = float(motor)
                    if 1.0 <= motor_float <= 6.0:
                        filters['motorizacao'] = motor
                except ValueError:
                    pass

        # Extrair combustível
        combustiveis = ['gasolina', 'etanol', 'flex', 'diesel', 'elétrico', 'híbrido']
        for combustivel in combustiveis:
            if combustivel in input_lower:
                filters['tipo_combustivel'] = combustivel.title()
                break

        # Extrair transmissão
        transmissoes = ['manual', 'automática', 'cvt', 'automatizada']
        for transmissao in transmissoes:
            if transmissao in input_lower:
                filters['transmissao'] = transmissao.title()
                break

        # Extrair número de portas
        portas_patterns = [
            r'(\d+)\s*portas?',
            r'portas?[:\s]+(\d+)',
        ]
        for pattern in portas_patterns:
            match = re.search(pattern, input_lower)
            if match:
                portas = int(match.group(1))
                if 2 <= portas <= 5:
                    filters['numero_portas'] = portas
                break

        # Extrair quilometragem
        km_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:km|quilômetros?|quilometros?)',
            r'km[:\s]+(\d+(?:\.\d+)?)',
            r'quilometragem[:\s]+(\d+(?:\.\d+)?)',
            r'até\s+(\d+(?:\.\d+)?)\s*(?:km|mil\s*km)',
            r'máximo\s+(\d+(?:\.\d+)?)\s*(?:km|mil\s*km)',
        ]
        for pattern in km_patterns:
            match = re.search(pattern, input_lower)
            if match:
                km = float(match.group(1))
                # Converter mil km para km se necessário
                if 'mil' in input_lower:
                    km *= 1000
                filters['quilometragem'] = {'max': km}
                break

        # Extrair faixa de quilometragem
        if 'entre' in input_lower and ('km' in input_lower or 'quilometragem' in input_lower):
            range_match = re.search(r'entre\s+(\d+(?:\.\d+)?)\s*e\s+(\d+(?:\.\d+)?)\s*(?:km|mil\s*km)', input_lower)
            if range_match:
                km_min = float(range_match.group(1))
                km_max = float(range_match.group(2))
                if 'mil' in input_lower:
                    km_min *= 1000
                    km_max *= 1000
                filters['quilometragem'] = {'min': km_min, 'max': km_max}

        return filters

    def _get_marcas_from_db(self) -> List[str]:
        """Busca todas as marcas disponíveis no banco de dados (com cache)."""
        if self._marcas_cache is not None:
            return self._marcas_cache
            
        try:
            from models import create_sqlalchemy_engine, Marca
            
            engine = create_sqlalchemy_engine()
            Session = sessionmaker(bind=engine)
            session = Session()
            
            marcas = session.query(Marca.nome).all()
            session.close()
            
            self._marcas_cache = [marca[0].lower() for marca in marcas]
            return self._marcas_cache
        except Exception as e:
            print(f"Erro ao buscar marcas: {e}")
            return []

    def _get_modelos_from_db(self) -> List[str]:
        """Busca todos os modelos disponíveis no banco de dados (com cache)."""
        if self._modelos_cache is not None:
            return self._modelos_cache
            
        try:
            from models import create_sqlalchemy_engine, Modelo
            
            engine = create_sqlalchemy_engine()
            Session = sessionmaker(bind=engine)
            session = Session()
            
            modelos = session.query(Modelo.nome).all()
            session.close()
            
            self._modelos_cache = [modelo[0].lower() for modelo in modelos]
            return self._modelos_cache
        except Exception as e:
            print(f"Erro ao buscar modelos: {e}")
            return []

    def _find_marca_in_input(self, input_lower: str, marcas_validas: List[str]) -> Optional[str]:
        """Encontra uma marca válida no input do usuário."""
        for marca in marcas_validas:
            if marca in input_lower:
                return marca.title()
        return None

    def _find_modelo_in_input(self, input_lower: str, modelos_validos: List[str]) -> Optional[str]:
        """Encontra um modelo válido no input do usuário."""
        for modelo in modelos_validos:
            if modelo in input_lower:
                return modelo.title()
        return None

    def _clear_cache(self) -> None:
        """Limpa o cache de marcas e modelos."""
        self._marcas_cache = None
        self._modelos_cache = None

    def _ask_follow_up_questions(self) -> None:
        """Faz perguntas de acompanhamento para refinar a busca."""
        # Só pergunta marca se não foi extraída da entrada inicial
        if not self.filters.get('marca'):
            print("🤔 Que marca você gosta mais? (Toyota, Honda, Ford, Volkswagen...)")
            marca = input("> ").strip()
            if marca:
                # Extrair filtros da resposta para capturar marca e modelo juntos
                marca_filters = self._extract_filters_from_input(marca)
                self.filters.update(marca_filters)

        # Só pergunta modelo se não foi extraído e temos marca
        if not self.filters.get('modelo') and self.filters.get('marca'):
            print(f"🚗 E qual modelo da {self.filters['marca']} te chama atenção?")
            modelo = input("> ").strip()
            if modelo:
                # Extrair filtros da resposta para capturar modelo
                modelo_filters = self._extract_filters_from_input(modelo)
                self.filters.update(modelo_filters)

        if not self.filters.get('ano'):
            print("📅 Tem preferência de ano? (2020, 2021, ou 'mais recente')")
            ano_input = input("> ").strip()
            if ano_input:
                ano_filters = self._extract_filters_from_input(ano_input)
                if 'ano' in ano_filters:
                    self.filters['ano'] = ano_filters['ano']

        if not self.filters.get('preco'):
            print("💰 Qual seu orçamento? (ex: 'até 50 mil', 'entre 30 e 60 mil')")
            preco_input = input("> ").strip()
            if preco_input:
                preco_filters = self._extract_filters_from_input(preco_input)
                if 'preco' in preco_filters:
                    self.filters['preco'] = preco_filters['preco']

    def _format_automovel(self, auto: Dict[str, Any]) -> str:
        """Formata um automóvel para exibição amigável.

        Args:
            auto: Dicionário com dados do automóvel.

        Returns:
            String formatada para exibição.
        """
        return (
            f"🚗 {auto['marca']} {auto['modelo']} {auto['versao']}\n"
            f"   📅 Ano: {auto['ano']} | 🎨 Cor: {auto['cor']}\n"
            f"   ⚙️  Motor: {auto['motorizacao']} | ⛽ Combustível: {auto['tipo_combustivel']}\n"
            f"   🚪 Portas: {auto['numero_portas']} | 🔄 Transmissão: {auto['transmissao']}\n"
            f"   🛣️  Quilometragem: {auto['quilometragem']:,} km\n"
            f"   💰 Preço: R$ {auto['preco']:,.2f}\n"
        )

    def _display_results(self, results: List[Dict[str, Any]]) -> None:
        """Exibe os resultados da busca de forma amigável.

        Args:
            results: Lista de automóveis encontrados.
        """
        if not results:
            print("😔 Nenhum automóvel encontrado com os filtros especificados.")
            print("💡 Tente ajustar os critérios de busca (marca, ano, preço, etc.)")
            return

        print(f"\n🎉 Encontrei {len(results)} automóvel(is) para você:\n")
        print("=" * 60)
        
        for i, auto in enumerate(results, 1):
            print(f"\n{i}. {self._format_automovel(auto)}")
            if i < len(results):
                print("-" * 40)

    def _search_automoveis(self) -> None:
        """Executa a busca de automóveis via MCP."""
        try:
            print("🔍 Buscando automóveis...")
            response = send_mcp_request("search_cars", self.filters)
            
            if response.get('status') == 'success':
                self._display_results(response.get('data', []))
            else:
                print(f"❌ Erro na busca: {response.get('message', 'Erro desconhecido')}")
                
        except Exception as e:
            logger.exception("Erro ao buscar automóveis: %s", e)
            print(f"❌ Erro de conexão: {e}")
            print("💡 Verifique se o servidor MCP está rodando.")

    def _show_filters_summary(self) -> None:
        """Mostra um resumo dos filtros coletados."""
        if not self.filters:
            return
            
        print("\n📋 Filtros aplicados:")
        for key, value in self.filters.items():
            if isinstance(value, dict):
                if 'min' in value and 'max' in value:
                    print(f"   {key}: entre {value['min']} e {value['max']}")
                elif 'min' in value:
                    print(f"   {key}: a partir de {value['min']}")
                elif 'max' in value:
                    print(f"   {key}: até {value['max']}")
            else:
                print(f"   {key}: {value}")

    def start_conversation(self) -> None:
        """Inicia a conversa com o usuário."""
        print("🤖 Olá! Sou seu assistente virtual para busca de automóveis.")
        print("💬 Vou te ajudar a encontrar o carro ideal! Você pode me falar:")
        print("   🚗 Qual marca prefere (Toyota, Honda, Ford, etc.)")
        print("   💰 Seu orçamento (ex: até 50 mil reais)")
        print("   🎨 Cor preferida (branco, preto, prata, etc.)")
        print("   📅 Ano do carro (2020, 2021, etc.)")
        print("   ⚙️ Motorização (1.0, 1.6, 2.0, etc.)")
        print("   ⛽ Combustível (gasolina, flex, diesel, etc.)")
        print("   🔄 Transmissão (manual, automática, etc.)")
        print("   🚪 Número de portas (2, 4, 5)")
        print("   📏 Quilometragem (ex: até 50 mil km)")
        print("   🏃‍♂️ Ou qualquer combinação dessas informações!")
        print("=" * 60)

        while self.conversation_active:
            try:
                user_input = input("\n🚗 Me conte sobre o carro dos seus sonhos: ").strip()
                
                if user_input.lower() in ['sair', 'exit', 'quit', 'bye']:
                    print("👋 Obrigado por usar nosso sistema! Até logo!")
                    self.conversation_active = False
                    break

                if not user_input:
                    continue

                # Limpar filtros anteriores e cache se necessário
                self.filters = {}
                # Opcional: limpar cache se quiser dados sempre atualizados
                # self._clear_cache()
                
                # Extrair filtros da entrada
                extracted_filters = self._extract_filters_from_input(user_input)
                self.filters.update(extracted_filters)
                
                # Verificar se já temos informações suficientes para buscar
                if self.filters:
                    # Mostrar resumo dos filtros
                    self._show_filters_summary()
                    
                    # Buscar diretamente se temos filtros
                    print("\n🎯 Perfeito! Vou buscar carros com essas características...")
                    self._search_automoveis()
                    
                    # Perguntar se os resultados são suficientes
                    print("\n🔍 Esses resultados atendem ao que você procura?")
                    satisfeito = input("(s/n ou me fale o que ajustar): ").strip().lower()
                    
                    if satisfeito in ['s', 'sim', 'y', 'yes', '']:
                        # Usuário está satisfeito, continuar para próxima busca
                        print("🎉 Ótimo! Vamos para a próxima busca.")
                        continue
                    else:
                        # Usuário quer ajustar, fazer perguntas de follow-up
                        print("🔄 Vamos refinar a busca!")
                        self._ask_follow_up_questions()
                        if self.filters:
                            self._show_filters_summary()
                            print("\n🎯 Buscando com os novos critérios...")
                            self._search_automoveis()
                else:
                    # Não conseguiu extrair filtros, fazer perguntas de follow-up
                    print("🤔 Não consegui entender bem o que você quer.")
                    print("💡 Vamos fazer algumas perguntas para te ajudar melhor!")
                    self._ask_follow_up_questions()
                    
                    if self.filters:
                        self._show_filters_summary()
                        print("\n🎯 Buscando com essas informações...")
                        self._search_automoveis()
                    else:
                        print("😔 Ainda não consegui entender. Tente ser mais específico!")
                        continue

                # Perguntar se quer fazer outra busca
                another = input("\n🔍 Quer buscar outro carro? (s/n): ").strip().lower()
                if another not in ['s', 'sim', 'y', 'yes', '']:
                    print("👋 Foi um prazer te ajudar! Boa sorte com seu novo carro! 🚗✨")
                    self.conversation_active = False

            except KeyboardInterrupt:
                print("\n👋 Interrupção detectada. Até logo!")
                self.conversation_active = False
            except Exception as e:
                logger.exception("Erro inesperado na conversa: %s", e)
                print(f"❌ Erro inesperado: {e}")
                print("🔄 Vamos tentar novamente!")


def main() -> None:
    """Função principal para iniciar o agente."""
    agent = AutomovelAgent()
    agent.start_conversation()


if __name__ == "__main__":
    main()
