/*
 * sketch.ino - Sensor RiskGuard (ESP32 / Wokwi)
 * Projeto : RiskGuard - prevencao de sinistros agricolas com IA | Cliente: Sompo Seguros
 * Autor   : Gustavo Pugas Linczuk - RM573087 | FIAP - Computer Systems & Sensors - Challenge Sprint 4
 *
 * O que faz a cada INTERVALO_MS:
 *   1. LE os 5 canais (temperatura, vibracao, pressao do oleo, umidade, horas desde manutencao)
 *   2. VALIDA: falha de leitura (NaN) e limites fisicos minimo/maximo -> mensagem de erro, NAO classifica
 *   3. CALCULA o score 0-100 e CLASSIFICA em BAIXO / MEDIO / ALTO (mesmas regras do Passo 1)
 *   4. ALERTA LOCAL: LED verde/amarelo/vermelho + buzzer (ALTO) + mensagem com fator principal e acao
 *   5. EMITE dados estruturados: JSON (1 linha por medicao) e CSV (mesmas colunas de dados/medicoes.csv)
 *
 * Simulacao no Wokwi (modo MANUAL, padrao):
 *   5 potenciometros simulam os sensores; botao FALHA (GPIO4) = sensor de temperatura desconectado;
 *   botao FORA (GPIO5) = temperatura 180 C (acima do limite fisico).
 * Modo DEMO_AUTO (MODO_DEMO_AUTO=1): roda uma sequencia pronta de cenarios (saudavel, atencao,
 *   critico, falhas e todos os limites estourados) - util para gravar o video sem ajustar potenciometros.
 */
#include <Arduino.h>
#include "regras_risco.h"

using namespace rg;

// ------------------------------------------------------------ configuracao
#ifndef MODO_DEMO_AUTO
#define MODO_DEMO_AUTO 0          // 0 = potenciometros (manual) | 1 = sequencia automatica de cenarios
#endif
#define ID_EQUIPAMENTO "EQP-001"  // trator - Fazenda Boa Vista - Talhao 3
#define ID_SENSOR      "SEN-001"
#define INTERVALO_MS   2000UL
#define EPOCH_INICIAL  1795635900UL   // 2026-11-25T19:45:00 (relogio simulado: ESP32 sem RTC)

// pinos
const int PIN_TEMP = 34, PIN_VIB = 35, PIN_OLEO = 32, PIN_UMID = 33, PIN_HORAS = 36;  // ADC (entrada)
const int PIN_BTN_FALHA = 4, PIN_BTN_FORA = 5;                                       // botoes (INPUT_PULLUP)
const int PIN_LED_VERDE = 25, PIN_LED_AMARELO = 26, PIN_LED_VERMELHO = 27, PIN_BUZZER = 14;
const int ADC_MAX = 4095;
const double HORAS_MAX_POT = 600.0;   // fundo de escala do potenciometro de horas

// ------------------------------------------------------------ estado
unsigned long ultimaLeitura = 0;
bool primeiraLeitura = true;
unsigned long seq = 0, nValidas = 0, nInvalidas = 0, nAlertas = 0;
unsigned long nBaixo = 0, nMedio = 0, nAlto = 0;

#if MODO_DEMO_AUTO
struct Cenario { const char* nome; double t, v, o, u, h; };
const Cenario CENARIOS[] = {
    {"saudavel",                    75,  6,   4.2, 50,  50},
    {"saudavel",                    78,  7,   4.0, 55,  60},
    {"atencao",                     90,  12,  3.2, 55,  200},
    {"atencao",                     95,  14,  2.8, 60,  250},
    {"critico",                     110, 24,  1.5, 50,  450},
    {"critico",                     118, 28,  1.2, 45,  480},
    {"FALHA: sensor de temperatura desconectado", NAN, 8, 4.0, 50, 100},
    {"temperatura acima do limite (180 C)",       180, 8, 4.0, 50, 100},
    {"vibracao acima do limite (75 mm/s)",        80,  75, 4.0, 50, 100},
    {"pressao do oleo acima do limite (12 bar)",  80,  8, 12.0, 50, 100},
    {"umidade acima de 100%",                     80,  8, 4.0, 140, 100},
    {"horas desde manutencao negativas",          80,  8, 4.0, 50, -5},
    {"borda valida maxima (150 C, 500 h)",        150, 25, 1.0, 100, 500},
    {"sensor recuperado",           72,  5,   4.3, 48,  55},
};
const int N_CENARIOS = sizeof(CENARIOS) / sizeof(CENARIOS[0]);
#endif

// ------------------------------------------------------------ atuadores
void ledsApagar() {
    digitalWrite(PIN_LED_VERDE, LOW);
    digitalWrite(PIN_LED_AMARELO, LOW);
    digitalWrite(PIN_LED_VERMELHO, LOW);
}

// buzzer passivo: onda quadrada ~2 kHz (nao depende da versao do core Arduino-ESP32)
void bipe(unsigned long ms) {
    unsigned long fim = millis() + ms;
    while (millis() < fim) {
        digitalWrite(PIN_BUZZER, HIGH); delayMicroseconds(250);
        digitalWrite(PIN_BUZZER, LOW);  delayMicroseconds(250);
    }
}

// alerta local conforme o resultado
void atuarLocal(const Resultado& r) {
    ledsApagar();
    if (!r.valida) {                         // erro de leitura: pisca os 3 LEDs, sem classificar
        for (int i = 0; i < 3; i++) {
            digitalWrite(PIN_LED_VERDE, HIGH); digitalWrite(PIN_LED_AMARELO, HIGH); digitalWrite(PIN_LED_VERMELHO, HIGH);
            bipe(60);
            ledsApagar();
            delay(150);
        }
    } else if (r.alerta) {                   // ALTO: LED vermelho fixo + 3 bipes
        digitalWrite(PIN_LED_VERMELHO, HIGH);
        for (int i = 0; i < 3; i++) { bipe(150); delay(100); }
    } else if (std::strcmp(r.risco, "MEDIO") == 0) {
        digitalWrite(PIN_LED_AMARELO, HIGH);
    } else {
        digitalWrite(PIN_LED_VERDE, HIGH);
    }
}

// ------------------------------------------------------------ leitura dos sensores
double lerCanal(int pin, double maximo) {
    long soma = 0;
    for (int i = 0; i < 8; i++) soma += analogRead(pin);   // media de 8 amostras (reduz ruido)
    return (soma / 8.0) / ADC_MAX * maximo;
}

Leitura lerSensores() {
#if MODO_DEMO_AUTO
    const Cenario& c = CENARIOS[(seq - 1) % N_CENARIOS];
    Serial.print("[RISKGUARD] --- cenario de demonstracao: ");
    Serial.print(c.nome);
    Serial.println(" ---");
    Leitura l = {c.t, c.v, c.o, c.u, c.h};
    return l;
#else
    Leitura l;
    l.temperatura_motor       = lerCanal(PIN_TEMP,  TEMP_MAX);        // 0-150 C
    l.vibracao                = lerCanal(PIN_VIB,   VIB_MAX);         // 0-50 mm/s
    l.pressao_oleo            = lerCanal(PIN_OLEO,  OLEO_MAX);        // 0-10 bar
    l.umidade                 = lerCanal(PIN_UMID,  UMID_MAX);        // 0-100 %
    l.horas_desde_manutencao  = lerCanal(PIN_HORAS, HORAS_MAX_POT);   // 0-600 h
    if (digitalRead(PIN_BTN_FORA) == LOW)  l.temperatura_motor = 180.0;   // injeta valor fora do limite
    if (digitalRead(PIN_BTN_FALHA) == LOW) l.temperatura_motor = NAN;     // injeta falha de leitura
    return l;
#endif
}

// ------------------------------------------------------------ ciclo de medicao
void executarCiclo() {
    seq++;
    Registro g;
    snprintf(g.id_medicao, sizeof g.id_medicao, "MED-E%04lu", seq);   // E = gerada pelo ESP32 (nao colide com MED-0xxxx / MED-Nxxx)
    g.id_sensor = ID_SENSOR;
    g.id_equipamento = ID_EQUIPAMENTO;
    formatarTimestamp(g.timestamp, sizeof g.timestamp, (time_t)(EPOCH_INICIAL + millis() / 1000UL));
    g.leitura = lerSensores();
    g.res = classificar(g.leitura);

    char buf[768];
    formatarLinha(buf, sizeof buf, g);
    Serial.println(buf);

    if (g.res.valida) {
        nValidas++;
        if (g.res.alerta) {
            nAlertas++;
            formatarAlerta(buf, sizeof buf, g);
            Serial.println(buf);
        }
        if (std::strcmp(g.res.risco, "BAIXO") == 0) nBaixo++;
        else if (std::strcmp(g.res.risco, "MEDIO") == 0) nMedio++;
        else nAlto++;
    } else {
        nInvalidas++;
    }

    formatarJson(buf, sizeof buf, g);       // dado estruturado 1: JSON (uma linha por medicao)
    Serial.println(buf);
    if (g.res.valida) formatarCsv(buf, sizeof buf, g);   // dado estruturado 2: CSV
    else              formatarCsvErro(buf, sizeof buf, g);
    Serial.println(buf);

    atuarLocal(g.res);

    if (seq % 10 == 0) {
        snprintf(buf, sizeof buf,
                 "[RISKGUARD][RESUMO] leituras=%lu validas=%lu invalidas=%lu alertas=%lu | BAIXO=%lu MEDIO=%lu ALTO=%lu",
                 seq, nValidas, nInvalidas, nAlertas, nBaixo, nMedio, nAlto);
        Serial.println(buf);
    }
}

// ------------------------------------------------------------ Arduino
void setup() {
    Serial.begin(115200);
    pinMode(PIN_BTN_FALHA, INPUT_PULLUP);
    pinMode(PIN_BTN_FORA, INPUT_PULLUP);
    pinMode(PIN_LED_VERDE, OUTPUT);
    pinMode(PIN_LED_AMARELO, OUTPUT);
    pinMode(PIN_LED_VERMELHO, OUTPUT);
    pinMode(PIN_BUZZER, OUTPUT);

    // autoteste dos LEDs
    digitalWrite(PIN_LED_VERDE, HIGH); digitalWrite(PIN_LED_AMARELO, HIGH); digitalWrite(PIN_LED_VERMELHO, HIGH);
    delay(500);
    ledsApagar();

    Serial.println("[RISKGUARD] ==============================================================");
    Serial.println("[RISKGUARD] Sensor iniciado | Gustavo Pugas Linczuk - RM573087");
    Serial.print("[RISKGUARD] equipamento=" ID_EQUIPAMENTO " sensor=" ID_SENSOR " | modo=");
#if MODO_DEMO_AUTO
    Serial.println("DEMO_AUTO (sequencia de cenarios)");
#else
    Serial.println("MANUAL (potenciometros + botoes FALHA/FORA)");
#endif
    Serial.println("[RISKGUARD] limites validos: temp 0-150 C | vib 0-50 mm/s | oleo 0-10 bar | umidade 0-100 %");
    Serial.println("[RISKGUARD] classes: score<40 BAIXO | 40-69.99 MEDIO | >=70 ALTO (alerta)");
    Serial.println("[RISKGUARD] ==============================================================");
    Serial.println(CSV_CABECALHO);
}

void loop() {
    if (primeiraLeitura || millis() - ultimaLeitura >= INTERVALO_MS) {
        primeiraLeitura = false;
        executarCiclo();
        ultimaLeitura = millis();
    }
    delay(10);
}
