"""
Etapa 4 — Indicadores de atendimento, calculados em SQL e conferidos em Pandas.

1. Monta um banco SQLite (data/processed/atendimento.db) com as tabelas
   chamados, pedidos, filiais e sla_canal (esquema em sql/00_esquema.sql).
2. Executa cada consulta da pasta sql/ e grava o resultado em
   reports/indicadores/<nome_da_consulta>.csv.
3. Recalcula os principais indicadores em Pandas e confere se batem com o SQL.
   Dois caminhos independentes chegando ao mesmo número dão confiança de
   que a definição foi implementada corretamente.

As definições de cada indicador estão em docs/indicadores.md e em src/metricas.py.

Uso:
    python src/04_indicadores.py
"""

from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from metricas import SLA_CANAL, dentro_sla, p90

RAIZ = Path(__file__).resolve().parents[1]
PASTA_SQL = RAIZ / "sql"
PASTA_SAIDA = RAIZ / "reports" / "indicadores"
ARQ_BANCO = RAIZ / "data" / "processed" / "atendimento.db"

COLUNAS_CHAMADOS = [
    "id_chamado", "data_abertura", "data_primeira_resposta", "data_resolucao", "ano_mes", "periodo_safra",
    "id_filial", "canal", "categoria_motivo", "id_pedido", "status", "reaberto",
    "horas_1a_resposta", "horas_uteis_1a_resposta", "horas_resolucao", "horas_uteis_resolucao",
]


# ---------------------------------------------------------------------------
# 1. Banco de dados
# ---------------------------------------------------------------------------
def montar_banco() -> tuple[sqlite3.Connection, pd.DataFrame]:
    chamados = pd.read_csv(RAIZ / "data" / "processed" / "chamados_tratados.csv")
    pedidos = pd.read_csv(RAIZ / "data" / "raw" / "pedidos.csv")
    filiais = pd.read_csv(RAIZ / "data" / "raw" / "filiais.csv")

    ARQ_BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(ARQ_BANCO)
    con.executescript((PASTA_SQL / "00_esquema.sql").read_text(encoding="utf-8"))

    tabela_chamados = chamados[COLUNAS_CHAMADOS].copy()
    tabela_chamados["reaberto"] = tabela_chamados["reaberto"].map({True: 1, False: 0})  # NaN continua NULL
    for nome, tabela in [("filiais", filiais), ("pedidos", pedidos), ("sla_canal", SLA_CANAL),
                         ("chamados", tabela_chamados)]:
        tabela.to_sql(nome, con, if_exists="append", index=False)
    con.commit()
    return con, chamados


# ---------------------------------------------------------------------------
# 2. Consultas SQL
# ---------------------------------------------------------------------------
def executar_consultas(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    resultados = {}
    for arquivo in sorted(PASTA_SQL.glob("[0-9][0-9]_*.sql")):
        if arquivo.stem.startswith("00_"):
            continue
        nome = arquivo.stem[3:]  # "02_indicadores_por_filial" -> "indicadores_por_filial"
        resultado = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        resultado.to_csv(PASTA_SAIDA / f"{nome}.csv", index=False)
        resultados[nome] = resultado
    return resultados


# ---------------------------------------------------------------------------
# 3. Conferência em Pandas
# ---------------------------------------------------------------------------
def conferir(nome: str, sql: pd.Series, pandas: pd.Series) -> None:
    sql, pandas = sql.astype(float).round(1), pandas.astype(float).round(1)
    diferentes = ~np.isclose(sql.to_numpy(), pandas.to_numpy(), atol=0.051)
    assert not diferentes.any(), f"SQL e Pandas divergem em {nome}:\n{pd.DataFrame({'sql': sql, 'pandas': pandas})}"


def conferir_com_pandas(df: pd.DataFrame, r: dict[str, pd.DataFrame]) -> None:
    resolvidos = df[df["status"] == "Resolvido"]
    df = df.assign(dentro_sla=dentro_sla(df))

    geral = r["visao_geral"].iloc[0]
    conferir("visão geral", geral[["total_chamados", "mediana_h_1a_resposta", "mediana_h_resolucao",
                                   "pct_reabertura", "pct_sla_1a_resposta"]],
             pd.Series([len(df), df["horas_uteis_1a_resposta"].median(),
                        resolvidos["horas_uteis_resolucao"].median(),
                        100 * resolvidos["reaberto"].dropna().astype(float).mean(),
                        100 * df["dentro_sla"].mean()]))

    com_filial = df[df["id_filial"].notna()]
    por_filial = com_filial.groupby("filial").agg(
        chamados=("id_chamado", "count"),
        mediana_h_1a_resposta=("horas_uteis_1a_resposta", "median"),
        p90_h_1a_resposta=("horas_uteis_1a_resposta", p90),
        pct_sla_1a_resposta=("dentro_sla", lambda s: 100 * s.mean()),
    )
    por_filial["mediana_h_resolucao"] = (com_filial[com_filial["status"] == "Resolvido"]
                                         .groupby("filial")["horas_uteis_resolucao"].median())
    sql_filial = r["indicadores_por_filial"].set_index("filial")
    for coluna in por_filial.columns:
        conferir(f"por filial / {coluna}", sql_filial[coluna], por_filial.loc[sql_filial.index, coluna])

    volume = df["categoria_motivo"].value_counts()
    sql_motivo = r["volume_por_motivo"].set_index("categoria_motivo")
    conferir("volume por motivo", sql_motivo["chamados"], volume.loc[sql_motivo.index])

    sla_canal = df[df["canal"].isin(SLA_CANAL["canal"])].groupby(["canal", "periodo_safra"])["dentro_sla"].mean()
    sql_sla = r["sla_por_canal"].set_index(["canal", "periodo_safra"])
    conferir("SLA por canal", sql_sla["pct_sla_1a_resposta"], 100 * sla_canal.loc[sql_sla.index])


# ---------------------------------------------------------------------------
# 4. Execução
# ---------------------------------------------------------------------------
def main() -> None:
    con, chamados = montar_banco()
    resultados = executar_consultas(con)
    con.close()
    conferir_com_pandas(chamados, resultados)

    pd.set_option("display.width", 160)
    for nome, tabela in resultados.items():
        print(f"\n=== {nome} ===")
        print(tabela.head(12).to_string(index=False))
    print(f"\nSQL e Pandas conferem. Banco: {ARQ_BANCO.relative_to(RAIZ)} | "
          f"resultados: {PASTA_SAIDA.relative_to(RAIZ)}/")


if __name__ == "__main__":
    main()
