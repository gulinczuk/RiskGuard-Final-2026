"""
regras_risco.py - Regras de risco FIXAS do projeto (Sompo - prevencao de sinistros agricolas).
Este modulo e a fonte unica da verdade: sensor, notebook, Neo4j, AWS, ML e ciberseguranca
devem reaproveitar estas mesmas regras e nomes.
"""

# ---------------------------------------------------------------- limites fisicos validos
LIMITES = {
    "temperatura_motor": (0, 150),   # graus C
    "vibracao": (0, 50),             # mm/s
    "pressao_oleo": (0, 10),         # bar
    "umidade": (0, 100),             # %
}

# ---------------------------------------------------------------- pesos do score (somam 1.0)
PESOS = {
    "temperatura_motor": 0.40,
    "vibracao": 0.30,
    "pressao_oleo": 0.20,
    "horas_desde_manutencao": 0.10,
}

# ---------------------------------------------------------------- normalizacao 0-100
# DECISAO DE PROJETO (o enunciado so diz "normalizada em 0-100"): faixa operacional
# em que 0 = situacao ideal e 100 = situacao critica. Valores fora da faixa sao truncados.
FAIXAS_NORM = {
    "temperatura_motor": (60.0, 120.0),         # 60 C -> 0 ; 120 C -> 100
    "vibracao": (2.0, 25.0),                    # 2 mm/s -> 0 ; 25 mm/s -> 100
    "pressao_oleo": (4.0, 1.0),                 # INVERTIDA: 4 bar -> 0 ; 1 bar -> 100
    "horas_desde_manutencao": (0.0, 500.0),     # 0 h -> 0 ; 500 h -> 100
}

LIMIAR_MEDIO = 40    # score < 40  -> BAIXO
LIMIAR_ALTO = 70     # score >= 70 -> ALTO ; 40 a 69.99 -> MEDIO

# Regra simplificada da Lambda (AWS): media de temperatura
LAMBDA_MEDIO = 85    # < 85 BAIXO ; 85 a 100 MEDIO ; > 100 ALTO
LAMBDA_ALTO = 100


class LeituraInvalida(ValueError):
    """Leitura ausente, nao numerica ou fora dos limites fisicos."""


def validar_leitura(leitura: dict) -> list:
    """Retorna lista de erros (vazia = leitura valida). Nunca levanta excecao."""
    erros = []
    for campo, (mn, mx) in LIMITES.items():
        v = leitura.get(campo)
        if v is None or isinstance(v, bool):
            erros.append(f"{campo}: falha de leitura (valor ausente)")
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            erros.append(f"{campo}: valor nao numerico ({v!r})")
            continue
        if v != v:  # NaN
            erros.append(f"{campo}: falha de leitura (NaN)")
        elif not (mn <= v <= mx):
            erros.append(f"{campo}: {v} fora do limite fisico [{mn}, {mx}]")
    h = leitura.get("horas_desde_manutencao")
    try:
        if h is None or float(h) < 0:
            erros.append("horas_desde_manutencao: ausente ou negativa")
    except (TypeError, ValueError):
        erros.append(f"horas_desde_manutencao: valor nao numerico ({h!r})")
    return erros


def normalizar(campo: str, valor: float) -> float:
    """Converte o valor para 0-100 (100 = pior), truncando fora da faixa."""
    ini, fim = FAIXAS_NORM[campo]
    n = (valor - ini) / (fim - ini) * 100.0
    return max(0.0, min(100.0, n))


def calcular_score(leitura: dict) -> float:
    """Score 0-100. Levanta LeituraInvalida se a leitura nao for valida."""
    erros = validar_leitura(leitura)
    if erros:
        raise LeituraInvalida("; ".join(erros))
    score = sum(PESOS[c] * normalizar(c, float(leitura[c])) for c in PESOS)
    return round(score, 2)


def classificar_score(score: float) -> str:
    if score >= LIMIAR_ALTO:
        return "ALTO"
    if score >= LIMIAR_MEDIO:
        return "MEDIO"
    return "BAIXO"


def classificar_leitura(leitura: dict) -> dict:
    """Valida, calcula e classifica. Leitura invalida NAO e classificada."""
    erros = validar_leitura(leitura)
    if erros:
        return {"valida": False, "score": None, "risco": None, "erros": erros, "alerta": False}
    s = calcular_score(leitura)
    r = classificar_score(s)
    return {"valida": True, "score": s, "risco": r, "erros": [], "alerta": r == "ALTO"}


def classificar_por_temperatura_media(media_temp: float) -> str:
    """Regra simplificada usada na Lambda 2 da AWS."""
    if media_temp > LAMBDA_ALTO:
        return "ALTO"
    if media_temp >= LAMBDA_MEDIO:
        return "MEDIO"
    return "BAIXO"
