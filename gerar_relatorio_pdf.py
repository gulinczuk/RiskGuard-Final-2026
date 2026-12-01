"""
gerar_relatorio_pdf.py - Passo 6: relatorio tecnico em PDF (ML & Modelling)
Projeto: RiskGuard | Autor: Gustavo Pugas Linczuk - RM573087
Uso: python treinar_modelos.py && python gerar_relatorio_pdf.py
EDITE os campos marcados com [PREENCHER] na secao CONFIG antes de gerar a versao final.
"""
import os, json
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image,
                                Table, TableStyle, PageBreak, KeepTogether, Preformatted)
from reportlab.graphics.shapes import Drawing, Polygon, Rect, String

# ------------------------------ CONFIG
AUTOR = "Gustavo Pugas Linczuk"; RM = "RM573087"
DISCIPLINA = "Machine Learning & Modelling"
GITHUB = "https://github.com/gulinczuk/RiskGuard-Final-2026"
SPRINT3 = ("Na Sprint 3 (3º entregável de Machine Learning & Modelling, em grupo com Lucas Lopes Arias e Gustavo Lino) foi desenvolvida a etapa de "
           "modelagem do CRISP-DM para um problema de <b>risco de crédito</b>: predição de inadimplência em crédito pessoal, com 1.500 registros simulados e 11 variáveis. "
           "Foram treinados Regressão Logística, Random Forest e KNN, com holdout estratificado 80/20, class_weight='balanced' para o desbalanceamento (~70/30), "
           "ajuste de hiperparâmetros por GridSearchCV (5 folds, otimizando F1-score) e interpretação por importância de variáveis e coeficientes. "
           "A Regressão Logística teve o melhor equilíbrio entre Precision e Recall. Repositório: github.com/gulinczuk/entregavel-ML-sprint3. "
           "<b>Nesta Sprint 4, o autor deu continuidade ao projeto individualmente</b>, pois os demais integrantes não permaneceram no grupo.")
LOGO_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "riskguard_logo.png")  # opcional
# ------------------------------
BASE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(BASE, "resultados")
PRETO, VERM, CINZA = colors.HexColor("#050505"), colors.HexColor("#DE1125"), colors.HexColor("#8A8A8A")
tab = pd.read_csv(os.path.join(R, "comparacao_modelos.csv"))
abl = pd.read_csv(os.path.join(R, "ablacao_variaveis.csv"), index_col=0)
imp = pd.read_csv(os.path.join(R, "importancia_permutacao_rf.csv"), index_col=0).iloc[:, 0]
eq = pd.read_csv(os.path.join(R, "loeo_por_equipamento_rf.csv"), index_col=0).iloc[:, 0]
tun = pd.read_csv(os.path.join(R, "tuning_aninhado.csv")).set_index("Modelo")
lim = pd.read_csv(os.path.join(R, "limiar_alto.csv")).set_index("limiar")
reg = pd.read_csv(os.path.join(R, "regressao_score.csv")).set_index("Modelo")
aj = json.load(open(os.path.join(R, "ajuste_resumo.json"), encoding="utf-8"))
T_OPT = aj["limiar_otimo"]

H1 = ParagraphStyle("H1", fontName="Helvetica-Bold", fontSize=15, leading=18, spaceBefore=10, spaceAfter=2, textColor=PRETO)
H2 = ParagraphStyle("H2", fontName="Helvetica-Bold", fontSize=11, leading=14, spaceBefore=8, spaceAfter=3, textColor=PRETO)
P = ParagraphStyle("P", fontName="Helvetica", fontSize=9.6, leading=13.4, alignment=TA_JUSTIFY, spaceAfter=5)
LEG = ParagraphStyle("LEG", parent=P, fontSize=8.4, leading=11, textColor=colors.HexColor("#333333"), spaceAfter=8)
BUL = ParagraphStyle("BUL", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)
CELL = ParagraphStyle("CELL", fontName="Helvetica", fontSize=7.8, leading=9.6)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")

def h1(t):  # titulo preto com barra vermelha
    return [Paragraph(t.upper(), H1), Table([[""]], colWidths=[17*cm], rowHeights=[3], style=[("BACKGROUND", (0,0), (-1,-1), VERM)]), Spacer(1, 5)]
def bul(items): return [Paragraph(t, BUL, bulletText="\u2022") for t in items]
def pct(v): return f"{v*100:.1f}%".replace(".", ",")
def fig(nome, w, legenda):
    from PIL import Image as PI
    iw, ih = PI.open(os.path.join(R, nome)).size
    return KeepTogether([Image(os.path.join(R, nome), width=w*cm, height=w*cm*ih/iw), Paragraph(legenda, LEG)])

def logo_drawing(w=5.2*cm, h=1.5*cm):
    d = Drawing(w, h); d.add(Rect(0, 0, w, h, fillColor=PRETO, strokeColor=PRETO))
    d.add(Polygon([0.45*cm, 0.2*cm, 1.45*cm, 0.2*cm, 0.95*cm, 1.25*cm], fillColor=VERM, strokeColor=colors.HexColor("#8F0000")))
    d.add(String(1.75*cm, 0.5*cm, "RISKGUARD", fontName="Helvetica-Bold", fontSize=15, fillColor=colors.white))
    return d

def pagina(c, doc):
    c.saveState(); w, h = A4
    if doc.page > 1:
        c.setFillColor(PRETO); c.rect(0, h - 1.0*cm, w, 1.0*cm, stroke=0, fill=1)
        c.setFillColor(VERM); c.rect(0, h - 1.0*cm, 0.8*cm, 1.0*cm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 9); c.drawString(1.2*cm, h - 0.65*cm, "RISKGUARD  |  Relatório Técnico de Machine Learning")
        c.setFillColor(CINZA); c.setFont("Helvetica", 8)
        c.drawCentredString(w/2, 0.9*cm, f"RiskGuard | {AUTOR} - {RM} | página {doc.page}")
    c.restoreState()

doc = BaseDocTemplate(os.path.join(BASE, "RiskGuard_Relatorio_ML_Sprint4.pdf"), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                      topMargin=1.9*cm, bottomMargin=1.8*cm, title="RiskGuard - Relatório Técnico de Machine Learning",
                      author=f"{AUTOR} - {RM}", subject="Sompo Seguros - Challenge Sprint 4")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(2*cm, 1.8*cm, 17*cm, 29.7*cm - 3.7*cm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=pagina)])
S = []

# ------------------------------ CAPA
S += [Spacer(1, 2.5*cm)]
def _logo():
    from PIL import Image as PI
    w, h = PI.open(LOGO_PNG).size; larg = 6.5*cm
    im = Image(LOGO_PNG, width=larg, height=larg*h/w); im.hAlign = 'LEFT'; return im
S.append(_logo() if os.path.exists(LOGO_PNG) else logo_drawing())
S += [Spacer(1, 1.2*cm),
      Paragraph("PREVISÃO DE RISCO EM EQUIPAMENTOS AGRÍCOLAS COM MACHINE LEARNING", ParagraphStyle("T", fontName="Helvetica-Bold", fontSize=24, leading=28)),
      Spacer(1, 6), Table([[""]], colWidths=[6*cm], rowHeights=[5], style=[("BACKGROUND", (0,0), (-1,-1), VERM)]), Spacer(1, 10),
      Paragraph("Relatório técnico - comparação de modelos, validação e lições aprendidas", ParagraphStyle("S", fontName="Helvetica", fontSize=12, leading=16, textColor=colors.HexColor("#333333"))),
      Spacer(1, 1.6*cm)]
for l in [f"<b>Autor:</b> {AUTOR} - {RM}", f"<b>Disciplina:</b> {DISCIPLINA}", "<b>Cliente:</b> Sompo Seguros - Challenge Sprint 4 (FIAP)",
          "<b>Data:</b> 30/11/2026", f"<b>Repositório:</b> {GITHUB}"]:
    S.append(Paragraph(l, ParagraphStyle("C", parent=P, fontSize=11, leading=17, alignment=0)))
S.append(PageBreak())

# ------------------------------ 1. PROBLEMA E SOLUÇÃO
S += h1("1. Problema e solução")
S.append(Paragraph("<b>Problema.</b> Quebras de tratores, colheitadeiras, pulverizadores, plantadeiras e pivôs de irrigação causam paradas na safra, "
    "custos de reparo e sinistros cobertos pela seguradora. Muitas falhas são precedidas por sinais mensuráveis: temperatura do motor elevada, vibração anormal, "
    "queda de pressão do óleo e excesso de horas sem manutenção. Hoje, esses sinais costumam ser observados tarde ou de forma subjetiva.", P))
S.append(Paragraph("<b>Solução (RiskGuard).</b> Sensores IoT coletam as leituras de cada equipamento; o sistema valida os dados, calcula um <b>score de risco (0-100)</b> "
    "e o classifica em <b>BAIXO (&lt; 40), MEDIO (40 a 69,99) ou ALTO (&gt;= 70)</b>, disparando alerta preventivo quando o risco é ALTO. "
    "O score é uma média ponderada fixa (40% temperatura, 30% vibração, 20% pressão do óleo invertida, 10% horas desde a manutenção).", P))
S.append(Paragraph("<b>Papel do Machine Learning.</b> Este relatório investiga se um modelo treinado consegue <b>prever a classe de risco diretamente das leituras brutas</b>, "
    "sem conhecer as fórmulas do score. A pergunta prática é: um modelo aprendido reproduz bem a regra de negócio, e em quais condições ele se torna útil como "
    "complemento (por exemplo, quando a regra não está disponível, quando se quer um segundo parecer ou como base para detecção de anomalias)?", P))
S.append(Paragraph("<b>Importante (transparência).</b> Neste projeto a classe de risco é <i>derivada</i> do score por regra determinística; não existe rótulo externo de sinistros reais. "
    "Portanto, as métricas abaixo medem <b>o quanto o modelo aprende a regra</b>, e não a capacidade de prever sinistros reais. Esta limitação é discutida na seção 5.", P))

# ------------------------------ 2. DADOS E MODELAGEM
S += h1("2. Dados e modelagem")
S.append(Paragraph("<b>Base de dados.</b> Dados 100% sintéticos, gerados de forma reprodutível (semente 241) a partir de três perfis de saúde: saudável (3 equipamentos), "
    "atenção (4) e crítico (3). São 5 clientes, 10 equipamentos, 10 sensores e <b>600 medições válidas</b> (60 por equipamento, uma a cada 4 horas). "
    "Cada medição tem 5 variáveis de entrada: temperatura_motor (°C), vibracao (mm/s), pressao_oleo (bar), umidade (%) e horas_desde_manutencao.", P))
S.append(fig("g1_classes.png", 9.5, "<b>Figura 1.</b> Distribuição das classes: 243 BAIXO (40,5%), 189 MEDIO (31,5%) e 168 ALTO (28,0%). "
    "As classes são razoavelmente balanceadas, de modo que a acurácia é interpretável, mas usamos também F1 macro e recall de ALTO."))
S.append(Paragraph("<b>Preparação e prevenção de vazamento.</b> A coluna <i>score</i> <b>não</b> é usada como variável de entrada, pois a classe é função direta dele (usá-lo daria acurácia "
    "de 100% sem aprendizado algum). Leituras inválidas (fora dos limites físicos, ausentes ou não numéricas) já são rejeitadas antes da classificação e não entram no treino. "
    "Modelos sensíveis à escala (Regressão Logística, KNN e MLP) usam padronização (StandardScaler) dentro de um pipeline, ajustada somente nos dados de treino.", P))
S.append(Paragraph("<b>Modelos comparados.</b>", P))
S += bul(["<b>Baseline:</b> sempre prevê a classe majoritária (piso de referência).",
          "<b>Regra Lambda:</b> aplica os limiares simplificados da AWS (&lt; 85 / 85-100 / &gt; 100 °C) a uma única leitura de temperatura; é o ponto de comparação 'sem ML' já existente no projeto.",
          "<b>Regressão Logística, KNN (k=7), Árvore de Decisão (profundidade 4):</b> modelos simples e/ou explicáveis.",
          "<b>Random Forest (300 árvores), Gradient Boosting e MLP (32-16):</b> modelos mais flexíveis."])
S.append(Spacer(1, 4))
S.append(Paragraph("<b>Protocolo de validação.</b> Usamos duas validações complementares: (A) <b>hold-out estratificado 70/30</b> (420 treino / 180 teste), "
    "que mede o ajuste ao padrão; e (B) <b>leave-one-equipment-out (LOEO)</b>, em que o modelo é treinado em 9 equipamentos e testado no equipamento deixado de fora, "
    "repetido 10 vezes. A validação LOEO é mais exigente e mais realista, porque medições consecutivas do mesmo equipamento são muito parecidas e um split aleatório "
    "tende a ser otimista. Reportamos ainda a validação cruzada estratificada de 5 dobras (média e desvio).", P))

# ------------------------------ 3. RESULTADOS
S += h1("3. Resultados e métricas")
hdr = ["Modelo", "Acurácia\nhold-out", "F1 macro\nhold-out", "Recall ALTO\nhold-out", "CV-5\n(média ± dp)", "Acurácia\nLOEO", "F1 macro\nLOEO", "Recall ALTO\nLOEO"]
rows = [[Paragraph(f"<b>{h.replace(chr(10), '<br/>')}</b>", ParagraphStyle("h", parent=CELL, textColor=colors.white, alignment=1)) for h in hdr]]
for _, r in tab.iterrows():
    cv = "-" if pd.isna(r["CV-5 acuracia media"]) else f"{pct(r['CV-5 acuracia media'])} ± {r['CV-5 desvio']*100:.1f}".replace(".", ",")
    rows.append([Paragraph(r["Modelo"].replace("Acuracia", "Acurácia").replace("Arvore de Decisao", "Árvore de Decisão").replace("Regressao Logistica", "Regressão Logística").replace("(so temperatura)", "(só temperatura)").replace("prof.", "prof."), CELLB),
                 pct(r["Acuracia (hold-out)"]), pct(r["F1 macro (hold-out)"]), pct(r["Recall ALTO (hold-out)"]), cv,
                 pct(r["LOEO acuracia"]), pct(r["LOEO F1 macro"]), pct(r["LOEO recall ALTO"])])
t = Table(rows, colWidths=[4.2*cm, 1.75*cm, 1.75*cm, 1.95*cm, 2.1*cm, 1.75*cm, 1.75*cm, 1.95*cm], repeatRows=1)
best = tab["LOEO acuracia"].idxmax()
t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), PRETO), ("FONTNAME", (0,1), (-1,-1), "Helvetica"), ("FONTSIZE", (0,0), (-1,-1), 7.8),
    ("ALIGN", (1,0), (-1,-1), "CENTER"), ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F3F3")]),
    ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#CCCCCC")), ("BACKGROUND", (0, best+1), (-1, best+1), colors.HexColor("#FBE3E5"))]))
S.append(t)
S.append(Paragraph("<b>Tabela 1.</b> Comparação dos modelos com hiperparâmetros padrão (linha destacada = melhor acurácia em LOEO). O desempenho do baseline em LOEO (10,5%) é um artefato esperado: "
    "ao retirar um equipamento de perfil homogêneo, a classe majoritária do treino deixa de coincidir com a do teste; use o valor do hold-out (40,6%) como piso de referência.", LEG))
S.append(fig("g2_comparacao.png", 12.5, "<b>Figura 2.</b> F1 macro por modelo nas duas validações. Todos os modelos treinados ficam entre 91% e 98% e superam com folga a regra só de temperatura (cerca de 81%). "
    "A queda do hold-out para o LOEO é pequena (no máximo cerca de 3 pontos percentuais), indicando que os modelos generalizam para equipamentos novos."))
L = tab.set_index("Modelo")
S.append(Paragraph("<b>Principais achados.</b>", P))
S += bul([f"<b>Ganho sobre a regra simples:</b> a Regra Lambda (só temperatura) atinge {pct(L.loc['Regra Lambda (so temperatura)','LOEO acuracia'])} em LOEO; a Regressão Logística chega a {pct(L.loc['Regressao Logistica','LOEO acuracia'])} e o MLP a {pct(L.loc['MLP (32-16)','LOEO acuracia'])}. "
          "Usar as quatro variáveis relevantes eleva a acurácia em cerca de 15 a 17 pontos percentuais.",
          f"<b>Melhor generalização (hiperparâmetros padrão):</b> MLP ({pct(L.loc['MLP (32-16)','LOEO acuracia'])}) e Regressão Logística ({pct(L.loc['Regressao Logistica','LOEO acuracia'])}). O Random Forest foi o melhor no hold-out ({pct(L.loc['Random Forest','Acuracia (hold-out)'])}), "
          f"mas caiu para {pct(L.loc['Random Forest','LOEO acuracia'])} em LOEO. Com apenas 600 linhas e desvios de 1 a 3 p.p. na validação cruzada, as diferenças entre os três ou quatro melhores modelos <b>não são estatisticamente conclusivas</b>.",
          "<b>Segurança operacional:</b> o recall da classe ALTO é de 97,6% a 100% em todos os modelos treinados (98,8% ou mais nos modelos recomendados), ou seja, quase nenhum equipamento crítico passa despercebido. Esse é o indicador mais relevante para a Sompo, pois um falso negativo em ALTO é o erro mais custoso."])
S.append(fig("g3_confusao.png", 7.0, "<b>Figura 3.</b> Matriz de confusão do Random Forest em LOEO. Os erros se concentram entre classes vizinhas (BAIXO/MEDIO e MEDIO/ALTO), perto das fronteiras 40 e 70 do score; "
    "não há confusão direta entre BAIXO e ALTO."))
S.append(Paragraph("<b>Quais variáveis importam?</b> A importância por permutação (Figura 4) mostra que vibração, horas desde a manutenção e temperatura dominam, seguidas pela pressão do óleo; "
    "a <b>umidade tem importância nula</b> (não faz parte do score). Isso é coerente com as regras e valida que os modelos aprenderam o padrão certo, e não ruído. "
    f"A ablação confirma: remover a umidade não piora o Random Forest em LOEO ({pct(abl.loc['Todas as 5 variaveis','loeo'])} com todas as variáveis vs {pct(abl.loc['Sem umidade','loeo'])} sem umidade), "
    f"enquanto usar somente temperatura derruba a acurácia para {pct(abl.loc['So temperatura','loeo'])}.", P))
S.append(fig("g4_importancia.png", 10.5, "<b>Figura 4.</b> Importância por permutação (Random Forest, conjunto de teste). Vibração (0,28), horas (0,23) e temperatura (0,22) lideram; umidade é ~0. "
    "Recomendação operacional: priorizar a instrumentação de vibração, que é o sinal individual mais informativo."))
S.append(fig("g5_loeo_equipamento.png", 11.5, f"<b>Figura 5.</b> Acurácia do Random Forest ao deixar cada equipamento de fora do treino. O pior caso é o EQP-002 ({pct(eq['EQP-002'])}), um equipamento do perfil 'atenção', "
    "cujas leituras ficam próximas à fronteira BAIXO/MEDIO; os equipamentos críticos (EQP-003, 007 e 008, em vermelho) ficam acima de 91%."))
S.append(Paragraph("<b>Modelo interpretável.</b> A árvore de decisão de profundidade 4 (92,2% de acurácia no hold-out) aprendeu regras legíveis, como: <i>horas desde a manutenção &gt; 378 e vibração &gt; 17,8 mm/s "
    "e temperatura &gt; 90,8 °C resulta em ALTO</i>. Isso permite explicar o alerta a um gestor de frota sem recorrer ao modelo mais complexo (regras completas em <i>resultados/arvore_regras.txt</i>).", P))

def _tab(rows, widths, destaque=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0,0), (-1,0), PRETO), ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("ALIGN", (1,0), (-1,-1), "CENTER"),
          ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F3F3")]),
          ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#CCCCCC"))]
    if destaque is not None: st.append(("BACKGROUND", (0, destaque), (-1, destaque), colors.HexColor("#FBE3E5")))
    t.setStyle(TableStyle(st)); return t
_hd = lambda h: Paragraph(f"<b>{h}</b>", ParagraphStyle("hh", parent=CELL, textColor=colors.white, alignment=1))
_nm = {"Regressao Logistica": "Regressão Logística", "Arvore de Decisao": "Árvore de Decisão"}
def _hp(txt):
    d = json.loads(txt); return ", ".join(f"{k}={('×'.join(map(str, v)) if isinstance(v, list) else v)}" for k, v in d.items())

S.append(Paragraph("Ajuste de hiperparâmetros (GridSearchCV aninhado)", H2))
S.append(Paragraph("Seguindo a abordagem elogiada na Sprint 3, os seis modelos passaram por <b>GridSearchCV otimizando o F1 macro</b>. A diferença é que aqui o ajuste é <b>aninhado</b>: "
    "para cada equipamento deixado de fora (laço externo, LOEO), os hiperparâmetros são escolhidos apenas nos outros nove, com validação interna por grupos de equipamentos (GroupKFold, 3 dobras). "
    "Assim, a métrica reportada nunca vê o equipamento usado no teste e não é inflada pela própria busca.", P))
_r = [[_hd(h) for h in ["Modelo", "Acurácia\npadrão", "Acurácia\najustado", "F1 macro\najustado", "Recall ALTO\najustado", "Melhores hiperparâmetros"]]]
_ord = tun["Acc ajustado"].sort_values(ascending=False).index.tolist()
for n in _ord:
    r = tun.loc[n]; _r.append([Paragraph(_nm.get(n, n), CELLB), pct(r["Acc padrao"]), pct(r["Acc ajustado"]), pct(r["F1 ajustado"]), pct(r["Recall ALTO ajustado"]), Paragraph(_hp(r["Melhores hiperparametros (busca final)"]), CELL)])
S.append(_tab(_r, [3.3*cm, 1.9*cm, 1.9*cm, 1.9*cm, 2.2*cm, 5.8*cm], destaque=1))
_g = tun.loc["Regressao Logistica"]
S.append(Paragraph(f"<b>Tabela 3.</b> Desempenho em leave-one-equipment-out com hiperparâmetros padrão e ajustados (estimativa aninhada). Hiperparâmetros da coluna final: busca final nos 600 dados. "
    f"<b>Interpretação:</b> só a Regressão Logística ganhou de forma material, de {pct(_g['Acc padrao'])} para {pct(_g['Acc ajustado'])}: com C=100 a regularização praticamente some, o que faz sentido porque o score é, por construção, "
    "uma combinação quase linear das variáveis. Nos demais modelos as variações ficam em torno de 1 ponto percentual, para cima ou para baixo, ou seja, o ajuste não mudou o resultado de forma relevante.", LEG))

S.append(Paragraph("Ajuste do limiar de decisão para a classe ALTO", H2))
_p5, _po = lim.loc[0.5], lim.loc[T_OPT]
S.append(Paragraph(f"Como o recall de ALTO é o indicador mais importante para a seguradora, o limiar padrão de 0,5 foi revisto. Com a Regressão Logística ajustada, o alerta ALTO é emitido quando a probabilidade estimada de ALTO é maior ou igual ao limiar; "
    f"caso contrário, vale a classe mais provável entre BAIXO e MEDIO. No limiar 0,5 há {int(_p5['falsos_negativos'])} ALTO não detectados e {int(_p5['falsos_alarmes'])} falsos alarmes (precision e recall de {pct(_p5['recall_ALTO'])}). "
    f"Assumindo, a título de <b>hipótese ilustrativa</b>, que perder um equipamento ALTO custa 5 vezes mais que um falso alarme, o limiar de menor custo é <b>{T_OPT:.2f}</b>: "
    f"{int(_po['falsos_negativos'])} ALTO não detectados, {int(_po['falsos_alarmes'])} falsos alarmes (recall {pct(_po['recall_ALTO'])}, precision {pct(_po['precision_ALTO'])}).", P))
S.append(fig("g6_limiar.png", 11.5, f"<b>Figura 6.</b> Trade-off entre Precision e Recall de ALTO conforme o limiar (previsões fora da amostra, LOEO). Baixar o limiar de 0,5 para {T_OPT:.2f} elimina os {int(_p5['falsos_negativos'])} ALTO perdidos ao custo de "
    f"{int(_po['falsos_alarmes'] - _p5['falsos_alarmes'])} falsos alarmes adicionais; acima de 0,7 o recall cai gradualmente, para cerca de 95%, sem ganho relevante de precision. O eixo vertical começa em 90% para evidenciar as diferenças. A razão de custo 5:1 é uma suposição: a Sompo deve substituí-la por custos reais de sinistro e de inspeção."))

_k = []
_k.append(Paragraph("Score contínuo (regressão, 0-100)", H2))
_k.append(Paragraph("A proposta do CS1 previa combinar classificação com um <b>score contínuo</b> para priorizar e ranquear equipamentos. Foram testados três regressores para prever o score diretamente das leituras brutas "
    "(avaliação LOEO); a classe também foi derivada do score previsto pelos mesmos cortes 40 e 70.", P))
_r = [[_hd(h) for h in ["Regressor", "MAE\n(pontos)", "RMSE\n(pontos)", "R<super>2</super>", "Acurácia da\nclasse derivada", "Recall ALTO\nderivado"]]]
for n, r in reg.iterrows():
    _r.append([Paragraph(n.replace("Regressao Linear", "Regressão Linear"), CELLB), f"{r['MAE']:.2f}".replace(".", ","), f"{r['RMSE']:.2f}".replace(".", ","), f"{r['R2']:.4f}".replace(".", ","), pct(r["Acuracia da classe derivada"]), pct(r["Recall ALTO derivado"])])
_k.append(_tab(_r, [5.0*cm, 2.0*cm, 2.0*cm, 2.0*cm, 3.0*cm, 3.0*cm]))
_b = reg["MAE"].idxmin()
_k.append(Paragraph(f"<b>Tabela 4.</b> Regressão do score em LOEO. <b>Interpretação:</b> o melhor regressor ({_b.replace('Regressao Linear','Regressão Linear')}) erra em média {reg.loc[_b,'MAE']:.2f} ponto em uma escala de 0 a 100 (R<super>2</super> = {reg.loc[_b,'R2']:.3f}) e, ao reaplicar os cortes, "
    f"acerta {pct(reg.loc[_b,'Acuracia da classe derivada'])} das classes. Como o score é calculado por uma fórmula quase linear, o modelo linear é o mais adequado; os erros se concentram perto das fronteiras 40 e 70.".replace(".", ",", 0), LEG))
S.append(KeepTogether(_k))
S.append(fig("g7_regressao.png", 8.0, "<b>Figura 7.</b> Score previsto versus score real (LOEO). Os pontos seguem a diagonal; as linhas tracejadas marcam os cortes 40 e 70. Os poucos desvios ficam junto aos cortes, onde um erro de 1 ou 2 pontos troca a classe."))

S.append(Paragraph("<b>Modelo recomendado.</b> Para uso explicável, recomenda-se a <b>Regressão Logística ajustada (C=100)</b>: melhor resultado aninhado "
    f"({pct(_g['Acc ajustado'])} de acurácia em LOEO, recall de ALTO de {pct(_g['Recall ALTO ajustado'])}), coeficientes interpretáveis e treino instantâneo, operando com o limiar {T_OPT:.2f} para o alerta ALTO. "
    f"O <b>MLP</b> ({pct(tun.loc['MLP','Acc ajustado'])} aninhado) fica como candidato para o Passo 7. Os modelos finais estão salvos em <i>resultados/*.joblib</i> "
    "(a Regressão Logística ajustada, com o limiar, em <i>modelo_risco_logreg_ajustado.joblib</i>).", P))

# ------------------------------ 4. EVOLUÇÃO
S += h1("4. Evolução desde a Sprint 3")
S.append(Paragraph(SPRINT3, P))
_c = lambda t, b=False: Paragraph(t, CELLB if b else CELL)
S.append(Paragraph("<b>Feedbacks recebidos e como esta sprint responde.</b> O feedback do CS2 apontou que a análise de inadimplência estava desconectada do tema da Sompo e exigiu o ajuste do tema no CS3; "
    "o CS3, apesar da nota máxima pela qualidade técnica, manteve o tema de crédito, e o avaliador recomendou realinhar dataset, alvo e interpretação ao problema do Challenge. "
    "Esta sprint corrige esse desalinhamento e incorpora as sugestões técnicas:", P))
_fb = [[_c("Feedback", True), _c("Resposta na Sprint 4", True)],
 [_c("CS2/CS3: realinhar o tema ao CS1 (equipamentos agrícolas, Sompo)"), _c("Domínio reorientado: dataset, alvo (BAIXO/MEDIO/ALTO) e interpretação tratam de risco de sinistro em equipamentos agrícolas.")],
 [_c("CS3: ajustar o limiar de classificação para priorizar o Recall"), _c("Implementado e analisado para a classe ALTO (Figura 6), com curva Precision × Recall e ponto de operação por custo.")],
 [_c("CS3: destaque para o GridSearchCV com validação cruzada e F1"), _c("Mantido e reforçado: GridSearchCV aninhado (validação por equipamento) em seis modelos (Tabela 3).")],
 [_c("CS3: validação estratificada e tratamento do desbalanceamento"), _c("Classes razoavelmente balanceadas aqui; a validação passou a ser por equipamento (LOEO), mais exigente que o holdout estratificado.")]]
_tfb = Table(_fb, colWidths=[7.0*cm, 10.0*cm], repeatRows=1)
_tfb.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#E6E6E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#CCCCCC")), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
S.append(_tfb); S.append(Spacer(1, 6))
S.append(Paragraph("<b>Continuidade e mudança de escopo.</b> A Sprint 4 aproveita o <i>método</i> da Sprint 3 (mesmos três algoritmos-base, pré-processamento dentro de pipeline, métricas por classe e interpretação de variáveis), "
    "mas aplica-o a um <b>novo domínio</b>: prevenção de sinistros agrícolas para a Sompo Seguros. Não se trata de refinar o modelo de crédito, e sim de transferir e ampliar a abordagem.", P))
S.append(Paragraph("<b>Alinhamento com a proposta do CS1.</b>", P))
_a = [[_c("Proposta do CS1", True), _c("Situação neste relatório", True)],
 [_c("Classificação de risco (alto/médio/baixo)"), _c("Atendido: 3 classes com alerta em ALTO.")],
 [_c("Regressão: score de risco 0-100"), _c("Atendido: seção 'Score contínuo' (MAE inferior a 1 ponto).")],
 [_c("Modelos: Random Forest, XGBoost, Regressão Logística, KNN"), _c("Random Forest, Regressão Logística e KNN usados. O XGBoost não foi testado: foi substituído pelo Gradient Boosting do scikit-learn, da mesma família.")],
 [_c("Variáveis ambientais, de geolocalização e de histórico (água, terreno, clima, GPS, sinistros anteriores)"), _c("<b>Não incluídas</b> nesta base. O modelo usa 5 variáveis de sensores IoT (temperatura, vibração, pressão do óleo, umidade, horas desde a manutenção). Lacuna declarada, listada em melhorias futuras.")],
 [_c("Entrega: dashboard, API REST e web app"), _c("Fora do escopo deste relatório; tratados nos demais passos do Challenge.")]]
_ta = Table(_a, colWidths=[7.0*cm, 10.0*cm], repeatRows=1)
_ta.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#E6E6E6")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#CCCCCC")), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
S.append(_ta); S.append(Paragraph("<b>Tabela 5.</b> Aderência da Sprint 4 ao que foi proposto no CS1.", LEG))
_ev = [[_c("Aspecto", True), _c("Sprint 3", True), _c("Sprint 4 (este relatório)", True)],
 [_c("Problema"), _c("Inadimplência em crédito pessoal"), _c("Risco de sinistro em equipamentos agrícolas (BAIXO/MEDIO/ALTO)")],
 [_c("Alvo"), _c("Binário (0/1), ~70/30"), _c("3 classes, 40,5% / 31,5% / 28,0%")],
 [_c("Dados"), _c("1.500 registros simulados, 11 variáveis"), _c("600 medições sintéticas de sensores, 5 variáveis, 10 equipamentos")],
 [_c("Modelos"), _c("Reg. Logística, Random Forest, KNN"), _c("Os três anteriores + Árvore de Decisão, Gradient Boosting, MLP, baseline e regra Lambda")],
 [_c("Validação"), _c("Holdout 80/20 estratificado"), _c("Holdout 70/30, CV-5 e leave-one-equipment-out (equipamento nunca visto)")],
 [_c("Tuning"), _c("GridSearchCV (5 folds, F1)"), _c("GridSearchCV aninhado (interno por grupos, externo LOEO), F1 macro, seis modelos")],
 [_c("Limiar de decisão"), _c("Padrão 0,5 (sugerido como próximo passo)"), _c("Ajustado para ALTO por custo (Figura 6)")],
 [_c("Saída"), _c("Classe (inadimplente ou não)"), _c("Classe e score contínuo 0-100")],
 [_c("Desbalanceamento"), _c("class_weight='balanced'"), _c("Não necessário (classes razoavelmente balanceadas); foco em F1 macro e recall de ALTO")],
 [_c("Interpretação"), _c("Importância da RF e coeficientes da LogReg"), _c("Importância por permutação, ablação de variáveis e árvore de regras")]]
_t = Table(_ev, colWidths=[2.8*cm, 6.0*cm, 8.2*cm], repeatRows=1)
_t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#E6E6E6")), ("VALIGN", (0,0), (-1,-1), "TOP"),
    ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#CCCCCC")), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
S.append(_t); S.append(Paragraph("<b>Tabela 2.</b> Comparação entre a Sprint 3 e a Sprint 4. Os resultados numéricos não são comparáveis entre si, pois os problemas e as bases são diferentes.", LEG))
S.append(Paragraph("<b>Avanços técnicos da Sprint 4 (verificáveis neste projeto):</b>", P))
S += bul(["<b>Base única de regras</b> (<i>regras_risco.py</i>): limites físicos, pesos, normalização, classes e regra da Lambda centralizados e cobertos por testes automatizados (todos passando).",
          "<b>Dataset ampliado e reprodutível:</b> 600 medições válidas com 3 perfis de saúde, mais 30 medições para Neo4j/DynamoDB e 7 casos de leituras inválidas para testar a validação.",
          "<b>Validação robusta:</b> além do split aleatório, validação leave-one-equipment-out para medir generalização a equipamentos novos.",
          "<b>Prevenção de vazamento de dados:</b> o score foi excluído das variáveis de entrada.",
          "<b>Comparação com baseline e com a regra existente</b>, e ablação de variáveis para justificar cada sensor.",
          "<b>Tuning aninhado, ajuste de limiar e regressão do score</b>, respondendo às sugestões do CS3 e à proposta do CS1.",
          "<b>Integração com as demais disciplinas:</b> as mesmas regras e nomes alimentam o sensor (ESP32), o notebook, o grafo Neo4j e a Step Function na AWS."])

# ------------------------------ 5. CONCLUSÃO
S += h1("5. Conclusão e melhorias futuras")
S.append(Paragraph("<b>Conclusão.</b> Modelos de Machine Learning treinados apenas com leituras brutas reproduzem a classificação de risco com 91% a 98,7% de acurácia, "
    "mesmo em equipamentos nunca vistos (98,7% na Regressão Logística ajustada), e identificam ao menos 97,6% dos casos ALTO (100% com o limiar ajustado para 0,15). Frente à regra baseada apenas em temperatura (cerca de 81%), o ganho é de 15 a 17 p.p. "
    "O principal resultado qualitativo é que os modelos 'descobriram' sozinhos quais sensores importam, o que reforça a coerência do desenho do score.", P))
S.append(Paragraph("<b>Limitações.</b>", P))
S += bul(["<b>Dados sintéticos e rótulo derivado:</b> a classe é calculada por regra; os modelos aprendem a regra, não a probabilidade real de sinistro. Em produção, a regra continua sendo a referência auditável e o modelo, um complemento.",
          "<b>Erros de borda:</b> sem ruído de rótulo, o erro residual (2% a 9%) vem das fronteiras 40 e 70, e não de falhas conceituais.",
          "<b>Amostra pequena:</b> 600 linhas e 10 equipamentos; as diferenças entre os melhores modelos estão dentro da variação da validação cruzada. Ganhos de tuning e de limiar foram medidos em dados sintéticos e podem não se repetir em dados reais.",
          "<b>Correlação com o tempo:</b> as horas desde a manutenção crescem ao longo da série de cada equipamento; em dados reais seria necessário validar por período (treino no passado, teste no futuro)."])
S.append(Paragraph("<b>Melhorias futuras.</b>", P))
S += bul(["Treinar com <b>histórico real de sinistros e manutenções corretivas</b> da Sompo, prevendo falha em horizonte de dias (rótulo externo), com métricas de custo (falso negativo vs falso positivo).",
          "Incorporar as variáveis <b>ambientais, de geolocalização e de histórico</b> previstas no CS1 (proximidade de água, terreno, clima, GPS, sinistros anteriores) e testar o XGBoost.",
          "Adicionar <b>detecção de anomalias</b> (por exemplo, Isolation Forest) para falhas fora do padrão das regras.",
          "Substituir a razão de custo hipotética (5:1) pelos custos reais de sinistro e de inspeção da Sompo ao definir o limiar; monitorar <i>drift</i> dos sensores e reexecutar o treino periodicamente.",
          "Embarcar a Regressão Logística (poucos coeficientes) no gateway do equipamento; levar o MLP para a nuvem (Passo 7)."])
S.append(Spacer(1, 6))
S.append(Paragraph("<b>Reprodutibilidade.</b> <i>python gerar_dataset.py</i> (semente 241), depois <i>python treinar_modelos.py</i>, <i>python ajuste_modelos.py</i> (tuning, limiar e regressão) e <i>python gerar_relatorio_pdf.py</i>. "
                   f"Código, dados e resultados: {GITHUB}.", P))
doc.build(S); print("PDF gerado")
