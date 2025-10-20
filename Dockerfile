# Dockerfile para o sistema de automóveis
FROM python:3.11-slim

# Definir variáveis de ambiente
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONPATH=/app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Definir diretório de trabalho raiz
WORKDIR /app

# Copiar requirements primeiro (para cache de layers)
COPY requirements.txt /app/requirements.txt

# Instalar dependências Python
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copiar código da aplicação
COPY . .

# Criar diretório para banco de dados persistente
RUN mkdir -p /app/data

# Expor porta do servidor MCP
EXPOSE 65432

# Comando padrão (pode ser sobrescrito)
CMD ["python", "mcp_server.py"]
