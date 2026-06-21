# =====================================================================
#  Makefile — MercadoKwanza | BDD Distribuídas | Lab #02 | Grupo 6
# ---------------------------------------------------------------------
#  Atalhos para levantar o cluster, correr cada fase da Parte 1 e a Parte 2
#  (Problema 3, Cenário B — migração para MongoDB).
#  Em Windows, correr a partir do Git Bash (ou WSL) com `make` instalado.
#  Para escolher o interpretador Python:  make transacao PYTHON=python3
# =====================================================================
# Forçar bash nas receitas (em Windows, correr a partir do Git Bash). Em Linux
# /bin/bash existe sempre; isto evita que o make resolva SHELL para cmd.exe.
SHELL := /bin/bash

PYTHON ?= python
ROOT_PW := kwanza2024
NODES   := no-luanda no-benguela no-huambo mongo-kwanza
# Prefixo para o cliente mysql como root no nó Luanda. MYSQL_PWD evita o aviso
# "password on command line" sem esconder erros reais (não usa 2>/dev/null).
MYSQL_L := docker exec -i -e MYSQL_PWD=$(ROOT_PW) no-luanda mysql -uroot

.PHONY: help up wait ps logs seed-check repl repl-status frag transacao \
        migracao-clientes transferencia migracao down reset

help:
	@echo "Alvos disponíveis:"
	@echo "  make up            - levanta os 4 contentores (compose up -d)"
	@echo "  make wait          - aguarda que os 4 contentores fiquem 'healthy'"
	@echo "  make ps            - estado dos contentores"
	@echo "  make logs          - logs (segue) dos contentores"
	@echo "  make seed-check    - contagens das tabelas no nó Luanda (Fase 1)"
	@echo "  make frag          - aplica scripts/fragmentacao.sql (Fase 2)"
	@echo "  make repl          - configura a replicação (Fase 3)"
	@echo "  make repl-status   - SHOW SLAVE STATUS resumido dos 2 slaves"
	@echo "  make transacao     - corre a transação distribuída (Fase 4)"
	@echo "  make migracao-clientes - migra CLIENTE+VENDA p/ MongoDB e compara (Parte 2, P3-B)"
	@echo "  make down          - pára os contentores (mantém os dados)"
	@echo "  make reset         - pára e APAGA os volumes (re-semear do zero)"

# ── Fase 1 ───────────────────────────────────────────────────────────
up:
	docker compose up -d

wait:
	@echo "A aguardar que os contentores fiquem 'healthy' (pode demorar no 1º arranque)..."
	@for i in $$(seq 1 90); do \
		ok=1; \
		for c in $(NODES); do \
			s=$$(docker inspect --format '{{.State.Health.Status}}' $$c 2>/dev/null || echo missing); \
			if [ "$$s" != "healthy" ]; then ok=0; fi; \
		done; \
		if [ $$ok -eq 1 ]; then echo ""; echo "Todos os contentores estão healthy."; exit 0; fi; \
		sleep 5; printf "."; \
	done; \
	echo ""; echo "TIMEOUT à espera de 'healthy'. Ver 'make ps' / 'make logs'."; exit 1

ps:
	docker compose ps

logs:
	docker compose logs -f --tail=50

seed-check:
	@echo "== Contagens no nó Luanda (esperado: VENDA 30000 | ITEM_VENDA 89932 | CLIENTE 5000 | PRODUTO 200) =="
	@$(MYSQL_L) mercadokwanza -e "\
		SELECT 'PROVINCIA' AS tabela, COUNT(*) AS total FROM PROVINCIA \
		UNION ALL SELECT 'LOJA',       COUNT(*) FROM LOJA \
		UNION ALL SELECT 'PRODUTO',    COUNT(*) FROM PRODUTO \
		UNION ALL SELECT 'STOCK',      COUNT(*) FROM STOCK \
		UNION ALL SELECT 'CLIENTE',    COUNT(*) FROM CLIENTE \
		UNION ALL SELECT 'VENDA',      COUNT(*) FROM VENDA \
		UNION ALL SELECT 'ITEM_VENDA', COUNT(*) FROM ITEM_VENDA;"

# ── Fase 2 ───────────────────────────────────────────────────────────
frag:
	@$(MYSQL_L) mercadokwanza < scripts/fragmentacao.sql

# ── Fase 3 ───────────────────────────────────────────────────────────
repl:
	bash scripts/setup_replicacao.sh

repl-status:
	@for c in no-benguela no-huambo; do \
		echo "=== SHOW SLAVE STATUS — $$c ==="; \
		docker exec -i -e MYSQL_PWD=$(ROOT_PW) $$c mysql -uroot -e "SHOW SLAVE STATUS\G" \
		  | grep -E 'Slave_IO_Running:|Slave_SQL_Running:|Seconds_Behind_Master:|Last_IO_Error:|Last_SQL_Error:'; \
	done

# ── Fase 4 ───────────────────────────────────────────────────────────
transacao:
	$(PYTHON) scripts/transacao.py

# ── Parte 2 — Problema 3, Cenário B (cenário do Grupo 6) ─────────────
migracao-clientes:
	$(PYTHON) scripts/migracao_clientes.py

# ── Parte 2 — esboços (cenários de outros grupos) ────────────────────
transferencia:
	$(PYTHON) scripts/transferencia.py

migracao:
	$(PYTHON) scripts/migracao.py

# ── Ciclo de vida ────────────────────────────────────────────────────
down:
	docker compose down

reset:
	docker compose down -v
