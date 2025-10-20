"""Cliente MCP (Model Context Protocol) para comunicação com o servidor.

Interface para enviar requisições ao servidor MCP e receber respostas
formatadas em JSON.
"""
from __future__ import annotations

import json
import logging
import socket
from typing import Any, Dict, Optional

import os
from dotenv import load_dotenv


logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


class MCPClient:
    """Cliente para comunicação com servidor MCP."""

    def __init__(self, host: str = "127.0.0.1", port: int = 65432, timeout: float = 10.0):
        """Inicializa o cliente MCP.

        Args:
            host: Endereço IP do servidor.
            port: Porta do servidor.
            timeout: Timeout para conexão em segundos.
        """
        self.host = host
        self.port = port
        self.timeout = timeout

    def send_mcp_request(self, action: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Envia requisição ao servidor MCP e retorna a resposta.

        Args:
            action: Ação a ser executada (ex: "search_cars").
            filters: Filtros opcionais para a busca.

        Returns:
            Dicionário com a resposta do servidor contendo 'status' e 'data'.

        Raises:
            ConnectionError: Se não conseguir conectar ao servidor.
            TimeoutError: Se a conexão expirar.
            ValueError: Se a resposta for inválida.
        """
        if filters is None:
            filters = {}

        # Preparar requisição
        request = {
            "action": action,
            "filters": filters
        }

        logger.debug("Enviando requisição: %s", request)

        try:
            # Conectar ao servidor
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(self.timeout)
                sock.connect((self.host, self.port))
                
                # Enviar requisição
                request_json = json.dumps(request, ensure_ascii=False)
                sock.send(request_json.encode('utf-8'))
                
                # Receber resposta (buffer maior para respostas grandes)
                response_data = sock.recv(1024 * 1024)  # 1MB buffer
                
                if not response_data:
                    raise ConnectionError("Servidor fechou a conexão sem enviar resposta")
                
                # Deserializar resposta
                response = json.loads(response_data.decode('utf-8'))
                logger.debug("Resposta recebida: %s", response)
                
                return response

        except socket.timeout:
            logger.error("Timeout ao conectar com servidor %s:%d", self.host, self.port)
            raise TimeoutError(f"Timeout ao conectar com servidor {self.host}:{self.port}")
        except ConnectionRefusedError:
            logger.error("Conexão recusada pelo servidor %s:%d", self.host, self.port)
            raise ConnectionError(f"Não foi possível conectar ao servidor {self.host}:{self.port}")
        except json.JSONDecodeError as e:
            logger.error("Erro ao decodificar resposta JSON: %s", e)
            raise ValueError(f"Resposta inválida do servidor: {e}")
        except Exception as e:
            logger.exception("Erro inesperado ao comunicar com servidor: %s", e)
            raise ConnectionError(f"Erro de comunicação: {e}")


def send_mcp_request(action: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Função de conveniência para enviar requisição MCP.

    Args:
        action: Ação a ser executada.
        filters: Filtros opcionais.

    Returns:
        Resposta do servidor.
    """
    load_dotenv(override=False)
    
    # Obter configurações do .env
    host = os.getenv("MCP_SERVER_HOST", "127.0.0.1")
    port = int(os.getenv("MCP_SERVER_PORT", "65432"))
    
    client = MCPClient(host, port)
    return client.send_mcp_request(action, filters)


if __name__ == "__main__":
    # Exemplo de uso
    try:
        response = send_mcp_request("search_cars", {"marca": "Toyota", "ano": {"min": 2020}})
        print(f"Status: {response.get('status')}")
        print(f"Encontrados: {response.get('count', 0)} automóveis")
        if response.get('data'):
            print("Primeiro resultado:", response['data'][0])
    except Exception as e:
        print(f"Erro: {e}")
