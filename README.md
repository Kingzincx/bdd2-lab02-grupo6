# MercadoKwanza — Lab #02: Exploração de Banco de Dados Distribuídos

**ISPTEC · Base de Dados II · 2025/2026 · Grupo 6**
Repositório GitHub: `https://github.com/Kingzincx/bd2-lab2-grupo-6`

Implementação completa da **Parte 1 (Fases 0 a 4)** do laboratório, de ponta a
ponta, com um cluster MySQL 8.0 (Master + 2 Slaves) e um nó MongoDB 7.0, tudo
orquestrado por Docker Compose, mais os scripts Python e SQL de cada fase.

> **Parte 2 — Problema 3, Cenário B (atribuído ao Grupo 6): IMPLEMENTADO.**
> Migração de **CLIENTE + VENDA** para o MongoDB como documentos embutidos e
> comparação de desempenho da consulta *"top 10 clientes por nº de compras"*
> entre MySQL e MongoDB. Ver [§8 — Parte 2](#8-parte-2--problema-3-cenário-b).
> Os ficheiros dos **outros** cenários (que pertencem a outros grupos) ficam
> como esboços.

---

## 1. Descrição do projecto

O **MercadoKwanza** simula uma empresa angolana de distribuição e retalho com
operações em três províncias — **Luanda**, **Benguela** e **Huambo**. Para
estudar conceitos de bases de dados distribuídas, montamos:

| Nó | Papel | Imagem | Porta (anfitrião) | Container |
|----|-------|--------|-------------------|-----------|
| **Luanda** | MySQL **Master** (escritas + binlog) | `mysql:8.0` | `3306` | `no-luanda` |
| **Benguela** | MySQL **Slave 1** (réplica de leitura) | `mysql:8.0` | `3307` | `no-benguela` |
| **Huambo** | MySQL **Slave 2** (réplica de leitura) | `mysql:8.0` | `3308` | `no-huambo` |
| **MongoDB** | NoSQL (migração — Parte 2) | `mongo:7.0` | `27017` | `mongo-kwanza` |

O dataset (`dados/mercadokwanza_p1.sql`) é **determinístico**: não usa `RAND()`
nem `NOW()` — todos os valores "aleatórios" derivam de um hash MD5 do índice da
linha com uma semente fixa (`det_rand()`). Resultado: **os mesmos dados, byte a
byte, em qualquer máquina e em qualquer execução** (mesmos `COUNT`, mesmos
`CHECKSUM TABLE`). Isto é a chave de toda a estratégia de replicação (ver §6).

Volumes esperados (confirmados nos testes):

```
PROVINCIA 3 | LOJA 15 | PRODUTO 200 | STOCK 3000
CLIENTE 5000 | VENDA 30000 | ITEM_VENDA 89932
```

---

## 2. Pré-requisitos

- **Docker Desktop** (testado com Docker `28.3.3` / Compose `v2.39`) com as
  imagens `mysql:8.0` e `mongo:7.0` (são descarregadas automaticamente no 1.º
  arranque, ~600 MB).
- **Python 3.10+** com as dependências em `requirements.txt`
  (`mysql-connector-python`, `pymongo`).
- **Git Bash** (Windows) ou um shell POSIX (Linux/macOS) para correr os `.sh`.
- *(Opcional)* **GNU Make** para usar os atalhos do `Makefile`. Se não tiver
  `make`, cada alvo tem o comando equivalente indicado em §4.

Instalar as dependências Python:

```bash
pip install -r requirements.txt
```

---

## 3. Estrutura do repositório

```
bdd2-lab02-grupo6/
├── README.md                     ← este ficheiro
├── docker-compose.yml            ← os 4 nós, volumes nomeados e healthchecks
├── Makefile                      ← atalhos (up, repl, frag, transacao, ...)
├── requirements.txt              ← dependências Python
├── .gitignore
├── dados/
│   ├── mercadokwanza_p1.sql      ← dataset determinístico da Parte 1 (semente MK-SEED-P1-2026)
│   └── mercadokwanza_p2.sql      ← cópia com semente MK-SEED-P2-2026 (dados frescos p/ Parte 2)
├── scripts/
│   ├── setup_replicacao.sh       ← Fase 3 — configura a replicação Master→Slaves
│   ├── fragmentacao.sql          ← Fase 2 — fragmentação horizontal (VENDA) e vertical (PRODUTO)
│   ├── transacao.py              ← Fase 4 — transação distribuída (2PC simplificado)
│   ├── migracao_clientes.py      ← Parte 2 (Problema 3-B) — IMPLEMENTADO (cenário do Grupo 6)
│   ├── transferencia.py          ← Parte 2 (Problema 2-B) — ESBOÇO (outro grupo)
│   ├── migracao.py               ← Parte 2 (Problema 3-A) — ESBOÇO (outro grupo)
│   ├── inserir_50_produtos.sql   ← Parte 2 (Problema 1-A) — ESBOÇO (outro grupo)
│   ├── inserir_100_clientes.sql  ← Parte 2 (Problema 1-B) — ESBOÇO (outro grupo)
│   └── medir_lag.sh              ← Parte 2 (Problema 1)   — ESBOÇO (outro grupo)
└── resultados/                   ← "carimbos": logs/outputs capturados nos testes
    ├── 01_docker_ps.txt
    ├── 02_seed_check_luanda.txt
    ├── 03_replicacao.txt
    ├── 04_falha_master.txt
    ├── 05_fragmentacao.txt
    ├── 06_transacao_sucesso.txt
    ├── 07_transacao_rollback.txt
    ├── 08_mongo_ping.txt
    └── 09_migracao_clientes.txt   ← Parte 2 (Problema 3-B)
```

---

## 4. Ordem exacta de execução (passo a passo)

> Em Windows, correr a partir do **Git Bash**. Cada passo mostra o **alvo do
> `make`** e, por baixo, o **comando equivalente** caso não tenha `make`.

### Passo 1 — Levantar o cluster (Fase 1)

```bash
make up          # docker compose up -d
make wait        # espera até os 4 contentores ficarem 'healthy' (1.º arranque ~1-3 min)
make ps          # docker compose ps   → confirmar 4 × Up (healthy)
```

### Passo 2 — Verificar a carga do dataset (Fase 1)

```bash
make seed-check
# docker exec -i -e MYSQL_PWD=kwanza2024 no-luanda mysql -uroot mercadokwanza -e "SELECT ... COUNT(*) ..."
```
Esperado: `VENDA 30000 | ITEM_VENDA 89932 | CLIENTE 5000 | PRODUTO 200`.

### Passo 3 — Fragmentação (Fase 2)

```bash
make frag
# docker exec -i -e MYSQL_PWD=kwanza2024 no-luanda mysql -uroot mercadokwanza < scripts/fragmentacao.sql
```
Cria as views `frag_venda_*` e os fragmentos verticais de `PRODUTO`, e imprime os
testes de **completude** (soma = 30000) e de **reconstituição**.

### Passo 4 — Replicação Master→Slaves (Fase 3)

```bash
make repl          # bash scripts/setup_replicacao.sh
make repl-status   # SHOW SLAVE STATUS resumido dos 2 slaves
```
Configura o utilizador `repl`, lê automaticamente `File`/`Position` do Master e
aponta os dois slaves para essa posição; confirma `Slave_IO_Running=Yes` /
`Slave_SQL_Running=Yes` e propaga os 3 produtos de teste do guião.

### Passo 5 — Transação distribuída (Fase 4)

```bash
make transacao
# python scripts/transacao.py                      → cenário de SUCESSO
FALHA_SIMULADA=1 python scripts/transacao.py        → demonstra o ROLLBACK total
```
*(No PowerShell: `$env:FALHA_SIMULADA=1; python scripts\transacao.py`)*

### Passo 6 — Migração para MongoDB (Parte 2 · Problema 3 · Cenário B)

```bash
make migracao-clientes
# python scripts/migracao_clientes.py
```
Migra CLIENTE+VENDA para o MongoDB (vendas embutidas) e compara o tempo do
*"top 10 clientes por nº de compras"* entre MongoDB e MySQL. Ver §8.

### Ciclo de vida

```bash
make down     # docker compose down        → pára os contentores, MANTÉM os dados (volumes)
make reset    # docker compose down -v      → APAGA os volumes (necessário para RE-SEMEAR)
```

> **Persistência (reflexão da Fase 1):** os dados ficam em **volumes nomeados**
> (`mysql_luanda_data`, etc.), por isso sobrevivem a `down`/`up` e a reinícios da
> máquina. Para recarregar o `.sql` do zero é **obrigatório** `make reset`
> (`down -v`), senão o `docker-entrypoint-initdb.d` não volta a correr.

---

## 5. Resultados (carimbos)

Todos os outputs abaixo foram **capturados em execução real** nesta máquina e
estão guardados em [`resultados/`](resultados/).

| Fase | Evidência | Resultado obtido |
|------|-----------|------------------|
| 1 — Cluster | [`01_docker_ps.txt`](resultados/01_docker_ps.txt) | 4 contentores `Up (healthy)` |
| 1 — Dados | [`02_seed_check_luanda.txt`](resultados/02_seed_check_luanda.txt) | `VENDA 30000 · ITEM_VENDA 89932 · CLIENTE 5000 · PRODUTO 200 · STOCK 3000 · LOJA 15 · PROVINCIA 3` |
| 2 — Fragmentação | [`05_fragmentacao.txt`](resultados/05_fragmentacao.txt) | Luanda **10014** + Benguela **10006** + Huambo **9980** = **30000** → `COMPLETUDE OK`; reconstituição de PRODUTO OK |
| 3 — Replicação | [`03_replicacao.txt`](resultados/03_replicacao.txt) | Ambos os slaves: `Slave_IO_Running=Yes`, `Slave_SQL_Running=Yes`, `Seconds_Behind_Master=0`; 3 produtos de teste propagados (3/3) |
| 3B — Falha do Master | [`04_falha_master.txt`](resultados/04_falha_master.txt) | Leitura no slave **funcionou** com o Master pausado; Master **inacessível**; após `unpause`, nova escrita propagou (1/1/1) e o slave re-sincronizou (lag 0) |
| 4 — Transação (sucesso) | [`06_transacao_sucesso.txt`](resultados/06_transacao_sucesso.txt) | Stock Benguela **163 → 153**; vendas Luanda **2003 → 2004**; `COMMIT` nos dois nós |
| 4 — Transação (rollback) | [`07_transacao_rollback.txt`](resultados/07_transacao_rollback.txt) | Falha simulada → `ROLLBACK` nos dois nós; stock **163 → 163** (inalterado nos 3 nós); vendas inalteradas |
| — MongoDB | [`08_mongo_ping.txt`](resultados/08_mongo_ping.txt) | `ping ok`, MongoDB `7.0.37` acessível |
| P2 — Migração (3-B) | [`09_migracao_clientes.txt`](resultados/09_migracao_clientes.txt) | 5000 clientes / 30000 vendas embutidas migrados; top-10 **idêntico** MySQL=MongoDB; MongoDB **~1.8× mais rápido** (23 ms vs 41 ms) |

### Mapa carimbos → registos do guião

- **FASE-1B:** 4 contentores Up; `COUNT(VENDA)=30000`; `COUNT(CLIENTE)=5000`; dados carregados automaticamente = **Sim**.
- **FASE-2:** frag Luanda 10014 / Benguela 10006 / Huambo 9980; soma = total = **Sim**; query de fragmentação vertical escrita = **Sim**.
- **FASE-3:** `Slave_IO_Running`/`Slave_SQL_Running` = **Yes** (Benguela e Huambo); `Seconds_Behind_Master` = **0**; 3 produtos aparecem nos dois slaves = **Sim/Sim**.
- **FASE-3B:** leitura no slave com Master pausado = **funcionou**; escrita no Master pausado = **falhou (inacessível)**; re-sincronização automática após restauro = **Sim**.
- **FASE-4B:** stock Benguela antes/depois (sucesso) = **163 / 153**; vendas antes/depois = **2003 / 2004**; com erro forçado → ROLLBACK = **Sim**; stock após ROLLBACK = **163 (igual ao inicial)**.

---

## 6. Decisões e desvios

1. **Montar o ficheiro único `mercadokwanza_p1.sql` nos 3 nós** (e não a pasta
   `dados/` inteira). Como o dataset é determinístico, os três nós carregam dados
   iniciais **byte-a-byte idênticos**. Por isso a replicação (Fase 3) arranca na
   **posição actual do binlog do Master** e só transporta as escritas **novas** —
   nunca há erro de chave duplicada. Montar a pasta inteira correria também o
   `p2.sql` e estragaria o estado inicial.

2. **Encoding dos acentos — `--skip-character-set-client-handshake`.** O
   `docker-entrypoint-initdb.d` carrega o `.sql` com `character_set_client=latin1`
   por omissão, o que faz **dupla codificação** dos acentos (ex.: `ç` ficava
   gravado como `Ã§`). Acrescentámos a flag de servidor
   `--skip-character-set-client-handshake` (que força `utf8mb4` em todas as
   ligações) aos três nós. **É uma flag de servidor, não uma alteração ao dataset**
   — o ficheiro `.sql` mantém-se intocado. Após a correcção, `HEX('Reforçado')`
   passou a conter `C3A7` (correcto) em vez de `C383C2A7`.

3. **Sintaxe clássica de replicação** (`CHANGE MASTER TO` / `START SLAVE` /
   `SHOW SLAVE STATUS`). Está **obsoleta** no MySQL 8.0 (substituída por
   `CHANGE REPLICATION SOURCE TO` / `START REPLICA` / `SHOW REPLICA STATUS`), mas
   funciona e corresponde exactamente aos campos do guião (`Slave_IO_Running`,
   `Seconds_Behind_Master`, …).

4. **Utilizador de replicação com `mysql_native_password`** (`repl`/`repl2024`).
   Evita o handshake de chave pública do `caching_sha2_password` sem SSL no canal
   de replicação. As ligações `root` a partir do Python usam `caching_sha2` sobre
   o TLS auto-assinado da imagem (modo `PREFERRED` do conector), pelo que também
   funcionam sem configuração extra.

5. **Correcção do bug do `transacao.py`.** No guião (pág. 18), o `INSERT` em
   `ITEM_VENDA` estava **partido em duas strings** passadas ao
   `cursor.execute()` — o cursor interpretaria a 2.ª string como parâmetros e
   rebentaria. Foi unido numa **única string SQL** com o tuplo de parâmetros como
   2.º argumento.

6. **Saída UTF-8 no `transacao.py`** (consolas Windows usam `cp1252`).
   Forçámos `sys.stdout.reconfigure(encoding="utf-8")` e usámos marcadores ASCII
   (`[OK]`/`[X]`) em vez de `✓`/`✗`, para os acentos e símbolos nunca rebentarem.

7. **`docker-compose.yml` sem `version:`** — a chave está obsoleta no Compose v2
   e gera apenas um aviso.

8. **Override local de porta (específico desta máquina, não versionado).** A porta
   `3306` do anfitrião estava ocupada por um `mysqld` nativo local, por isso, **só
   nesta máquina**, o nó Luanda foi publicado em `13306` através de um
   `docker-compose.override.yml` (no `.gitignore`). O `docker-compose.yml`
   **committado mantém `3306:3306`**, como no guião. A replicação, o `docker exec`,
   o `seed-check` e o `frag` usam a rede interna (`no-luanda:3306`) e **não** são
   afectados; só o `transacao.py` (a ligar a partir do anfitrião) correu com
   `MYSQL_PORT_LUANDA=13306`. Por isso os carimbos da Fase 4 mostram `13306` —
   numa máquina com a 3306 livre, corre tal e qual com a porta `3306`.

9. **Idempotência.** O `setup_replicacao.sh` pode ser re-executado em segurança
   (`STOP SLAVE; RESET SLAVE ALL;` antes de reconfigurar; os 3 produtos de teste
   só são inseridos se ainda não existirem).

---

## 7. Registo de uso de IA

> Conforme exigido no guião. As **conclusões e reflexões escritas são sempre
> individuais e com palavras próprias** — esta secção documenta apenas o apoio de
> IA na construção do código/infra-estrutura.

| # | Ferramenta | Prompt (resumo) | Resposta da IA (resumo) | O que o grupo alterou/validou |
|---|-----------|------------------|--------------------------|-------------------------------|
| 1 | Claude (Opus) | "Gerar `mercadokwanza.sql` para MySQL 8.0 (esquema + procedures + dados angolanos realistas)." | Script com `CREATE TABLE`, stored procedures com loops `WHILE` e dados de Luanda/Benguela/Huambo. | **Tornámos o dataset 100% determinístico**: substituímos `RAND()`/`NOW()` por `det_rand()` (hash MD5 do índice + semente fixa) e datas ancoradas. Garante `COUNT`/`CHECKSUM` idênticos em todos os nós — base de toda a estratégia de replicação. |
| 2 | Claude (Opus) | "Montar 3 nós MySQL + 1 MongoDB em Docker Compose com replicação Master-Slave." | `docker-compose.yml` a montar `./dados` só no Master e a replicar a partir do ficheiro. | **Montámos o ficheiro único `p1.sql` nos 3 nós** (carga idêntica) e configurámos a replicação para arrancar na **posição actual** do binlog — eliminando os erros de chave duplicada. Acrescentámos volumes nomeados e healthchecks. |
| 3 | Claude (Opus) | "Script `transacao.py` de transação distribuída (2PC simplificado)." | Versão do guião. | **Corrigimos o bug do `INSERT` em `ITEM_VENDA`** (duas strings → uma só com o tuplo de parâmetros); acrescentámos `log()` com timestamp, a flag `FALHA_SIMULADA`, leitura de parâmetros por variáveis de ambiente e saída UTF-8 robusta. |
| 4 | Claude (Opus) | "Os acentos do dataset aparecem corrompidos depois do load. Porquê?" | Diagnóstico: dupla codificação por `character_set_client=latin1` no entrypoint. | **Acrescentámos `--skip-character-set-client-handshake`** aos 3 nós (flag de servidor, sem tocar no dataset) e confirmámos via `HEX()` que os acentos passaram a ser gravados em UTF-8 correcto. |
| 5 | Claude (Opus) | "Revê de forma adversarial os scripts antes de levantar o Docker." | Apontou riscos de corrida com o entrypoint e de falha silenciosa sob `set -e`. | **Reforçámos o `setup_replicacao.sh`**: espera por TCP + `SELECT` numa tabela já semeada, `trap ERR` e mensagens de erro explícitas. |
| 6 | Claude (Opus) | "Implementa o Problema 3 Cenário B: migrar CLIENTE+VENDA para MongoDB e comparar a consulta top-10 clientes." | `migracao_clientes.py` com documentos embutidos e as duas consultas. | **Migração eficiente** (2 queries + agrupamento em memória, em vez de 1 query por cliente), conversão `Decimal→float`/`datetime→str`, medição com aquecimento + melhor de N, e **verificação cruzada** de que MySQL e MongoDB dão o mesmo top-10. |

---

## 8. Parte 2 — Problema 3, Cenário B

**Conceito:** SQL distribuído vs NoSQL + Teorema CAP. O Grupo 6 migra **CLIENTE +
VENDA** para o MongoDB como **documentos embutidos** (cada cliente leva as suas
vendas dentro do próprio documento) e compara o tempo da consulta analítica
*"top 10 clientes por nº de compras"* entre MySQL e MongoDB.

Script: [`scripts/migracao_clientes.py`](scripts/migracao_clientes.py) ·
Evidência: [`resultados/09_migracao_clientes.txt`](resultados/09_migracao_clientes.txt)

### 8.1 — Modelo de documento (embutido)

```json
{ "id": 1, "nome": "Manuel Pacheco", "nif": "000000001LA001",
  "provincia_id": 1, "telefone": "+244991800207", "activo": 1,
  "vendas": [
    { "id": 2326, "loja_id": 6, "data_venda": "2024-08-29 23:34:20", "total": 153955.27 },
    { "id": 7605, "loja_id": 6, "data_venda": "2024-05-24 06:49:16", "total": 1122808.19 }
  ] }
```

A migração é eficiente: lê **todos** os clientes e **todas** as vendas (2 queries)
e agrupa em memória, em vez de uma query de vendas por cliente. Os `Decimal` são
convertidos para `float` e as datas para `str` (BSON-compatível).

### 8.2 — As duas consultas

- **MongoDB** (agregação): `$project` com `$size` do array `vendas` → `$sort` → `$limit 10`.
- **MySQL**: `SELECT c.id, c.nome, COUNT(v.id) FROM CLIENTE c LEFT JOIN VENDA v ON v.cliente_id=c.id GROUP BY c.id, c.nome ORDER BY n_vendas DESC, c.id LIMIT 10`.

### 8.3 — Resultados (carimbos P3-B)

| Carimbo | Valor obtido |
|---------|--------------|
| Nº clientes migrados (com vendas embutidas) | **5000** (30000 vendas embutidas) |
| Tempo migração | ~918 ms |
| Tempo consulta **MongoDB** (top 10) | **~23 ms** (melhor de 5) |
| Tempo consulta **MySQL** (top 10) | **~41 ms** (melhor de 5) |
| Qual foi mais rápido? | **MongoDB (~1.8×)** |
| Cliente com mais compras (MySQL) | id **4362** — Natália Fernandes — **17** compras |
| Cliente com mais compras (MongoDB — igual?) | id **4362** — Natália Fernandes — **17** → **SIM, igual** |
| Top-10 idêntico nos dois sistemas? | **SIM** |

### 8.4 — Tabela comparativa MySQL vs MongoDB (Teorema CAP)

| Critério | MySQL (Master-Slave) | MongoDB (standalone) |
|----------|----------------------|----------------------|
| Modelo de dados | Relacional — tabelas normalizadas + FK | Documental — JSON/BSON com dados embutidos |
| Transações ACID | Sim (InnoDB: multi-statement, `FOR UPDATE`) | Atómico ao nível do **documento** (multi-doc só desde 4.0, não usado aqui) |
| Escalabilidade horizontal | Limitada — escala **leituras** via slaves; escritas só no Master | Nativa via **sharding** |
| Posição no CAP | **CP** — sem failover automático, as escritas param se o Master cair (preserva consistência); leituras nos slaves são *eventualmente* consistentes (lag) | Nó único → sem partição (P não se aplica): na prática **CA** enquanto o nó estiver vivo |
| Consistência dos dados | Forte no Master; eventual nos slaves | Forte (um só nó) |
| Velocidade em agregações | Boa, mas paga o `JOIN`+`GROUP BY` | **Mais rápida aqui** — dados pré-juntados/embutidos, `$size` é O(1) por documento (confirmado ~1.8×) |
| Recomendação p/ MercadoKwanza | **OLTP/transacional** (vendas, stock, integridade ACID) | **Analítico/relatórios** sobre dados desnormalizados |

> As **reflexões escritas** do Problema 3 (incl. o problema do array de vendas
> ilimitado e a recomendação de arquitectura) são **individuais** e ficam no
> relatório, conforme o guião.

### Outros cenários (de outros grupos) — esboços

`transferencia.py` (P2-B), `migracao.py` (P3-A), `inserir_50_produtos.sql` /
`inserir_100_clientes.sql` (P1) e `medir_lag.sh` (P1) ficam como esboços. O
`dados/mercadokwanza_p2.sql` (semente `MK-SEED-P2-2026`) está pronto para
fornecer o "dataset fresco" caso se queira repetir a Parte 2 com dados novos.

---

## 9. Conclusões

O laboratório mostrou, na prática, que uma base de dados distribuída não é apenas
um conjunto de contentores ligados na mesma rede. Para o MercadoKwanza funcionar
de forma coerente, foi necessário controlar a carga inicial dos dados, garantir
persistência por volumes, configurar a replicação a partir de uma posição segura
do binlog, validar fragmentação e testar o comportamento perante falhas.

A Parte 2 confirmou que o modelo de dados influencia directamente o desempenho
das consultas. No cenário do Grupo 6, o MongoDB foi mais rápido na consulta de
clientes com maior número de compras porque as vendas já estavam embutidas no
documento do cliente. Ainda assim, esse desenho não substitui o MySQL para as
operações transaccionais: vendas, stock e integridade continuam a beneficiar de
ACID, chaves estrangeiras e bloqueios controlados. A recomendação final é uma
arquitectura híbrida: MySQL como fonte transaccional principal e MongoDB como
camada analítica para relatórios preparados.

---

## 10. Referências

- ÖZSU, M. T.; VALDURIEZ, P. (2020). *Principles of Distributed Database Systems* (4.ª ed.). Springer.
- KLEPPMANN, M. (2017). *Designing Data-Intensive Applications*. O'Reilly.
- GRAY, J.; LAMPORT, L. (2006). *Consensus on Transaction Commit*. ACM TODS, 31(1).
- BREWER, E. A. (2000). *Towards Robust Distributed Systems*. ACM PODC.
- Oracle. *MySQL 8.0 Reference Manual*. https://dev.mysql.com/doc/refman/8.0/en/
- MongoDB, Inc. *MongoDB Manual 7.0*. https://www.mongodb.com/docs/manual/
