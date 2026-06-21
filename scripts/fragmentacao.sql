-- =====================================================================
--  Fase 2 — Arquitectura Distribuída e Fragmentação
--  Base de Dados II | ISPTEC | Lab #02 | Grupo 6
-- ---------------------------------------------------------------------
--  Executar no nó LUANDA (porta 3306):
--    docker exec -i no-luanda mysql -uroot -pkwanza2024 mercadokwanza < fragmentacao.sql
--  ou via Makefile:  make frag
--
--  Implementa:
--    (A) Fragmentação HORIZONTAL de VENDA por província (LOJA.provincia_id)
--        + teste de COMPLETUDE (soma dos 3 fragmentos == total).
--    (B) Fragmentação VERTICAL de PRODUTO (catálogo vs comercial)
--        + teste de RECONSTITUIÇÃO (JOIN dos 2 fragmentos == original).
--
--  Nota: usamos VIEWs porque, neste laboratório, os "fragmentos" vivem
--  todos no mesmo servidor (simulação). As VIEWs deixam claro o critério
--  de fragmentação sem distribuir fisicamente as linhas/colunas.
-- =====================================================================
USE mercadokwanza;

-- =====================================================================
-- (A) FRAGMENTAÇÃO HORIZONTAL DE VENDA — por província da loja
--     Divide as LINHAS de VENDA conforme a província da loja onde a
--     venda foi feita. Cada nó (Luanda/Benguela/Huambo) ficaria, num
--     cenário real, apenas com o seu fragmento.
-- =====================================================================

-- Fragmento de vendas da Luanda (lojas com provincia_id = 1)
CREATE OR REPLACE VIEW frag_venda_luanda AS
  SELECT v.* FROM VENDA v
  JOIN LOJA l ON v.loja_id = l.id
  WHERE l.provincia_id = 1;

-- Fragmento de vendas de Benguela (provincia_id = 2)
CREATE OR REPLACE VIEW frag_venda_benguela AS
  SELECT v.* FROM VENDA v
  JOIN LOJA l ON v.loja_id = l.id
  WHERE l.provincia_id = 2;

-- Fragmento de vendas de Huambo (provincia_id = 3)
CREATE OR REPLACE VIEW frag_venda_huambo AS
  SELECT v.* FROM VENDA v
  JOIN LOJA l ON v.loja_id = l.id
  WHERE l.provincia_id = 3;

-- ---- Teste de COMPLETUDE -------------------------------------------
-- A soma das contagens dos 3 fragmentos tem de igualar o COUNT(*) total
-- de VENDA. Se "soma_fragmentos" == "total_geral", a fragmentação é
-- completa (nenhuma venda ficou de fora) e disjunta (nenhuma foi contada
-- duas vezes — cada loja pertence a exactamente uma província).
SELECT 'Luanda'      AS provincia, COUNT(*) AS total FROM frag_venda_luanda
UNION ALL
SELECT 'Benguela'    AS provincia, COUNT(*) AS total FROM frag_venda_benguela
UNION ALL
SELECT 'Huambo'      AS provincia, COUNT(*) AS total FROM frag_venda_huambo
UNION ALL
SELECT 'TOTAL GERAL' AS provincia, COUNT(*) AS total FROM VENDA;

-- Verificação automática (1 linha): soma vs total e veredicto.
SELECT
  ( (SELECT COUNT(*) FROM frag_venda_luanda)
  + (SELECT COUNT(*) FROM frag_venda_benguela)
  + (SELECT COUNT(*) FROM frag_venda_huambo) ) AS soma_fragmentos,
  (SELECT COUNT(*) FROM VENDA)                 AS total_geral,
  IF(
    ( (SELECT COUNT(*) FROM frag_venda_luanda)
    + (SELECT COUNT(*) FROM frag_venda_benguela)
    + (SELECT COUNT(*) FROM frag_venda_huambo) ) = (SELECT COUNT(*) FROM VENDA),
    'COMPLETUDE OK', 'FALHA') AS veredicto;

-- =====================================================================
-- (B) FRAGMENTAÇÃO VERTICAL DE PRODUTO — catálogo vs comercial
--     Divide as COLUNAS: os atributos descritivos (catálogo) ficam num
--     fragmento e os atributos comerciais (preço/estado) noutro. A chave
--     primária (id) é REPLICADA nos dois fragmentos para permitir a
--     reconstituição por JOIN (requisito de Özsu & Valduriez).
-- =====================================================================

-- Fragmento 1: catálogo (ficha descritiva do produto)
CREATE OR REPLACE VIEW frag_produto_catalogo AS
  SELECT id, descricao, categoria FROM PRODUTO;

-- Fragmento 2: comercial (preço e estado de comercialização)
CREATE OR REPLACE VIEW frag_produto_comercial AS
  SELECT id, preco, activo FROM PRODUTO;

-- ---- Teste de RECONSTITUIÇÃO ---------------------------------------
-- O JOIN dos dois fragmentos pela PK (id) tem de devolver exactamente a
-- tabela PRODUTO original (mesmo nº de linhas, mesmos valores).
SELECT 'frag_produto_catalogo'  AS fragmento, COUNT(*) AS linhas FROM frag_produto_catalogo
UNION ALL
SELECT 'frag_produto_comercial' AS fragmento, COUNT(*) AS linhas FROM frag_produto_comercial
UNION ALL
SELECT 'PRODUTO (original)'     AS fragmento, COUNT(*) AS linhas FROM PRODUTO
UNION ALL
SELECT 'RECONSTITUIDO (JOIN)'   AS fragmento, COUNT(*) AS linhas
  FROM frag_produto_catalogo c JOIN frag_produto_comercial m ON c.id = m.id;

-- Amostra do produto reconstituído (deve ser idêntico ao original).
SELECT c.id, c.descricao, c.categoria, m.preco, m.activo
  FROM frag_produto_catalogo c
  JOIN frag_produto_comercial m ON c.id = m.id
  ORDER BY c.id
  LIMIT 5;

-- =====================================================================
-- FIM — Fase 2
-- (As views frag_stock_<provincia> e frag_cliente_<provincia> pertencem
--  ao Problema 1 da Parte 2 e serão acrescentadas quando o cenário for
--  atribuído.)
-- =====================================================================
