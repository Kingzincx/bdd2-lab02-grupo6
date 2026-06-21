#!/usr/bin/env bash
# =====================================================================
#  Fase 3 — Replicação MySQL Master-Slave (baseada em POSIÇÃO do binlog)
#  Base de Dados II | ISPTEC | Lab #02 | Grupo 6
# ---------------------------------------------------------------------
#  Master:  no-luanda   (3306)
#  Slaves:  no-benguela (3307), no-huambo (3308)
#
#  Usa a sintaxe CLÁSSICA (CHANGE MASTER TO / START SLAVE / SHOW SLAVE
#  STATUS). Estes comandos estão obsoletos no MySQL 8.0 mas funcionam e
#  correspondem aos campos pedidos no relatório (Slave_IO_Running,
#  Seconds_Behind_Master, etc.).
#
#  Estratégia anti-erro de chave duplicada:
#    Os 3 nós já carregaram, no arranque, o MESMO dataset determinístico
#    (mercadokwanza_p1.sql). Por isso configuramos os slaves para
#    arrancar na POSIÇÃO ACTUAL do binlog do Master — só replicam as
#    escritas NOVAS, nunca os dados iniciais.
#
#  O script é IDEMPOTENTE: pode ser re-executado em segurança.
#  Executar:  bash scripts/setup_replicacao.sh   (ou: make repl)
# =====================================================================
set -euo pipefail
trap 'echo "[ERRO] o script abortou (linha ${LINENO}). Ver a mensagem do MySQL acima." >&2' ERR

MASTER="no-luanda"
SLAVES=("no-benguela" "no-huambo")
ROOT_PW="kwanza2024"
REPL_USER="repl"
REPL_PW="repl2024"

# Helper: corre SQL num contentor como root.
# Usa MYSQL_PWD (em vez de -p) para evitar o aviso "password on command line"
# e NÃO suprime o stderr — assim erros reais ficam visíveis (diagnóstico).
msql() {  # $1=container ; restante via -e/stdin
  local c="$1"; shift
  docker exec -i -e MYSQL_PWD="${ROOT_PW}" "$c" mysql -uroot --default-character-set=utf8mb4 "$@"
}

echo "==============================================================="
echo " FASE 3 — Configuração da Replicação MercadoKwanza"
echo "==============================================================="

# ---------------------------------------------------------------------
# 0. Esperar que os 3 nós MySQL respondam (robustez)
# ---------------------------------------------------------------------
for node in "$MASTER" "${SLAVES[@]}"; do
  printf "A aguardar que %s termine o init e aceite ligações TCP..." "$node"
  tries=0
  # -h 127.0.0.1 força a ligação ao servidor DEFINITIVO (o servidor temporário
  # do entrypoint usa --skip-networking, só socket). O SELECT numa tabela já
  # semeada garante que a carga inicial (30000 vendas) terminou — evita a
  # condição de corrida com o entrypoint do MySQL.
  until docker exec -i -e MYSQL_PWD="${ROOT_PW}" "$node" \
        mysql -uroot -h 127.0.0.1 -N -s -e "SELECT 1 FROM mercadokwanza.PRODUTO LIMIT 1;" >/dev/null 2>&1; do
    tries=$((tries+1))
    if [ "$tries" -gt 90 ]; then echo " TIMEOUT"; exit 1; fi
    sleep 2; printf "."
  done
  echo " OK"
done

# ---------------------------------------------------------------------
# 1. No MASTER (Luanda): criar utilizador de replicação
#    mysql_native_password evita o handshake de chave pública do
#    caching_sha2_password sem SSL no canal de replicação.
#    Criamos o utilizador ANTES de ler a posição do binlog, para que os
#    slaves arranquem já depois desta escrita.
# ---------------------------------------------------------------------
echo
echo ">> [Master/$MASTER] A criar utilizador de replicação '${REPL_USER}'..."
msql "$MASTER" -e "
  CREATE USER IF NOT EXISTS '${REPL_USER}'@'%' IDENTIFIED WITH mysql_native_password BY '${REPL_PW}';
  ALTER USER '${REPL_USER}'@'%' IDENTIFIED WITH mysql_native_password BY '${REPL_PW}';
  GRANT REPLICATION SLAVE ON *.* TO '${REPL_USER}'@'%';
  FLUSH PRIVILEGES;
"
echo "   utilizador de replicação pronto."

# ---------------------------------------------------------------------
# 2. Ler File + Position do binlog do MASTER (NÃO fixar no código)
# ---------------------------------------------------------------------
echo
echo ">> [Master/$MASTER] SHOW MASTER STATUS:"
MASTER_STATUS=$(msql "$MASTER" -N -s -e "SHOW MASTER STATUS;") \
  || { echo "ERRO: 'SHOW MASTER STATUS' falhou — o log-bin está activo no Master?"; exit 1; }
MASTER_LOG_FILE=$(echo "$MASTER_STATUS" | awk '{print $1}')
MASTER_LOG_POS=$(echo "$MASTER_STATUS"  | awk '{print $2}')
if [ -z "${MASTER_LOG_FILE}" ] || [ -z "${MASTER_LOG_POS}" ]; then
  echo "ERRO: não consegui ler File/Position do Master. O log-bin está activo?"
  exit 1
fi
echo "   File     = ${MASTER_LOG_FILE}"
echo "   Position = ${MASTER_LOG_POS}"

# ---------------------------------------------------------------------
# 3. Em cada SLAVE: parar, limpar, apontar ao Master e arrancar
# ---------------------------------------------------------------------
for slave in "${SLAVES[@]}"; do
  echo
  echo ">> [Slave/$slave] A (re)configurar replicação..."
  msql "$slave" -e "STOP SLAVE;" || true            # idempotência (1ª vez ainda não há slave)
  msql "$slave" -e "RESET SLAVE ALL;" || true
  msql "$slave" -e "
    CHANGE MASTER TO
      MASTER_HOST='${MASTER}',
      MASTER_USER='${REPL_USER}',
      MASTER_PASSWORD='${REPL_PW}',
      MASTER_LOG_FILE='${MASTER_LOG_FILE}',
      MASTER_LOG_POS=${MASTER_LOG_POS};
    START SLAVE;
  "
  echo "   START SLAVE enviado."
done

# Pequena pausa para os threads de IO/SQL arrancarem.
sleep 3

# ---------------------------------------------------------------------
# 4. Verificar SHOW SLAVE STATUS em cada slave
# ---------------------------------------------------------------------
ALL_OK=1
for slave in "${SLAVES[@]}"; do
  echo
  echo "==============================================================="
  echo " SHOW SLAVE STATUS\\G  —  ${slave}"
  echo "==============================================================="
  STATUS=$(msql "$slave" -e "SHOW SLAVE STATUS\\G")
  echo "$STATUS" | grep -E 'Slave_IO_Running:|Slave_SQL_Running:|Seconds_Behind_Master:|Last_IO_Error:|Last_SQL_Error:|Master_Host:|Master_Log_File:' || true

  IO=$(echo "$STATUS"  | awk -F': ' '/Slave_IO_Running:/  {gsub(/[ \r]/,"",$2); print $2; exit}')
  SQLT=$(echo "$STATUS"| awk -F': ' '/Slave_SQL_Running:/ {gsub(/[ \r]/,"",$2); print $2; exit}')
  if [ "$IO" = "Yes" ] && [ "$SQLT" = "Yes" ]; then
    echo "   --> ${slave}: REPLICAÇÃO ACTIVA (IO=Yes, SQL=Yes)"
  else
    echo "   --> ${slave}: PROBLEMA (IO=${IO:-?}, SQL=${SQLT:-?})"
    ALL_OK=0
  fi
done

# ---------------------------------------------------------------------
# 5. Teste de propagação — inserir os 3 produtos do PDF (Fase 3) no
#    Master e confirmar que aparecem nos dois slaves. (Idempotente:
#    só insere se ainda não existirem.)
# ---------------------------------------------------------------------
echo
echo "==============================================================="
echo " TESTE DE PROPAGAÇÃO — 3 produtos do PDF (Fase 3)"
echo "==============================================================="
echo ">> [Master/$MASTER] A inserir os 3 produtos de teste..."
msql "$MASTER" mercadokwanza -e "
  INSERT INTO PRODUTO (descricao, categoria, preco, activo)
  SELECT * FROM (
              SELECT 'Sabão Protex 200g'      AS d, 'Higiene'     AS c, 850  AS p, 1 AS a
    UNION ALL SELECT 'Arroz Precioso 5kg',         'Alimentação',      3500,    1
    UNION ALL SELECT 'Pilha AA Energizer x4',      'Electrónica',      1200,    1
  ) t
  WHERE NOT EXISTS (SELECT 1 FROM PRODUTO WHERE descricao = 'Sabão Protex 200g');
"
echo "   inseridos (ou já existentes)."

echo ">> A aguardar 3s pela propagação..."
sleep 3

for node in "$MASTER" "${SLAVES[@]}"; do
  N=$(msql "$node" mercadokwanza -N -s -e "
      SELECT COUNT(*) FROM PRODUTO
      WHERE descricao IN ('Sabão Protex 200g','Arroz Precioso 5kg','Pilha AA Energizer x4');")
  echo "   ${node}: ${N}/3 produtos de teste presentes"
done

echo
echo ">> Amostra (ORDER BY id DESC LIMIT 5) em cada slave:"
for slave in "${SLAVES[@]}"; do
  echo "   --- ${slave} ---"
  msql "$slave" mercadokwanza -e "SELECT id, descricao, categoria, preco FROM PRODUTO ORDER BY id DESC LIMIT 5;"
done

echo
if [ "$ALL_OK" -eq 1 ]; then
  echo "==============================================================="
  echo " REPLICAÇÃO CONFIGURADA COM SUCESSO."
  echo "==============================================================="
else
  echo "==============================================================="
  echo " ATENÇÃO: pelo menos um slave não está 100% OK. Ver acima."
  echo "==============================================================="
  exit 2
fi
