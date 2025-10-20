# Makefile para o sistema de automóveis
.PHONY: help build up down populate test clean agent dev full

help: ## Mostra esta ajuda
	@echo "Comandos disponíveis:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

build: ## Constrói as imagens Docker
	docker compose build --no-cache

up: ## Inicia o servidor MCP
	docker compose up -d mcp-server

down: ## Para todos os serviços
	docker compose down

populate: ## Popula o banco de dados
	@echo "🧹 Limpando banco de dados existente..."
	@sudo rm -f data/database.db || true
	@echo "🚀 Executando população do banco..."
	docker compose --profile populate run --rm populate

test: ## Executa os testes
	docker compose --profile test run --rm tests

clean: ## Remove containers, volumes e imagens
	docker compose down -v --rmi all
	docker system prune -f

agent: ## Inicia o agente virtual interativo
	docker compose --profile dev run --rm -it agent

dev: populate up ## Setup completo para desenvolvimento (popula + inicia servidor)

full: build populate up ## Build completo + população + servidor