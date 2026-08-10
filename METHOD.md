# Method

## Data unit and weighting

Every estimate is a weighted sum of person records from an original quarterly
INE EPA microdata archive.

- 2005-2020: quarterly `FACTOREL`.
- 2021-2023 current series: person-level join to the matching annex and
  replacement of `FACTOREL` by `FACB2021`.
- 2024 onward: quarterly `FACTOREL`, already based on Census 2021 populations.
- Historical "as published" replication: original quarterly `FACTOREL` in every
  period, including 2021-2022.

`sources.lock.json` pins each input URL, byte size, and SHA-256 hash. Raw files
are not committed.

## Quarterly and annual frequency

Quarterly estimates are calculated directly from person-level records. Annual
rates are then reconstructed from the quarterly weighted components:

`annual rate = 100 × sum(quarterly numerators) / sum(quarterly denominators)`

This is not the arithmetic mean of quarterly rates. Annual population counts in
the derived CSV files are average quarterly levels. If the latest year is
incomplete, it remains in the annual file as a year-to-date observation with
`complete_year=False` and an explicit `quarters_observed` value.

The public repository tracks only derived CSV files. Raw INE ZIP files and any
optional Parquet cache are disposable local inputs and are excluded from Git.

## EPA operational U3-U6 (Felgueroso/FEDEA)

FEDEA's Methodological Note 3 defines an EPA adaptation of U3-U6. Let:

- `LF`: employed plus unemployed people;
- `U`: unemployed people;
- `D`: inactive people who did not search, want a job, are available, and did
  not search for an economic reason;
- `M`: all inactive people who did not search, want a job, and are available;
- `PT`: employed people working usual part time because they could not find a
  full-time job.

The implemented filters are:

| Component | Public EPA filter |
|---|---|
| Employed | `AOI in {03, 04}` |
| Unemployed | `AOI in {05, 06}` |
| `D` | inactive; `BUSCA=6`; `DESEA=1`; `DISP=1`; `NBUSCA in {01, 02}` |
| `M` | inactive; `BUSCA=6`; `DESEA=1`; `DISP=1` |
| `PT` | employed; `PARCO1=6`; `PARCO2=05` |

The formulas are:

```text
U3 = U / LF
U4 = (U + D) / (LF + D)
U5 = (U + M) / (LF + M)
U6 = (U + M + PT) / (LF + M)
```

`PT` is already employed and therefore already belongs to `LF`; it is added only
to the U6 numerator.

The codes are stable across the EPA-2005 and EPA-2021 public record designs.
`NBUSCA=01` changes wording from believing no job will be found to no suitable
job being available, while retaining the economic-reason role. `NBUSCA=02` is
being affected by an employment-regulation procedure. `PARCO2=05` is inability
to find full-time work.

## BLS-oriented experimental U1-U6 mapping

The stricter series in `epa_u1_u6.py` follows BLS formulas while exposing the
limits of the public EPA mapping.

| Rate | Implementation | Status |
|---|---|---|
| U1 | Unemployed 15+ weeks; interpolation inside EPA's 3-to-<6-month `ITBU` band, with bounds | Estimate |
| U2 | Unemployed with `RZULT in {01, 02}` | Direct from 2021; unavailable quarterly before 2021 |
| U3 | `AOI in {05, 06}` over `AOI in {03, 04, 05, 06}` | Exact EPA rate |
| U4 | U3 plus `AOI=07` | EPA discouraged-worker proxy |
| U5 | Available inactive people who want work or searched only passively | Upper-bound proxy |
| U6 | U5 plus the consistently observable strict part-time-underemployment subset | Lower-bound proxy |

The main difference from the Felgueroso/FEDEA U6 is deliberate. The latter adds
everyone with `PARCO1=6` and `PARCO2=05`. The BLS-oriented experimental series also
requires positive actual hours below 35, a desire for at least 35 hours, and
availability for more hours. EPA-2021 does not expose every CPS short-hours
screen consistently, so neither mapping should be labelled an official BLS rate.

## Population scope

FEDEA documents an age scope of 16-74. The public quarterly EPA variable
`EDAD5` (through 2020) or `EDAD1` (from 2021) groups everyone aged 65 or older
together. Therefore the public files cannot separate ages 65-74 from ages 75+.
The reproducible public-file series uses all people with a populated labor-force
status (effectively 16+). This is a genuine point for author confirmation.

## EPA-2021 boundary

The dashed line is a data-method marker, not an economic event. It records three
changes relevant to the repository:

1. the EPA-2021 questionnaire and sample redesign;
2. the start of the Census-2021 population-weight regime;
3. the first public quarterly files containing `RZULT`, which makes U2 observable.

## Validation

`validate.py` checks:

- 86 unique quarters from 2005 Q1 through 2026 Q2;
- logical nesting of U3-U6;
- missing U2 only before 2021;
- all 86 U3 observations against the official INE rate to two decimals;
- published Felgueroso/FEDEA chart checkpoints;
- the SHA-256 hash of the unchanged supplied `style.py`;
- compilation of every pipeline module.
