"""
Estilo visual comum a todos os gráficos do projeto (Matplotlib).

Centralizar cores e formatação aqui garante que o mesmo canal ou a mesma
época tenham sempre a mesma cor em todos os gráficos, e deixa os notebooks
mais limpos.
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

RAIZ = Path(__file__).resolve().parents[1]
PASTA_FIGURAS = RAIZ / "reports" / "figuras"

# Tinta e superfícies
FUNDO = "#fcfcfb"
TEXTO = "#0b0b0b"
TEXTO_SECUNDARIO = "#52514e"
TEXTO_APAGADO = "#898781"
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"
DESTAQUE_FUNDO = "#f0efec"

# Paleta categórica (a ordem importa: foi validada para daltonismo nessa sequência)
AZUL, LARANJA, VERDE_AGUA = "#2a78d6", "#eb6834", "#1baf7a"

# A mesma entidade tem sempre a mesma cor em todos os gráficos.
COR_CANAL = {"Telefone": AZUL, "Mensagem": LARANJA, "E-mail": VERDE_AGUA}
COR_PERIODO = {"Entressafra": AZUL, "Plantio (pico)": LARANJA}

# Escala sequencial (um só tom, do claro ao escuro) para mapas de calor.
AZUIS = LinearSegmentedColormap.from_list(
    "azuis", ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"])


def aplicar_estilo() -> None:
    mpl.rcParams.update({
        "figure.facecolor": FUNDO,
        "axes.facecolor": FUNDO,
        "savefig.facecolor": FUNDO,
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.family": "sans-serif",
        "font.size": 10,
        "text.color": TEXTO,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 24,
        "axes.labelcolor": TEXTO_SECUNDARIO,
        "axes.edgecolor": EIXO,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRADE,
        "grid.linewidth": 0.8,
        "xtick.color": TEXTO_APAGADO,
        "ytick.color": TEXTO_APAGADO,
        "xtick.labelcolor": TEXTO_SECUNDARIO,
        "ytick.labelcolor": TEXTO_SECUNDARIO,
        "lines.linewidth": 2,
        "legend.frameon": False,
        "axes.prop_cycle": mpl.cycler(color=[AZUL, LARANJA, VERDE_AGUA]),
    })


def subtitulo(ax: plt.Axes, texto: str) -> None:
    """Linha explicativa logo abaixo do título, em cinza."""
    ax.annotate(texto, xy=(0, 1), xycoords="axes fraction", xytext=(0, 8), textcoords="offset points",
                fontsize=9, color=TEXTO_APAGADO)


def salvar(fig: plt.Figure, nome: str) -> None:
    """Grava a figura em reports/figuras/<nome>.png (usada também no README)."""
    PASTA_FIGURAS.mkdir(parents=True, exist_ok=True)
    fig.savefig(PASTA_FIGURAS / f"{nome}.png")


def formatar_horas(h: float) -> str:
    """0.25 -> '15 min'; 3.5 -> '3,5 h'. Leitura mais natural que horas decimais."""
    if h < 1:
        return f"{h * 60:.0f} min"
    return f"{h:.1f} h".replace(".", ",")
