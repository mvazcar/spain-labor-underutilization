# Labor underutilization in Spain from EPA microdata

This repository builds quarterly and annual labor-underutilization measures for
Spain from person-level public microdata from the Spanish Labour Force Survey
(EPA). No published aggregate series is used to construct the estimates;
aggregates are used only as validation targets.

Only code, source URLs and hashes, derived CSV files, and figures are committed.
Raw person-level files and optional Parquet caches remain local and are ignored
by Git. Every figure can therefore be rebuilt directly from a tracked CSV, while
every tracked CSV can be rebuilt from the official INE URLs.

The repository produces two related but distinct families of measures:

1. **BLS-oriented experimental U1-U6 mapping.** This follows the BLS conceptual
   framework. Where public EPA variables cannot implement a BLS screen exactly,
   the output is explicitly labelled as an estimate or proxy.
2. **EPA operational U3-U6 (Felgueroso/FEDEA).** This reproduces the operational
   definitions documented by Florentino Felgueroso and FEDEA. With the original quarterly
   weights, it reproduces the published 2022 Q4 labels exactly after rounding:
   `12.9`, `13.4`, `15.5`, and `21.2`.

## Results

Explore the [interactive dashboard](https://mvazcar.com/visual/spain-labor-underutilization/)
to switch between quarterly and annual frequency, inspect levels and
quarter-on-quarter or year-on-year changes in percentage points, show or hide
individual U1-U6 lines, switch between chart and table views, and download the
CSV or chart image. The editorial interaction pattern is independently
implemented and inspired by Our World in Data; it does not include OWID Grapher
source code. The automated update approach is inspired by
[Pascal Michaillat's dashboard](https://pascalmichaillat.org/dashboard/), while
preserving this repository's Helvetica/Arial and ColorBrewer Set1 chart style.

### Quarterly

![Quarterly Felgueroso-style labor-underutilization measures](figures/felgueroso_quarterly.png)

### Annual

![Annual Felgueroso-style labor-underutilization measures](figures/felgueroso_annual.png)

## Reproduce everything

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
python -m pip install -r requirements-lock.txt
python pipeline.py all
```

The command downloads approximately 1.7 GB of locked INE archives into the
git-ignored `data/raw/` directory, verifies every SHA-256 hash, rebuilds the
quarterly CSV files from person records, derives the annual CSV files, renders
all figures from those CSV files, and runs the validation suite. On the
reference machine, the calculation stage takes about four minutes after
download.

Useful partial commands:

```bash
python pipeline.py download
python pipeline.py build
python pipeline.py validate
python validate.py --offline
python plot_series.py data/derived/felgueroso_annual.csv --family felgueroso --output figures/felgueroso_annual.png
```

To extend the repository after a new EPA quarter is published:

```bash
python pipeline.py refresh-lock --through 2026-Q3
python pipeline.py all
```

Review the changed `sources.lock.json`, output CSV files, and validation results
before committing an update.

## Main outputs

| File | Meaning |
|---|---|
| `data/derived/bls_quarterly.csv` | Current-weight quarterly BLS-oriented experimental U1-U6 mapping; U2 is missing before 2021 |
| `data/derived/bls_annual.csv` | Annual BLS-oriented experimental U1-U6 mapping; the last incomplete year is explicitly marked YTD |
| `data/derived/felgueroso_quarterly.csv` | Quarterly EPA operational U3-U6 (Felgueroso/FEDEA) with current weights |
| `data/derived/felgueroso_annual.csv` | Annual EPA operational U3-U6 (Felgueroso/FEDEA) with current weights |
| `data/derived/felgueroso_as_published_*.csv` | Quarterly and annual historical-weight replication files |
| `figures/*.png` | Quarterly and annual figures generated only from the tracked CSV files |
| `build_manifest.json` | Runtime versions and SHA-256 hashes of generated outputs |
| `sources.lock.json` | Official INE source URLs, sizes, periods, and SHA-256 hashes |

## Annual estimates

Annual rates are calculated as ratios of summed quarterly weighted components.
They are not simple arithmetic means of the four quarterly rates. Population
components in the annual CSV are average quarterly levels. An incomplete final
year is retained as a transparent year-to-date estimate with
`complete_year=False` and `quarters_observed` indicating its coverage.

## What is and is not identified

- EPA U3 is the official ILO unemployment rate. It is not a badly measured
  version of a broader concept; U4-U6 answer broader questions.
- Public quarterly EPA files support the Felgueroso/FEDEA operational U3-U6
  mapping from 2005 onward.
- Exact BLS U4/U5 require a prior-12-month job-search screen that public EPA does
  not provide.
- Exact quarterly BLS U2 cannot be built before 2021 because public quarterly
  files omit `RZULT`.
- Public EPA top-codes age at 65+, so FEDEA's documented 16-74 restriction cannot
  be imposed exactly from these files.

See [METHOD.md](METHOD.md) for formulas and variables,
[FELGUEROSO_COMPARISON.md](FELGUEROSO_COMPARISON.md) for the replication audit,
and [AUDIT.md](AUDIT.md) for the public-variable availability audit.

## Primary sources

- [INE EPA public microdata](https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176918&idp=1254735976595&menu=resultados&secc=1254736030639)
- [BLS alternative measures](https://www.bls.gov/lau/stalt.htm)
- [Felgueroso, 2014](https://nadaesgratis.es/felgueroso/subempleo-y-precariedad-indicadores-para-la-recuperaci%C3%B3n)
- [FEDEA methodological notes, Note 3](https://laboral.fedea.net/docs/OTMT/2023/OTMT_notas_tecnicas_may23.pdf)
- [FEDEA February 2023 chart](https://laboral.fedea.net/docs/OTMT/2023/04/OTMT-04_presentacion_Mar23.pdf)

The supplied `style.py` is included byte-for-byte unchanged. Charts use its
Helvetica/Arial typography and layout settings, with six readable colors from
ColorBrewer Set1.

## Attribution

Source: own calculations using public microdata from INE, www.ine.es. INE is
not responsible for these estimates, and this repository does not imply INE
participation, sponsorship, or endorsement.
