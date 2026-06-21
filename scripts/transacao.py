#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
#  Fase 4 — Transação Distribuída com Two-Phase Commit (2PC) simplificado
#  Base de Dados II | ISPTEC | Lab #02 | Grupo 6
# ---------------------------------------------------------------------
#  Cenário (venda interfilial):
#    Um cliente de LUANDA compra um produto cujo stock está numa loja de
#    BENGUELA. O stock é decrementado em Benguela (3307) e a venda é
#    registada em Luanda (3306). Ou tudo é confirmado (COMMIT nos dois
#    nós), ou nada é aplicado (ROLLBACK nos dois nós).
#
#  Correcção face ao guião do PDF (pág. 18):
#    No PDF, o INSERT em ITEM_VENDA estava PARTIDO em duas strings
#    separadas passadas ao cursor.execute(), o que rebenta com TypeError
#    (o cursor interpretaria a 2.ª string como parâmetros). Aqui está
#    corrigido: UMA única string SQL + o tuplo de parâmetros como 2.º
#    argumento.  (ver helper _inserir_item_venda)
#
#  Variável de ambiente FALHA_SIMULADA:
#    FALHA_SIMULADA=1  -> lança uma excepção DEPOIS do UPDATE em Benguela
#                         e ANTES do INSERT em Luanda, para demonstrar o
#                         ROLLBACK total (o stock volta ao valor original).
#    Por omissão (não definida) a execução é de SUCESSO.
#
#  Execução:
#    python scripts/transacao.py                 # sucesso
#    FALHA_SIMULADA=1 python scripts/transacao.py # demonstra ROLLBACK
#  (no PowerShell:  $env:FALHA_SIMULADA=1; python scripts\transacao.py)
# =====================================================================
import os
import sys
import datetime
import mysql.connector

# Garante saída em UTF-8 mesmo em consolas Windows (cp1252), para que os
# acentos não saiam corrompidos. (Os símbolos do output são ASCII, por isso
# o script nunca rebenta por encoding, mesmo que esta linha falhe.)
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── Parâmetros lidos de variáveis de ambiente (com defaults do compose) ──
HOST          = os.getenv("MYSQL_HOST", "127.0.0.1")
USER          = os.getenv("MYSQL_USER", "root")
PASSWORD      = os.getenv("MYSQL_PASSWORD", "kwanza2024")
PORT_LUANDA   = int(os.getenv("MYSQL_PORT_LUANDA", "3306"))
PORT_BENGUELA = int(os.getenv("MYSQL_PORT_BENGUELA", "3307"))

# ── Parâmetros do cenário (defaults validados contra o dataset P1) ──
#    Stock determinístico de (produto=5, loja=6 Benguela) = 163 (>= 10).
PRODUTO_ID    = int(os.getenv("PRODUTO_ID", "5"))
LOJA_BENGUELA = int(os.getenv("LOJA_BENGUELA", "6"))   # loja com provincia_id = 2
LOJA_LUANDA   = int(os.getenv("LOJA_LUANDA", "1"))     # loja com provincia_id = 1
CLIENTE_ID    = int(os.getenv("CLIENTE_ID", "42"))
QUANTIDADE    = int(os.getenv("QUANTIDADE", "10"))
PRECO_UNIT    = float(os.getenv("PRECO_UNIT", "1500"))  # preço fictício (como no PDF)

FALHA_SIMULADA = os.getenv("FALHA_SIMULADA", "0") not in ("0", "", "false", "False")


# ── Helpers ─────────────────────────────────────────────────────────
def conectar(porta):
    """Liga a um nó MySQL com autocommit DESACTIVADO (controlo manual)."""
    return mysql.connector.connect(
        host=HOST, port=porta,
        user=USER, password=PASSWORD,
        database="mercadokwanza",
        autocommit=False,            # IMPORTANTE: controlamos COMMIT/ROLLBACK
    )


def log(no, operacao, resultado):
    """Log com timestamp (Fase 4.3, passo 37 do PDF)."""
    ts = datetime.datetime.now().strftime("%H:%M:%S.%f")[:12]
    print(f"[{ts}] [{no:10}] {operacao:35} -> {resultado}")


def stock_benguela(cur):
    cur.execute(
        "SELECT quantidade FROM STOCK WHERE produto_id=%s AND loja_id=%s",
        (PRODUTO_ID, LOJA_BENGUELA),
    )
    r = cur.fetchone()
    return r[0] if r else None


def n_vendas_luanda(cur):
    cur.execute("SELECT COUNT(*) FROM VENDA WHERE loja_id=%s", (LOJA_LUANDA,))
    return cur.fetchone()[0]


def _inserir_item_venda(cur, venda_id):
    """INSERT corrigido: UMA string + tuplo de parâmetros (sem o bug do PDF)."""
    cur.execute(
        "INSERT INTO ITEM_VENDA (venda_id, produto_id, qtd, preco_unit, desconto) "
        "VALUES (%s, %s, %s, %s, %s)",
        (venda_id, PRODUTO_ID, QUANTIDADE, PRECO_UNIT, 0.0),
    )


# ── Transação distribuída ───────────────────────────────────────────
def main():
    print("=" * 63)
    print(" FASE 4 — Transação distribuída (2PC simplificado)")
    print(f" Cenário: vender {QUANTIDADE}x produto {PRODUTO_ID} "
          f"(stock em Benguela loja {LOJA_BENGUELA}) p/ cliente {CLIENTE_ID} de Luanda")
    print(f" FALHA_SIMULADA = {'LIGADA (vai fazer ROLLBACK)' if FALHA_SIMULADA else 'desligada (sucesso)'}")
    print("=" * 63)

    no_luanda = no_benguela = cur_l = cur_b = None
    try:
        # Ligações DENTRO do try -> no finally fechamos apenas o que abriu
        # (sem fugas de ligação se uma das ligações falhar a meio).
        no_luanda = conectar(PORT_LUANDA)
        no_benguela = conectar(PORT_BENGUELA)
        cur_l = no_luanda.cursor()
        cur_b = no_benguela.cursor()

        # Estado ANTES (para os carimbos do relatório)
        stk_antes = stock_benguela(cur_b)
        vendas_antes = n_vendas_luanda(cur_l)
        log("Benguela", "Stock ANTES da transação", f"{stk_antes}")
        log("Luanda",   "Nº vendas ANTES",          f"{vendas_antes}")

        try:
            # ── FASE 1: verificar e decrementar stock em Benguela (com bloqueio) ──
            cur_b.execute(
                "SELECT quantidade FROM STOCK WHERE produto_id=%s AND loja_id=%s FOR UPDATE",
                (PRODUTO_ID, LOJA_BENGUELA),
            )
            resultado = cur_b.fetchone()
            if resultado is None or resultado[0] < QUANTIDADE:
                disp = resultado[0] if resultado else 0
                raise Exception(f"Stock insuficiente em Benguela: disponível={disp}, pedido={QUANTIDADE}")

            cur_b.execute(
                "UPDATE STOCK SET quantidade=quantidade-%s WHERE produto_id=%s AND loja_id=%s",
                (QUANTIDADE, PRODUTO_ID, LOJA_BENGUELA),
            )
            log("Benguela", "UPDATE STOCK (-%d)" % QUANTIDADE, "OK")

            # ── Ponto de falha artificial (entre o UPDATE de Benguela e o INSERT de Luanda) ──
            if FALHA_SIMULADA:
                raise Exception("Falha simulada antes do INSERT em Luanda (FALHA_SIMULADA=1)")

            # ── FASE 2: registar a venda em Luanda ──
            cur_l.execute(
                "INSERT INTO VENDA (loja_id, cliente_id, data_venda, total) VALUES (%s, %s, NOW(), %s)",
                (LOJA_LUANDA, CLIENTE_ID, QUANTIDADE * PRECO_UNIT),
            )
            venda_id = cur_l.lastrowid
            log("Luanda", "INSERT VENDA", f"OK (id={venda_id})")

            _inserir_item_venda(cur_l, venda_id)
            log("Luanda", "INSERT ITEM_VENDA", "OK")

            # ── COMMIT nos dois nós (2PC simplificado) ──
            no_benguela.commit()
            log("Benguela", "COMMIT", "OK")
            no_luanda.commit()
            log("Luanda", "COMMIT", "OK")
            print("\n[OK] Transação concluída com SUCESSO em ambos os nós.")

        except Exception as e:
            # ── ROLLBACK nos dois nós ──
            no_benguela.rollback()
            log("Benguela", "ROLLBACK", "executado")
            no_luanda.rollback()
            log("Luanda", "ROLLBACK", "executado")
            print(f"\n[X] ROLLBACK efectuado em ambos os nós. Motivo: {e}")

        # ── Estado APÓS ── encerra qualquer leitura pendente e re-lê o valor
        # já confirmado (numa transação nova), para os carimbos.
        no_benguela.commit(); no_luanda.commit()
        stk_apos = stock_benguela(cur_b)
        vendas_apos = n_vendas_luanda(cur_l)
        print("-" * 63)
        log("Benguela", "Stock APÓS",     f"{stk_apos}  (antes={stk_antes})")
        log("Luanda",   "Nº vendas APÓS",  f"{vendas_apos}  (antes={vendas_antes})")

    finally:
        # Fecha sempre o que tiver sido aberto, sem deixar a limpeza rebentar.
        for c in (cur_l, cur_b):
            try:
                if c is not None:
                    c.close()
            except Exception:
                pass
        for con in (no_luanda, no_benguela):
            try:
                if con is not None:
                    con.close()
            except Exception:
                pass


if __name__ == "__main__":
    try:
        main()
    except mysql.connector.Error as err:
        print(f"ERRO de ligação/MySQL: {err}", file=sys.stderr)
        sys.exit(1)
