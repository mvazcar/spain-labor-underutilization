"""Plot tracked quarterly or annual derived CSV files."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


COLORS = {
    "u1": "#999999",
    "u2": "#a65628",
    "u3": "#ff7f00",
    "u4": "#377eb8",
    "u5": "#984ea3",
    "u6": "#4daf4a",
}

LABELS = {
    "bls": {
        "u1": "U1 · Unemployed 15+ weeks",
        "u2": "U2 · Job losers + temporary-job completers",
        "u3": "U3 · Total unemployed (official rate)",
        "u4": "U4 · U3 + discouraged workers",
        "u5": "U5 · U4 + other marginally attached workers",
        "u6": "U6 · U5 + involuntary part-time workers",
    },
    "felgueroso": {
        "u3": "U3 · Total unemployed (official rate)",
        "u4": "U4 · U3 + inactive for economic reasons",
        "u5": "U5 · U4 + other inactive people who want work",
        "u6": "U6 · U5 + involuntary part-time workers",
    },
}

TITLES = {
    "bls": "BLS-oriented experimental labor-underutilization measures — Spain",
    "felgueroso": "Felgueroso-style labor-underutilization measures — Spain",
}


def is_true(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().eq("true")


def set_time_axis(axis, results: pd.DataFrame, quarterly: bool) -> None:
    periods = results["period"].astype(str).reset_index(drop=True)
    last_index = len(periods) - 1

    if quarterly:
        ticks = [index for index, period in enumerate(periods) if period.endswith("Q1")]
        if ticks and periods.iloc[ticks[-1]][:4] == periods.iloc[last_index][:4]:
            ticks[-1] = last_index
        elif last_index not in ticks:
            ticks.append(last_index)
        labels = [
            periods.iloc[index][:4]
            if periods.iloc[index].endswith("Q1")
            else periods.iloc[index]
            for index in ticks
        ]
        rotation = 60
    else:
        ticks = list(range(0, len(periods), 2))
        if last_index not in ticks:
            ticks.append(last_index)
        labels = [periods.iloc[index] for index in ticks]
        if "complete_year" in results:
            complete = is_true(results["complete_year"])
            labels = [
                f"{label} YTD" if not complete.iloc[index] else label
                for label, index in zip(labels, ticks)
            ]
        rotation = 45

    axis.set_xticks(ticks, labels)
    axis.tick_params(axis="x", rotation=rotation)


def plot_rates(
    results: pd.DataFrame,
    destination: Path,
    family: str,
) -> None:
    import matplotlib.pyplot as plt
    from style import DARK, apply_style

    apply_style()
    results = results.copy()
    results["period"] = results["period"].astype(str)
    quarterly = results["period"].str.contains("-Q").all()
    frequency = "quarterly" if quarterly else "annual"
    columns = list(LABELS[family])

    figure, axis = plt.subplots()
    x = range(len(results))
    for column in columns:
        axis.plot(x, results[column], label=LABELS[family][column], color=COLORS[column])

    if family == "bls":
        axis.fill_between(
            x,
            results["u1_lower_bound"],
            results["u1_upper_bound"],
            color=COLORS["u1"],
            alpha=0.12,
            linewidth=0,
        )

    break_period = "2021-Q1" if quarterly else "2021"
    if break_period in set(results["period"]):
        break_index = results.index[results["period"].eq(break_period)][0]
        axis.axvline(break_index, color=DARK["gray"], linestyle="--", linewidth=1)
        axis.text(
            break_index + 0.25,
            0.98,
            "EPA-2021 break",
            color=DARK["gray"],
            ha="left",
            va="top",
            transform=axis.get_xaxis_transform(),
        )

    set_time_axis(axis, results, quarterly)
    axis.set_title(f"{TITLES[family]} ({frequency})", loc="left")
    axis.set_ylabel("Percent")
    axis.set_ylim(bottom=0)
    figure.legend(
        *axis.get_legend_handles_labels(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.07),
        ncol=2,
        columnspacing=1.8,
        handlelength=2.5,
    )

    notes = [
        "Dashed line: data-method boundary, not an economic event — EPA-2021 redesign "
        "and Census-2021 weights."
    ]
    if not quarterly:
        note = "Annual rates use summed quarterly weighted components, not mean quarterly rates."
        if "complete_year" in results and not is_true(results["complete_year"]).all():
            partial = results.loc[~is_true(results["complete_year"]), "period"].iloc[-1]
            quarters = int(
                results.loc[results["period"].eq(partial), "quarters_observed"].iloc[0]
            )
            note += f" {partial} is Q1–Q{quarters} YTD."
        notes.append(note)
    if family == "bls":
        notes.append("U1 shading: interval uncertainty; public quarterly U2 starts in 2021.")
    else:
        notes.append(
            "Public EPA replication: age is top-coded at 65+, so the documented 16–74 "
            "scope cannot be imposed exactly."
        )

    figure.text(
        0.08,
        0.015,
        "\n".join(notes),
        color=DARK["gray"],
        fontsize=8.15,
        va="bottom",
    )
    figure.tight_layout(rect=(0, 0.24, 1, 1))
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Tracked derived CSV")
    parser.add_argument("--family", choices=["bls", "felgueroso"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    plot_rates(pd.read_csv(args.input), args.output, args.family)


if __name__ == "__main__":
    main()
