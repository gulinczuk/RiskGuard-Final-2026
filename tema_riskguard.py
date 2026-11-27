"""tema_riskguard.py - Projeto RiskGuard | Autor: Gustavo Pugas Linczuk - RM573087
Cores e tema matplotlib (reconstruido a partir da SKILL de identidade visual)."""
import matplotlib as mpl
CORES = {"preto": "#050505", "grafite": "#161616", "cinza": "#8A8A8A", "branco": "#FFFFFF",
         "vermelho": "#DE1125", "vinho": "#8F0000"}
COR_RISCO = {"BAIXO": "#2E9E6B", "MEDIO": "#F2A900", "ALTO": "#DE1125"}

def aplicar_tema(dark=False):
    bg, fg = (CORES["preto"], CORES["branco"]) if dark else (CORES["branco"], CORES["preto"])
    mpl.rcParams.update({"figure.facecolor": bg, "axes.facecolor": bg, "savefig.facecolor": bg,
        "text.color": fg, "axes.labelcolor": fg, "xtick.color": fg, "ytick.color": fg,
        "axes.edgecolor": CORES["cinza"], "axes.titleweight": "bold", "axes.titlesize": 12,
        "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans",
        "axes.grid": True, "grid.color": "#DDDDDD" if not dark else "#333333", "grid.linewidth": 0.5})
