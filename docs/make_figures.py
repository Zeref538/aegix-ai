"""Draw the result figures and write the page's data from the committed eval files.

    python docs/make_figures.py
      -> docs/img/results.png   baseline vs current, four metrics
      -> docs/img/category.png  verdict accuracy per clause category
      -> docs/img/errors.png    the 18 remaining verdict errors, as a table
      -> docs/data.js           the per-contract rows the page's explorer reads

Every number comes from eval/results.json, eval/results_baseline.json and
kb/rules/rules.json, so the pictures regenerate from the repo alone.
"""
import json
from collections import Counter, OrderedDict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "img"

ROSE, GREY = "#9d174d", "#808080"   # one project colour; the baseline is grey
PAPER, INK, MUTED, GRID = "#ffffff", "#1c1917", "#6b645f", "#e7e5e4"

for f in (ROOT / "docs" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({
    "font.family": "Instrument Sans", "font.size": 11, "text.color": INK,
    "axes.facecolor": PAPER, "figure.facecolor": PAPER, "savefig.facecolor": PAPER,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True,
    "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.axisbelow": True,
})

cur = json.loads((ROOT / "eval/results.json").read_text())
base = json.loads((ROOT / "eval/results_baseline.json").read_text())
rules = json.loads((ROOT / "kb/rules/rules.json").read_text())

METRICS = [("precision", "Clause detection\nprecision"), ("recall", "Clause detection\nrecall"),
           ("verdict_accuracy", "Verdict\naccuracy"), ("citation_accuracy", "Citation\naccuracy")]
CATS = [("probation", "Probation"), ("termination", "Termination"), ("pay", "Pay & 13th month"),
        ("benefits", "SSS / PhilHealth / Pag-IBIG"), ("hours", "Hours & overtime"),
        ("ip", "IP ownership"), ("dispute", "Dispute resolution")]


def by_cat(res):
    c = OrderedDict((k, [0, 0]) for k, _ in CATS)
    for r in res["rows"]:
        c[r["category"]][0] += r["verdict_ok"]
        c[r["category"]][1] += 1
    return c


def save(fig, name):
    fig.savefig(OUT / name, dpi=130, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def results():
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, (k, label) in enumerate(METRICS):
        for j, (res, c, who) in enumerate([(base, GREY, "Baseline"), (cur, ROSE, "Current")]):
            x = i + (j - 0.5) * 0.38
            ax.bar(x, res[k] * 100, 0.34, color=c, edgecolor=PAPER, linewidth=2,
                   label=who if i == 0 else None)
            ax.text(x, res[k] * 100 + 1.2, f"{res[k] * 100:.1f}%", ha="center", fontsize=10.5)
    ax.set_xticks(range(4), [l for _, l in METRICS])
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    ax.legend(frameon=False, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.12))
    ax.set_title("Same model, same 18 contracts: baseline vs current", loc="left",
                 fontsize=14, fontweight="bold", pad=34)
    save(fig, "results.png")


def category():
    b, c = by_cat(base), by_cat(cur)
    fig, ax = plt.subplots(figsize=(11, 5.4))
    for i, (k, label) in enumerate(CATS):
        for j, (d, col) in enumerate([(b, GREY), (c, ROSE)]):
            x = i + (j - 0.5) * 0.38
            ok, n = d[k]
            ax.bar(x, ok / n * 100, 0.34, color=col, edgecolor=PAPER, linewidth=2)
            ax.text(x, ok / n * 100 + 1.2, f"{ok}/{n}", ha="center", fontsize=9.5)
    ax.set_xticks(range(len(CATS)), [l.replace(" / ", "/\n").replace(" & ", " &\n") for _, l in CATS],
                  fontsize=9.5)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(0, 112)
    ax.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    ax.legend(handles=[Patch(color=GREY, label="Baseline"), Patch(color=ROSE, label="Current")],
              frameon=False, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.12))
    ax.set_title("Verdicts right, per clause category", loc="left",
                 fontsize=14, fontweight="bold", pad=34)
    save(fig, "category.png")


def errors():
    """Word-style table: expected vs got for every wrong verdict in the current run."""
    wrong = Counter((r["expected"], r["got"]) for r in cur["rows"] if not r["verdict_ok"])
    rows = sorted(wrong.items(), key=lambda kv: -kv[1])
    total = sum(wrong.values())
    cells = [[e, g, str(n), "stricter" if (g == "Non-compliant" or (g == "Vague" and e == "Compliant"))
              else "more lenient"] for (e, g), n in rows]
    cells.append(["All wrong verdicts", "", str(total), ""])
    fig, ax = plt.subplots(figsize=(11, 0.55 * (len(cells) + 1.6)))
    ax.axis("off")
    t = ax.table(cellText=cells, colLabels=["Should have been", "Model said", "Count", "Direction"],
                 loc="center", cellLoc="left", colWidths=[0.3, 0.3, 0.12, 0.28])
    t.auto_set_font_size(False)
    t.set_fontsize(12)
    t.scale(1, 2.0)
    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#a8a29e")
        cell.set_linewidth(0.6)
        if r == 0:
            cell.set_facecolor("#1c1917")
            cell.set_text_props(color="white", fontweight="bold")
        elif r == len(cells):
            cell.set_text_props(fontweight="bold")
    save(fig, "errors.png")


def data_js():
    """Rows for the in-page explorer, plus the counts the page quotes."""
    contracts = OrderedDict()
    for tag, res in (("base", base), ("cur", cur)):
        for r in res["rows"]:
            row = contracts.setdefault(r["contract"], {}).setdefault(r["category"], {"exp": r["expected"]})
            row[tag] = r["got"]
            row[tag + "Ok"] = r["verdict_ok"]
    data = {
        "contracts": contracts,
        "cats": dict(CATS),
        "rules": Counter(r["clause_category"] for r in rules),
        "nRules": len(rules),
    }
    (ROOT / "docs" / "data.js").write_text("const D = " + json.dumps(data, indent=1) + ";\n",
                                           encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    results()
    category()
    errors()
    data_js()
    print("wrote docs/img/results.png, category.png, errors.png and docs/data.js")
