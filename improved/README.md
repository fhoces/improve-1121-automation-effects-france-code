# Automation and industry employment in France (Aghion, Antonin, Bunel and Jaravel, 2020): code written from the paper

What was improved and how it was checked: see [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

The authors published no code and no data. Their data are French administrative files (firm accounts and matched employer-employee records) held in the secure data centre CASD. This folder holds code written from the paper for the chain behind Table 7, column 2 (the elasticity of industry employment to machines over five-year changes), ready to run on those files, and tests on made-up files. It has never been run on the authors' data.

## Input layout (one folder, CSV with a header)

- `firms.csv`, one row per firm and year: siren, year, naf (detailed industry code, NAF rev. 2), k_machines, k_land, k_buildings, k_other (balance sheet values in euros), sales.
- `plants.csv`, one row per plant and year: siret, siren, year, employment, hours.

## How to run

    python3 code/run_all.py <inputs folder> [<output folder>]
    python3 test/run_tests.py

Every choice the paper leaves open is a switch in `code/settings.json`, with its place in the paper; `out/choices.tsv` lists them and `out/variants.tsv` gives the estimate with each other option.
