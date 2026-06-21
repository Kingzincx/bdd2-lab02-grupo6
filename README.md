# MercadoKwanza - Lab 02 de Bases de Dados Distribuídas

**ISPTEC - Base de Dados II - 2025/2026 - Grupo 6**

O MercadoKwanza é um laboratório de bases de dados distribuídas que simula uma
empresa angolana de retalho com operações em Luanda, Benguela e Huambo. O
repositório entrega a Parte 1 do laboratório e a Parte 2 atribuída ao Grupo 6:
**Problema 3, Cenário B**, com migração de `CLIENTE` e `VENDA` para MongoDB como
documentos embutidos.

## Índice

1. [Visão geral](#1-visão-geral)
2. [Arquitectura](#2-arquitectura)
3. [Estrutura do repositório](#3-estrutura-do-repositório)
4. [Pré-requisitos](#4-pré-requisitos)
5. [Execução rápida](#5-execução-rápida)
6. [Execução por fase](#6-execução-por-fase)
7. [Resultados e evidências](#7-resultados-e-evidências)
8. [Parte 2: Problema 3, Cenário B](#8-parte-2-problema-3-cenário-b)
9. [Notas técnicas importantes](#9-notas-técnicas-importantes)
10. [Relatório final](#10-relatório-final)
11. [Referências](#11-referências)

## 1. Visão geral

O projecto usa Docker Compose para levantar um cluster com três nós MySQL 8.0 e
um nó MongoDB 7.0. A Parte 1 cobre carga inicial, fragmentação, replicação
Master-Slave, simulação de falha do Master e uma transacção distribuída com
rollback. A Parte 2 compara MySQL e MongoDB para uma consulta analítica sobre os
clientes com maior número de compras.

O dataset principal está em `dados/mercadokwanza_p1.sql` e é determinístico:
usa uma semente fixa para gerar os mesmos dados em qualquer execução. Isto
permite que os três nós MySQL comecem com dados equivalentes e que a replicação
transporte apenas escritas novas.

Volumes esperados após a carga inicial:

```text
PROVINCIA 3
LOJA 15
PRODUTO 200
STOCK 3000
CLIENTE 5000
VENDA 30000
ITEM_VENDA 89932
```

## 2. Arquitectura

| Nó | Papel | Imagem | Porta no anfitrião | Contentor |
|----|-------|--------|--------------------|-----------|
| Luanda | MySQL Master | `mysql:8.0` | `3306` | `no-luanda` |
| Benguela | MySQL Slave 1 | `mysql:8.0` | `3307` | `no-benguela` |
| Huambo | MySQL Slave 2 | `mysql:8.0` | `3308` | `no-huambo` |
| MongoDB | NoSQL para a Parte 2 | `mongo:7.0` | `27017` | `mongo-kwanza` |

```mermaid
flowchart LR
    App["Scripts Python / comandos Make"] --> Luanda["MySQL Master\nno-luanda"]
    Luanda --> Benguela["MySQL Slave\nno-benguela"]
    Luanda --> Huambo["MySQL Slave\nno-huambo"]
    App --> Mongo["MongoDB\nmongo-kwanza"]
```

## 3. Estrutura do repositório

```text
bdd2-lab02-grupo6/
├── README.md
├── docker-compose.yml
├── Makefile
├── requirements.txt
├── dados/
│   ├── mercadokwanza_p1.sql
│   └── mercadokwanza_p2.sql
├── scripts/
│   ├── fragmentacao.sql
│   ├── migracao_clientes.py
│   ├── setup_replicacao.sh
│   └── transacao.py
├── resultados/
│   ├── 01_docker_ps.txt
│   ├── 02_seed_check_luanda.txt
│   ├── 03_replicacao.txt
│   ├── 04_falha_master.txt
│   ├── 05_fragmentacao.txt
│   ├── 06_transacao_sucesso.txt
│   ├── 07_transacao_rollback.txt
│   ├── 08_mongo_ping.txt
│   ├── 09_migracao_clientes.txt
│   └── 10_fase4a_transacao_local.txt
└── relatorio/
    ├── Lab02_Grupo6.docx
    └── Lab02_Grupo6.pdf
```

`mercadokwanza_p2.sql` fica guardado como dataset alternativo com outra semente,
útil para repetir experiências com dados frescos. O Compose usa
`mercadokwanza_p1.sql` por omissão.

## 4. Pré-requisitos

- Docker Desktop com Docker Compose v2.
- Python 3.10 ou superior.
- Git Bash, WSL ou outro shell compatível com Bash para correr os scripts `.sh`
  em Windows.
- GNU Make, opcional mas recomendado.

Instalar dependências Python:

```bash
pip install -r requirements.txt
```

## 5. Execução rápida

```bash
make up
make wait
make seed-check
make frag
make repl
make repl-status
make transacao
make migracao-clientes
```

Parar os contentores sem apagar volumes:

```bash
make down
```

Apagar volumes e voltar a semear a base de dados do zero:

```bash
make reset
```

## 6. Execução por fase

### Fase 1: arranque do cluster

```bash
make up
make wait
make ps
make seed-check
```

O `seed-check` valida as contagens principais no nó Luanda.

### Fase 2: fragmentação

```bash
make frag
```

Executa `scripts/fragmentacao.sql`, criando views de fragmentação horizontal de
`VENDA` por província e views de fragmentação vertical de `PRODUTO`.

### Fase 3: replicação Master-Slave

```bash
make repl
make repl-status
```

`setup_replicacao.sh` cria o utilizador de replicação, lê a posição actual do
binlog do Master e configura Benguela e Huambo como slaves.

### Fase 4: transacção distribuída

```bash
make transacao
```

Para testar o rollback:

```bash
FALHA_SIMULADA=1 python scripts/transacao.py
```

No PowerShell:

```powershell
$env:FALHA_SIMULADA=1
python scripts\transacao.py
```

### Parte 2: migração para MongoDB

```bash
make migracao-clientes
```

Executa a migração `CLIENTE + VENDA` para MongoDB e compara a consulta "top 10
clientes por número de compras" entre MongoDB e MySQL.

## 7. Resultados e evidências

Os ficheiros em `resultados/` são carimbos de execução real e fazem parte da
entrega.

| Ficheiro | Evidência |
|----------|-----------|
| `01_docker_ps.txt` | Quatro contentores activos e saudáveis |
| `02_seed_check_luanda.txt` | Contagens da carga inicial no nó Luanda |
| `03_replicacao.txt` | Configuração da replicação e propagação de produtos de teste |
| `04_falha_master.txt` | Leitura nos slaves com o Master pausado e recuperação após `unpause` |
| `05_fragmentacao.txt` | Fragmentação horizontal e vertical com verificações de completude |
| `06_transacao_sucesso.txt` | Transacção distribuída concluída com `COMMIT` nos dois nós |
| `07_transacao_rollback.txt` | Falha simulada com `ROLLBACK` nos dois nós |
| `08_mongo_ping.txt` | Verificação de conectividade do MongoDB |
| `09_migracao_clientes.txt` | Migração para MongoDB e comparação MySQL vs MongoDB |
| `10_fase4a_transacao_local.txt` | Demonstração local de `START TRANSACTION`, `ROLLBACK` e `COMMIT` |

Resumo dos principais resultados:

| Fase | Resultado |
|------|-----------|
| Fase 1 | `VENDA=30000`, `ITEM_VENDA=89932`, `CLIENTE=5000`, `PRODUTO=200` |
| Fase 2 | Fragmentos Luanda `10014`, Benguela `10006`, Huambo `9980`; soma `30000` |
| Fase 3 | Slaves com `Slave_IO_Running=Yes`, `Slave_SQL_Running=Yes` e lag `0` |
| Fase 4 | Sucesso: stock Benguela `163 -> 153`; vendas Luanda `2003 -> 2004` |
| Fase 4 | Rollback: stock regressa a `163` e vendas ficam inalteradas |
| Parte 2 | 5000 clientes e 30000 vendas migrados; top 10 igual em MySQL e MongoDB |

## 8. Parte 2: Problema 3, Cenário B

O cenário atribuído ao Grupo 6 consiste em migrar `CLIENTE` e `VENDA` para
MongoDB como documentos embutidos. Cada documento de cliente contém os dados do
cliente e um array `vendas`.

Exemplo simplificado:

```json
{
  "id": 1,
  "nome": "Cliente",
  "nif": "000000001LA001",
  "provincia_id": 1,
  "telefone": "+244991800207",
  "activo": 1,
  "vendas": [
    {
      "id": 2326,
      "loja_id": 6,
      "data_venda": "2024-08-29 23:34:20",
      "total": 153955.27
    }
  ]
}
```

A consulta comparada foi "top 10 clientes por número de compras":

- Em MongoDB: agregação com `$project`, `$size`, `$sort` e `$limit`.
- Em MySQL: `LEFT JOIN` entre `CLIENTE` e `VENDA`, `GROUP BY`, `COUNT` e
  `LIMIT`.

Resultado registado em `resultados/09_migracao_clientes.txt`:

| Métrica | Valor |
|---------|-------|
| Clientes migrados | 5000 |
| Vendas embutidas | 30000 |
| Melhor tempo MongoDB | cerca de 23 ms |
| Melhor tempo MySQL | cerca de 41 ms |
| Top 10 igual nos dois sistemas | Sim |
| Sistema mais rápido neste teste | MongoDB, cerca de 1,8x |

Este resultado favorece o MongoDB porque a pergunta analítica escolhida beneficia
directamente do modelo embutido: as vendas já estão no documento do cliente.
Para operações transaccionais como vendas, stock e integridade referencial, o
MySQL continua a ser a melhor fonte principal.

## 9. Notas técnicas importantes

- O ficheiro `docker-compose.yml` monta apenas `mercadokwanza_p1.sql` nos três
  nós MySQL. Montar a pasta `dados/` inteira também executaria `p2` e alteraria o
  estado inicial esperado.
- Os dados são persistidos em volumes nomeados. `make down` pára os contentores,
  mas mantém os dados; `make reset` remove os volumes.
- A replicação usa a sintaxe clássica do MySQL 8.0: `CHANGE MASTER TO`,
  `START SLAVE` e `SHOW SLAVE STATUS`.
- Os nós MySQL usam `--skip-character-set-client-handshake` para forçar
  `utf8mb4` e evitar corrupção de acentos no carregamento inicial.
- `docker-compose.override.yml` pode existir localmente para mudar portas em
  máquinas onde `3306` já esteja ocupada. Esse ficheiro é ignorado pelo Git.

## 10. Relatório final

O relatório final da entrega está em:

- `relatorio/Lab02_Grupo6.docx`
- `relatorio/Lab02_Grupo6.pdf`

O README serve como guia técnico do repositório. As reflexões individuais, o
registo detalhado de uso de IA, a análise CAP e as conclusões extensas ficam no
relatório final.

Os geradores locais do relatório não fazem parte da entrega versionada e estão
ignorados por `.gitignore`.

## 11. Referências

- Oracle. MySQL 8.0 Reference Manual: https://dev.mysql.com/doc/refman/8.0/en/
- MongoDB. MongoDB Manual 7.0: https://www.mongodb.com/docs/manual/
- ÖZSU, M. T.; VALDURIEZ, P. *Principles of Distributed Database Systems*.
- KLEPPMANN, M. *Designing Data-Intensive Applications*.
