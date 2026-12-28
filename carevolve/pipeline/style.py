"""Shared chart style for all notebooks: one quiet grey for data, one blue accent for the point of the chart."""
import matplotlib.pyplot as plt

from carevolve.config import FIG_DIR

GREY, BLUE, INK, INK2 = "#b4b4b4", "#257de0", "#191919", "#666666"
DARK_GREY = "#7a7a7a"


def apply():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "font.size": 10,
        "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.grid": True, "axes.axisbelow": True,
        "grid.color": "#eeeeee", "grid.linewidth": 0.8})


def save(fig, name):
    """Save to reports/figures/<name>.png and show it."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"{name}.png", bbox_inches="tight")
    plt.show()
