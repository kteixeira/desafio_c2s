"""Servidor TCP para busca de carros."""
import json
import logging
import os
import socket
import threading
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from models import Automovel, Cor, Marca, Modelo, Versao, create_sqlalchemy_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MCPServer:
    """Servidor TCP para buscar carros."""

    def __init__(self, host: str = "127.0.0.1", port: int = 65432):
        """Cria o servidor."""
        self.host = host
        self.port = port
        self.engine = create_sqlalchemy_engine()
        self.socket: Optional[socket.socket] = None
        self.running = False

    def _build_search_query(self, session: Session, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Constrói query dinâmica baseada nos filtros fornecidos.

        Args:
            session: Sessão do SQLAlchemy.
            filters: Dicionário com filtros de busca.

        Returns:
            Lista de dicionários com os automóveis encontrados.
        """
        # Query base com JOINs para todas as tabelas relacionadas
        query = (
            session.query(Automovel)
            .join(Versao)
            .join(Modelo)
            .join(Marca)
            .join(Cor)
        )

        # Aplicar filtros dinamicamente
        conditions = []

        if marca := filters.get("marca"):
            if isinstance(marca, str):
                conditions.append(Marca.nome.ilike(f"%{marca}%"))
            elif isinstance(marca, list):
                conditions.append(Marca.nome.in_(marca))

        if modelo := filters.get("modelo"):
            if isinstance(modelo, str):
                conditions.append(Modelo.nome.ilike(f"%{modelo}%"))
            elif isinstance(modelo, list):
                conditions.append(Modelo.nome.in_(modelo))

        if versao := filters.get("versao"):
            if isinstance(versao, str):
                conditions.append(Versao.nome.ilike(f"%{versao}%"))
            elif isinstance(versao, list):
                conditions.append(Versao.nome.in_(versao))

        if cor := filters.get("cor"):
            if isinstance(cor, str):
                conditions.append(Cor.nome.ilike(f"%{cor}%"))
            elif isinstance(cor, list):
                conditions.append(Cor.nome.in_(cor))

        if ano := filters.get("ano"):
            if isinstance(ano, int):
                conditions.append(Automovel.ano == ano)
            elif isinstance(ano, dict):
                if ano_min := ano.get("min"):
                    conditions.append(Automovel.ano >= ano_min)
                if ano_max := ano.get("max"):
                    conditions.append(Automovel.ano <= ano_max)

        if preco := filters.get("preco"):
            if isinstance(preco, dict):
                if preco_min := preco.get("min"):
                    conditions.append(Automovel.preco >= preco_min)
                if preco_max := preco.get("max"):
                    conditions.append(Automovel.preco <= preco_max)

        if motorizacao := filters.get("motorizacao"):
            if isinstance(motorizacao, str):
                conditions.append(Automovel.motorizacao.ilike(f"%{motorizacao}%"))
            elif isinstance(motorizacao, list):
                conditions.append(Automovel.motorizacao.in_(motorizacao))

        if combustivel := filters.get("tipo_combustivel"):
            if isinstance(combustivel, str):
                conditions.append(Automovel.tipo_combustivel.ilike(f"%{combustivel}%"))
            elif isinstance(combustivel, list):
                conditions.append(Automovel.tipo_combustivel.in_(combustivel))

        if transmissao := filters.get("transmissao"):
            if isinstance(transmissao, str):
                conditions.append(Automovel.transmissao.ilike(f"%{transmissao}%"))
            elif isinstance(transmissao, list):
                conditions.append(Automovel.transmissao.in_(transmissao))

        if portas := filters.get("numero_portas"):
            if isinstance(portas, int):
                conditions.append(Automovel.numero_portas == portas)
            elif isinstance(portas, list):
                conditions.append(Automovel.numero_portas.in_(portas))

        if quilometragem := filters.get("quilometragem"):
            if isinstance(quilometragem, dict):
                if km_min := quilometragem.get("min"):
                    conditions.append(Automovel.quilometragem >= km_min)
                if km_max := quilometragem.get("max"):
                    conditions.append(Automovel.quilometragem <= km_max)

        # Aplicar condições se existirem
        if conditions:
            query = query.filter(and_(*conditions))

        # Executar query e formatar resultados
        automoveis = query.all()
        
        results = []
        for auto in automoveis:
            result = {
                "id": auto.id,
                "marca": auto.versao.modelo.marca.nome,
                "modelo": auto.versao.modelo.nome,
                "versao": auto.versao.nome,
                "cor": auto.cor.nome,
                "ano": auto.ano,
                "motorizacao": auto.motorizacao,
                "tipo_combustivel": auto.tipo_combustivel,
                "quilometragem": auto.quilometragem,
                "numero_portas": auto.numero_portas,
                "transmissao": auto.transmissao,
                "preco": auto.preco,
            }
            results.append(result)

        return results

    def _handle_client(self, client_socket: socket.socket, client_address: tuple) -> None:
        """Processa requisições de um cliente conectado.

        Args:
            client_socket: Socket do cliente.
            client_address: Endereço do cliente.
        """
        logger.info("Cliente conectado: %s", client_address)
        
        try:
            with Session(self.engine) as session:
                while self.running:
                    # Receber dados do cliente (buffer maior para respostas grandes)
                    data = client_socket.recv(65536)  # 64KB buffer
                    if not data:
                        break

                    try:
                        # Deserializar requisição JSON
                        request = json.loads(data.decode('utf-8'))
                        logger.debug("Requisição recebida: %s", request)

                        # Validar estrutura da requisição
                        if not isinstance(request, dict):
                            response = {"status": "error", "message": "Requisição deve ser um objeto JSON"}
                        elif "action" not in request:
                            response = {"status": "error", "message": "Campo 'action' é obrigatório"}
                        elif request["action"] != "search_cars":
                            response = {"status": "error", "message": f"Ação '{request['action']}' não suportada"}
                        else:
                            # Processar busca de automóveis
                            filters = request.get("filters", {})
                            logger.info("Buscando automóveis com filtros: %s", filters)
                            
                            results = self._build_search_query(session, filters)
                            response = {
                                "status": "success",
                                "data": results,
                                "count": len(results)
                            }
                            logger.info("Encontrados %d automóveis", len(results))

                    except json.JSONDecodeError as e:
                        logger.error("Erro ao decodificar JSON: %s", e)
                        response = {"status": "error", "message": "JSON inválido"}
                    except Exception as e:
                        logger.exception("Erro ao processar requisição: %s", e)
                        response = {"status": "error", "message": f"Erro interno: {str(e)}"}

                    # Enviar resposta
                    response_json = json.dumps(response, ensure_ascii=False)
                    client_socket.send(response_json.encode('utf-8'))

        except Exception as e:
            logger.exception("Erro na conexão com cliente %s: %s", client_address, e)
        finally:
            client_socket.close()
            logger.info("Cliente desconectado: %s", client_address)

    def start(self) -> None:
        """Inicia o servidor MCP."""
        load_dotenv(override=False)
        
        # Obter configurações do .env
        host = os.getenv("MCP_SERVER_HOST", self.host)
        port = int(os.getenv("MCP_SERVER_PORT", self.port))
        
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.socket.bind((host, port))
            self.socket.listen(5)
            self.running = True
            
            logger.info("Servidor MCP iniciado em %s:%d", host, port)
            
            while self.running:
                try:
                    client_socket, client_address = self.socket.accept()
                    # Criar thread para cada cliente
                    client_thread = threading.Thread(
                        target=self._handle_client,
                        args=(client_socket, client_address),
                        daemon=True
                    )
                    client_thread.start()
                    
                except OSError:
                    if self.running:
                        logger.exception("Erro ao aceitar conexão")
                    break
                    
        except Exception as e:
            logger.exception("Erro ao iniciar servidor: %s", e)
            raise
        finally:
            self.stop()

    def stop(self) -> None:
        """Para o servidor MCP."""
        self.running = False
        if self.socket:
            self.socket.close()
        logger.info("Servidor MCP parado")


def start_server() -> None:
    """Função de conveniência para iniciar o servidor."""
    server = MCPServer()
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("Interrupção recebida, parando servidor...")
    finally:
        server.stop()


if __name__ == "__main__":
    start_server()
