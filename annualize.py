"""Build annual estimates from quarterly weighted components."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from epa_u1_u6 import rate


def complete_year(periods: pd.Series, year: str) -> bool:
    return set(periods) == {f"{year}-Q{quarter}" for quarter in range(1, 5)}


def source_label(group: pd.DataFrame, column: str) -> str:
    return "+".join(sorted(group[column].dropna().astype(str).unique()))


def implied_numerator(group: pd.DataFrame, rate_column: str) -> float:
    values = pd.to_numeric(group[rate_column], errors="coerce")
    if values.isna().any():
        return float("nan")
    return float((values * group["labor_force_thousands"] / 100).sum())


def annualize_bls(quarterly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    quarterly = quarterly.copy()
    quarterly["period"] = quarterly["period"].astype(str)

    for year, group in quarterly.groupby(quarterly["period"].str[:4], sort=True):
        labor_force = float(group["labor_force_thousands"].sum())
        unemployed = float(group["unemployed_thousands"].sum())
        discouraged = float(group["discouraged_proxy_thousands"].sum())
        marginal = float(group["marginal_proxy_thousands"].sum())
        involuntary_part_time = float(
            group["involuntary_part_time_proxy_thousands"].sum()
        )
        u1_n = implied_numerator(group, "u1")
        u1_lower_n = implied_numerator(group, "u1_lower_bound")
        u1_upper_n = implied_numerator(group, "u1_upper_bound")
        u2_n = implied_numerator(group, "u2")

        rows.append({
            "period": year,
            "quarters_observed": len(group),
            "complete_year": complete_year(group["period"], year),
            "labor_force_thousands": group["labor_force_thousands"].mean(),
            "unemployed_thousands": group["unemployed_thousands"].mean(),
            "discouraged_proxy_thousands": group["discouraged_proxy_thousands"].mean(),
            "marginal_proxy_thousands": group["marginal_proxy_thousands"].mean(),
            "involuntary_part_time_proxy_thousands": group[
                "involuntary_part_time_proxy_thousands"
            ].mean(),
            "u1": rate(u1_n, labor_force),
            "u1_lower_bound": rate(u1_lower_n, labor_force),
            "u1_upper_bound": rate(u1_upper_n, labor_force),
            "u2": rate(u2_n, labor_force),
            "u2_available": pd.notna(u2_n),
            "u3": rate(unemployed, labor_force),
            "u4": rate(unemployed + discouraged, labor_force + discouraged),
            "u5": rate(unemployed + marginal, labor_force + marginal),
            "u6": rate(
                unemployed + marginal + involuntary_part_time,
                labor_force + marginal,
            ),
            "weight_source": source_label(group, "weight_source"),
        })

    return pd.DataFrame(rows)


def annualize_felgueroso(quarterly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    quarterly = quarterly.copy()
    quarterly["period"] = quarterly["period"].astype(str)

    for year, group in quarterly.groupby(quarterly["period"].str[:4], sort=True):
        labor_force = float(group["labor_force_thousands"].sum())
        unemployed = float(group["unemployed_thousands"].sum())
        economic_reason = float(group["economic_reason_inactive_thousands"].sum())
        wants_available = float(group["wants_available_inactive_thousands"].sum())
        involuntary_part_time = float(group["involuntary_part_time_thousands"].sum())

        rows.append({
            "period": year,
            "quarters_observed": len(group),
            "complete_year": complete_year(group["period"], year),
            "labor_force_thousands": group["labor_force_thousands"].mean(),
            "unemployed_thousands": group["unemployed_thousands"].mean(),
            "economic_reason_inactive_thousands": group[
                "economic_reason_inactive_thousands"
            ].mean(),
            "wants_available_inactive_thousands": group[
                "wants_available_inactive_thousands"
            ].mean(),
            "involuntary_part_time_thousands": group[
                "involuntary_part_time_thousands"
            ].mean(),
            "u3": rate(unemployed, labor_force),
            "u4": rate(
                unemployed + economic_reason,
                labor_force + economic_reason,
            ),
            "u5": rate(
                unemployed + wants_available,
                labor_force + wants_available,
            ),
            "u6": rate(
                unemployed + wants_available + involuntary_part_time,
                labor_force + wants_available,
            ),
            "weight_source": source_label(group, "weight_source"),
            "weight_vintage": source_label(group, "weight_vintage"),
        })

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Quarterly derived CSV")
    parser.add_argument("--family", choices=["bls", "felgueroso"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    quarterly = pd.read_csv(args.input)
    annual = (
        annualize_bls(quarterly)
        if args.family == "bls"
        else annualize_felgueroso(quarterly)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    annual.to_csv(args.output, index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
