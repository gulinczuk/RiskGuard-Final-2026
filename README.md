# RiskGuard - Prevenção de sinistros agrícolas com IA (Sompo Seguros)

**Autor:** Gustavo Pugas Linczuk - RM573087 | FIAP - Challenge Sprint 4
**Disciplina deste entregável:** Machine Learning & Modelling (Passo 6)

Sistema que monitora equipamentos agrícolas (trator, colheitadeira, pulverizador, plantadeira, pivô de irrigação)
com sensores IoT, calcula um score de risco (0-100) e classifica em BAIXO / MEDIO / ALTO.
Este repositório traz as regras de risco, o dataset sintético e a comparação de modelos de Machine Learning.

## Estrutura
| Arquivo / pasta | Descrição |
|---|---|
| `regras_risco.py` | Fonte única das regras: limites físicos, pesos, normalização, score, classes, regra da Lambda |
| `test_regras.py` | Testes automatizados das regras |
| `gerar_dataset.py` | Gera os CSVs em `dados/` (seed 241, reprodutível) |
| `treinar_modelos.py` | Treina e compara 8 modelos; gera métricas, gráficos e modelos salvos em `resultados/` |
| `ajuste_modelos.py` | GridSearchCV aninhado, ajuste do limiar de ALTO e regressão do score (usa `dados/` e `resultados/`) |
| `gerar_relatorio_pdf.py` | Gera o relatório técnico `RiskGuard_Relatorio_ML_Sprint4.pdf` |
| `tema_riskguard.py` | Cores e tema dos gráficos |
| `dados/` | clientes, equipamentos, sensores, medicoes (600), medicoes_neo4j (30), leituras_invalidas (7) |
| `resultados/` | tabelas de métricas, gráficos (g1..g5), árvore de regras, modelos `.joblib` |

## Como rodar (macOS / Linux)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python gerar_dataset.py
python test_regras.py
python treinar_modelos.py
python ajuste_modelos.py   # tuning aninhado leva alguns minutos; apague resultados/tuning_aninhado.csv para refazer
python gerar_relatorio_pdf.py
```

## Regras de risco
Score = 0,40·temperatura + 0,30·vibração + 0,20·pressão do óleo (invertida) + 0,10·horas desde a manutenção, cada uma normalizada em 0-100.
Classes: score < 40 BAIXO | 40 a 69,99 MEDIO | >= 70 ALTO. Alerta quando ALTO. Leituras fora dos limites físicos são inválidas e não são classificadas.

## Resultados (acurácia, validação leave-one-equipment-out)
| Modelo | Acurácia |
|---|---|
| Regra Lambda (só temperatura) | 81,0% |
| Árvore de Decisão (prof. 4) | 91,2% |
| KNN (k=7) | 92,8% |
| Gradient Boosting | 94,8% |
| Random Forest | 95,3% |
| Regressão Logística | 96,3% |
| MLP (32-16) | 97,8% |
| **Regressão Logística ajustada (C=100, tuning aninhado)** | **98,7%** |

Recall da classe ALTO: 97,6% a 100%. Com o limiar de decisão ajustado para 0,15, o recall de ALTO chega a 100% (custo hipotético 5:1). Regressão do score: MAE inferior a 1 ponto (R2 = 0,997). Detalhes e interpretação no PDF.

## Limitações
Dados 100% sintéticos e classe derivada do score por regra: os modelos aprendem a regra, não a probabilidade real de sinistro.
O `score` não é usado como feature (evita vazamento).
