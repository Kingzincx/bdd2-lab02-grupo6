#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera o PDF final do relatório do Lab 02 do Grupo 6."""

from html import escape
from pathlib import Path
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerar_relatorio_final import reflexoes_p1, reflexoes_p2, students  # noqa: E402


OUT = Path("relatorio/Lab02_Grupo6.pdf")
BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#1F4D78")
GRID = colors.HexColor("#D9DEE7")
LIGHT = colors.HexColor("#F2F4F7")
TEXT = colors.HexColor("#222222")


def make_styles():
    base = getSampleStyleSheet()
    styles = {}
    styles["title"] = ParagraphStyle(
        "TitleCustom",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=BLUE,
        spaceAfter=8,
    )
    styles["subtitle"] = ParagraphStyle(
        "SubtitleCustom",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        textColor=TEXT,
        spaceAfter=5,
    )
    styles["h1"] = ParagraphStyle(
        "H1Custom",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=BLUE,
        spaceBefore=12,
        spaceAfter=7,
    )
    styles["h2"] = ParagraphStyle(
        "H2Custom",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        textColor=BLUE,
        spaceBefore=9,
        spaceAfter=5,
    )
    styles["h3"] = ParagraphStyle(
        "H3Custom",
        parent=base["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=13,
        textColor=DARK_BLUE,
        spaceBefore=6,
        spaceAfter=3,
    )
    styles["body"] = ParagraphStyle(
        "BodyCustom",
        parent=base["BodyText"],
        fontName="Helvetica",
        fontSize=9.6,
        leading=12.4,
        alignment=TA_LEFT,
        textColor=TEXT,
        spaceAfter=5,
    )
    styles["small"] = ParagraphStyle(
        "SmallCustom",
        parent=styles["body"],
        fontSize=8.2,
        leading=10.2,
        spaceAfter=3,
    )
    styles["table"] = ParagraphStyle(
        "TableCustom",
        parent=styles["body"],
        fontSize=7.6,
        leading=9.4,
        spaceAfter=0,
    )
    styles["table_header"] = ParagraphStyle(
        "TableHeaderCustom",
        parent=styles["table"],
        fontName="Helvetica-Bold",
        textColor=TEXT,
    )
    return styles


STYLES = make_styles()


def p(text, style="body"):
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), STYLES[style])


def heading(text, level=1):
    return Paragraph(escape(text), STYLES[f"h{level}"])


def table(headers, rows, widths):
    data = [[p(h, "table_header") for h in headers]]
    for row in rows:
        data.append([p(cell, "table") for cell in row])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.45, GRID),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawCentredString(A4[0] / 2, 1.15 * cm, f"Grupo 6 | MercadoKwanza | Página {doc.page}")
    canvas.restoreState()


def cover(story):
    story.append(Spacer(1, 0.6 * cm))
    for text, style in [
        ("INSTITUTO SUPERIOR POLITÉCNICO DE TECNOLOGIAS E CIÊNCIAS", "subtitle"),
        ("Departamento de Engenharia e Tecnologias", "subtitle"),
        ("Licenciatura em Engenharia Informática", "subtitle"),
        ("Base de Dados II", "subtitle"),
    ]:
        story.append(p(text, style))
    story.append(Spacer(1, 1.0 * cm))
    story.append(Paragraph("Lab 02: Exploração de Banco de Dados Distribuídos", STYLES["title"]))
    story.append(p("Projecto MercadoKwanza", "subtitle"))
    story.append(p("Grupo 6", "subtitle"))
    story.append(p("Problema 3: SQL vs NoSQL e Teorema CAP, Cenário B", "subtitle"))
    story.append(p("Migração de CLIENTE e VENDA para MongoDB", "subtitle"))
    story.append(Spacer(1, 0.45 * cm))
    story.append(
        table(
            ["Integrante", "Número de estudante", "Função"],
            students,
            [7.3 * cm, 4.4 * cm, 3.0 * cm],
        )
    )
    story.append(Spacer(1, 1.0 * cm))
    story.append(p("Turma: Engenharia Informática", "subtitle"))
    story.append(p("Docente: Judson Paiva", "subtitle"))
    story.append(p("Luanda, Junho de 2026", "subtitle"))
    story.append(PageBreak())


def toc(story):
    story.append(heading("Índice", 1))
    for item in [
        "1. Parte 1: Resultados e carimbos",
        "2. Parte 1: Reflexões individuais",
        "3. Registo de uso de IA",
        "4. Parte 2: Implementação do Cenário B",
        "5. Parte 2: Análise comparativa e Teorema CAP",
        "6. Parte 2: Reflexões individuais",
        "7. Preparação para observação crítica",
        "8. Dificuldades e resolução",
        "9. Conclusão",
        "10. Repositório GitHub",
        "11. Referências",
    ]:
        story.append(p(item))
    story.append(PageBreak())


def parte1(story):
    story.append(heading("1. Parte 1: Resultados e carimbos", 1))
    story.append(p("Os valores abaixo foram obtidos em execução real do cluster. Os registos completos estão guardados na pasta resultados do repositório."))
    sections = [
        (
            "Fase 0: Dataset MercadoKwanza",
            [
                ("N.º de linhas em VENDA após importação", "30000"),
                ("N.º de linhas em ITEM_VENDA", "89932"),
                ("N.º de clientes importados", "5000"),
                ("N.º de produtos importados", "200"),
                ("Erros encontrados no script da IA", "Sim. O grupo tornou o dataset determinístico, substituindo RAND e NOW por geração baseada em semente fixa."),
            ],
        ),
        (
            "Fase 1: Docker e arranque do cluster",
            [
                ("Versão do Docker e Compose", "Docker 28.3.3 e Compose v2.39.2"),
                ("Sistema operativo usado", "Windows 11"),
                ("Contentores activos", "4: no-luanda, no-benguela, no-huambo e mongo-kwanza"),
                ("Tempo de arranque aproximado", "Cerca de 80 segundos após re-semeadura. Na primeira execução pode demorar mais por causa das imagens."),
                ("COUNT em VENDA no nó Luanda", "30000"),
                ("COUNT em CLIENTE no nó Luanda", "5000"),
                ("Carregamento automático dos dados", "Sim, através de docker-entrypoint-initdb.d"),
            ],
        ),
        (
            "Fase 2: Fragmentação",
            [
                ("Total de vendas no fragmento Luanda", "10014"),
                ("Total de vendas no fragmento Benguela", "10006"),
                ("Total de vendas no fragmento Huambo", "9980"),
                ("Soma dos três fragmentos", "30000. O resultado confirma a completude."),
                ("Fragmentação vertical de PRODUTO", "Sim. Catálogo e dados comerciais foram separados e reconstituídos por JOIN."),
            ],
        ),
        (
            "Fase 3: Replicação",
            [
                ("Slave_IO_Running em Benguela e Huambo", "Yes e Yes"),
                ("Slave_SQL_Running em Benguela e Huambo", "Yes e Yes"),
                ("Seconds_Behind_Master em Benguela e Huambo", "0 e 0"),
                ("Produtos de teste nos slaves", "Sim. Os três produtos aparecem em Benguela e Huambo."),
                ("Leitura no slave com o Master pausado", "Funcionou normalmente."),
                ("Acesso ao Master pausado", "Falhou porque o contentor estava inacessível."),
                ("Sincronização após restauro", "Sim. A nova escrita propagou e o atraso voltou a 0."),
            ],
        ),
        (
            "Fase 4: Transações e 2PC simplificado",
            [
                ("Transação local, quantidade antes", "206"),
                ("Transação local, após UPDATE antes do ROLLBACK", "201"),
                ("Transação local, após ROLLBACK", "206, igual ao valor inicial"),
                ("Transação local, após COMMIT", "201"),
                ("Stock em Benguela antes da transação distribuída", "163"),
                ("Stock após transação com sucesso", "153"),
                ("Vendas em Luanda antes e depois", "2003 e 2004"),
                ("Erro forçado com FALHA_SIMULADA", "ROLLBACK executado nos dois nós"),
                ("Stock após ROLLBACK", "163, inalterado nos três nós"),
                ("Log por timestamp, nó e operação", "Sim"),
            ],
        ),
    ]
    for title, rows in sections:
        story.append(heading(title, 2))
        story.append(table(["Registo", "Valor obtido"], rows, [6.2 * cm, 9.2 * cm]))
        story.append(Spacer(1, 0.2 * cm))


def reflexoes_parte1(story):
    story.append(heading("2. Parte 1: Reflexões individuais", 1))
    story.append(p("As respostas seguintes foram organizadas por estudante e por fase. Cada texto usa linguagem própria e liga as observações práticas aos conceitos estudados."))
    for name, items in reflexoes_p1.items():
        story.append(heading(name, 2))
        for fase, text in items:
            story.append(heading(fase, 3))
            story.append(p(text))


def registo_ia(story):
    story.append(heading("3. Registo de uso de IA", 1))
    story.append(p("A IA foi usada como apoio técnico. O grupo validou, corrigiu e adaptou as respostas antes de integrar qualquer solução no projecto."))
    rows = [
        ("1", "Gerar o script mercadokwanza.sql com esquema, procedures e dados angolanos.", "A IA sugeriu tabelas, chaves, procedures com WHILE e dados realistas.", "O grupo tornou o dataset determinístico e validou as contagens."),
        ("2", "Montar três nós MySQL e um MongoDB em Docker Compose.", "A IA propôs um compose inicial com Master, slaves e MongoDB.", "O grupo ajustou volumes, healthchecks, portas e estratégia de carga idêntica nos três nós."),
        ("3", "Criar transacao.py com 2PC simplificado.", "A IA devolveu uma versão próxima do guião.", "O grupo corrigiu o INSERT em ITEM_VENDA, adicionou logs, FALHA_SIMULADA e UTF-8."),
        ("4", "Diagnosticar acentos corrompidos após carregar o SQL.", "A IA apontou dupla codificação no entrypoint do MySQL.", "O grupo aplicou skip-character-set-client-handshake e confirmou por HEX."),
        ("5", "Revisão adversarial dos scripts antes da execução.", "A IA apontou riscos de corrida e falhas silenciosas.", "O grupo reforçou setup_replicacao.sh com espera por tabela semeada e trap ERR."),
        ("6", "Implementar o Cenário B do Problema 3.", "A IA sugeriu migrar clientes com vendas embutidas e comparar consultas.", "O grupo optimizou a migração, mediu com aquecimento e confirmou que MySQL e MongoDB dão o mesmo top 10."),
    ]
    story.append(table(["N.º", "Prompt resumido", "Resposta da IA", "Correcção ou validação do grupo"], rows, [1.0 * cm, 4.7 * cm, 4.8 * cm, 4.9 * cm]))


def parte2(story):
    story.append(PageBreak())
    story.append(heading("4. Parte 2: Implementação do Cenário B", 1))
    story.append(p("O cenário atribuído ao Grupo 6 consiste em migrar CLIENTE e VENDA para o MongoDB como documentos embutidos, colocando a lista de vendas dentro de cada cliente. O objectivo é comparar a consulta de top 10 clientes por número de compras no MySQL e no MongoDB."))
    story.append(heading("Modelo de documento", 2))
    story.append(p("Cada documento da colecção clientes tem id, nome, nif, provincia_id, telefone, activo e um array vendas. Cada venda embutida contém id, loja_id, data_venda e total."))
    story.append(
        table(
            ["Componente", "Implementação"],
            [
                ("Script", "scripts/migracao_clientes.py"),
                ("Colecção MongoDB", "mercadokwanza.clientes"),
                ("Estratégia de migração", "Duas consultas ao MySQL, uma para clientes e outra para vendas, com agrupamento em memória."),
                ("Conversões", "Decimal para float e datetime para string, garantindo compatibilidade com BSON."),
                ("Verificação", "Comparação do top 10 produzido por MongoDB e MySQL."),
            ],
            [4.2 * cm, 11.2 * cm],
        )
    )
    story.append(heading("Consultas comparadas", 2))
    story.append(
        table(
            ["Sistema", "Consulta lógica"],
            [
                ("MongoDB", "Projecta id, nome e n_vendas com $size sobre o array vendas, ordena por n_vendas de forma descendente e limita a 10 resultados."),
                ("MySQL", "Usa LEFT JOIN entre CLIENTE e VENDA, agrupa por cliente, conta as vendas e ordena por n_vendas de forma descendente."),
            ],
            [3.2 * cm, 12.2 * cm],
        )
    )
    story.append(heading("5. Parte 2: Análise comparativa e Teorema CAP", 1))
    story.append(heading("Carimbos do Cenário B", 2))
    story.append(
        table(
            ["Registo", "Valor obtido"],
            [
                ("Clientes migrados com vendas embutidas", "5000 clientes e 30000 vendas"),
                ("Tempo de migração", "Cerca de 918 ms"),
                ("Tempo consulta MongoDB, melhor de 5", "23,26 ms"),
                ("Tempo consulta MySQL, melhor de 5", "41,5 ms"),
                ("Sistema mais rápido nesta consulta", "MongoDB, cerca de 1,8 vezes"),
                ("Cliente com mais compras no MySQL", "id 4362, Natália Fernandes, 17 compras"),
                ("Cliente com mais compras no MongoDB", "id 4362, Natália Fernandes, 17 compras"),
                ("Top 10 idêntico", "Sim"),
            ],
            [6.2 * cm, 9.2 * cm],
        )
    )
    story.append(heading("Tabela comparativa", 2))
    story.append(
        table(
            ["Critério", "MySQL com Master e Slaves", "MongoDB standalone"],
            [
                ("Modelo de dados", "Relacional, com tabelas normalizadas, chaves estrangeiras e JOINs.", "Documental, com BSON e dados embutidos no documento."),
                ("Transações ACID", "Suportadas pelo InnoDB, incluindo transações multi statement.", "Atómico ao nível do documento. Transações multi documento existem, mas não foram usadas neste cenário."),
                ("Escalabilidade horizontal", "Escala leituras com slaves, mas concentra escritas no Master.", "Tem suporte nativo para sharding quando configurado em cluster."),
                ("Posição no CAP", "Tende para CP nesta arquitectura, pois as escritas param se o Master cair e não há failover automático.", "Standalone não testa partições. Na prática comporta-se como CA enquanto o nó estiver disponível."),
                ("Consistência", "Forte no Master e eventual nos slaves, dependendo do atraso de replicação.", "Forte num único nó, sem divergência entre réplicas."),
                ("Agregações", "Boa capacidade, mas esta consulta paga o custo do JOIN e do GROUP BY.", "Mais rápida neste teste, porque as vendas já estão junto do cliente e o $size é directo."),
                ("Recomendação", "Melhor para OLTP, vendas, stock e integridade transaccional.", "Útil para relatórios e consultas analíticas sobre dados preparados."),
            ],
            [3.3 * cm, 6.0 * cm, 6.1 * cm],
        )
    )


def reflexoes_parte2_observacao(story):
    story.append(heading("6. Parte 2: Reflexões individuais", 1))
    for name, text in reflexoes_p2.items():
        story.append(heading(name, 2))
        story.append(p(text))
    story.append(heading("7. Preparação para observação crítica", 1))
    story.append(p("Como o Grupo 6 trabalhou o Cenário B do Problema 3, a observação crítica deve comparar este cenário com o Cenário A, onde VENDA e ITEM_VENDA são migradas para MongoDB."))
    story.append(heading("Duas diferenças técnicas a apresentar", 2))
    story.append(
        table(
            ["Diferença", "Explicação"],
            [
                ("Eixo de embutimento", "No Cenário A, os itens ficam dentro da venda. No Cenário B, as vendas ficam dentro do cliente. Cada escolha acelera perguntas diferentes."),
                ("Tamanho do documento", "No Cenário A, uma venda costuma ter poucos itens. No Cenário B, um cliente pode acumular muitas vendas ao longo do tempo, aumentando o risco de documentos grandes."),
            ],
            [4.2 * cm, 11.2 * cm],
        )
    )
    story.append(heading("Três perguntas para o grupo defensor do Cenário A", 2))
    story.append(
        table(
            ["N.º", "Pergunta"],
            [
                ("1", "Como garantiram que a medição de tempo não foi influenciada apenas por cache ou por uma execução isolada?"),
                ("2", "Que índices criariam no MongoDB se a consulta por loja ou por produto passasse a ser executada todos os dias?"),
                ("3", "Se os dados mudassem durante a migração, como manteriam consistência entre MySQL e MongoDB?"),
            ],
            [1.0 * cm, 14.4 * cm],
        )
    )


def dificuldades(story):
    story.append(heading("8. Dificuldades e resolução", 1))
    story.append(
        table(
            ["Dificuldade", "Resolução aplicada"],
            [
                ("Porta 3306 ocupada no anfitrião", "Foi criado um override local para publicar Luanda em 13306 nesta máquina, mantendo 3306 no compose versionado."),
                ("Acentos corrompidos ao carregar o SQL", "Foi aplicada a flag skip-character-set-client-handshake nos três nós e o resultado foi confirmado por HEX."),
                ("Bug no INSERT em ITEM_VENDA do exemplo do guião", "A query foi reescrita como uma única string SQL com tuplo de parâmetros."),
                ("Saída problemática no Windows por causa de cp1252", "Os scripts Python passaram a reconfigurar stdout e stderr para UTF-8 e a usar marcadores ASCII."),
                ("Condição de corrida na replicação", "O setup_replicacao.sh espera por ligação TCP e por tabela já semeada antes de configurar os slaves."),
            ],
            [5.0 * cm, 10.4 * cm],
        )
    )
    story.append(heading("9. Conclusão", 1))
    story.append(p("O laboratório permitiu transformar conceitos de bases de dados distribuídas em testes concretos. A equipa começou por construir um dataset comum, depois levantou um ambiente com três nós MySQL e um MongoDB, validou fragmentação, configurou replicação, simulou falha do Master e implementou uma transação distribuída com ROLLBACK. A parte mais importante foi perceber que uma arquitectura distribuída não é apenas ter vários contentores: é preciso controlar consistência, persistência, replicação, falhas e a forma como os dados são consultados."))
    story.append(p("No cenário do Grupo 6, a migração de CLIENTE e VENDA para MongoDB mostrou que um modelo documental pode ser mais rápido quando os dados são preparados para a pergunta certa. Ao mesmo tempo, o grupo percebeu que este ganho tem custos, como o crescimento dos documentos e a duplicação de dados. A recomendação final para o MercadoKwanza é uma arquitectura híbrida: MySQL como sistema transaccional principal e MongoDB como camada analítica para relatórios específicos."))
    story.append(heading("10. Repositório GitHub", 1))
    story.append(p("Repositório público: https://github.com/Kingzincx/bd2-lab2-grupo-6"))
    story.append(p("O repositório contém README, docker-compose.yml, scripts, datasets, evidências em resultados e este relatório em DOCX e PDF."))
    story.append(heading("11. Referências", 1))
    for ref in [
        "Brewer, E. A. (2000). Towards robust distributed systems. ACM PODC.",
        "Gilbert, S., & Lynch, N. (2002). Brewer's conjecture and the feasibility of consistent, available, partition-tolerant web services. ACM SIGACT News, 33(2).",
        "Gray, J., & Lamport, L. (2006). Consensus on transaction commit. ACM Transactions on Database Systems, 31(1), 133 a 160.",
        "Kleppmann, M. (2017). Designing data-intensive applications. O'Reilly Media.",
        "Özsu, M. T., & Valduriez, P. (2020). Principles of distributed database systems (4.ª ed.). Springer.",
        "Oracle. (2024). MySQL 8.0 reference manual. https://dev.mysql.com/doc/refman/8.0/en/",
        "MongoDB, Inc. (2024). MongoDB manual 7.0. https://www.mongodb.com/docs/manual/",
    ]:
        story.append(p(ref))


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.7 * cm,
        title="Lab02 Grupo 6",
        author="Grupo 6",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])
    story = []
    cover(story)
    toc(story)
    parte1(story)
    reflexoes_parte1(story)
    registo_ia(story)
    parte2(story)
    reflexoes_parte2_observacao(story)
    dificuldades(story)
    doc.build(story)
    print(OUT)


if __name__ == "__main__":
    build()
