# Replication of Felgueroso and Fedea

## Sources used

The reconstruction combines three public descriptions:

1. Felgueroso's 2014 post defines U4 as U3 plus available non-searchers excluded
   for labor-market reasons, U5 as the remaining available people who want work,
   and U6 as U5 plus involuntary part-time workers.
2. Fedea's Methodological Note 3 formalizes the same operational definitions.
3. The February 2023 Fedea presentation publishes the 2022 Q4 values shown in
   the reference chart.

## Recovered operational mapping

The following public-variable mapping reproduces the chart:

| Rate | Recovered construction |
|---|---|
| U3 | Official EPA unemployment rate |
| U4 | U3 plus `BUSCA=6`, `DESEA=1`, `DISP=1`, `NBUSCA in {01,02}` |
| U5 | U3 plus all inactive records with `BUSCA=6`, `DESEA=1`, `DISP=1` |
| U6 | U5 plus employed records with `PARCO1=6`, `PARCO2=05`; denominator unchanged from U5 |

This is not the strict BLS marginal-attachment screen because the public EPA
does not provide prior-12-month search. Felgueroso explicitly acknowledges that
European data cannot impose this BLS condition.

## Numerical replication

Using the original quarterly `FACTOREL` weights—the vintage available when the
chart was published—the one-decimal results are:

| Period and measure | Published | Repository |
|---|---:|---:|
| 2013 Q2, U6 | 36.7 | 36.7 |
| 2014 Q3, U6 | 34.2 | 34.2 |
| 2022 Q4, U3 | 12.9 | 12.9 |
| 2022 Q4, U4 | 13.4 | 13.4 |
| 2022 Q4, U5 | 15.5 | 15.5 |
| 2022 Q4, U6 | 21.2 | 21.2 |

The unrounded 2022 Q4 replication is `12.874671`, `13.394952`, `15.488516`,
and `21.189452`.

Using the later Census-2021 annex weights, the same quarter becomes `12.990346`,
`13.504234`, `15.621159`, and `21.338872`. Both are legitimate: the first
reproduces the historical publication; the second belongs in a currently
maintained dashboard.

## Questions that remain genuinely open

The broad construction is no longer unclear. Four implementation details are
still worth confirming with the author:

1. Does U5 include people who report searching but use only non-active methods
   (`BUSCA=1`, `FOBACT=6`), or only records with `BUSCA=6`? The published values
   match the latter.
2. How was the documented 16-74 scope imposed when public quarterly EPA files
   top-code age at 65+? Was a more detailed restricted extract used, or was the
   practical scope all people aged 16+?
3. Do the maintained Fedea series exclude members of the armed forces, as
   discussed in the comments to the 2014 post?
4. After the 2024 population-base revision, does Fedea use `FACB2021` for
   2021-2023 in its maintained series while retaining original `FACTOREL` only
   for historical chart replication?

These are the questions in `EMAIL_TO_FELGUEROSO.md`. Asking for the full method
would now be unnecessarily broad: the public notes and numerical checkpoints
identify almost all of it.
