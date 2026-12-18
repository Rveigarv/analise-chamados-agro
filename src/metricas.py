"""
Definições dos indicadores de atendimento, compartilhadas entre a conferência
da etapa 4 (src/04_indicadores.py) e o dashboard (app/dashboard.py).

Manter as definições num lugar só garante que o dashboard mostre exatamente os
mesmos números que as consultas SQL. As explicações de cada indicador estão em
docs/indicadores.md.
"""

import numpy as np
import pandas as pd

# DECISÃO: metas de primeira resposta por canal, em horas úteis. São metas
# hipotéticas, definidas a partir do que o cliente espera de cada canal:
# quem liga e não é atendido espera retorno rápido; quem manda e-mail aceita
# resposta no mesmo dia útil.
SLA_CANAL = pd.DataFrame([
    ("Telefone", 1.0, "Retorno em até 1 hora útil"),
    ("Mensagem", 4.0, "Resposta em até 4 horas úteis (meio expediente)"),
    ("E-mail", 10.0, "Resposta em até 1 dia útil"),
], columns=["canal", "meta_horas_uteis", "descricao"])


def p90(serie: pd.Series) -> float:
    """Tempo dentro do qual 90% dos chamados foram atendidos.
    Mesmo método do SQL: o valor na posição ceil(0,9 * n) da lista ordenada."""
    valores = serie.dropna()
    return float(np.quantile(valores, 0.9, method="inverted_cdf")) if len(valores) else np.nan


def dentro_sla(df: pd.DataFrame) -> pd.Series:
    """1/0 para chamados com resposta registrada e canal com meta; NaN para os demais."""
    meta = df["canal"].map(SLA_CANAL.set_index("canal")["meta_horas_uteis"])
    resultado = (df["horas_uteis_1a_resposta"] <= meta).astype(float)
    return resultado.where(meta.notna() & df["horas_uteis_1a_resposta"].notna())


def resumo(df: pd.DataFrame) -> dict[str, float]:
    """Indicadores principais de um conjunto qualquer de chamados."""
    resolvidos = df[df["status"] == "Resolvido"]
    reaberto = resolvidos["reaberto"].dropna().astype(float)
    return {
        "chamados": len(df),
        "pct_resolvidos": 100 * (df["status"] == "Resolvido").mean() if len(df) else np.nan,
        "mediana_h_1a_resposta": df["horas_uteis_1a_resposta"].median(),
        "p90_h_1a_resposta": p90(df["horas_uteis_1a_resposta"]),
        "pct_sla_1a_resposta": 100 * dentro_sla(df).mean(),
        "mediana_h_resolucao": resolvidos["horas_uteis_resolucao"].median(),
        "pct_reabertura": 100 * reaberto.mean() if len(reaberto) else np.nan,
    }
