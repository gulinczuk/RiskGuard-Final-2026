"""
ajuste_modelos.py - Passo 6 (complemento): tuning, ajuste de limiar e regressao do score
Projeto: RiskGuard | Autor: Gustavo Pugas Linczuk - RM573087

Responde ao feedback das sprints anteriores:
  1) GridSearchCV com validacao CRUZADA ANINHADA (externa = leave-one-equipment-out; interna = GroupKFold(3)),
     otimizando F1 macro. O aninhamento evita estimativa otimista (nao se escolhe hiperparametro nos mesmos
     equipamentos usados para reportar a metrica).
  2) Ajuste do limiar (threshold) de decisao da classe ALTO: trade-off Precision x Recall (sugestao do CS3).
  3) Regressao do score 0-100 (proposta do CS1: classificacao + score continuo).
Uso: python gerar_dataset.py && python ajuste_modelos.py
"""
import json, os, warnings, time
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import GridSearchCV, GroupKFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (RandomForestClassifier, GradientBoostingClassifier,
                              RandomForestRegressor, GradientBoostingRegressor)
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score, mean_absolute_error, r2_score
from tema_riskguard import aplicar_tema, COR_RISCO, CORES
from regras_risco import classificar_score

warnings.filterwarnings("ignore")
SEED = 241
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "resultados"); os.makedirs(OUT, exist_ok=True)
CLASSES = ["BAIXO", "MEDIO", "ALTO"]
FEATS = ["temperatura_motor", "vibracao", "pressao_oleo", "umidade", "horas_desde_manutencao"]
df = pd.read_csv(os.path.join(BASE, "dados", "medicoes.csv"))
X, y, g, score = df[FEATS], df["risco"], df["id_equipamento"], df["score"]
logo, inner = LeaveOneGroupOut(), GroupKFold(3)

# ------------------------------------------------------------------ 1) TUNING ANINHADO
espaco = {
 "Regressao Logistica": (make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, random_state=SEED)),
                         {"logisticregression__C": [0.01, 0.1, 1, 10, 100]}),
 "KNN": (make_pipeline(StandardScaler(), KNeighborsClassifier()),
         {"kneighborsclassifier__n_neighbors": [3, 5, 7, 11, 15, 21], "kneighborsclassifier__weights": ["uniform", "distance"]}),
 "Arvore de Decisao": (DecisionTreeClassifier(random_state=SEED),
         {"max_depth": [3, 4, 5, 6, 8], "min_samples_leaf": [1, 5, 10]}),
 "Random Forest": (RandomForestClassifier(random_state=SEED, n_jobs=-1),
         {"n_estimators": [100, 300], "max_depth": [4, 6, 8, None]}),
 "Gradient Boosting": (GradientBoostingClassifier(random_state=SEED),
         {"n_estimators": [100, 200], "learning_rate": [0.05, 0.1], "max_depth": [2, 3]}),
 "MLP": (make_pipeline(StandardScaler(), MLPClassifier(max_iter=2000, random_state=SEED)),
         {"mlpclassifier__hidden_layer_sizes": [(16,), (32, 16)], "mlpclassifier__alpha": [1e-4, 1e-2]}),
}
padrao = {  # configuracao 'padrao' = a usada em treinar_modelos.py (referencia)
 "Regressao Logistica": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=SEED)),
 "KNN": make_pipeline(StandardScaler(), KNeighborsClassifier(7)),
 "Arvore de Decisao": DecisionTreeClassifier(max_depth=4, random_state=SEED),
 "Random Forest": RandomForestClassifier(300, random_state=SEED, n_jobs=-1),
 "Gradient Boosting": GradientBoostingClassifier(random_state=SEED),
 "MLP": make_pipeline(StandardScaler(), MLPClassifier((32, 16), max_iter=2000, random_state=SEED)),
}
def met(yv, yp):
    return (accuracy_score(yv, yp), f1_score(yv, yp, average="macro", labels=CLASSES),
            recall_score(yv, yp, labels=["ALTO"], average=None)[0])

linhas, escolhas = [], {}
ARQ_TUN = os.path.join(OUT, "tuning_aninhado.csv")
CACHE = os.path.exists(ARQ_TUN)   # apague o CSV para refazer o tuning (~8 min)
for nome, (est, grade) in ([] if CACHE else espaco.items()):
    t0 = time.time()
    # validacao aninhada manual (GridSearchCV precisa receber 'groups' em .fit)
    yp_tun = pd.Series(index=y.index, dtype=object)
    for tr, te in logo.split(X, y, g):
        gs = GridSearchCV(est, grade, scoring="f1_macro", cv=inner, n_jobs=-1)
        gs.fit(X.iloc[tr], y.iloc[tr], groups=g.iloc[tr])
        yp_tun.iloc[te] = gs.predict(X.iloc[te])
    yp_pad = cross_val_predict(padrao[nome], X, y, cv=logo, groups=g)
    a0, f0, r0 = met(y, yp_pad); a1, f1, r1 = met(y, yp_tun.astype(str))
    # hiperparametros finais: busca nos 600 dados (inner GroupKFold por equipamento)
    gsf = GridSearchCV(est, grade, scoring="f1_macro", cv=GroupKFold(5), n_jobs=-1).fit(X, y, groups=g)
    escolhas[nome] = {k.split("__")[-1]: (list(v) if isinstance(v, tuple) else v) for k, v in gsf.best_params_.items()}
    linhas.append({"Modelo": nome, "Acc padrao": a0, "F1 padrao": f0, "Recall ALTO padrao": r0,
                   "Acc ajustado": a1, "F1 ajustado": f1, "Recall ALTO ajustado": r1,
                   "Melhores hiperparametros (busca final)": json.dumps(escolhas[nome], ensure_ascii=False)})
    print(f"{nome:22s} padrao F1={f0:.4f} | ajustado (aninhado) F1={f1:.4f} | {escolhas[nome]} | {time.time()-t0:.0f}s", flush=True)
if CACHE:
    tun = pd.read_csv(ARQ_TUN)
    escolhas = {r["Modelo"]: json.loads(r["Melhores hiperparametros (busca final)"]) for _, r in tun.iterrows()}
else:
    tun = pd.DataFrame(linhas); tun.round(4).to_csv(ARQ_TUN, index=False)

# ------------------------------------------------------------------ 2) LIMIAR DA CLASSE ALTO
C_LR = escolhas["Regressao Logistica"]["C"]   # C escolhido no tuning
base_lr = make_pipeline(StandardScaler(), LogisticRegression(C=C_LR, max_iter=3000, random_state=SEED))
prob = cross_val_predict(base_lr, X, y, cv=logo, groups=g, method="predict_proba")
cls = list(np.sort(y.unique()))                       # ['ALTO','BAIXO','MEDIO']
iA = cls.index("ALTO"); pA = prob[:, iA]
outras = np.array(cls)[[i for i in range(3) if i != iA]]
prob_out = prob[:, [i for i in range(3) if i != iA]]
def prever(t):
    return np.where(pA >= t, "ALTO", outras[prob_out.argmax(1)])
CUSTO_FN, CUSTO_FP = 5.0, 1.0   # HIPOTESE ilustrativa: perder um ALTO custa 5x um falso alarme (a Sompo deve calibrar)
ts = np.round(np.arange(0.05, 0.96, 0.05), 2); rows = []
for t in ts:
    yp = prever(t); real = (y == "ALTO").values; pr = (yp == "ALTO")
    tp, fp, fn = int((real & pr).sum()), int((~real & pr).sum()), int((real & ~pr).sum())
    rows.append({"limiar": t, "precision_ALTO": tp / max(tp + fp, 1), "recall_ALTO": tp / (tp + fn),
                 "f1_ALTO": 2 * tp / max(2 * tp + fp + fn, 1), "falsos_negativos": fn, "falsos_alarmes": fp,
                 "custo_hipotetico": CUSTO_FN * fn + CUSTO_FP * fp, "acuracia_3_classes": accuracy_score(y, yp)})
lim = pd.DataFrame(rows); lim.round(4).to_csv(os.path.join(OUT, "limiar_alto.csv"), index=False)
i_pad = int(np.argmin(abs(lim.limiar - 0.5))); i_opt = int(lim.custo_hipotetico.idxmin())
print(lim.round(3).to_string(index=False)); print("limiar otimo (custo 5:1):", lim.limiar[i_opt])

aplicar_tema(dark=False)
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(lim.limiar, lim.recall_ALTO, color=CORES["vermelho"], lw=2, label="Recall de ALTO")
ax.plot(lim.limiar, lim.precision_ALTO, color=CORES["preto"], lw=2, label="Precision de ALTO")
ax.axvline(0.5, color=CORES["cinza"], ls="--", lw=1); ax.text(0.505, 0.915, "padrão 0,5", fontsize=8, color=CORES["cinza"])
ax.axvline(lim.limiar[i_opt], color=CORES["vinho"], ls=":", lw=1.5)
ax.text(lim.limiar[i_opt] + 0.01, 0.915, f"ponto de operação\n({lim.limiar[i_opt]:.2f})".replace(".", ","), fontsize=8, color=CORES["vinho"])
ax.set_ylim(0.9, 1.01); ax.set_xlabel("Limiar de probabilidade para alertar ALTO"); ax.set_ylabel("Métrica (classe ALTO)")
ax.set_title(f"Trade-off Precision × Recall (Reg. Logística C={C_LR:g}, LOEO)"); ax.legend(fontsize=8, loc="lower right", ncol=2)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "g6_limiar.png"), dpi=200); plt.close(fig)

# ------------------------------------------------------------------ 3) REGRESSAO DO SCORE
regs = {"Regressao Linear (Ridge)": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "Random Forest (regressor)": RandomForestRegressor(300, random_state=SEED, n_jobs=-1),
        "Gradient Boosting (regressor)": GradientBoostingRegressor(random_state=SEED)}
rl, preds = [], {}
for nome, m in regs.items():
    p = cross_val_predict(m, X, score, cv=logo, groups=g); preds[nome] = p
    cl = np.array([classificar_score(v) for v in p])
    rl.append({"Modelo": nome, "MAE": mean_absolute_error(score, p), "RMSE": float(np.sqrt(np.mean((score - p) ** 2))),
               "R2": r2_score(score, p), "Acuracia da classe derivada": accuracy_score(y, cl),
               "Recall ALTO derivado": recall_score(y, cl, labels=["ALTO"], average=None)[0]})
reg = pd.DataFrame(rl); reg.round(4).to_csv(os.path.join(OUT, "regressao_score.csv"), index=False); print(reg.round(4).to_string(index=False))
melhor = reg.loc[reg.MAE.idxmin(), "Modelo"]
fig, ax = plt.subplots(figsize=(5.4, 4.4))
for k in CLASSES:
    mk = (y == k).values; ax.scatter(score[mk], preds[melhor][mk], s=9, alpha=0.6, color=COR_RISCO[k], label=k)
ax.plot([0, 100], [0, 100], color=CORES["preto"], lw=1)
for v in (40, 70): ax.axvline(v, color=CORES["cinza"], ls="--", lw=0.8); ax.axhline(v, color=CORES["cinza"], ls="--", lw=0.8)
ax.set_xlabel("Score real (regra)"); ax.set_ylabel("Score previsto (LOEO)"); ax.set_title(f"{melhor}: score previsto × real")
ax.legend(fontsize=8, title="Classe real", title_fontsize=8); fig.tight_layout()
fig.savefig(os.path.join(OUT, "g7_regressao.png"), dpi=200); plt.close(fig)

import joblib
lr_final = make_pipeline(StandardScaler(), LogisticRegression(C=C_LR, max_iter=3000, random_state=SEED)).fit(X, y)
joblib.dump({"modelo": lr_final, "features": FEATS, "classes": list(lr_final.classes_), "limiar_ALTO": float(lim.limiar[i_opt])},
            os.path.join(OUT, "modelo_risco_logreg_ajustado.joblib"))
json.dump({"tuning_escolhas": escolhas, "limiar_otimo": float(lim.limiar[i_opt]), "custo_fn_fp": [CUSTO_FN, CUSTO_FP],
           "regressao_melhor": melhor}, open(os.path.join(OUT, "ajuste_resumo.json"), "w"), indent=2, ensure_ascii=False)
print("OK")
