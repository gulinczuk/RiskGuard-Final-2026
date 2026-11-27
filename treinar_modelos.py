"""
treinar_modelos.py - Passo 6 (Machine Learning & Modelling)
Projeto: RiskGuard - prevencao de sinistros agricolas com IA | Cliente: Sompo Seguros
Autor: Gustavo Pugas Linczuk - RM573087

Treina e compara modelos para prever a classe de risco (BAIXO/MEDIO/ALTO) a partir das
leituras dos sensores. Duas validacoes:
  A) hold-out estratificado 70/30 (aleatorio)  -> mede ajuste ao padrao
  B) leave-one-equipment-out (10 dobras)       -> mede generalizacao p/ equipamento NUNCA visto
IMPORTANTE: 'score' NAO e usado como feature (evita vazamento: risco = f(score)).
Uso: python gerar_dataset.py && python treinar_modelos.py
"""
import json, os, warnings
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import joblib
from sklearn.model_selection import train_test_split, LeaveOneGroupOut, StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, f1_score, recall_score, confusion_matrix
from sklearn.inspection import permutation_importance
from tema_riskguard import aplicar_tema, COR_RISCO, CORES
from regras_risco import classificar_por_temperatura_media

warnings.filterwarnings("ignore")
SEED = 241
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "resultados"); os.makedirs(OUT, exist_ok=True)
CLASSES = ["BAIXO", "MEDIO", "ALTO"]
FEATS = ["temperatura_motor", "vibracao", "pressao_oleo", "umidade", "horas_desde_manutencao"]

df = pd.read_csv(os.path.join(BASE, "dados", "medicoes.csv"))
X, y, grupos = df[FEATS], df["risco"], df["id_equipamento"]
print("Dados:", df.shape, y.value_counts().to_dict())

def modelos():
    return {
        "Baseline (classe majoritaria)": DummyClassifier(strategy="most_frequent"),
        "Regra Lambda (so temperatura)": None,  # regra fixa, sem treino
        "Regressao Logistica": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=SEED)),
        "KNN (k=7)": make_pipeline(StandardScaler(), KNeighborsClassifier(7)),
        "Arvore de Decisao (prof. 4)": DecisionTreeClassifier(max_depth=4, random_state=SEED),
        "Random Forest": RandomForestClassifier(300, random_state=SEED),
        "Gradient Boosting": GradientBoostingClassifier(random_state=SEED),
        "MLP (32-16)": make_pipeline(StandardScaler(), MLPClassifier((32, 16), max_iter=2000, random_state=SEED)),
    }

def metricas(yv, yp):
    return {"acuracia": accuracy_score(yv, yp),
            "f1_macro": f1_score(yv, yp, average="macro", labels=CLASSES),
            "recall_ALTO": recall_score(yv, yp, labels=["ALTO"], average=None)[0]}

def regra_lambda(Xd):  # aplica os limiares da Lambda a UMA leitura de temperatura
    return Xd["temperatura_motor"].apply(classificar_por_temperatura_media)

# ---------------- A) hold-out estratificado
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)
resA, predsA, treinados = {}, {}, {}
for nome, m in modelos().items():
    if m is None: yp = regra_lambda(Xte)
    else:
        m.fit(Xtr, ytr); yp = m.predict(Xte); treinados[nome] = m
    resA[nome] = metricas(yte, yp); predsA[nome] = yp

# ---------------- B) leave-one-equipment-out (+ CV 5 dobras estratificada p/ media/desvio)
resB, resCV = {}, {}
logo = LeaveOneGroupOut()
skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
for nome, m in modelos().items():
    if m is None:
        yp = regra_lambda(X); resB[nome] = metricas(y, yp); resCV[nome] = (np.nan, np.nan); continue
    yp = cross_val_predict(m, X, y, cv=logo, groups=grupos); resB[nome] = metricas(y, yp)
    accs = []
    for a, b in skf.split(X, y):
        mm = modelos()[nome]; mm.fit(X.iloc[a], y.iloc[a]); accs.append(accuracy_score(y.iloc[b], mm.predict(X.iloc[b])))
    resCV[nome] = (np.mean(accs), np.std(accs))

tab = pd.DataFrame({
    "Modelo": list(resA),
    "Acuracia (hold-out)": [resA[n]["acuracia"] for n in resA],
    "F1 macro (hold-out)": [resA[n]["f1_macro"] for n in resA],
    "Recall ALTO (hold-out)": [resA[n]["recall_ALTO"] for n in resA],
    "CV-5 acuracia media": [resCV[n][0] for n in resA],
    "CV-5 desvio": [resCV[n][1] for n in resA],
    "LOEO acuracia": [resB[n]["acuracia"] for n in resA],
    "LOEO F1 macro": [resB[n]["f1_macro"] for n in resA],
    "LOEO recall ALTO": [resB[n]["recall_ALTO"] for n in resA],
}).round(4)
tab.to_csv(os.path.join(OUT, "comparacao_modelos.csv"), index=False)
print(tab.to_string(index=False))

# ---------------- ablacao: sem 'umidade' e sem 'horas' (Random Forest, hold-out e LOEO)
abl = {}
for nome, cols in {"Todas as 5 variaveis": FEATS,
                   "Sem umidade": [f for f in FEATS if f != "umidade"],
                   "Sem horas_desde_manutencao": [f for f in FEATS if f != "horas_desde_manutencao"],
                   "So temperatura": ["temperatura_motor"]}.items():
    m = RandomForestClassifier(300, random_state=SEED)
    yp = cross_val_predict(m, X[cols], y, cv=logo, groups=grupos)
    m.fit(Xtr[cols], ytr)
    abl[nome] = {"holdout": accuracy_score(yte, m.predict(Xte[cols])), "loeo": accuracy_score(y, yp)}
pd.DataFrame(abl).T.round(4).to_csv(os.path.join(OUT, "ablacao_variaveis.csv"))
print(pd.DataFrame(abl).T.round(4))

# ---------------- LOEO por equipamento (melhor modelo = RF) e erros
yp_rf = cross_val_predict(RandomForestClassifier(300, random_state=SEED), X, y, cv=logo, groups=grupos)
por_eq = df.assign(ok=(yp_rf == y)).groupby("id_equipamento")["ok"].mean().round(3)
por_eq.to_csv(os.path.join(OUT, "loeo_por_equipamento_rf.csv"))
print(por_eq.to_dict())

# ---------------- importancia (permutacao) e arvore interpretavel
rf = treinados["Random Forest"]
imp = permutation_importance(rf, Xte, yte, n_repeats=30, random_state=SEED)
imp_s = pd.Series(imp.importances_mean, index=FEATS).sort_values()
imp_s.to_csv(os.path.join(OUT, "importancia_permutacao_rf.csv"))
arv_txt = export_text(treinados["Arvore de Decisao (prof. 4)"], feature_names=FEATS)
open(os.path.join(OUT, "arvore_regras.txt"), "w", encoding="utf-8").write(arv_txt)

# ---------------- graficos (tema claro p/ PDF)
aplicar_tema(dark=False)
# 1) distribuicao de classes
fig, ax = plt.subplots(figsize=(6, 3.4))
c = y.value_counts().reindex(CLASSES)
ax.bar(c.index, c.values, color=[COR_RISCO[k] for k in c.index])
for i, v in enumerate(c.values): ax.text(i, v + 5, f"{v} ({v/len(y):.0%})", ha="center", fontsize=9)
ax.set_title("Distribuição das classes de risco (600 medições)"); ax.set_xlabel("Classe de risco"); ax.set_ylabel("Número de medições")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g1_classes.png"), dpi=200); plt.close(fig)
# 2) comparacao de modelos
fig, ax = plt.subplots(figsize=(7.2, 3.8))
nomes = [n for n in resA if n != "Baseline (classe majoritaria)"]
xs = np.arange(len(nomes)); w = 0.38
ax.bar(xs - w/2, [resA[n]["f1_macro"] for n in nomes], w, label="Hold-out 70/30", color=CORES["preto"])
ax.bar(xs + w/2, [resB[n]["f1_macro"] for n in nomes], w, label="Leave-one-equipment-out", color=CORES["vermelho"])
ax.set_xticks(xs); ax.set_xticklabels([n.replace(" (", "\n(") for n in nomes], fontsize=7)
ax.set_ylim(0, 1.18); ax.set_ylabel("F1 macro"); ax.set_title("Comparação de modelos por F1 macro"); ax.legend(fontsize=8, ncol=2, loc="upper center")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g2_comparacao.png"), dpi=200); plt.close(fig)
# 3) matriz de confusao do RF no LOEO
cm = confusion_matrix(y, yp_rf, labels=CLASSES)
fig, ax = plt.subplots(figsize=(4.4, 3.8)); ax.grid(False)
ax.imshow(cm, cmap="Greys")
for i in range(3):
    for j in range(3): ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max()/2 else "black", fontweight="bold")
ax.set_xticks(range(3)); ax.set_xticklabels(CLASSES); ax.set_yticks(range(3)); ax.set_yticklabels(CLASSES)
ax.set_xlabel("Classe prevista"); ax.set_ylabel("Classe real"); ax.set_title("Matriz de confusão - RF (LOEO)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g3_confusao.png"), dpi=200); plt.close(fig)
# 4) importancia
fig, ax = plt.subplots(figsize=(6, 3.2))
ax.barh(imp_s.index, imp_s.values, color=CORES["vermelho"]); ax.set_xlabel("Queda de acurácia ao embaralhar a variável")
ax.set_title("Importância por permutação (RF)"); ax.set_ylabel("Variavel")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g4_importancia.png"), dpi=200); plt.close(fig)
# 5) LOEO por equipamento
fig, ax = plt.subplots(figsize=(7, 3.4))
perf = pd.read_csv(os.path.join(BASE, "dados", "equipamentos.csv"))
cor_perf = {"EQP-001": "saudavel", "EQP-006": "saudavel", "EQP-009": "saudavel", "EQP-003": "critico", "EQP-007": "critico", "EQP-008": "critico"}
cols_b = [CORES["vermelho"] if cor_perf.get(e) == "critico" else (CORES["cinza"] if cor_perf.get(e) == "saudavel" else CORES["preto"]) for e in por_eq.index]
ax.bar(por_eq.index, por_eq.values, color=cols_b); ax.set_ylim(0, 1.05); ax.tick_params(axis="x", labelsize=7)
ax.set_xlabel("Equipamento deixado de fora do treino"); ax.set_ylabel("Acurácia"); ax.set_title("Generalização por equipamento (RF, LOEO)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g5_loeo_equipamento.png"), dpi=200); plt.close(fig)

# ---------------- modelo final (RF treinado em tudo) + metadados
final = RandomForestClassifier(300, random_state=SEED).fit(X, y)
joblib.dump({"modelo": final, "features": FEATS, "classes": list(final.classes_)}, os.path.join(OUT, "modelo_risco_rf.joblib"))
json.dump({"hold_out": resA, "loeo": resB, "ablacao": abl, "loeo_por_equipamento_rf": por_eq.to_dict(),
           "importancia": imp_s.to_dict(), "n": len(df)}, open(os.path.join(OUT, "metricas.json"), "w"), indent=2, default=float)
# modelos alternativos salvos (producao explicavel = Reg. Logistica; Passo 7 = MLP)
for rot, nome in (("logreg", "Regressao Logistica"), ("mlp", "MLP (32-16)")):
    mm = modelos()[nome].fit(X, y)
    joblib.dump({"modelo": mm, "features": FEATS, "classes": list(mm.classes_)}, os.path.join(OUT, f"modelo_risco_{rot}.joblib"))
print("\nArvore de decisao (regras aprendidas):\n", arv_txt)
print("OK - resultados em", OUT)
