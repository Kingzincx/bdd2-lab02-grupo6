#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
#  Parte 2 — Problema 3, Cenário B — Migração CLIENTE+VENDA -> MongoDB
#  Base de Dados II | ISPTEC | Lab #02 | Grupo 6
# ---------------------------------------------------------------------
#  Migra os CLIENTES do MySQL (nó Luanda) para o MongoDB como documentos
#  EMBUTIDOS — cada cliente leva a sua lista de vendas dentro do próprio
#  documento (guião pág. 30-31):
#
#    { id: 42, nome: 'Ana Domingos', nif: '...', provincia_id: 1,
#      telefone: '...', activo: 1,
#      vendas: [ { id: 101, loja_id: 3, data_venda: '2024-03-15', total: 4500.0 },
#                { id: 205, loja_id: 1, data_venda: '2024-06-20', total: 2800.0 } ] }
#
#  Depois compara o tempo da consulta analítica "top 10 clientes por nº de
#  compras" entre o MongoDB (agregação com $size) e o MySQL (LEFT JOIN +
#  COUNT + GROUP BY) e confirma que os dois sistemas dão o MESMO resultado.
#
#  Execução:
#    python scripts/migracao_clientes.py
#  (nesta máquina, com o override de porta do nó Luanda:
#     MYSQL_PORT=13306 python scripts/migracao_clientes.py)
# =====================================================================
import os
import sys
import time
from decimal import Decimal

import mysql.connector
import pymongo

# Saída UTF-8 mesmo em consolas Windows (cp1252).
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── Parâmetros de ligação (env com defaults do compose) ──────────────
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))   # nó Luanda (Master)
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PW   = os.getenv("MYSQL_PASSWORD", "kwanza2024")
MONGO_URI  = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
N_REPET    = int(os.getenv("N_REPETICOES", "5"))    # repetições da medição


def ms(segundos):
    return round(segundos * 1000.0, 2)


def bench(funcao, repeticoes=N_REPET):
    """Corre `funcao` uma vez (aquecimento) e depois `repeticoes` vezes,
    devolvendo (resultado, tempos_ms_lista, melhor_ms)."""
    funcao()                                  # aquecimento (cache quente, fair-play)
    tempos = []
    resultado = None
    for _ in range(repeticoes):
        t0 = time.perf_counter()
        resultado = funcao()
        tempos.append(ms(time.perf_counter() - t0))
    return resultado, tempos, min(tempos)


def main():
    print("=" * 67)
    print(" PARTE 2 — Problema 3, Cenário B — CLIENTE+VENDA -> MongoDB")
    print("=" * 67)

    mysql_conn = mysql.connector.connect(
        host=MYSQL_HOST, port=MYSQL_PORT, user=MYSQL_USER,
        password=MYSQL_PW, database="mercadokwanza",
    )
    mongo_client = pymongo.MongoClient(MONGO_URI)
    db = mongo_client["mercadokwanza"]
    col = db["clientes"]

    try:
        # ── 1. MIGRAÇÃO ────────────────────────────────────────────────
        col.drop()  # limpar colecção antes de importar (idempotência)
        cur = mysql_conn.cursor(dictionary=True)

        t0 = time.perf_counter()
        # Buscar TODOS os clientes e TODAS as vendas (2 queries) e agrupar
        # em memória — muito mais rápido do que 1 query de vendas por cliente.
        cur.execute("SELECT id, nome, nif, provincia_id, telefone, activo FROM CLIENTE")
        clientes = cur.fetchall()
        cur.execute("SELECT id, cliente_id, loja_id, data_venda, total FROM VENDA")
        vendas = cur.fetchall()

        vendas_por_cliente = {}
        for v in vendas:
            vendas_por_cliente.setdefault(v["cliente_id"], []).append({
                "id": v["id"],
                "loja_id": v["loja_id"],
                "data_venda": str(v["data_venda"]),            # datetime -> str
                "total": float(v["total"]) if isinstance(v["total"], Decimal) else v["total"],
            })

        docs = []
        for c in clientes:
            docs.append({
                "id": c["id"],
                "nome": c["nome"],
                "nif": c["nif"],
                "provincia_id": c["provincia_id"],
                "telefone": c["telefone"],
                "activo": c["activo"],
                "vendas": vendas_por_cliente.get(c["id"], []),   # lista (pode ser vazia)
            })

        col.insert_many(docs)
        t_migracao = ms(time.perf_counter() - t0)

        n_docs = col.count_documents({})
        total_vendas_embutidas = sum(len(d["vendas"]) for d in docs)
        print(f"\n[migração] {n_docs} clientes migrados, "
              f"{total_vendas_embutidas} vendas embutidas, em {t_migracao} ms.")

        # ── 2. Verificar a coerência do modelo de documento (passo 47) ──
        amostra = col.find_one({"vendas.0": {"$exists": True}}, {"_id": 0})
        if amostra:
            amostra_corte = dict(amostra)
            amostra_corte["vendas"] = amostra_corte["vendas"][:2]  # mostrar só 2 vendas
            print("\n[amostra de documento (2 vendas)]")
            print("  ", amostra_corte)

        # ── 3. Consulta "top 10 clientes por nº de compras" no MONGODB ──
        pipeline = [
            {"$project": {"_id": 0, "id": 1, "nome": 1,
                          "n_vendas": {"$size": {"$ifNull": ["$vendas", []]}}}},
            {"$sort": {"n_vendas": -1, "id": 1}},
            {"$limit": 10},
        ]
        top_mongo, tempos_mongo, melhor_mongo = bench(lambda: list(col.aggregate(pipeline)))

        # ── 4. Mesma consulta no MYSQL ──────────────────────────────────
        sql = ("SELECT SQL_NO_CACHE c.id, c.nome, COUNT(v.id) AS n_vendas "
               "FROM CLIENTE c LEFT JOIN VENDA v ON v.cliente_id = c.id "
               "GROUP BY c.id, c.nome ORDER BY n_vendas DESC, c.id ASC LIMIT 10")
        cur_t = mysql_conn.cursor()

        def query_mysql():
            cur_t.execute(sql)
            return cur_t.fetchall()

        top_mysql, tempos_mysql, melhor_mysql = bench(query_mysql)

        # ── 5. Apresentar resultados lado a lado ────────────────────────
        print("\n" + "-" * 67)
        print(" TOP 10 CLIENTES POR Nº DE COMPRAS")
        print("-" * 67)
        print(f"{'#':>2}  {'id':>5}  {'n_vendas':>8}  {'MongoDB nome':<24}  {'MySQL nome':<24}")
        for i in range(10):
            m = top_mongo[i]
            s = top_mysql[i]
            print(f"{i+1:>2}  {m['id']:>5}  {m['n_vendas']:>8}  {m['nome']:<24}  {s[1]:<24}")

        ids_mongo = [(d["id"], d["n_vendas"]) for d in top_mongo]
        ids_mysql = [(r[0], r[2]) for r in top_mysql]
        iguais = ids_mongo == ids_mysql
        print(f"\n  Resultados idênticos (MongoDB == MySQL)? {'SIM' if iguais else 'NÃO'}")
        cliente_top = f"id={top_mongo[0]['id']} ({top_mongo[0]['nome']}) com {top_mongo[0]['n_vendas']} compras"
        print(f"  Cliente com mais compras: {cliente_top}")

        # ── 6. Comparação de tempos ─────────────────────────────────────
        print("\n" + "-" * 67)
        print(" TEMPOS DA CONSULTA ANALÍTICA (ms) — melhor de %d execuções" % N_REPET)
        print("-" * 67)
        print(f"  MongoDB (agregação $size): melhor={melhor_mongo} ms  | corridas={tempos_mongo}")
        print(f"  MySQL   (JOIN+GROUP BY)  : melhor={melhor_mysql} ms  | corridas={tempos_mysql}")
        mais_rapido = "MongoDB" if melhor_mongo < melhor_mysql else "MySQL"
        if melhor_mongo and melhor_mysql:
            ratio = round(max(melhor_mongo, melhor_mysql) / max(min(melhor_mongo, melhor_mysql), 0.001), 1)
            print(f"  -> Mais rápido: {mais_rapido} (~{ratio}x)")
        print(f"  (migração inicial: {t_migracao} ms para {n_docs} documentos)")

    finally:
        try:
            mysql_conn.close()
        except Exception:
            pass
        try:
            mongo_client.close()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except (mysql.connector.Error, pymongo.errors.PyMongoError) as err:
        print(f"ERRO de ligação/BD: {err}", file=sys.stderr)
        sys.exit(1)
