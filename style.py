from __future__ import annotations

import matplotlib as mpl


# Pascal Michaillat's qualitative/paired palettes, ported from the referenced
# MATLAB template.
DARK = {
    "green": "#1b9e77",
    "orange": "#d95f02",
    "purple": "#7570b3",
    "pink": "#e7298a",
    "apple": "#66a61e",
    "yellow": "#e6ab02",
    "brown": "#a6761d",
    "gray": "#666666",
}
PAIRED = {
    "blue_light": "#a6cee3",
    "blue_dark": "#1f78b4",
    "green_light": "#b2df8a",
    "green_dark": "#33a02c",
    "red_light": "#fb9a99",
    "red_dark": "#e31a1c",
    "orange_light": "#fdbf6f",
    "orange_dark": "#ff7f00",
    "purple_light": "#cab2d6",
    "purple_dark": "#6a3d9a",
    "yellow_light": "#ffff99",
    "yellow_dark": "#b15928",
}
GRAY = {
    "light": "#d9d9d9",
    "mid": "#969696",
    "dark": "#525252",
    "black": "#252525",
}


def apply_style() -> None:
    mpl.rcParams.update(
        {
            "figure.figsize": (10, 7.5),
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "savefig.facecolor": "white",
            "font.family": "sans-serif",
            "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.titleweight": "semibold",
            "axes.labelsize": 11,
            "axes.labelweight": "normal",
            "axes.edgecolor": GRAY["black"],
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.facecolor": "white",
            "grid.color": GRAY["light"],
            "grid.linewidth": 0.8,
            "grid.alpha": 0.8,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": 3,
            "ytick.major.size": 0,
            "xtick.color": GRAY["dark"],
            "ytick.color": GRAY["dark"],
            "legend.frameon": False,
            "legend.fontsize": 10,
            "lines.linewidth": 2.6,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
