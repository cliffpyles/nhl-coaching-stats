# NHL Coaching Stats Platform - Universal command interface
# Requires: make, uv (optional but recommended), docker, terraform

.PHONY: setup lint format test test-api test-pipeline test-unit test-integration coverage \
	run-api run-pipeline deploy destroy help

SHELL := /bin/bash
ROOT := $(CURDIR)
API_DIR := $(ROOT)/api
PIPELINE_DIR := $(ROOT)/pipeline
INFRA_DIR := $(ROOT)/infra

# Load .env if present
ifneq (,$(wildcard .env))
	include .env
	export
endif

# -----------------------------------------------------------------------------
# Setup
# -----------------------------------------------------------------------------
setup:
	cd $(API_DIR) && uv sync
	cd $(PIPELINE_DIR) && uv sync
	@echo "Run 'uv sync' in api/ and pipeline/ for dev; pre-commit install for hooks."

# -----------------------------------------------------------------------------
# Code quality
# -----------------------------------------------------------------------------
lint:
	cd $(API_DIR) && uv run ruff check src tests && uv run mypy src
	cd $(PIPELINE_DIR) && uv run ruff check src tests && uv run mypy src

format:
	cd $(API_DIR) && uv run ruff format src tests && uv run ruff check --fix src tests
	cd $(PIPELINE_DIR) && uv run ruff format src tests && uv run ruff check --fix src tests

# -----------------------------------------------------------------------------
# Testing
# -----------------------------------------------------------------------------
test: test-api test-pipeline

test-api:
	cd $(API_DIR) && uv run pytest tests/ -v

test-pipeline:
	cd $(PIPELINE_DIR) && uv run pytest tests/ -v

test-unit:
	cd $(API_DIR) && uv run pytest tests/ -m unit -v
	cd $(PIPELINE_DIR) && uv run pytest tests/ -m unit -v

test-integration:
	cd $(API_DIR) && uv run pytest tests/ -m integration -v
	cd $(PIPELINE_DIR) && uv run pytest tests/ -m integration -v

coverage:
	cd $(API_DIR) && uv run pytest tests/ --cov=src/nhl_coaching_api --cov-report=term-missing
	cd $(PIPELINE_DIR) && uv run pytest tests/ --cov=src/nhl_coaching_pipeline --cov-report=term-missing

# -----------------------------------------------------------------------------
# Local run
# -----------------------------------------------------------------------------
run-api:
	cd $(API_DIR) && uv run uvicorn nhl_coaching_api.main:app --reload --port $${API_PORT:-8080}

run-pipeline:
	cd $(PIPELINE_DIR) && uv run python -m nhl_coaching_pipeline.main

# -----------------------------------------------------------------------------
# Deploy (single command: build, push, terraform apply)
# -----------------------------------------------------------------------------
IMAGE_TAG ?= latest
API_IMAGE ?= $(GCP_REGION)-docker.pkg.dev/$(GCP_PROJECT_ID)/nhl-coaching/api:$(IMAGE_TAG)
PIPELINE_IMAGE ?= $(GCP_REGION)-docker.pkg.dev/$(GCP_PROJECT_ID)/nhl-coaching/pipeline:$(IMAGE_TAG)

deploy:
	@test -n "$(GCP_PROJECT_ID)" || (echo "Set GCP_PROJECT_ID (e.g. in .env)" && exit 1)
	$(MAKE) docker-build
	$(MAKE) docker-push
	cd $(INFRA_DIR) && terraform init -upgrade && terraform apply \
		-var-file=environments/dev.tfvars \
		-var="api_image=$(API_IMAGE)" \
		-var="pipeline_image=$(PIPELINE_IMAGE)" \
		-auto-approve

docker-build:
	docker build -t $(API_IMAGE) $(API_DIR)
	docker build -t $(PIPELINE_IMAGE) $(PIPELINE_DIR)

docker-push:
	docker push $(API_IMAGE)
	docker push $(PIPELINE_IMAGE)

# -----------------------------------------------------------------------------
# Infrastructure
# -----------------------------------------------------------------------------
destroy:
	cd $(INFRA_DIR) && terraform destroy -var-file=environments/dev.tfvars -auto-approve

# -----------------------------------------------------------------------------
# Help
# -----------------------------------------------------------------------------
help:
	@echo "NHL Coaching Stats Platform"
	@echo ""
	@echo "  setup           Install dependencies (api + pipeline)"
	@echo "  lint            Lint and type-check both services"
	@echo "  format          Format code with Ruff"
	@echo "  test            Run all tests"
	@echo "  test-api        Run API tests only"
	@echo "  test-pipeline   Run pipeline tests only"
	@echo "  test-unit       Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  coverage        Run tests with coverage report"
	@echo "  run-api         Start API locally (uvicorn)"
	@echo "  run-pipeline    Run pipeline locally"
	@echo "  deploy          Build images, push, terraform apply (set GCP_PROJECT_ID)"
	@echo "  destroy         Terraform destroy"
