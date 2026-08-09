"""Validate generated series, published checkpoints, and provenance."""

from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import urllib.request
from pathlib import Path

import pandas as pd

from annualize import annualize_bls, annualize_felgueroso


ROOT = Path(__file__).resolve().parent
OFFICIAL_U3 = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65219?nult=100&tip=A"
STYLE_SHA256 = "3daff20631e6e0505f4265191df7df855f7d62ac586ed39e6fa1eb4b3e38749b"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ordered(frame: pd.DataFrame, columns: list[str]) -> bool:
    return bool(frame[columns].apply(lambda row: row.is_monotonic_increasing, axis=1).all())


def official_u3() -> dict[str, float]:
    with urllib.request.urlopen(OFFICIAL_U3, timeout=30) as response:
        data = json.load(response)[0]["Data"]
    return {
        f"{item['Anyo']}-Q{item['T3_Periodo'][1:]}": float(item["Valor"])
        for item in data
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    derived = ROOT / "data" / "derived"
    bls = pd.read_csv(derived / "bls_quarterly.csv")
    current = pd.read_csv(derived / "felgueroso_quarterly.csv")
    published = pd.read_csv(derived / "felgueroso_as_published_quarterly.csv")
    bls_annual = pd.read_csv(derived / "bls_annual.csv", dtype={"period": str})
    current_annual = pd.read_csv(
        derived / "felgueroso_annual.csv", dtype={"period": str}
    )
    published_annual = pd.read_csv(
        derived / "felgueroso_as_published_annual.csv", dtype={"period": str}
    )

    assert len(bls) == 86 and bls.iloc[0].period == "2005-Q1" and bls.iloc[-1].period == "2026-Q2"
    assert len(current) == 86 and current.iloc[0].period == "2005-Q1" and current.iloc[-1].period == "2026-Q2"
    assert len(published) == 72 and published.iloc[-1].period == "2022-Q4"
    assert bls.period.is_unique and current.period.is_unique and published.period.is_unique
    assert len(bls_annual) == 22 and bls_annual.iloc[-1].period == "2026"
    assert len(current_annual) == 22 and len(published_annual) == 18
    assert int(bls_annual.iloc[-1].quarters_observed) == 2
    assert not bool(bls_annual.iloc[-1].complete_year)
    assert bls_annual.iloc[:-1].complete_year.all()

    pd.testing.assert_frame_equal(
        bls_annual,
        annualize_bls(bls),
        check_dtype=False,
        check_exact=False,
        atol=1e-6,
        rtol=0,
    )
    pd.testing.assert_frame_equal(
        current_annual,
        annualize_felgueroso(current),
        check_dtype=False,
        check_exact=False,
        atol=1e-6,
        rtol=0,
    )
    pd.testing.assert_frame_equal(
        published_annual,
        annualize_felgueroso(published),
        check_dtype=False,
        check_exact=False,
        atol=1e-6,
        rtol=0,
    )

    assert bls.loc[bls.period < "2021-Q1", "u2"].isna().all()
    assert bls.loc[bls.period >= "2021-Q1", "u2"].notna().all()
    assert ordered(bls, ["u3", "u4", "u5", "u6"])
    assert ordered(current, ["u3", "u4", "u5", "u6"])
    assert ordered(published, ["u3", "u4", "u5", "u6"])
    assert ordered(bls_annual, ["u3", "u4", "u5", "u6"])
    assert ordered(current_annual, ["u3", "u4", "u5", "u6"])
    assert ordered(published_annual, ["u3", "u4", "u5", "u6"])
    assert (bls.u3.round(10) == current.u3.round(10)).all()
    assert (bls_annual.u3.round(10) == current_annual.u3.round(10)).all()

    checkpoints = {
        "2013-Q2": {"u6": 36.7},
        "2014-Q3": {"u6": 34.2},
        "2022-Q4": {"u3": 12.9, "u4": 13.4, "u5": 15.5, "u6": 21.2},
    }
    for period, expected in checkpoints.items():
        row = published.loc[published.period.eq(period)].iloc[0]
        for column, value in expected.items():
            assert round(float(row[column]), 1) == value, (period, column, row[column], value)

    official_matches = None
    if not args.offline:
        official = official_u3()
        differences = [
            abs(round(float(row.u3), 2) - official[row.period])
            for row in bls.itertuples()
        ]
        assert max(differences) < 0.0051
        official_matches = len(differences)

    assert sha256(ROOT / "style.py") == STYLE_SHA256
    py_compile.compile(str(ROOT / "epa_u1_u6.py"), doraise=True)
    py_compile.compile(str(ROOT / "felgueroso_u3_u6.py"), doraise=True)
    py_compile.compile(str(ROOT / "annualize.py"), doraise=True)
    py_compile.compile(str(ROOT / "plot_series.py"), doraise=True)
    py_compile.compile(str(ROOT / "pipeline.py"), doraise=True)

    print(json.dumps({
        "quarters": len(bls),
        "span": f"{bls.iloc[0].period} to {bls.iloc[-1].period}",
        "annual_rows": len(bls_annual),
        "last_annual": "2026 YTD (Q1-Q2)",
        "felgueroso_checkpoints": "passed",
        "official_u3_matches": official_matches,
        "style_sha256": "passed",
    }, indent=2))


if __name__ == "__main__":
    main()
