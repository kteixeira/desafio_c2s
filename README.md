## Sistema de Busca de Carros - Desafio C2S

Sistema para buscar carros usando linguagem natural. Inclui banco SQLite, servidor TCP/IP e interface de linha de comando.

## Requisitos

- Python 3.10+ 
- Docker e Docker Compose (recomendado)
- Ou instalação local com pip

## Como usar

### Docker (mais fácil)

```bash
# Clonar e configurar
git clone <repository-url>
cd desafio_c2s
cp env.example .env

# Setup completo
make full
```

#### Comandos Docker disponíveis
```bash
make help      # Lista todos os comandos
make build     # Constrói as imagens Docker
make up        # Inicia o servidor MCP
make down      # Para todos os serviços
make populate  # Popula o banco de dados
make test      # Executa os testes
make clean     # Remove containers e volumes
make agent     # Inicia o agente virtual interativo
make dev       # Setup completo (popula + inicia servidor)
make full      # Build completo + população + servidor
```

### Opção 2: Docker Compose (sem Make)

Se preferir não usar o Makefile, execute os comandos do Docker Compose diretamente:
```bash
# Clonar e preparar .env
git clone <repository-url>
cd desafio_c2s && cp env.example .env

# Build
docker-compose build

# Popular banco (limpar banco existente primeiro)
sudo rm -f data/database.db
docker-compose --profile populate run --rm populate

# Servidor MCP
docker-compose up -d mcp-server

# Agente interativo (em outro terminal)
docker-compose --profile dev run --rm -it agent

# Testes
docker-compose --profile test run --rm tests
```

### Opção 3: Instalação local (sem Docker)

#### Clonar e criar ambiente virtual
```bash
git clone <repository-url>
cd desafio_c2s
python3 -m venv venv
# Linux/macOS
source venv/bin/activate
# Windows (PowerShell)
# .\\venv\\Scripts\\Activate.ps1
```

#### Instalar dependências
```bash
pip install -r requirements.txt
```

#### Configurar variáveis de ambiente
Crie um arquivo `.env` na raiz do projeto seguindo o exemplo:
```env
DATABASE_URL=sqlite:///./data/database.db
MCP_SERVER_HOST=127.0.0.1
MCP_SERVER_PORT=65432
```
Se preferir, copie do `env.example`:
```bash
cp env.example .env
```

## Uso

### Opção 1: Make (Recomendado)

#### Setup completo em um comando
```bash
make full
```
Isso irá:
1. Construir as imagens Docker
2. Popular o banco de dados
3. Iniciar o servidor MCP

#### Usar o agente virtual
```bash
make agent
```

#### Comandos úteis
```bash
make test          # Executar testes
make dev           # Setup completo para desenvolvimento
make clean         # Limpar tudo
```

### Opção 2: Docker Compose (sem Make)

```bash
# Construir imagens
docker-compose build

# Popular banco de dados
docker-compose --profile populate run --rm populate

# Iniciar servidor MCP
docker-compose up -d mcp-server

# Iniciar agente virtual interativo (em outro terminal)
docker-compose --profile dev run --rm -it agent

# Executar testes
docker-compose --profile test run --rm tests
```

### Opção 3: Instalação local

#### 1) Popular o banco de dados (dados fictícios)
```bash
python populate_db.py
```
- Gera 20 marcas reais, 100+ modelos reais, 300+ versões e 300 automóveis com dados realistas.

#### 2) Iniciar o servidor MCP
```bash
python mcp_server.py
```
- Servidor TCP/IP que atende na porta definida em `MCP_SERVER_PORT`.

#### 3) Executar o agente virtual (terminal)
```bash
python agent_app.py
```
- Exemplos de entradas (o agente extrai filtros automaticamente):

  **Filtros Básicos:**
  - "Quero um Toyota Corolla 2020"
  - "Carro até 50 mil reais"
  - "Honda branco automático"
  - "Entre 2018 e 2022, máximo 60 mil"
  - "Preço entre 30 e 50 mil"

  **Filtros Avançados:**
  - "Motorização 2.0, ano 2021"
  - "Carro flex, 4 portas, até 80 mil km"
  - "Honda Civic branco, transmissão manual, flex"
  - "Toyota Corolla 2020, automático, até 50 mil km"
  - "Carro diesel, 5 portas, entre 2019 e 2022"
  - "Ford Focus 1.6, gasolina, 4 portas, até 60 mil km"
  - "Híbrido, até 100 mil reais, 4 portas"
  - "Elétrico, transmissão automática, cor prata"

  **Combinações Complexas:**
  - "Quero um carro até 40 mil reais, 4 portas, gasolina, até 50 mil km"
  - "Honda Civic branco, automático, flex, 2021, até 70 mil km"
  - "Toyota Corolla 2.0, diesel, 5 portas, entre 2019 e 2021"
  - "Carro híbrido, transmissão CVT, até 80 mil reais"

#### 4) Rodar os testes
```bash
pytest tests/ -v
```
- Com cobertura:
```bash
pytest tests/ --cov=. --cov-report=html
```

## Estrutura
```
desafio_c2s/
├── models.py              # Modelos SQLAlchemy
├── populate_db.py         # População de dados com Faker
├── mcp_server.py          # Servidor MCP (TCP/IP + JSON)
├── mcp_client.py          # Cliente MCP
├── agent_app.py           # Agente virtual no terminal
├── requirements.txt       # Dependências Python
├── env.example            # Exemplo de .env
├── .env                   # Variáveis de ambiente (criado automaticamente)
├── .gitignore             # Arquivos ignorados pelo Git
├── Dockerfile             # Imagem Docker
├── docker-compose.yml     # Orquestração de containers
├── Makefile               # Comandos de automação
├── README.md              # Documentação do projeto
├── data/                  # Diretório para banco de dados
│   └── database.db        # Banco SQLite
└── tests/                 # Testes (pytest)
    ├── __init__.py
    ├── test_models.py
    ├── test_mcp_server.py
    └── test_agent_app.py
```

## Funcionalidades

### 🎯 Extração Inteligente de Filtros
O agente extrai automaticamente filtros de busca a partir de linguagem natural:

#### **Filtros Básicos:**
- **Marca**: "Toyota", "Honda", "Ford", "Volkswagen", etc.
- **Modelo**: "Corolla", "Civic", "Focus", "Golf", etc.
- **Ano**: "2020", "de 2018 para cima", "entre 2019 e 2022"
- **Preço**: "até 50 mil", "entre 30 e 60 mil", "máximo 40 mil"

#### **Filtros Avançados:**
- **Cor**: "branco", "preto", "prata", "azul", "vermelho", etc.
- **Motorização**: "2.0", "motorização 1.6", "motor 1.8", "1.6" (sem palavra-chave)
- **Combustível**: "gasolina", "flex", "diesel", "elétrico", "híbrido"
- **Transmissão**: "manual", "automática", "CVT", "automatizada"
- **Portas**: "2 portas", "4 portas", "5 portas"
- **Quilometragem**: "até 50 mil km", "entre 20 e 80 mil km"

### 🚗 Dados Realistas
- **20 marcas reais** (Toyota, Honda, Ford, Volkswagen, etc.)
- **100+ modelos reais** (Corolla, Civic, Focus, Golf, etc.)
- **300+ versões** com nomes realistas
- **300 automóveis** com dados consistentes

### 🧪 Testes Abrangentes
- **41 testes automatizados** cobrindo todas as funcionalidades
- **100% de cobertura** nos componentes principais
- **Testes de integração** e unitários

## Exemplos Práticos de Uso

### 🚗 **Busca Simples**
```
Usuário: "Quero um Toyota Corolla"
Agente: Extrai marca="Toyota", modelo="Corolla"
```

### 💰 **Busca por Preço**
```
Usuário: "Carro até 50 mil reais"
Agente: Extrai preço={max: 50000}
```

### 🎨 **Busca por Características**
```
Usuário: "Honda branco automático"
Agente: Extrai marca="Honda", cor="Branco", transmissao="Automática"
```

### ⚙️ **Busca Técnica**
```
Usuário: "Motorização 2.0, flex, 4 portas, até 80 mil km"
Agente: Extrai motorizacao="2.0", tipo_combustivel="Flex", numero_portas=4, quilometragem={max: 80000}
```

### 🔧 **Busca por Motorização (Flexível)**
```
Usuário: "1.6"
Agente: Extrai motorizacao="1.6"

Usuário: "quero um carro 1.6"
Agente: Extrai motorizacao="1.6"

Usuário: "honda 1.8 automático"
Agente: Extrai marca="Honda", motorizacao="1.8", transmissao="Automática"

Usuário: "toyota 2.0"
Agente: Extrai marca="Toyota", motorizacao="2.0"
```

### 🔄 **Busca Complexa**
```
Usuário: "Toyota Corolla 2020, automático, flex, até 50 mil km, branco"
Agente: Extrai marca="Toyota", modelo="Corolla", ano=2020, transmissao="Automática", tipo_combustivel="Flex", quilometragem={max: 50000}, cor="Branco"
```

### 🎯 **Exemplos de Motorização (Todas as formas funcionam)**
```
Usuário: "motorização 1.6"     → motorizacao="1.6"
Usuário: "motor 2.0"           → motorizacao="2.0"  
Usuário: "1.6"                 → motorizacao="1.6"
Usuário: "carro 2.0 flex"      → motorizacao="2.0", tipo_combustivel="Flex"
Usuário: "ford 1.0"            → marca="Ford", motorizacao="1.0"
Usuário: "preciso de um 1.4"   → motorizacao="1.4"
Usuário: "2.5 turbo"           → motorizacao="2.5"
```

## Filtros suportados (busca)
- **Marca, Modelo, Versão, Cor**
- **Ano** (exato ou faixa `{min, max}`)
- **Preço** (faixa `{min, max}`)
- **Motorização** (flexível: "1.6", "motor 2.0", "motorização 1.8")
- **Tipo de combustível, Transmissão**
- **Número de portas, Quilometragem** (faixa `{min, max}`)

## Dicas de execução
- **Setup rápido**: Use `make full` para build + população + servidor em um comando
- **Desenvolvimento**: Use `make dev` para população + servidor (sem rebuild)
- **Agente**: Use `make agent` para interagir com o agente virtual
- **Testes**: Use `make test` para executar todos os testes automatizados
- Mantenha o servidor MCP rodando enquanto usa o agente virtual

## Troubleshooting

### Docker
- **Container não inicia**: Verifique se a porta 65432 está livre: `netstat -tulpn | grep 65432`
- **Erro de permissão no volume**: `sudo chown -R $USER:$USER ./data`
- **Banco de dados não persiste**: Verifique se o volume `./data` está montado corretamente
- **Agente não conecta**: Aguarde o servidor estar totalmente iniciado (`make logs` para verificar)

### Instalação local
- **Conexão recusada ao usar o agente**:
  - Verifique se o servidor MCP está rodando e se `MCP_SERVER_HOST/PORT` conferem com o `.env`.
  - Cheque firewall/antivírus (Windows) ou porta em uso por outro processo.
- **Erro de JSON no servidor**:
  - Garanta que o cliente envia um objeto JSON com `action` e `filters`.
- **Banco SQLite bloqueado (database is locked)**:
  - Feche processos concorrentes. Evite múltiplas escritas simultâneas. Tente novamente.
- **ImportError ao rodar com `-m`**:
  - Execute a partir da raiz do repositório, com o venv ativo.
- **Versão do Python incompatível**:
  - Use Python 3.11 (recomendado) ou 3.10+. Confirme com `python3 --version`.

## Arquitetura e boas práticas
- SQLAlchemy 2.0 com `DeclarativeBase`, relacionamentos e índices úteis.
- Servidor multi‑thread para múltiplos clientes.
- Logging estruturado (INFO/DEBUG/ERROR) em todas as camadas.
- Type hints e docstrings para legibilidade e manutenção.
- Variáveis de ambiente via `python-dotenv`.

## Licença
MIT. Consulte o arquivo de licença da distribuição, se aplicável.
