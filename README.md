# Improvement of "What are the labor and product market effects of automation? New evidence from France" (Aghion, Antonin, Bunel and Jaravel)

OFCE working paper 01/2020, January 2020.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper by the census project, from firm balance sheets and plant employment records to the paper's industry-level elasticity of employment to machines (Table 7, column 2), tested on made-up files. Everything is in `improved/`. It holds none of the authors' materials and no input data. The code has never been run on the authors' data.

## Where to get the original materials

- **The paper**: https://www.ofce.sciences-po.fr/pdf/dtravail/OFCEWP2020-01.pdf. The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **Firm balance sheets** (FICUS and FARE files of INSEE, from tax returns) and **matched employer-employee data** (DADS, INSEE): confidential, through the French secure data centre CASD, to accredited researchers on approval of a project.

## Running

Python 3 with numpy, pandas and statsmodels. From `improved/`:

    python3 test/run_tests.py                     # made-up files and checks, under a minute
    python3 code/run_all.py test/madeup out        # the pipeline on the made-up files

On the real data: `python3 code/run_all.py <inputs folder>`; the input layout is in `improved/README.md`.
