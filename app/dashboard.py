"""
Etapa 5 — Dashboard de atendimento (Streamlit).

Alternativa em Python ao Power BI: os mesmos indicadores da etapa 4, com
filtros por período, filial e canal, e uma leitura escrita do que cada
número mostra e do que não mostra.

Uso:
    streamlit run app/dashboard.py
"""

from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ / "src"))
from estilo_graficos import AZUL, COR_CANAL, GRADE, TEXTO, TEXTO_APAGADO, TEXTO_SECUNDARIO, formatar_horas  # noqa: E402
from metricas import SLA_CANAL, dentro_sla, resumo  # noqa: E402

ARQ_DADOS = RAIZ / "data" / "processed" / "chamados_tratados.csv"

st.set_page_config(page_title="Painel de Atendimento", page_icon="📞", layout="wide")


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------
@st.cache_data
def carregar() -> pd.DataFrame:
    df = pd.read_csv(ARQ_DADOS, parse_dates=["data_abertura", "data_primeira_resposta", "data_resolucao"])
    df["dentro_sla"] = dentro_sla(df)
    return df


if not ARQ_DADOS.exists():
    st.error("Base tratada não encontrada. Rode antes: `python src/01_gerar_dados.py` e "
             "`python src/02_limpar_dados.py`.")
    st.stop()

df = carregar()
meses = sorted(df["ano_mes"].unique())
filiais = sorted(f for f in df["filial"].unique() if f != "Não informada")
canais = [c for c in [*COR_CANAL, "Não informado"] if c in df["canal"].unique()]


# ---------------------------------------------------------------------------
# Filtros
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Filtros")
    inicio, fim = st.select_slider("Período", options=meses, value=(meses[0], meses[-1]),
                                   format_func=lambda m: f"{m[5:]}/{m[:4]}")
    filiais_sel = st.multiselect("Filiais", filiais, default=filiais)
    canais_sel = st.multiselect("Canais", canais, default=canais)
    st.divider()
    st.caption("**Base fictícia**, gerada para fins de portfólio. Nenhum dado é de empresa real.")
    st.caption("Tempos em **horas úteis** (seg–sex 8h–18h, sáb 8h–12h).")

if not filiais_sel or not canais_sel:
    st.warning("Selecione ao menos uma filial e um canal.")
    st.stop()

no_periodo = df[df["ano_mes"].between(inicio, fim) & df["canal"].isin(canais_sel)]
# Com todas as filiais selecionadas, entram também os chamados sem filial identificada (~1%),
# para os totais baterem com os indicadores da etapa 4.
filtrando_filial = len(filiais_sel) < len(filiais)
sel = no_periodo[no_periodo["filial"].isin(filiais_sel)] if filtrando_filial else no_periodo
# Referência para comparação: todas as filiais no mesmo período e canais.
ref = resumo(no_periodo)
ind = resumo(sel)

if sel.empty:
    st.warning("Nenhum chamado com esses filtros.")
    st.stop()


# ---------------------------------------------------------------------------
# Helpers de gráfico
# ---------------------------------------------------------------------------
def estilizar(fig: go.Figure, altura: int = 340) -> go.Figure:
    fig.update_layout(
        height=altura, margin=dict(l=10, r=10, t=10, b=10),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXTO_SECUNDARIO, size=13), hoverlabel=dict(font_size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRADE, title_font_color=TEXTO_APAGADO)
    fig.update_yaxes(gridcolor=GRADE, zeroline=False, title_font_color=TEXTO_APAGADO)
    return fig


SEM_BARRA = {"displayModeBar": False}


def le(mostra: str, nao_mostra: str) -> None:
    st.caption(f"**Mostra:** {mostra}  \n**Não mostra:** {nao_mostra}")


def fmt_pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


# ---------------------------------------------------------------------------
# Cabeçalho e indicadores
# ---------------------------------------------------------------------------
st.title("Painel de Atendimento")
st.caption(f"Distribuidora de insumos agrícolas · {inicio[5:]}/{inicio[:4]} a {fim[5:]}/{fim[:4]} · "
           f"{len(filiais_sel)} de {len(filiais)} filiais · {', '.join(canais_sel)}")


def delta(chave: str, sufixo: str, casas: int = 1):
    """Diferença para a média das filiais no mesmo período — só aparece quando há filtro de filial."""
    if not filtrando_filial:
        return None
    d = ind[chave] - ref[chave]
    return f"{d:+.{casas}f}{sufixo} vs. geral".replace(".", ",")


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Chamados", f"{ind['chamados']:,}".replace(",", "."))
c2.metric("SLA de 1ª resposta", fmt_pct(ind["pct_sla_1a_resposta"]), delta("pct_sla_1a_resposta", " p.p."),
          help="% de chamados respondidos dentro da meta do canal: telefone 1 h, mensagem 4 h, e-mail 10 h úteis.")
c3.metric("Mediana da 1ª resposta", formatar_horas(ind["mediana_h_1a_resposta"]),
          delta("mediana_h_1a_resposta", " h", 2), delta_color="inverse",
          help="Metade dos chamados foi respondida mais rápido que isso, metade mais devagar.")
c4.metric("Mediana de resolução", formatar_horas(ind["mediana_h_resolucao"]),
          delta("mediana_h_resolucao", " h"), delta_color="inverse",
          help="Da abertura à resolução, só chamados resolvidos.")
c5.metric("Reabertura", fmt_pct(ind["pct_reabertura"]), delta("pct_reabertura", " p.p."), delta_color="inverse",
          help="% dos chamados resolvidos que o cliente precisou reabrir.")


# ---------------------------------------------------------------------------
# Leitura automática do recorte selecionado
# ---------------------------------------------------------------------------
por_filial = (sel[sel["filial"] != "Não informada"].groupby("filial")
              .agg(chamados=("id_chamado", "count"), sla=("dentro_sla", "mean")))
por_canal = sel.groupby("canal")["dentro_sla"].mean().dropna()
resolvidos = sel[sel["status"] == "Resolvido"]
esforco = (resolvidos[resolvidos["categoria_motivo"] != "Não informado"]
           .groupby("categoria_motivo")["horas_uteis_resolucao"].sum())
pct_esforco = esforco / esforco.sum()
volume_motivo = sel["categoria_motivo"].value_counts(normalize=True)

frases = [f"De cada 10 chamados, **{ind['pct_sla_1a_resposta'] / 10:.0f}** foram respondidos dentro do prazo."]
if len(por_filial) > 1:
    melhor, pior = por_filial["sla"].idxmax(), por_filial["sla"].idxmin()
    frases.append(f"A filial com melhor SLA é **{melhor}** ({fmt_pct(100 * por_filial.loc[melhor, 'sla'])}); "
                  f"a pior é **{pior}** ({fmt_pct(100 * por_filial.loc[pior, 'sla'])}).")
if len(por_canal) > 1:
    canal_pior = por_canal.idxmin()
    frases.append(f"O canal com mais atrasos é **{canal_pior}**, com {fmt_pct(100 * por_canal.min())} no prazo.")
if not esforco.empty:
    # O motivo mais desproporcional: maior razão entre participação nas horas e no volume.
    caro = (pct_esforco / volume_motivo.reindex(pct_esforco.index)).idxmax()
    frases.append(f"**{caro}** é {fmt_pct(100 * volume_motivo.get(caro, 0))} do volume, mas "
                  f"{fmt_pct(100 * pct_esforco[caro])} das horas até a resolução.")
st.info("  \n".join(frases), icon="📝")


# ---------------------------------------------------------------------------
# Abas
# ---------------------------------------------------------------------------
aba_tempo, aba_filiais, aba_canais, aba_motivos, aba_ler = st.tabs(
    ["Evolução mensal", "Filiais", "Canais", "Motivos", "Como ler os indicadores"])

with aba_tempo:
    mensal = (sel.groupby("ano_mes")
              .agg(chamados=("id_chamado", "count"), sla=("dentro_sla", "mean"))
              .reset_index())
    mensal["mes"] = pd.to_datetime(mensal["ano_mes"])
    mensal["sla"] *= 100

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Chamados por mês")
        fig = px.line(mensal, x="mes", y="chamados", markers=True,
                      labels={"mes": "", "chamados": "chamados"})
        fig.update_traces(line_color=AZUL, line_width=2, marker_size=7,
                          hovertemplate="%{x|%m/%Y}<br><b>%{y}</b> chamados<extra></extra>")
        fig.update_yaxes(rangemode="tozero")
        st.plotly_chart(estilizar(fig), width="stretch", config=SEM_BARRA)
        le("o volume segue o calendário agrícola: sobe no plantio (jan–fev e set–nov).",
           "se o volume cresce na mesma proporção das vendas — para isso, ver chamados por pedido.")
    with col_b:
        st.subheader("SLA de 1ª resposta por mês")
        fig = px.line(mensal, x="mes", y="sla", markers=True, labels={"mes": "", "sla": "% dentro do prazo"})
        fig.update_traces(line_color=AZUL, line_width=2, marker_size=7,
                          hovertemplate="%{x|%m/%Y}<br><b>%{y:.1f}%</b> no prazo<extra></extra>")
        fig.update_yaxes(range=[0, 100], ticksuffix="%")
        st.plotly_chart(estilizar(fig), width="stretch", config=SEM_BARRA)
        le("o SLA cai justamente nos meses de maior volume — a equipe não acompanha o pico.",
           "quantos atendentes havia em cada mês; a queda pode ser falta de gente ou de processo.")

with aba_filiais:
    tab = (sel[sel["filial"] != "Não informada"].groupby("filial")
           .apply(lambda g: pd.Series(resumo(g)), include_groups=False)
           .sort_values("pct_sla_1a_resposta"))
    st.subheader("SLA de 1ª resposta por filial")
    fig = go.Figure(go.Bar(
        x=tab["pct_sla_1a_resposta"], y=tab.index, orientation="h", marker_color=AZUL,
        text=[fmt_pct(v) for v in tab["pct_sla_1a_resposta"]], textposition="outside",
        customdata=tab[["chamados"]], hovertemplate="<b>%{y}</b><br>%{x:.1f}% no prazo<br>"
                                                    "%{customdata[0]:,.0f} chamados<extra></extra>"))
    fig.update_xaxes(range=[0, 105], ticksuffix="%")
    st.plotly_chart(estilizar(fig, 320), width="stretch", config=SEM_BARRA)
    le("quais filiais cumprem o prazo combinado. A diferença se mantém dentro de cada canal (ver notebook da etapa 3).",
       "a causa da diferença — tamanho da equipe por filial não está na base.")

    st.subheader("Indicadores por filial")
    st.dataframe(
        tab.sort_values("pct_sla_1a_resposta", ascending=False)[
            ["chamados", "pct_sla_1a_resposta", "mediana_h_1a_resposta", "p90_h_1a_resposta",
             "mediana_h_resolucao", "pct_reabertura"]],
        width="stretch",
        column_config={
            "chamados": st.column_config.NumberColumn("Chamados", format="%d"),
            "pct_sla_1a_resposta": st.column_config.ProgressColumn("SLA", format="%.1f%%", min_value=0, max_value=100),
            "mediana_h_1a_resposta": st.column_config.NumberColumn("Mediana 1ª resp. (h)", format="%.2f"),
            "p90_h_1a_resposta": st.column_config.NumberColumn("p90 1ª resp. (h)", format="%.1f",
                                                               help="90% dos chamados foram respondidos até esse tempo"),
            "mediana_h_resolucao": st.column_config.NumberColumn("Mediana resolução (h)", format="%.1f"),
            "pct_reabertura": st.column_config.NumberColumn("Reabertura", format="%.1f%%"),
        })

with aba_canais:
    sla_c = (sel[sel["canal"].isin(COR_CANAL)].groupby(["canal", "periodo_safra"])["dentro_sla"].mean()
             .mul(100).rename("sla").reset_index())
    st.subheader("SLA por canal: entressafra × plantio")
    fig = px.bar(sla_c, x="canal", y="sla", color="periodo_safra", barmode="group",
                 category_orders={"canal": list(COR_CANAL), "periodo_safra": ["Entressafra", "Plantio (pico)"]},
                 color_discrete_map={"Entressafra": AZUL, "Plantio (pico)": "#eb6834"},
                 labels={"canal": "", "sla": "% dentro do prazo", "periodo_safra": ""},
                 text=sla_c["sla"].map(fmt_pct))
    fig.update_traces(textposition="outside", hovertemplate="%{x}<br><b>%{y:.1f}%</b> no prazo<extra></extra>",
                      marker_line_color="white", marker_line_width=2)
    fig.update_yaxes(range=[0, 108], ticksuffix="%")
    st.plotly_chart(estilizar(fig), width="stretch", config=SEM_BARRA)
    metas = " · ".join(f"{r.canal}: {r.meta_horas_uteis:g} h úteis" for r in SLA_CANAL.itertuples())
    st.caption(f"Metas de 1ª resposta — {metas} (metas hipotéticas).")
    le("o e-mail é o canal que mais sofre no plantio: é a fila que fica para depois quando o telefone toca mais.",
       "quanto o prazo foi estourado — um atraso de 5 minutos conta igual a um de 3 dias. Ver o p90 na aba Filiais.")

with aba_motivos:
    mot = (sel.groupby("categoria_motivo")
           .agg(chamados=("id_chamado", "count"))
           .join(esforco.rename("horas"))
           .drop(index="Não informado", errors="ignore"))
    mot["pct_volume"] = 100 * mot["chamados"] / mot["chamados"].sum()
    mot["pct_horas"] = 100 * mot["horas"] / mot["horas"].sum()
    mot = mot.sort_values("pct_horas")
    st.subheader("Participação no volume × nas horas até a resolução")
    fig = go.Figure()
    for coluna, nome, cor in [("pct_volume", "% dos chamados", "#9ec5f4"), ("pct_horas", "% das horas", AZUL)]:
        fig.add_bar(y=mot.index, x=mot[coluna], name=nome, orientation="h", marker_color=cor,
                    marker_line_color="white", marker_line_width=2,
                    hovertemplate="<b>%{y}</b><br>" + nome + ": %{x:.1f}%<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_xaxes(ticksuffix="%")
    st.plotly_chart(estilizar(fig, 420), width="stretch", config=SEM_BARRA)
    le("onde a equipe gasta esforço: avaria e troca são poucos chamados, mas longos e com mais reabertura.",
       "horas efetivamente trabalhadas — o chamado pode ficar dias esperando a transportadora.")

with aba_ler:
    st.markdown("""
| Indicador | Responde | Mostra | Não mostra |
|---|---|---|---|
| **Chamados** | Quanto a equipe foi demandada? | volume e sazonalidade | a complexidade de cada chamado |
| **SLA de 1ª resposta** | Cumprimos o prazo combinado? | % no prazo, fácil de acompanhar | o tamanho do atraso de quem estourou |
| **Mediana da 1ª resposta** | Quanto o cliente típico espera? | a experiência do chamado "do meio" | os piores casos (para isso, o p90) |
| **Mediana de resolução** | Quanto leva para resolver? | a eficiência do processo | chamados ainda abertos, que ficam de fora |
| **Reabertura** | A solução resolveu de verdade? | a qualidade, contrapeso da pressa | o motivo pelo qual o cliente voltou |

**Por que mediana e não média?** Poucos chamados muito demorados puxam a média para cima.
A mediana mostra o caso típico.

**Por que horas úteis?** Um chamado aberto às 22h e respondido às 8h30 esperou 10h30 corridas,
mas só 0,5 h útil. Para avaliar a equipe, conta só o horário em que a filial estava aberta.
Para a experiência do cliente, as horas corridas também importam — e são bem maiores.

Definições completas em `docs/indicadores.md`; cálculo em SQL na pasta `sql/`.
""")
