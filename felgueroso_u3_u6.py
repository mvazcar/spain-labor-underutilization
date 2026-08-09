"""Replicate Felgueroso/Fedea U3-U6 from public quarterly EPA microdata."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from epa_u1_u6 import (
    apply_rebased_weight,
    code,
    expand_inputs,
    rate,
    read_epa,
    read_weight_annex,
    weighted_sum,
)


def compute_quarter(df: pd.DataFrame, period: str) -> dict[str, object]:
    """Apply the operational definitions in Fedea's Methodological Note 3."""
    weight = pd.to_numeric(code(df, "FACTOREL"), errors="coerce").fillna(0.0)
    aoi = code(df, "AOI").str.zfill(2)

    employed = aoi.isin(["03", "04"])
    unemployed = aoi.isin(["05", "06"])
    labor_force = employed | unemployed
    inactive = aoi.isin(["07", "08", "09"])

    wants_available = (
        inactive
        & code(df, "BUSCA").eq("6")
        & code(df, "DESEA").eq("1")
        & code(df, "DISP").eq("1")
    )
    economic_reason = wants_available & code(df, "NBUSCA").str.zfill(2).isin(["01", "02"])
    involuntary_part_time = (
        employed
        & code(df, "PARCO1").eq("6")
        & code(df, "PARCO2").str.zfill(2).eq("05")
    )

    labor_force_n = weighted_sum(weight, labor_force)
    unemployed_n = weighted_sum(weight, unemployed)
    economic_reason_n = weighted_sum(weight, economic_reason)
    wants_available_n = weighted_sum(weight, wants_available)
    involuntary_part_time_n = weighted_sum(weight, involuntary_part_time)
    extended_labor_force_n = labor_force_n + wants_available_n

    return {
        "period": period,
        "labor_force_thousands": labor_force_n / 1000,
        "unemployed_thousands": unemployed_n / 1000,
        "economic_reason_inactive_thousands": economic_reason_n / 1000,
        "wants_available_inactive_thousands": wants_available_n / 1000,
        "involuntary_part_time_thousands": involuntary_part_time_n / 1000,
        "u3": rate(unemployed_n, labor_force_n),
        "u4": rate(
            unemployed_n + economic_reason_n,
            labor_force_n + economic_reason_n,
        ),
        "u5": rate(
            unemployed_n + wants_available_n,
            extended_labor_force_n,
        ),
        "u6": rate(
            unemployed_n + wants_available_n + involuntary_part_time_n,
            extended_labor_force_n,
        ),
    }


def build_results(
    inputs: list[str],
    weights: list[str],
    weight_vintage: str,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    annex_by_period = {}
    if weight_vintage == "current":
        for path in expand_inputs(weights, annexes=True):
            annex, period = read_weight_annex(path)
            annex_by_period[period] = annex

    rows = []
    for path in expand_inputs(inputs):
        frame, period = read_epa(path)
        if start and period < start:
            continue
        if end and period > end:
            continue

        year = int(period[:4])
        weight_source = "FACTOREL"
        if weight_vintage == "current" and 2021 <= year <= 2023:
            if period not in annex_by_period:
                raise ValueError(f"Missing FACB2021 weight annex for {period}")
            frame = apply_rebased_weight(frame, annex_by_period[period])
            weight_source = "FACB2021"

        row = compute_quarter(frame, period)
        row["weight_source"] = weight_source
        row["weight_vintage"] = weight_vintage
        rows.append(row)

    return (
        pd.DataFrame(rows)
        .drop_duplicates("period")
        .sort_values("period")
        .reset_index(drop=True)
    )


def plot_rates(results: pd.DataFrame, destination: Path) -> None:
    import matplotlib.pyplot as plt
    from style import DARK, apply_style

    apply_style()
    colors = {
        "u3": "#ff7f00",
        "u4": "#377eb8",
        "u5": "#984ea3",
        "u6": "#4daf4a",
    }
    labels = {
        "u3": "U3 · Total unemployed (official rate)",
        "u4": "U4 · U3 + inactive for economic reasons",
        "u5": "U5 · U4 + other inactive people who want work",
        "u6": "U6 · U5 + involuntary part-time workers",
    }

    figure, axis = plt.subplots()
    x = range(len(results))
    for column in ["u3", "u4", "u5", "u6"]:
        axis.plot(x, results[column], label=labels[column], color=colors[column])

    if "2021-Q1" in set(results["period"]):
        break_index = results.index[results["period"].eq("2021-Q1")][0]
        axis.axvline(break_index, color=DARK["gray"], linestyle="--", linewidth=1)
        axis.text(
            break_index + 0.5,
            0.98,
            "EPA-2021 break",
            color=DARK["gray"],
            ha="left",
            va="top",
            transform=axis.get_xaxis_transform(),
        )

    ticks = [index for index, period in enumerate(results["period"]) if period.endswith("Q1")]
    last_index = len(results) - 1
    if ticks and results.iloc[ticks[-1]]["period"][:4] == results.iloc[last_index]["period"][:4]:
        ticks[-1] = last_index
    elif last_index not in ticks:
        ticks.append(last_index)
    tick_labels = [
        results.iloc[index]["period"][:4]
        if results.iloc[index]["period"].endswith("Q1")
        else results.iloc[index]["period"]
        for index in ticks
    ]

    axis.set_xticks(ticks, tick_labels)
    axis.set_title("Felgueroso-style labor-underutilization measures — Spain", loc="left")
    axis.set_ylabel("Percent")
    axis.set_ylim(bottom=0)
    axis.tick_params(axis="x", rotation=60)
    figure.legend(
        *axis.get_legend_handles_labels(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.07),
        ncol=2,
        columnspacing=1.8,
        handlelength=2.5,
    )
    figure.text(
        0.08,
        0.02,
        "Dashed line: data-method boundary, not an economic event — EPA-2021 redesign "
        "and Census-2021 weights.\n"
        "Public EPA replication: age is top-coded at 65+, so the documented 16–74 "
        "scope cannot be imposed exactly.",
        color=DARK["gray"],
        fontsize=8.25,
    )
    figure.tight_layout(rect=(0, 0.20, 1, 1))
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", help="INE EPA ZIP files or directories")
    parser.add_argument("--weights", nargs="+", default=[], help="INE FACB2021 annexes")
    parser.add_argument(
        "--weight-vintage",
        choices=["current", "published"],
        default="current",
        help="Use current Census-2021 weights or original quarterly weights",
    )
    parser.add_argument("--start", help="First period, for example 2005-Q1")
    parser.add_argument("--end", help="Last period, for example 2022-Q4")
    parser.add_argument("--output", type=Path, default=Path("felgueroso_rates.csv"))
    parser.add_argument("--plot", type=Path, help="Optional PNG chart")
    args = parser.parse_args()

    results = build_results(
        args.inputs,
        args.weights,
        args.weight_vintage,
        args.start,
        args.end,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output, index=False, float_format="%.6f")
    if args.plot:
        plot_rates(results, args.plot)

    print(results[["period", "u3", "u4", "u5", "u6"]].to_string(
        index=False,
        float_format=lambda value: f"{value:.2f}",
    ))


if __name__ == "__main__":
    main()
