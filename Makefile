# ─────────────────────────────────────────────
#  No-RespondAI — Makefile
# ─────────────────────────────────────────────

SHELL  := /bin/bash
PYTHON := python3.12
VENV   := backend/.venv
PIP    := $(VENV)/bin/pip
UV     := $(VENV)/bin/uvicorn
PORT   := 8010

# GCP / Docker
REGION     ?= us-central1
PROJECT_ID ?= $(GCP_PROJECT_ID)
IMAGE      := $(REGION)-docker.pkg.dev/$(PROJECT_ID)/no-respondai/backend:latest

# ─── Helpers ──────────────────────────────────

.PHONY: help
help: ## Mostrar esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ─── Setup ────────────────────────────────────

.PHONY: venv
venv: ## Crear virtualenv + instalar dependencias
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e "backend/.[dev]"

.PHONY: env
env: ## Copiar .env.example → .env (si no existe)
	@test -f backend/.env || cp backend/.env.example backend/.env
	@echo "✔ backend/.env listo"

.PHONY: setup
setup: venv env ## Setup completo (venv + .env)
	@echo "✔ Setup completo. Editá backend/.env con tus credenciales."

# ─── Dev ──────────────────────────────────────

.PHONY: dev
dev: ## Levantar backend con hot-reload
	cd ./backend && source .venv/bin/activate && uvicorn app.main:app --reload --port $(PORT)

.PHONY: emulator
emulator: ## Levantar Firestore emulator
	firebase emulators:start --only firestore

.PHONY: ngrok
ngrok: ## Exponer puerto local con ngrok
	ngrok http $(PORT)

# ─── Quality ──────────────────────────────────

.PHONY: lint
lint: ## Correr linter (ruff check)
	cd backend && ../$(VENV)/bin/ruff check .

.PHONY: format
format: ## Formatear código (ruff format)
	cd backend && ../$(VENV)/bin/ruff format .

.PHONY: test
test: ## Correr tests con pytest
	cd backend && ../$(VENV)/bin/pytest -v

.PHONY: test-cov
test-cov: ## Tests con reporte de cobertura
	cd backend && ../$(VENV)/bin/pytest --cov=app --cov-report=term-missing

# ─── Docker ───────────────────────────────────

.PHONY: docker-build
docker-build: ## Build imagen Docker local
	docker build -t no-respondai-backend backend/

.PHONY: docker-run
docker-run: ## Correr contenedor local
	docker run --rm -p $(PORT):8080 --env-file backend/.env no-respondai-backend

# ─── Deploy ───────────────────────────────────

.PHONY: deploy-build
deploy-build: ## Build y push imagen a Artifact Registry (GCP)
	gcloud builds submit backend/ --tag $(IMAGE)

.PHONY: deploy-infra
deploy-infra: ## Aplicar infraestructura con Terraform
	cd infra && terraform apply

.PHONY: deploy
deploy: deploy-build deploy-infra ## Deploy completo (build + infra)

# ─── Clean ────────────────────────────────────

.PHONY: clean
clean: ## Limpiar archivos temporales
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✔ Limpio"
