/*
 * regras_risco.h - Regras de risco RiskGuard em C++ (espelho de regras_risco.py do Passo 1)
 * Projeto : RiskGuard - prevencao de sinistros agricolas com IA | Cliente: Sompo Seguros
 * Autor   : Gustavo Pugas Linczuk - RM573087 | FIAP - Challenge Sprint 4
 *
 * C++ puro (sem Arduino.h): roda no ESP32/Wokwi E no PC (g++), o que permite testar
 * a paridade com o Python. Mesmos limites, pesos, faixas de normalizacao e classes.
 */
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstddef>
#include <ctime>

namespace rg {

// ------------------------------------------------------------ limites fisicos validos
static const double TEMP_MIN = 0,  TEMP_MAX = 150;   // graus C
static const double VIB_MIN  = 0,  VIB_MAX  = 50;    // mm/s
static const double OLEO_MIN = 0,  OLEO_MAX = 10;    // bar
static const double UMID_MIN = 0,  UMID_MAX = 100;   // %

// ------------------------------------------------------------ pesos do score (somam 1.0)
static const double PESO_TEMP = 0.40, PESO_VIB = 0.30, PESO_OLEO = 0.20, PESO_HORAS = 0.10;

// ------------------------------------------------------------ faixas de normalizacao 0-100
// (decisao de projeto registrada no Passo 1; 0 = ideal, 100 = critico, truncando fora da faixa)
static const double NORM_TEMP_INI  = 60.0, NORM_TEMP_FIM  = 120.0;
static const double NORM_VIB_INI   = 2.0,  NORM_VIB_FIM   = 25.0;
static const double NORM_OLEO_INI  = 4.0,  NORM_OLEO_FIM  = 1.0;   // INVERTIDA
static const double NORM_HORAS_INI = 0.0,  NORM_HORAS_FIM = 500.0;

static const double LIMIAR_MEDIO = 40;   // score < 40  -> BAIXO
static const double LIMIAR_ALTO  = 70;   // score >= 70 -> ALTO ; 40 a 69.99 -> MEDIO

// ------------------------------------------------------------ tipos
struct Leitura {
    double temperatura_motor;       // graus C   (NAN = falha de leitura)
    double vibracao;                // mm/s
    double pressao_oleo;            // bar
    double umidade;                 // %
    double horas_desde_manutencao;  // h
};

static const int MAX_ERROS = 5;
static const int TAM_MSG = 88;
struct Erros {
    int n;
    char msg[MAX_ERROS][TAM_MSG];
};

struct Resultado {
    bool valida;
    double score;                   // NAN se invalida
    const char* risco;              // "BAIXO"/"MEDIO"/"ALTO" ou nullptr se invalida
    bool alerta;                    // true somente se ALTO
    const char* fator_principal;    // variavel com maior contribuicao ponderada (explicabilidade)
    Erros erros;
};

struct Registro {
    char id_medicao[16];
    const char* id_sensor;
    const char* id_equipamento;
    char timestamp[24];
    Leitura leitura;
    Resultado res;
};

// ------------------------------------------------------------ validacao
inline void checarFaixa(Erros& e, const char* nome, double v, double mn, double mx) {
    if (e.n >= MAX_ERROS) return;
    if (std::isnan(v))
        snprintf(e.msg[e.n++], TAM_MSG, "%s: falha de leitura (valor ausente/NaN)", nome);
    else if (v < mn || v > mx)
        snprintf(e.msg[e.n++], TAM_MSG, "%s: %.2f fora do limite fisico [%g, %g]", nome, v, mn, mx);
}

inline Erros validar(const Leitura& l) {
    Erros e;
    e.n = 0;
    checarFaixa(e, "temperatura_motor", l.temperatura_motor, TEMP_MIN, TEMP_MAX);
    checarFaixa(e, "vibracao",          l.vibracao,          VIB_MIN,  VIB_MAX);
    checarFaixa(e, "pressao_oleo",      l.pressao_oleo,      OLEO_MIN, OLEO_MAX);
    checarFaixa(e, "umidade",           l.umidade,           UMID_MIN, UMID_MAX);
    if (e.n < MAX_ERROS && (std::isnan(l.horas_desde_manutencao) || l.horas_desde_manutencao < 0))
        snprintf(e.msg[e.n++], TAM_MSG, "horas_desde_manutencao: ausente ou negativa");
    return e;
}

// ------------------------------------------------------------ score e classe
inline double normalizar(double v, double ini, double fim) {
    double n = (v - ini) / (fim - ini) * 100.0;
    if (n < 0.0) return 0.0;
    if (n > 100.0) return 100.0;
    return n;
}

inline double arredondar2(double x) { return std::floor(x * 100.0 + 0.5) / 100.0; }

inline const char* classeDoScore(double s) {
    if (s >= LIMIAR_ALTO) return "ALTO";
    if (s >= LIMIAR_MEDIO) return "MEDIO";
    return "BAIXO";
}

// Valida, calcula e classifica. Leitura invalida NAO e classificada.
inline Resultado classificar(const Leitura& l) {
    Resultado r;
    r.erros = validar(l);
    r.valida = (r.erros.n == 0);
    r.score = NAN;
    r.risco = nullptr;
    r.alerta = false;
    r.fator_principal = nullptr;
    if (!r.valida) return r;

    double ct = PESO_TEMP  * normalizar(l.temperatura_motor,      NORM_TEMP_INI,  NORM_TEMP_FIM);
    double cv = PESO_VIB   * normalizar(l.vibracao,               NORM_VIB_INI,   NORM_VIB_FIM);
    double co = PESO_OLEO  * normalizar(l.pressao_oleo,           NORM_OLEO_INI,  NORM_OLEO_FIM);
    double ch = PESO_HORAS * normalizar(l.horas_desde_manutencao, NORM_HORAS_INI, NORM_HORAS_FIM);

    r.score = arredondar2(ct + cv + co + ch);
    r.risco = classeDoScore(r.score);
    r.alerta = (std::strcmp(r.risco, "ALTO") == 0);

    // fator principal = maior contribuicao ponderada (explica o alerta)
    double maior = ct;
    r.fator_principal = "temperatura_motor";
    if (cv > maior) { maior = cv; r.fator_principal = "vibracao"; }
    if (co > maior) { maior = co; r.fator_principal = "pressao_oleo"; }
    if (ch > maior) { maior = ch; r.fator_principal = "horas_desde_manutencao"; }
    return r;
}

inline const char* acaoRecomendada(const char* fator) {
    if (!fator) return "verificar sensores";
    if (!std::strcmp(fator, "temperatura_motor")) return "reduzir carga e verificar arrefecimento/radiador";
    if (!std::strcmp(fator, "vibracao"))          return "parar e inspecionar rolamentos, correias e fixacoes";
    if (!std::strcmp(fator, "pressao_oleo"))      return "checar nivel e filtro de oleo; parar se persistir";
    return "agendar manutencao preventiva imediata";
}

// ------------------------------------------------------------ timestamp
inline void formatarTimestamp(char* buf, size_t tam, time_t epoch) {
    struct tm t;
    gmtime_r(&epoch, &t);
    strftime(buf, tam, "%Y-%m-%dT%H:%M:%S", &t);
}

// ------------------------------------------------------------ saida estruturada
static const char* CSV_CABECALHO =
    "CSV_HEADER,id_medicao,id_sensor,id_equipamento,timestamp,temperatura_motor,vibracao,"
    "pressao_oleo,umidade,horas_desde_manutencao,score,risco";

inline void anexar(char* buf, size_t tam, size_t& pos, const char* fmt, ...) {
    if (pos >= tam - 1) return;
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(buf + pos, tam - pos, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    pos += (size_t)n;
    if (pos > tam - 1) pos = tam - 1;
}

inline void anexarNumJson(char* buf, size_t tam, size_t& pos, const char* chave, double v, int casas) {
    if (std::isnan(v)) anexar(buf, tam, pos, "\"%s\":null,", chave);
    else               anexar(buf, tam, pos, "\"%s\":%.*f,", chave, casas, v);
}

// Uma linha JSON por medicao (NDJSON). Campos nulos quando invalida.
inline void formatarJson(char* buf, size_t tam, const Registro& g) {
    size_t p = 0;
    buf[0] = '\0';
    anexar(buf, tam, p, "{\"id_medicao\":\"%s\",\"id_sensor\":\"%s\",\"id_equipamento\":\"%s\",\"timestamp\":\"%s\",",
           g.id_medicao, g.id_sensor, g.id_equipamento, g.timestamp);
    anexarNumJson(buf, tam, p, "temperatura_motor",      g.leitura.temperatura_motor, 2);
    anexarNumJson(buf, tam, p, "vibracao",               g.leitura.vibracao, 2);
    anexarNumJson(buf, tam, p, "pressao_oleo",           g.leitura.pressao_oleo, 2);
    anexarNumJson(buf, tam, p, "umidade",                g.leitura.umidade, 2);
    anexarNumJson(buf, tam, p, "horas_desde_manutencao", g.leitura.horas_desde_manutencao, 1);
    anexarNumJson(buf, tam, p, "score",                  g.res.score, 2);
    if (g.res.risco) anexar(buf, tam, p, "\"risco\":\"%s\",", g.res.risco);
    else             anexar(buf, tam, p, "\"risco\":null,");
    anexar(buf, tam, p, "\"valida\":%s,\"alerta\":%s,", g.res.valida ? "true" : "false", g.res.alerta ? "true" : "false");
    if (g.res.fator_principal) anexar(buf, tam, p, "\"fator_principal\":\"%s\",", g.res.fator_principal);
    else                       anexar(buf, tam, p, "\"fator_principal\":null,");
    anexar(buf, tam, p, "\"erros\":[");
    for (int i = 0; i < g.res.erros.n; i++)
        anexar(buf, tam, p, "%s\"%s\"", i ? "," : "", g.res.erros.msg[i]);
    anexar(buf, tam, p, "]}");
}

// Linha CSV (mesmas colunas de dados/medicoes.csv) - so para leituras validas
inline void formatarCsv(char* buf, size_t tam, const Registro& g) {
    snprintf(buf, tam, "CSV,%s,%s,%s,%s,%.2f,%.2f,%.2f,%.2f,%.1f,%.2f,%s",
             g.id_medicao, g.id_sensor, g.id_equipamento, g.timestamp,
             g.leitura.temperatura_motor, g.leitura.vibracao, g.leitura.pressao_oleo, g.leitura.umidade,
             g.leitura.horas_desde_manutencao, g.res.score, g.res.risco);
}

// Linha CSV de erro (leitura invalida): id, timestamp, erros separados por " | "
inline void formatarCsvErro(char* buf, size_t tam, const Registro& g) {
    size_t p = 0;
    buf[0] = '\0';
    anexar(buf, tam, p, "CSV_ERRO,%s,%s,", g.id_medicao, g.timestamp);
    for (int i = 0; i < g.res.erros.n; i++)
        anexar(buf, tam, p, "%s%s", i ? " | " : "", g.res.erros.msg[i]);
}

inline void valorTxt(char* out, size_t tam, const char* fmt, double v) {
    if (std::isnan(v)) snprintf(out, tam, "ERRO");
    else snprintf(out, tam, fmt, v);
}

// Linha legivel para o Serial Monitor (prefixo [RISKGUARD])
inline void formatarLinha(char* buf, size_t tam, const Registro& g) {
    char t[12], v[12], o[12], u[12], h[12];
    valorTxt(t, sizeof t, "%.1f", g.leitura.temperatura_motor);
    valorTxt(v, sizeof v, "%.1f", g.leitura.vibracao);
    valorTxt(o, sizeof o, "%.2f", g.leitura.pressao_oleo);
    valorTxt(u, sizeof u, "%.1f", g.leitura.umidade);
    valorTxt(h, sizeof h, "%.0f", g.leitura.horas_desde_manutencao);
    size_t p = 0;
    buf[0] = '\0';
    if (g.res.valida) {
        anexar(buf, tam, p, "[RISKGUARD] %s %s %s | T=%sC V=%smm/s P=%sbar U=%s%% H=%sh | score=%.2f | %s",
               g.id_medicao, g.timestamp, g.id_equipamento, t, v, o, u, h, g.res.score, g.res.risco);
    } else {
        anexar(buf, tam, p, "[RISKGUARD][ERRO] %s %s %s | T=%s V=%s P=%s U=%s H=%s | leitura invalida, NAO classificada: ",
               g.id_medicao, g.timestamp, g.id_equipamento, t, v, o, u, h);
        for (int i = 0; i < g.res.erros.n; i++)
            anexar(buf, tam, p, "%s%s", i ? "; " : "", g.res.erros.msg[i]);
    }
}

inline void formatarAlerta(char* buf, size_t tam, const Registro& g) {
    snprintf(buf, tam, "[RISKGUARD][ALERTA] %s RISCO ALTO (score %.2f) | fator principal: %s | acao: %s",
             g.id_equipamento, g.res.score, g.res.fator_principal, acaoRecomendada(g.res.fator_principal));
}

}  // namespace rg
