#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera o relatório final do Lab 02 do Grupo 6."""

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT = "relatorio/Lab02_Grupo6.docx"
BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
GRAY = RGBColor(88, 88, 88)
LIGHT_GRAY = "F2F4F7"


students = [
    ("Joel Camuenho", "20210092", "Líder"),
    ("Manuel Sulo", "20221465", "Membro"),
    ("Eduarda Manuel", "20200835", "Membro"),
]


def set_run_font(run, size=None, bold=None, italic=None, color=None, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width_in):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:type"), "dxa")
    tc_w.set(qn("w:w"), str(int(width_in * 1440)))


def set_table_widths(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 1440)))
    for row in table.rows:
        for i, width in enumerate(widths):
            set_cell_width(row.cells[i], width)
            row.cells[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def format_table(table, widths=None, header=True, font_size=9):
    if widths:
        set_table_widths(table, widths)
    for r_idx, row in enumerate(table.rows):
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(2)
                paragraph.paragraph_format.line_spacing = 1.05
                for run in paragraph.runs:
                    set_run_font(run, size=font_size, bold=(header and r_idx == 0))
            if header and r_idx == 0:
                set_cell_shading(cell, LIGHT_GRAY)


def add_para(doc, text="", size=11, bold=False, italic=False, color=None, align=None, after=6):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.1
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold, italic=italic, color=color)
    return p


def add_h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    set_run_font(r, size=16, bold=True, color=BLUE)
    return p


def add_h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    set_run_font(r, size=13, bold=True, color=BLUE)
    return p


def add_h3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_run_font(r, size=12, bold=True, color=DARK_BLUE)
    return p


def add_page_break(doc):
    doc.add_page_break()


def add_simple_table(doc, headers, rows, widths, font_size=9):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    format_table(table, widths=widths, font_size=font_size)
    return table


def add_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("Grupo 6 | MercadoKwanza | Página ")
    set_run_font(r, size=9, color=GRAY)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run = p.add_run()
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    set_run_font(run, size=9, color=GRAY)


def configure_document(doc):
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.49)
    section.footer_distance = Inches(0.49)
    add_footer(section)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)


def cover(doc):
    for text, size, bold in [
        ("INSTITUTO SUPERIOR POLITÉCNICO DE TECNOLOGIAS E CIÊNCIAS", 14, True),
        ("Departamento de Engenharia e Tecnologias", 12, False),
        ("Licenciatura em Engenharia Informática", 12, False),
        ("Base de Dados II", 12, False),
    ]:
        add_para(doc, text, size=size, bold=bold, align=WD_ALIGN_PARAGRAPH.CENTER, after=3)
    add_para(doc, "", after=18)
    add_para(doc, "Lab 02: Exploração de Banco de Dados Distribuídos", size=18, bold=True, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
    add_para(doc, "Projecto MercadoKwanza", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    add_para(doc, "Grupo 6", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=4)
    add_para(doc, "Problema 3: SQL vs NoSQL e Teorema CAP, Cenário B", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    add_para(doc, "Migração de CLIENTE e VENDA para MongoDB", size=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, after=18)
    add_simple_table(
        doc,
        ["Integrante", "Número de estudante", "Função"],
        students,
        [3.0, 2.0, 1.2],
        font_size=10,
    )
    add_para(doc, "", after=18)
    add_para(doc, "Turma: Engenharia Informática", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    add_para(doc, "Docente: Judson Paiva", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    add_para(doc, "Luanda, Junho de 2026", size=11, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    add_page_break(doc)


def toc(doc):
    add_h1(doc, "Índice")
    items = [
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
    ]
    for item in items:
        add_para(doc, item, after=2)
    add_page_break(doc)


def parte1_resultados(doc):
    add_h1(doc, "1. Parte 1: Resultados e carimbos")
    add_para(doc, "Os valores abaixo foram obtidos em execução real do cluster. Os registos completos estão guardados na pasta resultados do repositório.")

    add_h2(doc, "Fase 0: Dataset MercadoKwanza")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
        ("N.º de linhas em VENDA após importação", "30000"),
        ("N.º de linhas em ITEM_VENDA", "89932"),
        ("N.º de clientes importados", "5000"),
        ("N.º de produtos importados", "200"),
        ("Erros encontrados no script da IA", "Sim. O grupo tornou o dataset determinístico, substituindo RAND e NOW por geração baseada em semente fixa."),
    ], [2.65, 3.85])

    add_h2(doc, "Fase 1: Docker e arranque do cluster")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
        ("Versão do Docker e Compose", "Docker 28.3.3 e Compose v2.39.2"),
        ("Sistema operativo usado", "Windows 11"),
        ("Contentores activos", "4: no-luanda, no-benguela, no-huambo e mongo-kwanza"),
        ("Tempo de arranque aproximado", "Cerca de 80 segundos após re-semeadura. Na primeira execução pode demorar mais por causa das imagens."),
        ("COUNT em VENDA no nó Luanda", "30000"),
        ("COUNT em CLIENTE no nó Luanda", "5000"),
        ("Carregamento automático dos dados", "Sim, através de docker-entrypoint-initdb.d"),
    ], [2.65, 3.85])

    add_h2(doc, "Fase 2: Fragmentação")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
        ("Total de vendas no fragmento Luanda", "10014"),
        ("Total de vendas no fragmento Benguela", "10006"),
        ("Total de vendas no fragmento Huambo", "9980"),
        ("Soma dos três fragmentos", "30000. O resultado confirma a completude."),
        ("Fragmentação vertical de PRODUTO", "Sim. Catálogo e dados comerciais foram separados e reconstituídos por JOIN."),
    ], [2.65, 3.85])

    add_h2(doc, "Fase 3: Replicação")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
        ("Slave_IO_Running em Benguela e Huambo", "Yes e Yes"),
        ("Slave_SQL_Running em Benguela e Huambo", "Yes e Yes"),
        ("Seconds_Behind_Master em Benguela e Huambo", "0 e 0"),
        ("Produtos de teste nos slaves", "Sim. Os três produtos aparecem em Benguela e Huambo."),
        ("Leitura no slave com o Master pausado", "Funcionou normalmente."),
        ("Acesso ao Master pausado", "Falhou porque o contentor estava inacessível."),
        ("Sincronização após restauro", "Sim. A nova escrita propagou e o atraso voltou a 0."),
    ], [2.65, 3.85])

    add_h2(doc, "Fase 4: Transações e 2PC simplificado")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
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
    ], [2.65, 3.85])


reflexoes_p1 = {
    "Joel Camuenho": [
        ("Fase 0", "O script inicial serviu como ponto de partida, mas não podia ser usado sem validação. A maior aprendizagem foi perceber que dados gerados com funções aleatórias podem tornar a replicação muito mais difícil de defender, porque cada nó poderia começar com valores diferentes. A solução foi tornar o dataset determinístico, usando uma semente fixa e datas controladas. As stored procedures com ciclos também fizeram sentido, porque evitam milhares de INSERTs manuais e tornam o ficheiro mais curto, repetível e fácil de corrigir."),
        ("Fase 1", "O mapeamento 3307:3306 mostra que a porta 3307 do computador aponta para a porta 3306 dentro do contentor. Isto é necessário porque todos os MySQL usam internamente a mesma porta, mas no anfitrião cada um precisa de uma porta diferente. O volume de inicialização permitiu carregar o SQL automaticamente, sem entrar manualmente em cada nó. Ao testar o down e o up, confirmou-se que os dados permanecem por causa dos volumes nomeados."),
        ("Fase 2", "As views de VENDA respeitam a completude porque a soma dos fragmentos é igual ao total geral. Também respeitam a disjunção, pois cada loja pertence apenas a uma província. A reconstituição foi demonstrada na fragmentação vertical de PRODUTO, juntando os fragmentos por id. A limitação principal é que VIEWs apenas simulam a distribuição lógica: os dados continuam fisicamente no mesmo servidor, logo não há latência real, falhas de rede nem custo de coordenação entre nós."),
        ("Fase 3", "A replicação usada é assíncrona. O Master confirma a escrita e os slaves aplicam depois através do binary log, por isso pode existir um pequeno atraso. Isso significa que uma leitura imediata num slave pode mostrar um valor antigo. O binlog é o diário das alterações; se fosse apagado antes de os slaves lerem tudo, a cadeia de replicação ficaria incompleta. Num sistema com muitos slaves seria necessário failover planeado, promoção de réplica e monitorização automática."),
        ("Fase 4", "O 2PC implementado é útil para demonstrar atomicidade, mas ainda é simplificado. Se Benguela fizesse COMMIT e a ligação caísse antes do COMMIT em Luanda, o sistema poderia ficar num estado in-doubt. Numa solução real seria preciso um coordenador transacional, logs de preparação e recuperação. O SELECT FOR UPDATE evita que duas transações mexam no mesmo stock ao mesmo tempo, mas também pode bloquear outros processos se a transação ficar aberta demasiado tempo."),
    ],
    "Manuel Sulo": [
        ("Fase 0", "O grupo aprendeu que usar IA para gerar um dataset não elimina a responsabilidade de testar o resultado. O ficheiro precisava de contagens previsíveis e de dados iguais em todos os nós. Ao retirar a dependência de RAND e NOW, a carga passou a ser repetível. As stored procedures foram importantes porque permitiram criar muitos dados com menos código e com uma lógica mais fácil de alterar."),
        ("Fase 1", "No Docker, cada contentor tem o seu próprio ambiente, por isso todos podem ouvir na porta interna 3306. O problema aparece no computador anfitrião, onde duas aplicações não podem usar a mesma porta ao mesmo tempo. Por isso Benguela e Huambo usam portas externas diferentes. O volume de entrada automatiza a criação da base de dados e os volumes nomeados garantem persistência mesmo depois de parar os contentores."),
        ("Fase 2", "A fragmentação horizontal por província é coerente com o negócio, porque as vendas de cada loja pertencem a uma única província. A fragmentação vertical de PRODUTO também é válida porque o id ficou nos dois fragmentos e permite reconstruir a tabela original. Mesmo assim, as VIEWs não substituem uma distribuição física: não há independência de nós, não há comunicação remota e não há avaliação real do custo de juntar dados em servidores diferentes."),
        ("Fase 3", "A replicação Master e Slave melhora as leituras e a disponibilidade parcial, mas não transforma os slaves em nós de escrita. Como é assíncrona, o slave pode ficar alguns segundos atrás do Master em situações de carga. O binary log é a fonte que permite repetir as alterações nos slaves. Se o Master caísse permanentemente, seria necessário escolher uma réplica, promovê-la e reconfigurar as aplicações para escreverem no novo nó principal."),
        ("Fase 4", "A transação distribuída mostrou a regra principal: ou as duas operações são confirmadas, ou nenhuma fica persistida. O ROLLBACK manual é diferente de um erro de sintaxe isolado, porque aqui o script controla duas ligações e precisa desfazer os dois lados. READ COMMITTED reduz bloqueios e SERIALIZABLE dá mais isolamento, mas pode ser pesado. Para stock, a escolha tem de equilibrar segurança contra concorrência e desempenho."),
    ],
    "Eduarda Manuel": [
        ("Fase 0", "A fase do dataset mostrou que a qualidade dos dados influencia todas as fases seguintes. Se os dados iniciais variassem em cada execução, seria difícil provar que a replicação e as consultas estavam correctas. A correcção para dados determinísticos tornou o projecto mais confiável. Usar ciclos nas stored procedures também facilitou a manutenção, porque o volume de dados ficou controlado por regras e não por linhas repetidas."),
        ("Fase 1", "O mapeamento de portas separa o mundo de dentro do contentor do mundo do computador. Dentro do contentor, o MySQL continua na porta 3306; fora dele, cada nó recebe uma porta própria. O carregamento automático pelo directório de inicialização reduziu passos manuais e evitou esquecimentos. Ao reiniciar a stack, os dados continuaram disponíveis porque estavam em volumes persistentes."),
        ("Fase 2", "As views criadas cumprem o objectivo pedagógico de mostrar fragmentação. A soma das vendas de Luanda, Benguela e Huambo bate certo com o total, logo não ficaram vendas perdidas. Como uma loja só tem uma província, a mesma venda não entra em dois fragmentos. A limitação é que a distribuição é apenas simulada, não havendo armazenamento físico separado nem tolerância real a falhas por província."),
        ("Fase 3", "A replicação observada depende do binlog do Master. Cada alteração fica registada e os slaves aplicam essas alterações depois. Por ser assíncrona, a consistência dos slaves pode ser eventual. O teste de pausa do Master mostrou que os slaves ainda podiam responder a leituras, mas as escritas pararam porque não havia failover automático. Numa arquitectura maior, seria preciso automatizar promoção, monitorização e recuperação."),
        ("Fase 4", "A experiência com transações ajudou a ver porque atomicidade é essencial em sistemas de stock. Se a venda fosse registada sem baixar o stock, ou se o stock baixasse sem venda, o negócio ficaria inconsistente. O bloqueio FOR UPDATE protege o registo contra alterações concorrentes, mas pode criar espera em períodos de muita actividade. O 2PC simplificado funciona para o laboratório, embora não resolva todos os casos de falha real."),
    ],
}


reflexoes_p2 = {
    "Joel Camuenho": "O modelo com vendas embutidas no cliente favorece directamente a consulta de clientes com mais compras, porque basta contar o tamanho do array. O risco é o crescimento ilimitado desse array, que pode aproximar o documento do limite de 16 MB do BSON e tornar as actualizações mais pesadas. A solução seria separar vendas numa colecção própria, usar referências ou aplicar bucketing por período. Para uma escala com 10 províncias, 500 lojas e milhões de clientes, eu recomendaria uma arquitectura híbrida: MySQL para operações transaccionais e MongoDB, eventualmente com sharding, para leituras analíticas e dados desnormalizados.",
    "Manuel Sulo": "O resultado mostrou que o MongoDB foi mais rápido nesta consulta porque os dados já estavam pré agrupados por cliente. Isso não significa que MongoDB seja sempre melhor; significa que o modelo documental foi desenhado para esta pergunta específica. O cenário em que vendas têm itens embutidos favorece consultas por venda, loja ou produto, enquanto clientes com vendas embutidas favorece análise de comportamento do cliente. Para crescimento grande, o mais prudente seria manter MySQL como fonte de verdade e alimentar uma base analítica optimizada para relatórios.",
    "Eduarda Manuel": "A principal fragilidade de embutir vendas dentro de clientes é o tamanho do documento. Clientes muito activos podem acumular muitas vendas e tornar a leitura ou actualização menos eficiente. O MongoDB resolveria melhor isso com colecções separadas, referências ou documentos agrupados por mês. Comparando os cenários, nenhum modelo é universal: o melhor depende da pergunta que se quer responder. Para o MercadoKwanza, uma solução híbrida é mais equilibrada, porque preserva ACID nas vendas e permite análises rápidas em dados preparados para consulta.",
}


def parte1_reflexoes(doc):
    add_h1(doc, "2. Parte 1: Reflexões individuais")
    add_para(doc, "As respostas seguintes foram organizadas por estudante e por fase. Cada texto usa linguagem própria e liga as observações práticas aos conceitos estudados.")
    for name, items in reflexoes_p1.items():
        add_h2(doc, name)
        for fase, text in items:
            add_h3(doc, fase)
            add_para(doc, text)


def registo_ia(doc):
    add_h1(doc, "3. Registo de uso de IA")
    add_para(doc, "A IA foi usada como apoio técnico. O grupo validou, corrigiu e adaptou as respostas antes de integrar qualquer solução no projecto.")
    rows = [
        ("1", "Gerar o script mercadokwanza.sql com esquema, procedures e dados angolanos.", "A IA sugeriu tabelas, chaves, procedures com WHILE e dados realistas.", "O grupo tornou o dataset determinístico e validou as contagens."),
        ("2", "Montar três nós MySQL e um MongoDB em Docker Compose.", "A IA propôs um compose inicial com Master, slaves e MongoDB.", "O grupo ajustou volumes, healthchecks, portas e estratégia de carga idêntica nos três nós."),
        ("3", "Criar transacao.py com 2PC simplificado.", "A IA devolveu uma versão próxima do guião.", "O grupo corrigiu o INSERT em ITEM_VENDA, adicionou logs, FALHA_SIMULADA e UTF-8."),
        ("4", "Diagnosticar acentos corrompidos após carregar o SQL.", "A IA apontou dupla codificação no entrypoint do MySQL.", "O grupo aplicou skip-character-set-client-handshake e confirmou por HEX."),
        ("5", "Revisão adversarial dos scripts antes da execução.", "A IA apontou riscos de corrida e falhas silenciosas.", "O grupo reforçou setup_replicacao.sh com espera por tabela semeada e trap ERR."),
        ("6", "Implementar o Cenário B do Problema 3.", "A IA sugeriu migrar clientes com vendas embutidas e comparar consultas.", "O grupo optimizou a migração, mediu com aquecimento e confirmou que MySQL e MongoDB dão o mesmo top 10."),
    ]
    add_simple_table(doc, ["N.º", "Prompt resumido", "Resposta da IA", "Correcção ou validação do grupo"], rows, [0.35, 1.85, 2.0, 2.3], font_size=8)


def parte2_impl(doc):
    add_h1(doc, "4. Parte 2: Implementação do Cenário B")
    add_para(doc, "O cenário atribuído ao Grupo 6 consiste em migrar CLIENTE e VENDA para o MongoDB como documentos embutidos, colocando a lista de vendas dentro de cada cliente. O objectivo é comparar a consulta de top 10 clientes por número de compras no MySQL e no MongoDB.")
    add_h2(doc, "Modelo de documento")
    add_para(doc, "Cada documento da colecção clientes tem id, nome, nif, provincia_id, telefone, activo e um array vendas. Cada venda embutida contém id, loja_id, data_venda e total.")
    add_simple_table(doc, ["Componente", "Implementação"], [
        ("Script", "scripts/migracao_clientes.py"),
        ("Colecção MongoDB", "mercadokwanza.clientes"),
        ("Estratégia de migração", "Duas consultas ao MySQL, uma para clientes e outra para vendas, com agrupamento em memória."),
        ("Conversões", "Decimal para float e datetime para string, garantindo compatibilidade com BSON."),
        ("Verificação", "Comparação do top 10 produzido por MongoDB e MySQL."),
    ], [2.0, 4.5])

    add_h2(doc, "Consultas comparadas")
    add_simple_table(doc, ["Sistema", "Consulta lógica"], [
        ("MongoDB", "Projecta id, nome e n_vendas com $size sobre o array vendas, ordena por n_vendas de forma descendente e limita a 10 resultados."),
        ("MySQL", "Usa LEFT JOIN entre CLIENTE e VENDA, agrupa por cliente, conta as vendas e ordena por n_vendas de forma descendente."),
    ], [1.4, 5.1])


def parte2_analise(doc):
    add_h1(doc, "5. Parte 2: Análise comparativa e Teorema CAP")
    add_h2(doc, "Carimbos do Cenário B")
    add_simple_table(doc, ["Registo", "Valor obtido"], [
        ("Clientes migrados com vendas embutidas", "5000 clientes e 30000 vendas"),
        ("Tempo de migração", "Cerca de 918 ms"),
        ("Tempo consulta MongoDB, melhor de 5", "23,26 ms"),
        ("Tempo consulta MySQL, melhor de 5", "41,5 ms"),
        ("Sistema mais rápido nesta consulta", "MongoDB, cerca de 1,8 vezes"),
        ("Cliente com mais compras no MySQL", "id 4362, Natália Fernandes, 17 compras"),
        ("Cliente com mais compras no MongoDB", "id 4362, Natália Fernandes, 17 compras"),
        ("Top 10 idêntico", "Sim"),
    ], [2.65, 3.85])

    add_h2(doc, "Tabela comparativa")
    add_simple_table(doc, ["Critério", "MySQL com Master e Slaves", "MongoDB standalone"], [
        ("Modelo de dados", "Relacional, com tabelas normalizadas, chaves estrangeiras e JOINs.", "Documental, com BSON e dados embutidos no documento."),
        ("Transações ACID", "Suportadas pelo InnoDB, incluindo transações multi statement.", "Atómico ao nível do documento. Transações multi documento existem, mas não foram usadas neste cenário."),
        ("Escalabilidade horizontal", "Escala leituras com slaves, mas concentra escritas no Master.", "Tem suporte nativo para sharding quando configurado em cluster."),
        ("Posição no CAP", "Tende para CP nesta arquitectura, pois as escritas param se o Master cair e não há failover automático.", "Standalone não testa partições. Na prática comporta-se como CA enquanto o nó estiver disponível."),
        ("Consistência", "Forte no Master e eventual nos slaves, dependendo do atraso de replicação.", "Forte num único nó, sem divergência entre réplicas."),
        ("Agregações", "Boa capacidade, mas esta consulta paga o custo do JOIN e do GROUP BY.", "Mais rápida neste teste, porque as vendas já estão junto do cliente e o $size é directo."),
        ("Recomendação", "Melhor para OLTP, vendas, stock e integridade transaccional.", "Útil para relatórios e consultas analíticas sobre dados preparados."),
    ], [1.45, 2.5, 2.55], font_size=8)


def parte2_reflexoes(doc):
    add_h1(doc, "6. Parte 2: Reflexões individuais")
    for name, text in reflexoes_p2.items():
        add_h2(doc, name)
        add_para(doc, text)


def observacao(doc):
    add_h1(doc, "7. Preparação para observação crítica")
    add_para(doc, "Como o Grupo 6 trabalhou o Cenário B do Problema 3, a observação crítica deve comparar este cenário com o Cenário A, onde VENDA e ITEM_VENDA são migradas para MongoDB.")
    add_h2(doc, "Duas diferenças técnicas a apresentar")
    add_simple_table(doc, ["Diferença", "Explicação"], [
        ("Eixo de embutimento", "No Cenário A, os itens ficam dentro da venda. No Cenário B, as vendas ficam dentro do cliente. Cada escolha acelera perguntas diferentes."),
        ("Tamanho do documento", "No Cenário A, uma venda costuma ter poucos itens. No Cenário B, um cliente pode acumular muitas vendas ao longo do tempo, aumentando o risco de documentos grandes."),
    ], [2.0, 4.5])
    add_h2(doc, "Três perguntas para o grupo defensor do Cenário A")
    add_simple_table(doc, ["N.º", "Pergunta"], [
        ("1", "Como garantiram que a medição de tempo não foi influenciada apenas por cache ou por uma execução isolada?"),
        ("2", "Que índices criariam no MongoDB se a consulta por loja ou por produto passasse a ser executada todos os dias?"),
        ("3", "Se os dados mudassem durante a migração, como manteriam consistência entre MySQL e MongoDB?"),
    ], [0.6, 5.9])


def dificuldades_conclusao(doc):
    add_h1(doc, "8. Dificuldades e resolução")
    add_simple_table(doc, ["Dificuldade", "Resolução aplicada"], [
        ("Porta 3306 ocupada no anfitrião", "Foi criado um override local para publicar Luanda em 13306 nesta máquina, mantendo 3306 no compose versionado."),
        ("Acentos corrompidos ao carregar o SQL", "Foi aplicada a flag skip-character-set-client-handshake nos três nós e o resultado foi confirmado por HEX."),
        ("Bug no INSERT em ITEM_VENDA do exemplo do guião", "A query foi reescrita como uma única string SQL com tuplo de parâmetros."),
        ("Saída problemática no Windows por causa de cp1252", "Os scripts Python passaram a reconfigurar stdout e stderr para UTF-8 e a usar marcadores ASCII."),
        ("Condição de corrida na replicação", "O setup_replicacao.sh espera por ligação TCP e por tabela já semeada antes de configurar os slaves."),
    ], [2.35, 4.15])

    add_h1(doc, "9. Conclusão")
    add_para(doc, "O laboratório permitiu transformar conceitos de bases de dados distribuídas em testes concretos. A equipa começou por construir um dataset comum, depois levantou um ambiente com três nós MySQL e um MongoDB, validou fragmentação, configurou replicação, simulou falha do Master e implementou uma transação distribuída com ROLLBACK. A parte mais importante foi perceber que uma arquitectura distribuída não é apenas ter vários contentores: é preciso controlar consistência, persistência, replicação, falhas e a forma como os dados são consultados.")
    add_para(doc, "No cenário do Grupo 6, a migração de CLIENTE e VENDA para MongoDB mostrou que um modelo documental pode ser mais rápido quando os dados são preparados para a pergunta certa. Ao mesmo tempo, o grupo percebeu que este ganho tem custos, como o crescimento dos documentos e a duplicação de dados. A recomendação final para o MercadoKwanza é uma arquitectura híbrida: MySQL como sistema transaccional principal e MongoDB como camada analítica para relatórios específicos.")

    add_h1(doc, "10. Repositório GitHub")
    add_para(doc, "Repositório público: https://github.com/Kingzincx/bd2-lab2-grupo-6")
    add_para(doc, "O repositório contém README, docker-compose.yml, scripts, datasets, evidências em resultados e este relatório em DOCX e PDF.")

    add_h1(doc, "11. Referências")
    refs = [
        "Brewer, E. A. (2000). Towards robust distributed systems. ACM PODC.",
        "Gilbert, S., & Lynch, N. (2002). Brewer's conjecture and the feasibility of consistent, available, partition-tolerant web services. ACM SIGACT News, 33(2).",
        "Gray, J., & Lamport, L. (2006). Consensus on transaction commit. ACM Transactions on Database Systems, 31(1), 133 a 160.",
        "Kleppmann, M. (2017). Designing data-intensive applications. O'Reilly Media.",
        "Özsu, M. T., & Valduriez, P. (2020). Principles of distributed database systems (4.ª ed.). Springer.",
        "Oracle. (2024). MySQL 8.0 reference manual. https://dev.mysql.com/doc/refman/8.0/en/",
        "MongoDB, Inc. (2024). MongoDB manual 7.0. https://www.mongodb.com/docs/manual/",
    ]
    for ref in refs:
        add_para(doc, ref, after=3)


def main():
    doc = Document()
    configure_document(doc)
    cover(doc)
    toc(doc)
    parte1_resultados(doc)
    add_page_break(doc)
    parte1_reflexoes(doc)
    add_page_break(doc)
    registo_ia(doc)
    add_page_break(doc)
    parte2_impl(doc)
    parte2_analise(doc)
    add_page_break(doc)
    parte2_reflexoes(doc)
    observacao(doc)
    dificuldades_conclusao(doc)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
