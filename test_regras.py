"""Testes rapidos das regras de risco. Uso: python test_regras.py"""
import csv, os
from regras_risco import *

ok = {"temperatura_motor": 75, "vibracao": 6, "pressao_oleo": 4.2, "umidade": 50, "horas_desde_manutencao": 50}
critico = {"temperatura_motor": 110, "vibracao": 24, "pressao_oleo": 1.5, "umidade": 50, "horas_desde_manutencao": 450}

# classificacao por score
assert classificar_leitura(ok)["risco"] == "BAIXO"
assert classificar_leitura(critico)["risco"] == "ALTO" and classificar_leitura(critico)["alerta"]
assert classificar_score(39.99) == "BAIXO" and classificar_score(40) == "MEDIO"
assert classificar_score(69.99) == "MEDIO" and classificar_score(70) == "ALTO"
# pesos somam 1
assert abs(sum(PESOS.values()) - 1) < 1e-9
# limites fisicos: bordas validas, fora invalidas
assert validar_leitura({**ok, "temperatura_motor": 0}) == [] and validar_leitura({**ok, "temperatura_motor": 150}) == []
assert validar_leitura({**ok, "temperatura_motor": 150.1}) and validar_leitura({**ok, "temperatura_motor": -0.1})
assert validar_leitura({**ok, "umidade": None}) and validar_leitura({**ok, "vibracao": "x"})
# invalida nao e classificada
r = classificar_leitura({**ok, "temperatura_motor": 999})
assert r["valida"] is False and r["risco"] is None and r["alerta"] is False
# regra da Lambda
assert classificar_por_temperatura_media(84.99) == "BAIXO"
assert classificar_por_temperatura_media(85) == "MEDIO" and classificar_por_temperatura_media(100) == "MEDIO"
assert classificar_por_temperatura_media(100.01) == "ALTO"
# baixa pressao piora o score
assert calcular_score({**ok, "pressao_oleo": 1}) > calcular_score({**ok, "pressao_oleo": 5})

# dataset: invalidas realmente rejeitadas
pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
for l in csv.DictReader(open(os.path.join(pasta, "leituras_invalidas.csv"), encoding="utf-8")):
    leit = {k: (v if v != "" else None) for k, v in l.items() if k != "caso"}
    assert not classificar_leitura(leit)["valida"], l["caso"]
print("OK - todos os testes passaram")
