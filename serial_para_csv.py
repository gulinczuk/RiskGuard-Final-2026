"""
serial_para_csv.py - Converte o log do Serial Monitor do Wokwi em arquivos estruturados.

Uso:
    python serial_para_csv.py log_serial.txt            # arquivo salvo do Serial Monitor
    python serial_para_csv.py < log_serial.txt          # ou via stdin

Entrada : texto copiado do Serial Monitor (linhas CSV, CSV_ERRO e JSON emitidas pelo sketch).
Saidas (pasta ./saida_esp32/):
    medicoes_esp32.csv    - leituras validas, MESMAS colunas de dados/medicoes.csv (Passo 1)
    erros_esp32.csv       - leituras invalidas com a mensagem de erro (nao foram classificadas)
    medicoes_esp32.jsonl  - uma linha JSON por medicao (validas e invalidas)
Tambem confere cada linha valida contra regras_risco.py (score e classe devem bater).
"""
import csv, json, os, sys
from regras_risco import classificar_leitura

COLUNAS = ["id_medicao", "id_sensor", "id_equipamento", "timestamp", "temperatura_motor",
           "vibracao", "pressao_oleo", "umidade", "horas_desde_manutencao", "score", "risco"]
PASTA = "saida_esp32"


def main():
    texto = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    os.makedirs(PASTA, exist_ok=True)

    validas, erros, jsons = [], [], []
    for bruto in texto.splitlines():
        linha = bruto.strip()
        if linha.startswith("CSV,"):
            campos = linha.split(",")[1:]
            if len(campos) == len(COLUNAS):
                validas.append(dict(zip(COLUNAS, campos)))
        elif linha.startswith("CSV_ERRO,"):
            _, id_med, ts, msg = (linha.split(",", 3) + [""])[:4]
            erros.append({"id_medicao": id_med, "timestamp": ts, "erros": msg})
        elif linha.startswith("{") and linha.endswith("}"):
            try:
                jsons.append(json.loads(linha))
            except json.JSONDecodeError:
                print(f"[aviso] JSON invalido ignorado: {linha[:60]}...")

    with open(f"{PASTA}/medicoes_esp32.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS)
        w.writeheader()
        w.writerows(validas)
    with open(f"{PASTA}/erros_esp32.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id_medicao", "timestamp", "erros"])
        w.writeheader()
        w.writerows(erros)
    with open(f"{PASTA}/medicoes_esp32.jsonl", "w", encoding="utf-8") as f:
        for j in jsons:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")

    # conferencia cruzada com as regras do Passo 1 (Python)
    divergentes = 0
    for m in validas:
        leitura = {c: float(m[c]) for c in COLUNAS[4:9]}
        r = classificar_leitura(leitura)
        if not r["valida"] or abs(r["score"] - float(m["score"])) > 0.011 or r["risco"] != m["risco"]:
            divergentes += 1
            print(f"[DIVERGENCIA] {m['id_medicao']}: ESP32={m['score']}/{m['risco']} Python={r['score']}/{r['risco']}")

    print(f"Leituras validas : {len(validas)}  -> {PASTA}/medicoes_esp32.csv")
    print(f"Leituras invalidas: {len(erros)}  -> {PASTA}/erros_esp32.csv")
    print(f"Registros JSON   : {len(jsons)}  -> {PASTA}/medicoes_esp32.jsonl")
    print(f"Conferencia com regras_risco.py: {len(validas) - divergentes}/{len(validas)} iguais")
    sys.exit(1 if divergentes else 0)


if __name__ == "__main__":
    main()
