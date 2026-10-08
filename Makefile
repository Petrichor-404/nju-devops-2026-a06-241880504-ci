# A06 一键命令（E4 骨架）。
# 每次运行在 work/<UTC 时间>/ 下生成证据，不覆盖旧记录。
#
#   make doctor       服务器与 Git 身份自检                 -> work/<时间>/env.json
#   make build        构建服务镜像                          -> build.log, image.json, toolchain.lock
#   make test         容器内运行单元测试                     -> test.log
#   make smoke        容器内运行 EChecker 冒烟测试           -> smoke.json
#   make scan         工作区 / Git 历史 / 镜像的密钥检查     -> secret-scan.txt
#   make all          依次执行上面五步
#   make lock         重新生成 requirements-dev.lock（需要网络）
#   make verify-lock  用 --require-hashes 安装锁文件，验证锁文件可用
#
# 本机没有 Docker 引擎时，容器相关的目标会明确失败并写出原因，
# 替代路径见 docs/e4/ENVIRONMENT.md：make test-local / make smoke-local / make scan。

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.NOTPARALLEL:
STUDENT_ID ?= local
SERVICE    ?= echecker
IMAGE      ?= e4-$(SERVICE):$(STUDENT_ID)
WORK       ?= work/$(shell date -u +%Y%m%dT%H%M%S%NZ)
# Freeze the directory once and propagate it to recursive make invocations.
WORK       := $(WORK)
export WORK STUDENT_ID
COMPOSE    ?= docker compose
VENV       ?= work/venv
PYTHON     ?= python3
DOCKER     := $(shell command -v docker 2>/dev/null)

.PHONY: help doctor build test smoke scan all lock venv verify-lock test-local smoke-local docker-guard clean

help:
	@sed -n '2,12p' Makefile

doctor:
	@mkdir -p $(WORK)
	python3 scripts/doctor.py --output $(WORK)/env.json
	@echo "env.json -> $(WORK)/env.json"

build:
	@mkdir -p $(WORK)
	$(MAKE) --no-print-directory docker-guard TARGET=build LOG=$(WORK)/build.log
	$(COMPOSE) config --format json > $(WORK)/compose.json
	timeout 600 $(COMPOSE) build $(SERVICE) 2>&1 | tee -a $(WORK)/build.log
	docker image inspect $(IMAGE) --format '{{json .}}' > $(WORK)/image.json
	docker run --rm --entrypoint cat $(IMAGE) /opt/toolchain.lock > $(WORK)/toolchain.lock
	python3 scripts/image_summary.py --image-json $(WORK)/image.json 2>&1 | tee -a $(WORK)/build.log

test:
	@mkdir -p $(WORK)
	$(MAKE) --no-print-directory docker-guard TARGET=test LOG=$(WORK)/test.log
	python3 scripts/run_container.py --compose "$(COMPOSE)" --service $(SERVICE) --log $(WORK)/test.log --command python -m pytest -q tests

smoke:
	@mkdir -p $(WORK)
	$(MAKE) --no-print-directory docker-guard TARGET=smoke LOG=$(WORK)/smoke.json
	@if [ "$(SERVICE)" = "buildchecker" ]; then \
	  python3 scripts/run_container.py --compose "$(COMPOSE)" --service $(SERVICE) --log $(WORK)/smoke.log \
	    --artifact /tmp/buildchecker-smoke --artifact-output $(WORK)/buildchecker-smoke \
	    --command python -m buildchecker.cli smoke --output /tmp/buildchecker-smoke --timeout 60; \
	  cp $(WORK)/buildchecker-smoke/smoke.json $(WORK)/smoke.json; \
	else \
	  python3 scripts/run_container.py --compose "$(COMPOSE)" --service $(SERVICE) --log $(WORK)/smoke.log --result-output $(WORK)/smoke.json \
	    --command python -m echecker.smoke --json; \
	fi

scan:
	@mkdir -p $(WORK)
	python3 scripts/secret_scan.py --image $(IMAGE) --output $(WORK)/secret-scan.txt
	@cat $(WORK)/secret-scan.txt

all: doctor build test smoke scan
	@echo "evidence: $(WORK)"

lock:
	@rm -rf $(WORK)/lock-wheels
	@mkdir -p $(WORK)/lock-wheels
	python3 -m pip download --quiet --dest $(WORK)/lock-wheels -r requirements-dev.in
	python3 scripts/lock_dependencies.py --wheels $(WORK)/lock-wheels --output requirements-dev.lock

venv:
	@mkdir -p $(WORK)
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install --quiet --disable-pip-version-check --upgrade pip
	$(VENV)/bin/python -m pip install --disable-pip-version-check --require-hashes -r requirements-dev.lock 2>&1 | tee $(WORK)/lock-install.log
	@echo "installed from requirements-dev.lock with --require-hashes" | tee $(WORK)/lock-verification.txt

verify-lock: venv


test-local:
	@mkdir -p $(WORK)
	cd services/$(SERVICE) && $(PYTHON) -m pytest -q tests 2>&1 | tee ../../$(WORK)/test-local.log

smoke-local:
	@mkdir -p $(WORK)
	@if [ "$(SERVICE)" = "buildchecker" ]; then \
	  cd services/buildchecker; \
	  $(PYTHON) -m buildchecker.cli smoke --output ../../$(WORK)/buildchecker-smoke-local --timeout 60 \
	    2>&1 | tee ../../$(WORK)/smoke-local.json; \
	else \
	  cd services/echecker; $(PYTHON) -m echecker.smoke --json 2>&1 | tee ../../$(WORK)/smoke-local.json; \
	fi

docker-guard:
	@if [ -z "$(DOCKER)" ]; then \
	  echo "FAIL docker is not available on this host, so $(TARGET) cannot run here." | tee -a $(LOG); \
	  echo "See docs/e4/ENVIRONMENT.md; run this target on the group server." | tee -a $(LOG); \
	  exit 1; \
	fi

clean:
	rm -rf work
	@echo "removed work/ (local evidence only; evidence/ is kept)"
