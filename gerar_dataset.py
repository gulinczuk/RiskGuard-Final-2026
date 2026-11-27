"""
gerar_dataset.py - Gera o dataset sintetico (reprodutivel, seed fixa) em ./dados/
Saidas:
  clientes.csv, equipamentos.csv, sensores.csv   (5 / 10 / 10)
  medicoes.csv            ~600 linhas validas (para Python, ML, estatistica)
  medicoes_neo4j.csv      30 linhas (3 por equipamento) para o grafo / DynamoDB
  leituras_invalidas.csv  casos de falha/limite para testar validacao
Uso: python gerar_dataset.py
"""
import csv, os, random
from datetime import datetime, timedelta
from regras_risco import classificar_leitura

random.seed(241)
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
os.makedirs(PASTA, exist_ok=True)

clientes = [
    ("CLI-001", "Agropecuaria Boa Vista", "Ribeirao Preto - SP"),
    ("CLI-002", "Fazenda Santa Clara", "Rio Verde - GO"),
    ("CLI-003", "Grupo Terra Fertil", "Sorriso - MT"),
    ("CLI-004", "Agro Cerrado Ltda", "Luis Eduardo Magalhaes - BA"),
    ("CLI-005", "Cooperativa Campos do Sul", "Cascavel - PR"),
]

# id, tipo, modelo, cliente, local, perfil de saude
equipamentos = [
    ("EQP-001", "trator", "John Deere 7230J", "CLI-001", "Fazenda Boa Vista - Talhao 3", "saudavel"),
    ("EQP-002", "colheitadeira", "Case IH 8250", "CLI-001", "Fazenda Boa Vista - Talhao 5", "atencao"),
    ("EQP-003", "trator", "New Holland T7.245", "CLI-002", "Fazenda Santa Clara - Talhao 1", "critico"),
    ("EQP-004", "pulverizador", "Jacto Uniport 3030", "CLI-002", "Fazenda Santa Clara - Talhao 2", "atencao"),
    ("EQP-005", "plantadeira", "Stara Absolut 2", "CLI-003", "Fazenda Terra Fertil - Talhao 7", "atencao"),
    ("EQP-006", "pivo_irrigacao", "Valley 8000", "CLI-003", "Fazenda Terra Fertil - Talhao 9", "saudavel"),
    ("EQP-007", "colheitadeira", "John Deere S780", "CLI-004", "Fazenda Cerrado Alto - Talhao 4", "critico"),
    ("EQP-008", "pulverizador", "Case IH Patriot 350", "CLI-004", "Fazenda Cerrado Alto - Talhao 4", "critico"),
    ("EQP-009", "pivo_irrigacao", "Lindsay Zimmatic", "CLI-005", "Sitio Campos do Sul - Talhao 2", "saudavel"),
    ("EQP-010", "trator", "Massey Ferguson 7719", "CLI-005", "Sitio Campos do Sul - Talhao 6", "atencao"),
]

# 1 sensor por equipamento; o "tipo" cicla pelos 4 tipos do modelo de dados
tipos_sensor = ["temperatura_motor", "vibracao", "pressao_oleo", "umidade"]
sensores = [(f"SEN-{i+1:03d}", tipos_sensor[i % 4], e[0]) for i, e in enumerate(equipamentos)]

# perfis: (temp, dp), (vib, dp), (oleo, dp), horas_ini, passo_horas
PERFIS = {
    "saudavel": ((75, 5), (6, 1.5), (4.2, 0.3), 50, 2),
    "atencao":  ((90, 6), (12, 3), (3.2, 0.4), 200, 3),
    "critico":  ((108, 8), (22, 4), (1.8, 0.5), 380, 4),
}
N_POR_EQP = 60
inicio = datetime(2026, 10, 1, 6, 0, 0)


def cortar(v, mn, mx):
    return round(max(mn, min(mx, v)), 2)


medicoes, n = [], 0
for eq, sen in zip(equipamentos, sensores):
    (t, ts), (v, vs), (o, os_), h0, hp = PERFIS[eq[5]]
    for k in range(N_POR_EQP):
        n += 1
        leit = {
            "temperatura_motor": cortar(random.gauss(t, ts), 20, 145),
            "vibracao": cortar(random.gauss(v, vs), 0.2, 45),
            "pressao_oleo": cortar(random.gauss(o, os_), 0.3, 8),
            "umidade": cortar(random.gauss(55, 12), 10, 95),
            "horas_desde_manutencao": h0 + k * hp,
        }
        res = classificar_leitura(leit)
        medicoes.append({
            "id_medicao": f"MED-{n:05d}", "id_sensor": sen[0], "id_equipamento": eq[0],
            "timestamp": (inicio + timedelta(hours=4 * k)).isoformat(),
            **leit, "score": res["score"], "risco": res["risco"],
        })

COLS_MED = ["id_medicao", "id_sensor", "id_equipamento", "timestamp", "temperatura_motor",
            "vibracao", "pressao_oleo", "umidade", "horas_desde_manutencao", "score", "risco"]


def salvar(nome, cols, linhas):
    with open(os.path.join(PASTA, nome), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for l in linhas:
            w.writerow([l[c] for c in cols] if isinstance(l, dict) else list(l))


salvar("clientes.csv", ["id_cliente", "nome", "regiao"], clientes)
salvar("equipamentos.csv", ["id_equipamento", "tipo", "modelo", "id_cliente", "local_instalacao"],
       [e[:5] for e in equipamentos])
salvar("sensores.csv", ["id_sensor", "tipo", "id_equipamento"], sensores)
salvar("medicoes.csv", COLS_MED, medicoes)

# subconjunto p/ Neo4j/DynamoDB: 3 por equipamento (menor score, mediana, maior score)
sub = []
for eq in equipamentos:
    do_eq = sorted([m for m in medicoes if m["id_equipamento"] == eq[0]], key=lambda m: m["score"])
    sub += [do_eq[0], do_eq[len(do_eq) // 2], do_eq[-1]]
for i, m in enumerate(sub, 1):
    m = dict(m); m["id_medicao"] = f"MED-N{i:03d}"; sub[i - 1] = m
salvar("medicoes_neo4j.csv", COLS_MED, sub)

# leituras invalidas (casos de teste da validacao)
inv = [
    {"caso": "falha_sensor_temp", "temperatura_motor": None, "vibracao": 8, "pressao_oleo": 4, "umidade": 50, "horas_desde_manutencao": 100},
    {"caso": "temp_acima_limite", "temperatura_motor": 180, "vibracao": 8, "pressao_oleo": 4, "umidade": 50, "horas_desde_manutencao": 100},
    {"caso": "temp_negativa", "temperatura_motor": -5, "vibracao": 8, "pressao_oleo": 4, "umidade": 50, "horas_desde_manutencao": 100},
    {"caso": "vibracao_acima_limite", "temperatura_motor": 80, "vibracao": 75, "pressao_oleo": 4, "umidade": 50, "horas_desde_manutencao": 100},
    {"caso": "pressao_acima_limite", "temperatura_motor": 80, "vibracao": 8, "pressao_oleo": 12, "umidade": 50, "horas_desde_manutencao": 100},
    {"caso": "umidade_acima_100", "temperatura_motor": 80, "vibracao": 8, "pressao_oleo": 4, "umidade": 140, "horas_desde_manutencao": 100},
    {"caso": "valor_texto", "temperatura_motor": "ERR", "vibracao": 8, "pressao_oleo": 4, "umidade": 50, "horas_desde_manutencao": 100},
]
salvar("leituras_invalidas.csv", ["caso", "temperatura_motor", "vibracao", "pressao_oleo", "umidade", "horas_desde_manutencao"], inv)

from collections import Counter
print("Medicoes:", len(medicoes), dict(Counter(m["risco"] for m in medicoes)))
print("Neo4j   :", len(sub), dict(Counter(m["risco"] for m in sub)))
print("Arquivos em:", PASTA)
