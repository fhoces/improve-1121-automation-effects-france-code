"""One command: python3 code/run_all.py <inputs folder> [<output folder>]

The inputs folder holds firms.csv (balance sheets) and plants.csv (plant employment), shaped as the paper describes
(see README). Writes result.txt, cells.csv, choices.tsv and variants.tsv to the output folder (default: out/ next to code/).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aabj  # noqa: E402


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 code/run_all.py <inputs folder> [<output folder>]")
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "out")
    os.makedirs(out, exist_ok=True)
    spath = os.path.join(HERE, "settings.json")
    s = aabj.load_settings(spath)
    firms, plants = aabj.read_inputs(inp)
    r = aabj.estimate(firms, plants, s)
    with open(os.path.join(out, "result.txt"), "w") as f:
        f.write("Table 7, column 2 (our code, default switches)\n")
        f.write(f"elasticity of industry employment to machines: {r['coef']:.6f}\n")
        f.write(f"standard error ({s['se']}): {r['se']:.6f}\n")
        f.write(f"industry-period cells: {r['n']}\n")
        for line in r["log"]:
            f.write(line + "\n")
    r["cells"].to_csv(os.path.join(out, "cells.csv"), index=False, float_format="%.10g")
    raw = json.load(open(spath))
    with open(os.path.join(out, "choices.tsv"), "w") as f:
        f.write("switch\tdefault\toptions\tplace in the paper\n")
        for k, v in raw.items():
            if not k.startswith("_"):
                f.write(f"{k}\t{json.dumps(v['value'])}\t{json.dumps(v['options'])}\t{v['place']}\n")
    # every other option of every switch, one at a time
    with open(os.path.join(out, "variants.tsv"), "w") as f:
        f.write("switch\toption\tcoef\tse\tn\n")
        f.write(f"(defaults)\t\t{r['coef']:.6f}\t{r['se']:.6f}\t{r['n']}\n")
        for k, v in raw.items():
            if k.startswith("_"):
                continue
            for o in v["options"]:
                if o == v["value"]:
                    continue
                s2 = dict(s, **{k: o})
                r2 = aabj.estimate(firms, plants, s2)
                f.write(f"{k}\t{json.dumps(o)}\t{r2['coef']:.6f}\t{r2['se']:.6f}\t{r2['n']}\n")
    print(open(os.path.join(out, "result.txt")).read(), end="")


if __name__ == "__main__":
    main()
