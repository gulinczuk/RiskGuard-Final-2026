# Passo 2 — Computer Systems & Sensors (ESP32 / Wokwi)

**RiskGuard** · Sompo Seguros · FIAP Challenge Sprint 4
Gustavo Pugas Linczuk — RM573087

## Arquivos

| Arquivo | Para quê |
|---|---|
| `wokwi_projeto/sketch.ino` | Firmware do ESP32 (leitura, validação, score, alerta, JSON/CSV) |
| `wokwi_projeto/regras_risco.h` | Regras do Passo 1 em C++ puro (limites, pesos, normalização, classes) |
| `wokwi_projeto/diagram.json` | Circuito: 5 potenciômetros, 2 botões, 3 LEDs, buzzer |
| `serial_para_csv.py` | Converte o log do Serial Monitor em CSV/JSONL e confere com `regras_risco.py` |
| `regras_risco.py`, `gerar_dataset.py`, `dados/` | Base do Passo 1 (não mudou) |
| `test_paridade.cpp`, `test_sketch.cpp`, `Arduino.h` | Testes no PC (não vão para o Wokwi) |

## Como montar no Wokwi

1. Acesse wokwi.com → **New Project → ESP32** → "Arduino".
2. Apague o código padrão. Cole `sketch.ino` na aba `sketch.ino`.
3. Clique em **+** (novo arquivo), nomeie `regras_risco.h` e cole o conteúdo.
4. Aba `diagram.json`: cole o conteúdo de `diagram.json`.
5. **Start**. O Serial Monitor deve mostrar o banner `[RISKGUARD]` e uma medição a cada 2 s.

Modo de demonstração automática (sem mexer nos potenciômetros): no topo do `sketch.ino`, troque `#define MODO_DEMO_AUTO 0` por `1`. Ele percorre saudável → atenção → crítico → 6 falhas/limites → borda válida → recuperação (14 cenários, ~30 s).

## Como funciona

1. **Lê** 5 canais (média de 8 amostras do ADC): temperatura 0–150 °C, vibração 0–50 mm/s, pressão do óleo 0–10 bar, umidade 0–100 %, horas desde manutenção 0–600 h.
2. **Valida**: falha de leitura (NaN) e limites mín/máx. Leitura inválida gera mensagem de erro, pisca os 3 LEDs + bipe curto e **não é classificada**.
3. **Calcula** o score 0–100: 40 % temperatura + 30 % vibração + 20 % pressão do óleo (invertida) + 10 % horas.
4. **Classifica**: < 40 BAIXO, 40–69,99 MÉDIO, ≥ 70 ALTO.
5. **Alerta local**: LED verde/amarelo/vermelho; em ALTO, 3 bipes + mensagem com fator principal e ação recomendada.
6. **Emite dados estruturados**: uma linha JSON e uma linha CSV por medição (CSV com as mesmas colunas de `dados/medicoes.csv`; erro em `CSV_ERRO`).

Controles: 5 potenciômetros (temp, vib, óleo, umid, horas), botão **FALHA** (GPIO4 = sensor de temperatura desconectado), botão **FORA** (GPIO5 = 180 °C).

## Pinagem

| Função | GPIO | | Função | GPIO |
|---|---|---|---|---|
| Temperatura (pot) | 34 | | LED verde | 25 |
| Vibração (pot) | 35 | | LED amarelo | 26 |
| Pressão óleo (pot) | 32 | | LED vermelho | 27 |
| Umidade (pot) | 33 | | Buzzer | 14 |
| Horas manutenção (pot) | 36 (VP) | | Botão FALHA / FORA | 4 / 5 |

## Gerar os dados estruturados a partir da simulação

1. No Serial Monitor do Wokwi, deixe rodar (modo DEMO), selecione tudo (Ctrl+A), copie e salve como `log_serial.txt`.
2. `python serial_para_csv.py log_serial.txt`
3. Saída em `saida_esp32/`: `medicoes_esp32.csv`, `erros_esp32.csv`, `medicoes_esp32.jsonl` e a conferência "N/N iguais" com o Python.

## O que foi testado (no PC) e o que depende de você

Testado:
- Paridade C++ × Python: **600/600** linhas de `medicoes.csv` com score e classe idênticos.
- 7 casos de `leituras_invalidas.csv` rejeitados e não classificados; limites exatos (0, 150, 150,1, −0,1), 3 erros simultâneos, limiares 39,99/40/69,99/70, pesos somando 1.
- O próprio `sketch.ino` rodou com um mock do Arduino: modos MANUAL (7 cenários, LEDs corretos) e DEMO (15 ciclos). A saída passou por `serial_para_csv.py`: 9 válidas, 6 inválidas, 9/9 conferem com o Python.

Depende do seu ambiente (não consegui rodar o Wokwi daqui):
- Abrir o projeto no Wokwi e confirmar que o `diagram.json` carrega sem erro de pino. Se algum fio ficar solto, o nome do pino do ESP32 pode variar. Os usados são `34, 35, 32, 33, VP, 4, 5, 25, 26, 27, 14, 3V3, GND.1`.
- Som do buzzer e piscar dos LEDs.

## Decisões e avisos

- Faixas de normalização (decisão do Passo 1, mantida): temp 60→120 °C, vib 2→25 mm/s, óleo 4→1 bar (invertida), horas 0→500 h, com truncamento em 0–100.
- Classe MÉDIO é 40 a 69,99 (o enunciado diz "40 a 69").
- Horas desde manutenção: leitura inválida se negativa ou ausente; o potenciômetro vai até 600 h (acima de 500 h a normalização satura em 100).
- IDs gerados pelo ESP32: `MED-E0001…`, para não colidir com `MED-00001` e `MED-N001`.
- O ESP32 não tem relógio: o timestamp é simulado a partir de 2026-11-25T19:45:00 + tempo de execução.
- O ADC de 12 bits do ESP32 introduz pequena quantização (ex.: 75,02 °C em vez de 75,00). É esperado.

---

# Roteiro do vídeo (até 5 min — YouTube não listado)

Critérios e pesos: validação 30, base de dados 30, demonstração integrada 40. Gravar o Wokwi + o editor de código na mesma tela.

| Tempo | Tela | Fala (resumo) |
|---|---|---|
| 0:00–0:25 | Slide/README com nome e RM | "Sou Gustavo Pugas Linczuk, RM573087. Este é o sensor do RiskGuard, solução para a Sompo prevenir sinistros em máquinas agrícolas. O ESP32 lê o equipamento EQP-001, um trator, valida, classifica o risco e alerta." |
| 0:25–1:10 | Wokwi, circuito | Mostre os 5 potenciômetros (temp, vibração, óleo, umidade, horas), 2 botões (FALHA e FORA), 3 LEDs e buzzer. "Cada potenciômetro simula um sensor do trator." |
| 1:10–2:10 | `sketch.ino` e `regras_risco.h` | Mostre `validar()` (limites 0–150, 0–50, 0–10, 0–100, NaN) e `classificar()` (pesos 40/30/20/10, limiares 40 e 70). "São as mesmas regras do dataset do Passo 1; testei 600 linhas e deu paridade total com o Python." |
| 2:10–3:10 | Simulação: **valores válidos** | Start. Potenciômetros em estado saudável → LED verde, `BAIXO`. Suba para atenção → amarelo, `MEDIO`. Suba para crítico → vermelho, bipes, `[ALERTA]` com fator principal e ação. Aponte o score, o JSON e a linha CSV. |
| 3:10–4:10 | Simulação: **validação** | Aperte **FALHA** → `[ERRO] falha de leitura`, LEDs piscando, score `null`, "NÃO classificada". Aperte **FORA** → "180 fora do limite [0,150]". Ajuste vibração/óleo/umidade fora do limite (modo DEMO mostra todos). |
| 4:10–4:45 | Terminal | Cole o log em `log_serial.txt`, rode `python serial_para_csv.py log_serial.txt`. Abra `medicoes_esp32.csv` e `erros_esp32.csv`. "Mesmas colunas do modelo de dados; 9/9 conferem com o Python." |
| 4:45–5:00 | Slide final | "Benefício: detecta falha de sensor e risco alto antes do sinistro, com dado estruturado pronto para Neo4j, AWS e ML. Obrigado." |

Dica: para garantir que todos os casos apareçam, grave o trecho 3:10–4:10 com `MODO_DEMO_AUTO 1`. Publique como **Não listado** e cole o link na entrega.

---

# BLOCO DE CONTINUIDADE (cole no próximo passo)

```
PROJETO RiskGuard (Sompo) | Gustavo Pugas Linczuk RM573087 | FIAP Challenge Sprint 4
PASSOS CONCLUÍDOS: 1 (dataset+regras), 2 (ESP32/Wokwi)

ARQUIVOS: regras_risco.py, gerar_dataset.py (seed 241), test_regras.py (Projeto);
 dados/: clientes.csv(5) equipamentos.csv(10) sensores.csv(10) medicoes.csv(600) medicoes_neo4j.csv(30) leituras_invalidas.csv(7)
 Passo 2: wokwi_projeto/{sketch.ino, regras_risco.h, diagram.json, libraries.txt}, serial_para_csv.py,
 saida_esp32/{medicoes_esp32.csv, erros_esp32.csv, medicoes_esp32.jsonl}, README_PASSO2.md

MODELO: Cliente(id_cliente,nome,regiao) | Equipamento(id_equipamento,tipo,modelo,id_cliente,local_instalacao)
 Sensor(id_sensor,tipo,id_equipamento) | Medicao(id_medicao,id_sensor,id_equipamento,timestamp,temperatura_motor,
 vibracao,pressao_oleo,umidade,horas_desde_manutencao,score,risco)  [score adicionado ao CSV]
REGRAS: limites temp 0-150, vib 0-50, oleo 0-10, umid 0-100; inválido => erro, NÃO classifica.
 Score = 40% temp + 30% vib + 20% óleo(invertido) + 10% horas; normalização: temp 60-120, vib 2-25, óleo 4→1, horas 0-500, truncada 0-100
 BAIXO<40 | MEDIO 40-69.99 | ALTO>=70 (alerta). Lambda: média temp <85 BAIXO, 85-100 MEDIO, >100 ALTO.
IDS: MED-00001..00600 (CSV), MED-N001..N030 (Neo4j), MED-E0001.. (ESP32). Equip. do sensor: EQP-001 / SEN-001.
 Perfis: saudável EQP-001/006/009; atenção 002/004/005/010; crítico 003/007/008. 168 ALTO, 189 MEDIO, 243 BAIXO.
 medicoes_neo4j: 13 BAIXO, 11 MEDIO, 6 ALTO.
STATUS PASSO 2: testado no PC (paridade 600/600, sketch com mock, conversor 9/9). Pendente: eu abrir no Wokwi,
 gravar vídeo (≤5 min, não listado) e anotar o link.
PRÓXIMO: Passo 3 (notebook Python).
```
