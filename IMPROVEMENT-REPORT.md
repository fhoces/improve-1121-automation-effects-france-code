# Improvement report: Automation and industry employment in France (Table 7, column 2)

| | |
|---|---|
| Study | What are the labor and product market effects of automation? New evidence from France |
| Authors | Philippe Aghion, Céline Antonin, Simon Bunel and Xavier Jaravel, 2020 |
| Version used | OFCE working paper 01/2020, January 2020, https://www.ofce.sciences-po.fr/pdf/dtravail/OFCEWP2020-01.pdf |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code of the census project written from the paper's description, from firm and plant records to the main number, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 3.97 dollars at API list prices: 2.19 for the searches, the code and its checks and 1.78 for the second check and this repository |

## 1. Summary
The authors published no code and no data, and their data are French administrative files that are not public. This repository adds code, written from the paper's words, that goes from firm balance sheets and plant employment records, shaped as the paper describes them, to the main number: the elasticity of industry employment to machines over five years (Table 7, column 2: 0.275, s.e. 0.082, 972 industry-period cells). The code has never been run on the authors' data; it was tested on made-up files only, so the new score says that the method can now be run by anyone with access to the data, not that the number was reproduced.

## 2. What the authors published
The paper (OFCE working paper 01/2020; the same title appeared as CEPR discussion paper 14443) has no data or code statement and no link to materials. A later, re-titled version by the same authors ("Modern Manufacturing Capital, Labor Demand, and Product Market Dynamics: Evidence from France", dated October 2026, posted in a public paper repository of one author on GitHub) uses a different industry-level design (a shift-share instrument over 5-digit industries, data to 2017) and also names no materials. Places searched on 28 December 2026: the GitHub repositories of the third author (papers only, no code); a GitHub search by title (none); DataCite, which covers openICPSR, Dataverse, Zenodo and others (two hits, both the package of another paper by overlapping authors, AEA Papers and Proceedings 2023); Crossref for a journal version of either title (none); the home page of the fourth author (its content is drawn by a script and could not be read by a script). Earlier searches by the census (December 2026) found nothing on Zenodo, OSF, Dataverse, Hugging Face or the RePEc pages; the CEPR page and the first author's Harvard page refused the script.

## 3. What was improved
`code/` holds the pipeline. It reads two files: firm balance sheets (firm identifier, year, detailed industry code, and the four balance sheet categories of fixed assets the paper names: industrial equipment and machines, land, buildings, others) and plant employment (plant and firm identifiers, year, employment, hours). It keeps manufacturing firms, sums machines, the other capital categories and plant employment to industry-year totals, takes log changes between the end years 1995, 2000, 2005, 2010 and 2015, and regresses the change in employment on the change in machines and the change in other capital, with 2-digit industry by year dummies. Every rule the paper leaves open is a named switch in `code/settings.json`, with the place in the paper. Rows dropped at each step are counted in the output.

`test/` holds a generator of made-up files with the sizes the paper gives (16,227 firms, 19,448 plants, 245 industries in 24 two-digit industries, 1994 to 2015, entry and exit of firms, a few firms that change industry, rows outside manufacturing, blank cells), an independent regression on the generator's industry-level truth, and the tests.

## 4. How it was checked
- On made-up files, the code's estimate from the firm and plant files equals an independent regression on the industry-level table used to make those files, to eight decimals: 0.2219178 against 0.2219178, standard error 0.0258736 against 0.0258736, 972 cells against 972. The same holds for column 1 (no control): 0.3719722 against 0.3719722.
- The regression step, done again with plain matrix algebra on the code's own cells, gives the same coefficient.
- Six planted errors each break the comparison: plants merged to firms without the year (0.2154), totals by mean instead of sum (0.2028), blank-only totals counted as zero (0.0024, 980 cells), a four-year window (0.1321, 1,217 cells), levels instead of logs (0.0505), the control left out (0.3720).
- A run from a clean copy in a new folder gave identical files.
- A second check by a new agent wrote its own chain from the paper and the frozen note before reading this code, and got the same numbers on the same made-up files (0.2219178, s.e. 0.0258736, 972 cells). Two errors it planted (the control built from land only; fixed effects by 2-digit industry without the year) both broke the comparison.
- What falls short: the 972 cells of the made-up files are 972 by construction (245 industries, four changes, eight blank totals), so the printed N is not a test of the code. No check against the paper's 0.275 is possible without the data.

## 5. What it does not do
It does not reproduce 0.275: it has never seen the authors' data. It does not rebuild the other columns of Table 7 (the split by exposure to international competition needs export shares and has N of 143 and 145 cells, which the paper does not explain), the firm-level estimates, or the figures. The made-up files say nothing about the size of the effect; their elasticity was set by the census project.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`, except gross or net machine value, which the code cannot choose (it reads one machine value); the defaults and reasons are in the frozen note of the build.
- Industry cell: the firm's detailed industry code in each year (default) or its first code. The paper says nothing on firms that change code, so neither option rests on the paper. On made-up files the estimate moves from 0.222 to 0.078, but the made-up files define the industry by the code of each year, so this gap is set by the generator and says nothing of its size in the real data. In the real files the French classification changed in 2008 (NAF rev. 1 to rev. 2), so most firms change code once unless one classification is used for all years; the code assumes NAF rev. 2 codes in every year.
- Five-year window: end years 1995, 2000, 2005, 2010, 2015 (245 times 4 is 980, near the printed 972). Table 1 of the paper gives industry data for 1995 to 2013 only (245 industries, 4,655 industry-years), which would allow three changes; four changes need years outside that window (1995 to 2015, or 1994 to 2014). The paper does not say which; this is the weakest point.
- Machines: the balance sheet value of industrial equipment and machines, summed over all firms of the industry (gross or net value is not stated).
- Employment: headcount (default) or hours.
- Other capital: the log change of land plus buildings plus others (default) or three separate changes.
- Weights: none (default) or base-year employment. Standard errors: robust (default) or clustered by industry. The paper states neither.
- Estimator: OLS without instrument, as the paper says.

## 7. How to get the data
The firm balance sheets (FICUS and FARE files of INSEE, built from tax returns) and the matched employer-employee data (DADS) are held by the French secure data centre CASD and are open to accredited researchers on approval of a project. None were obtained. The repository holds no data.

## 8. How to run it
Python 3.11 with numpy, pandas and statsmodels. From the folder `improved/`:

    python3 test/run_tests.py                       # makes the made-up files in test/madeup/ and runs the checks (under a minute)
    python3 code/run_all.py test/madeup out          # the pipeline on the made-up files: out/result.txt, cells, choices, variants

On the real data: `python3 code/run_all.py <inputs folder>`, with `firms.csv` and `plants.csv` laid out as in `inputs/SOURCES.tsv` and section 3.

## 9. Files
`improved/code/`: the pipeline (`aabj.py`), the one command (`run_all.py`) and the switches (`settings.json`). `improved/test/`: the generator of made-up files (`make_fake.py`), the independent regression on the generator's industry table (`oracle.py`) and the checks with planted errors (`run_tests.py`). `improved/out/`: results on the made-up files (`result.txt`, `cells.csv`), the checks (`checks.txt`), the choices with their place in the paper (`choices.tsv`) and one-switch variants (`variants.tsv`). `improved/log/frozen.txt`: the note written before the first run. `improved/inputs/SOURCES.tsv`: the inputs and where they are held. There is no `original/` folder: the authors published no code or data.
