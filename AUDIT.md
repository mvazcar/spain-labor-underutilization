# Audit: BLS U1-U6 mapped to Spain's public EPA microdata

## Bottom line

The INE unemployment rate is not measured incorrectly. EPA U3 answers the ILO
question it is designed to answer. U4-U6 answer broader questions and should be
published alongside U3, not presented as corrections to a defective U3.

The earliest complete quarterly U1-U6 series that can be built from the public
EPA files is 2021 Q1. Earlier quarterly files do not publish `RZULT`, which is
needed to distinguish BLS job losers and temporary-job completers (U2).

## Availability by period

| Period | Public microdata result | Main break |
|---|---|---|
| 2021 Q1 onward | Quarterly U1-U6 | Complete public `RZULT`; EPA-2021 design |
| 2005 Q1-2020 Q4 | Quarterly U1 and U3-U6; no quarterly U2 | `RZULT` is asked but reserved for the annual structural subsample |
| 2002 Q1-2004 Q4 | Historical U1 and U3-U6 are technically reconstructible | Old fixed-width record and pre-EPA-2005 design; report as a separate regime |
| 1999 Q1-2001 Q4 | Descriptive appendix only | Operational unemployment-definition break around 2001-2002 |

All rates above must be calculated from person records and their survey weights.
Published aggregate tables are useful only as validation targets.

## Definition audit

| Rate | What the public EPA supports | Verdict |
|---|---|---|
| U1 | `ITBU`; 15 weeks lies inside the 3-to-<6-month band | Interpolated estimate with lower/upper bounds |
| U2 | `RZULT` 01 or 02 among the unemployed | Direct quarterly mapping only from 2021 |
| U3 | `AOI` 05 or 06 over `AOI` 03-06 | Exact EPA/ILO unemployment rate |
| U4 | U3 plus `AOI` 07 | Spanish discouraged-worker proxy; not exact CPS screening |
| U5 | Available inactive people who want work or only searched passively | Upper-bound proxy because EPA lacks the CPS prior-12-month search screen |
| U6 | U5 plus actual 1-34-hour workers meeting the observable economic-reason, full-time desire and availability tests | Lower-bound proxy because EPA-2021 public files omit the short-hours reason for usual full-time workers |

## Replication of the reference chart at 2022 Q4

The FEDEA Methodological Note 3 and the chart values identify the operational
construction. Using the original `FACTOREL` weight vintage available when the
chart was published gives:

| Measure | Reference chart | Operational replication |
|---|---:|---:|
| U3 | 12.9 | 12.8747 |
| U4 | 13.4 | 13.3950 |
| U5 | 15.5 | 15.4885 |
| U6 | 21.2 | 21.1895 |

The one-decimal values match exactly. U4 uses non-searchers who want work, are
available, and report `NBUSCA` 01 or 02. U5 removes the reason restriction. U6
adds usual part-time workers with `PARCO2=05` only to the numerator.

This operational mapping is broader than the strict observable BLS-oriented subset.
Using current `FACB2021` weights, alternative U6 definitions give:

| Added employed group | U6 |
|---|---:|
| Usual part-time and unable to find full-time work | 21.48 |
| Same group, restricted to 1-34 actual hours | 20.53 |
| Same group plus observable desire/availability for 35+ hours | 18.67 |
| EPA `AOI` time-related underemployment category | 22.68 |

The chart's 21.2 is therefore not a mystery: it is the documented FEDEA mapping,
and it can be recovered from the public microdata. It remains an EPA adaptation,
not a strictly CPS-equivalent BLS U6.

## Pre-2021 U2

The 2005 questionnaire contains `RZULT`, but the public quarterly record omits it.
The INE documentation identifies it as an annual structural-subsample variable.
Detailed annual subsample microdata are available from INE on request from 2006.
They could support an annual U2 for 2006-2020. They cannot, without additional
quarter-specific calibration and sampling-error work, create the same quarterly
series as 2021 onward.

## Weighting and validation

- 2021-2023: person-level join to the matching annex; use `FACB2021`.
- 2024 onward: use `FACTOREL`, already on Census-2021 population weights.
- The generated U3 matches all 86 official INE rates from 2005 Q1 to 2026 Q2
  after rounding to two decimals.
- `style.py` is byte-for-byte identical to the supplied file.

## Primary sources

- BLS concepts and formulas: https://www.bls.gov/cps/definitions.htm
- INE public EPA microdata and weight-annex instructions: https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176918&idp=1254735976595&menu=resultados&secc=1254736030639
- INE EPA-2005 questionnaire: https://www.ine.es/inebaseDYN/epa30308/docs/epacues05.pdf
- INE structural-subsample documentation: https://www.ine.es/daco/daco42/daco4211/submuestra.pdf
- INE detailed-microdata service: https://www.ine.es/dyngs/SER/es/index.htm?cid=1902
- Reference post: https://nadaesgratis.es/felgueroso/subempleo-y-precariedad-indicadores-para-la-recuperaci%C3%B3n
- FEDEA Methodological Note 3: https://laboral.fedea.net/docs/OTMT/2023/OTMT_notas_tecnicas_may23.pdf
- FEDEA February 2023 chart: https://laboral.fedea.net/docs/OTMT/2023/04/OTMT-04_presentacion_Mar23.pdf
