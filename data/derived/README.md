# Derived data

These CSV files contain aggregate estimates only. They contain no person-level
EPA records.

- `*_quarterly.csv` is calculated directly from quarterly EPA microdata.
- `*_annual.csv` is calculated from summed quarterly weighted components.
- Population components are expressed in thousands; U-rates are percentages.
- An incomplete final year is marked with `complete_year=False`.

Rebuild every file with `python pipeline.py build` after downloading the locked
INE inputs. Source: own calculations using public microdata from INE,
www.ine.es. INE is not responsible for these estimates.
