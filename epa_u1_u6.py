"""Compute a BLS-oriented experimental U1-U6 mapping from public EPA microdata."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path

import pandas as pd


COLUMNS = {
    "CICLO", "CCAA", "NVIVI", "NIVEL", "NPERS", "FACB2021",
    "AOI", "FACTOREL", "ITBU", "RZULT", "BUSCA", "DESEA", "FOBACT",
    "NBUSCA", "DISP", "PARCO1", "PARCO2", "HORASE", "HORPLU",
    "HOREPLU", "MASHOR", "DISMAS", "HORDES",
}

JOIN_KEYS = ["CICLO", "CCAA", "NVIVI", "NIVEL", "NPERS"]


def code(df: pd.DataFrame, name: str) -> pd.Series:
    if name not in df:
        return pd.Series("", index=df.index, dtype="string")
    return df[name].fillna("").astype(str).str.strip()


def period_from_name(name: str) -> str:
    match = re.search(r"(20\d{2})T([1-4])", name, re.IGNORECASE)
    if match:
        return f"{match.group(1)}-Q{match.group(2)}"
    match = re.search(r"datos_([1-4])t(\d{2})", name, re.IGNORECASE)
    if match:
        return f"20{match.group(2)}-Q{match.group(1)}"
    raise ValueError(f"Cannot infer quarter from {name!r}")


def detect_separator(first_line: str) -> str:
    candidates = ["\t", ";", ","]
    return max(candidates, key=first_line.count)


def read_epa(path: Path) -> tuple[pd.DataFrame, str]:
    """Read the CSV/TAB member from an INE quarterly ZIP, or a plain data file."""
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            candidates = [
                name for name in archive.namelist()
                if re.search(r"EPA_20\d{2}T[1-4]\.(csv|tab)$", name, re.IGNORECASE)
            ]
            if not candidates:
                raise ValueError(f"No EPA CSV/TAB file found inside {path}")
            member = min(candidates, key=len)
            with archive.open(member) as raw:
                first_line = raw.readline().decode("utf-8-sig", errors="replace")
            with archive.open(member) as raw:
                frame = pd.read_csv(
                    raw,
                    sep=detect_separator(first_line),
                    dtype=str,
                    usecols=lambda column: column in COLUMNS,
                    keep_default_na=False,
                    low_memory=False,
                )
        return frame, period_from_name(member)

    with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
        first_line = handle.readline()
    frame = pd.read_csv(
        path,
        sep=detect_separator(first_line),
        dtype=str,
        usecols=lambda column: column in COLUMNS,
        keep_default_na=False,
        low_memory=False,
    )
    return frame, period_from_name(path.name)


def read_weight_annex(path: Path) -> tuple[pd.DataFrame, str]:
    """Read an INE 2021-base weight annex."""
    with zipfile.ZipFile(path) as archive:
        candidates = [
            name for name in archive.namelist()
            if re.search(r"EPAAnexo_20\d{2}T[1-4]\.(csv|tab)$", name, re.IGNORECASE)
        ]
        if not candidates:
            raise ValueError(f"No EPA annex CSV/TAB file found inside {path}")
        member = min(candidates, key=len)
        with archive.open(member) as raw:
            first_line = raw.readline().decode("utf-8-sig", errors="replace")
        with archive.open(member) as raw:
            frame = pd.read_csv(
                raw,
                sep=detect_separator(first_line),
                dtype=str,
                usecols=JOIN_KEYS + ["FACB2021"],
                keep_default_na=False,
                low_memory=False,
            )
    return frame, period_from_name(member)


def apply_rebased_weight(df: pd.DataFrame, annex: pd.DataFrame) -> pd.DataFrame:
    """Replace FACTOREL with the official 2021-base factor for 2021-2023."""
    merged = df.merge(
        annex,
        on=JOIN_KEYS,
        how="left",
        validate="one_to_one",
        suffixes=("", "_annex"),
    )
    if merged["FACB2021"].eq("").any() or merged["FACB2021"].isna().any():
        raise ValueError("The 2021-base weight annex does not cover every EPA record")
    merged["FACTOREL"] = merged["FACB2021"]
    return merged


def hhmm(series: pd.Series) -> pd.Series:
    """Convert EPA hhmm strings such as 0730 or 3500 to decimal hours."""
    text = series.fillna("").astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    value = pd.to_numeric(text, errors="coerce")
    hours = (value // 100).astype("Float64")
    minutes = (value % 100).astype("Float64")
    valid = value.notna() & ~value.isin([9859, 9999]) & (hours <= 98) & (minutes < 60)
    return (hours + minutes / 60).where(valid).astype(float)


def weighted_sum(weight: pd.Series, mask: pd.Series) -> float:
    return float(weight[mask.fillna(False)].sum())


def rate(numerator: float, denominator: float) -> float:
    return 100 * numerator / denominator if denominator else float("nan")


def compute_quarter(df: pd.DataFrame, period: str) -> dict[str, object]:
    weight = pd.to_numeric(code(df, "FACTOREL"), errors="coerce").fillna(0.0)
    aoi = code(df, "AOI").str.zfill(2)

    employed = aoi.isin(["03", "04"])
    unemployed = aoi.isin(["05", "06"])
    labor_force = employed | unemployed

    labor_force_n = weighted_sum(weight, labor_force)
    unemployed_n = weighted_sum(weight, unemployed)

    # U1: BLS uses 15+ weeks. EPA only publishes a 3-to-<6-month band.
    # We interpolate within that band and retain lower/upper bounds in the output.
    itbu = code(df, "ITBU").str.zfill(2)
    duration_3_to_6 = weighted_sum(weight, unemployed & (itbu == "03"))
    duration_6_plus = weighted_sum(weight, unemployed & itbu.isin(["04", "05", "06", "07", "08"]))
    u1_lower_n = duration_6_plus
    u1_upper_n = duration_6_plus + duration_3_to_6
    u1_n = duration_6_plus + duration_3_to_6 * (11 / 13)

    # U2 is observable only when RZULT exists (EPA 2021 onward).
    rzult = code(df, "RZULT").str.zfill(2)
    u2_available = rzult.ne("00").any() & code(df, "RZULT").ne("").any()
    u2_n = (
        weighted_sum(weight, unemployed & rzult.isin(["01", "02"]))
        if u2_available else float("nan")
    )

    # U4: INE discouraged workers. EPA does not reveal the BLS prior-12-month
    # search test, so this remains a transparent BLS-oriented proxy.
    discouraged = aoi == "07"
    discouraged_n = weighted_sum(weight, discouraged)

    # U5: available people who want work but did not use an active search method.
    # This is an upper-bound proxy because prior-12-month search is unobserved.
    inactive = aoi.isin(["07", "08", "09"])
    passive_search = (code(df, "BUSCA") == "1") & (code(df, "FOBACT") == "6")
    wants_without_search = (code(df, "BUSCA") == "6") & (code(df, "DESEA") == "1")
    marginal = inactive & (code(df, "DISP") == "1") & (passive_search | wants_without_search)
    marginal = marginal | discouraged  # Preserve the BLS nesting U4 <= U5.
    marginal_n = weighted_sum(weight, marginal)

    # U6: consistent observable subset of BLS part-time for economic reasons.
    # EPA no longer publishes the reason for temporary short hours after 2020,
    # so this counts usual part-time workers unable to find full-time work who
    # worked 1-<35 hours, want 35+ hours, and are available for more hours.
    main_hours = hhmm(code(df, "HORASE"))
    second_name = "HOREPLU" if code(df, "HOREPLU").ne("").any() else "HORPLU"
    total_hours = main_hours + hhmm(code(df, second_name)).fillna(0.0)
    desired_hours = pd.to_numeric(code(df, "HORDES"), errors="coerce").where(
        lambda values: values != 99
    )
    involuntary_part_time = (
        employed
        & (code(df, "PARCO1") == "6")
        & code(df, "PARCO2").str.zfill(2).eq("05")
        & total_hours.gt(0)
        & total_hours.lt(35)
        & (code(df, "MASHOR") == "1")
        & (code(df, "DISMAS") == "1")
        & desired_hours.ge(35)
    )
    involuntary_part_time_n = weighted_sum(weight, involuntary_part_time)

    extended_labor_force_n = labor_force_n + marginal_n

    return {
        "period": period,
        "labor_force_thousands": labor_force_n / 1000,
        "unemployed_thousands": unemployed_n / 1000,
        "discouraged_proxy_thousands": discouraged_n / 1000,
        "marginal_proxy_thousands": marginal_n / 1000,
        "involuntary_part_time_proxy_thousands": involuntary_part_time_n / 1000,
        "u1": rate(u1_n, labor_force_n),
        "u1_lower_bound": rate(u1_lower_n, labor_force_n),
        "u1_upper_bound": rate(u1_upper_n, labor_force_n),
        "u2": rate(u2_n, labor_force_n),
        "u2_available": bool(u2_available),
        "u3": rate(unemployed_n, labor_force_n),
        "u4": rate(unemployed_n + discouraged_n, labor_force_n + discouraged_n),
        "u5": rate(unemployed_n + marginal_n, extended_labor_force_n),
        "u6": rate(
            unemployed_n + marginal_n + involuntary_part_time_n,
            extended_labor_force_n,
        ),
    }


def expand_inputs(inputs: list[str], *, annexes: bool = False) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            candidates = sorted(path.rglob("*.zip"))
            if annexes:
                files.extend(file for file in candidates if file.stem.lower().endswith("_a"))
            else:
                files.extend(file for file in candidates if not file.stem.lower().endswith("_a"))
                files.extend(sorted(path.rglob("*.csv")))
                files.extend(sorted(path.rglob("*.tab")))
        else:
            files.append(path)
    return files


def plot_rates(results: pd.DataFrame, destination: Path) -> None:
    import matplotlib.pyplot as plt
    from style import DARK, apply_style

    apply_style()
    colors = {
        "u1": "#999999",
        "u2": "#a65628",
        "u3": "#ff7f00",
        "u4": "#377eb8",
        "u5": "#984ea3",
        "u6": "#4daf4a",
    }
    labels = {
        "u1": "U1 · Unemployed 15+ weeks",
        "u2": "U2 · Job losers + temporary-job completers",
        "u3": "U3 · Total unemployed (official rate)",
        "u4": "U4 · U3 + discouraged workers",
        "u5": "U5 · U4 + other marginally attached workers",
        "u6": "U6 · U5 + involuntary part-time workers",
    }
    figure, axis = plt.subplots()
    x = range(len(results))
    for column in ["u1", "u2", "u3", "u4", "u5", "u6"]:
        axis.plot(x, results[column], label=labels[column], color=colors[column])
    axis.fill_between(
        x,
        results["u1_lower_bound"],
        results["u1_upper_bound"],
        color=colors["u1"],
        alpha=0.12,
        linewidth=0,
    )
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
    axis.set_title("BLS-oriented experimental labor-underutilization measures — Spain", loc="left")
    axis.set_ylabel("Percent")
    axis.set_ylim(bottom=0)
    axis.tick_params(axis="x", rotation=60)
    figure.legend(
        *axis.get_legend_handles_labels(),
        loc="lower center",
        bbox_to_anchor=(0.5, 0.055),
        ncol=2,
        columnspacing=1.8,
        handlelength=2.5,
    )
    figure.text(
        0.08,
        0.015,
        "Dashed line: data-method boundary, not an economic event — EPA-2021 redesign, "
        "Census-2021 weights, and start of public quarterly U2.\nU1 shading: interval uncertainty.",
        color=DARK["gray"],
        fontsize=8.5,
    )
    figure.tight_layout(rect=(0, 0.22, 1, 1))
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", help="INE EPA ZIP files, CSV/TAB files, or directories")
    parser.add_argument(
        "--weights",
        nargs="+",
        default=[],
        help="INE 2021-base weight-annex ZIP files or directories (required for 2021-2023)",
    )
    parser.add_argument("--output", type=Path, default=Path("epa_u1_u6.csv"))
    parser.add_argument("--plot", type=Path, help="Optional PNG chart")
    args = parser.parse_args()

    annex_by_period = {}
    for path in expand_inputs(args.weights, annexes=True):
        annex, period = read_weight_annex(path)
        annex_by_period[period] = annex

    rows = []
    for path in expand_inputs(args.inputs):
        frame, period = read_epa(path)
        year = int(period[:4])
        weight_source = "FACTOREL"
        if 2021 <= year <= 2023:
            if period not in annex_by_period:
                raise ValueError(f"Missing FACB2021 weight annex for {period}")
            frame = apply_rebased_weight(frame, annex_by_period[period])
            weight_source = "FACB2021"
        row = compute_quarter(frame, period)
        row["weight_source"] = weight_source
        rows.append(row)

    results = (
        pd.DataFrame(rows)
        .drop_duplicates("period")
        .sort_values("period")
        .reset_index(drop=True)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output, index=False, float_format="%.6f")
    if args.plot:
        plot_rates(results, args.plot)

    print(results[["period", "u1", "u2", "u3", "u4", "u5", "u6"]].to_string(
        index=False, float_format=lambda value: f"{value:.2f}"
    ))


if __name__ == "__main__":
    main()
