"""Charts + one-page HTML report for the vitamin D label audit (reads output/results.json and the scored CSV)."""
import base64
import html
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
R = json.load(open(os.path.join(OUT, "results.json")))
df = pd.read_csv(os.path.join(OUT, "vitamin_d_labels_scored.csv"))
adult = df[~df.child_product]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
BLUE, TEAL, RED, AMBER, GREEN, GREY = "#2B4C7E", "#2A9D8F", "#C8553D", "#E9A23B", "#3A9D5D", "#8A8F98"

# 1. Max daily dose distribution vs UL
bands = pd.Series(R["dose_bands"])
fig, ax = plt.subplots(figsize=(7.2, 3.2))
cols = [GREEN, GREEN, GREEN, RED, RED]
ax.bar(["Up to 25 mcg\n(1,000 IU)", "25-50 mcg", "50-100 mcg", "100-250 mcg", "Over 250 mcg"], bands.values, color=cols)
for i, v in enumerate(bands.values):
    ax.text(i, v + 3, str(int(v)), ha="center")
ax.set_ylabel("Adult products")
ax.set_title("Maximum daily dose on the label vs the adult upper limit (100 mcg / 4,000 IU)", loc="left", fontweight="bold", fontsize=10.5)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "1_dose_vs_ul.png"), dpi=160); plt.close(fig)

# 2. QC issues found
issues = {
    "Daily dose above the adult upper limit": R["adult_above_ul"],
    "%DV doesn't match the amount": R["dv_mismatch"],
    "Vitamin D listed in IU only (no mcg)": R["iu_only"],
    "No daily servings stated": R["no_daily_servings"],
    "Conflicting dose directions": R["conflicting_directions"],
}
fig, ax = plt.subplots(figsize=(7.2, 3.0))
ax.barh(list(issues)[::-1], list(issues.values())[::-1], color=[AMBER, AMBER, AMBER, AMBER, RED])
for i, v in enumerate(list(issues.values())[::-1]):
    ax.text(v + 2, i, str(v), va="center")
ax.set_xlabel(f"Products (out of {R['products']})")
ax.set_title("What the quality checks caught", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "2_qc_issues.png"), dpi=160); plt.close(fig)

# 3. Score distribution
fig, ax = plt.subplots(figsize=(7.2, 2.9))
ax.hist(df.score, bins=range(0, 105, 5), color=BLUE, edgecolor="white")
ax.axvline(70, color=GREY, ls="--", lw=1); ax.text(69, ax.get_ylim()[1] * 0.9, "70+ = strong label  ", color=GREY, ha="right")
ax.set_xlabel("Label quality score (0-100)"); ax.set_ylabel("Products")
ax.set_title("Label quality scores across all products", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "3_scores.png"), dpi=160); plt.close(fig)


def img(n):
    return f'<img src="data:image/png;base64,{base64.b64encode(open(os.path.join(OUT, n), "rb").read()).decode()}" alt="{n}">'


pct = lambda a, b: f"{a / b * 100:.0f}%"
conf = df[df.conflicting_directions].head(3)
conf_rows = "".join(f"<tr><td><a href='{r.dsld_url}'>DSLD {r.dsld_id}</a></td><td>{html.escape(str(r.product))}</td>"
                    f"<td>{r.per_serving_mcg:,.0f} mcg ({r.per_serving_mcg*40:,.0f} IU)</td></tr>" for r in conf.itertuples())

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vitamin D supplement label audit: a data research and QA method</title>
<style>
 :root {{ --ink:#1d2433; --muted:#5b6475; --line:#e3e6ec; --accent:#2B4C7E; --bg:#fbfbfd; }}
 body {{ margin:0; font-family:-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; color:var(--ink); background:var(--bg); line-height:1.55; }}
 main {{ max-width:860px; margin:0 auto; padding:40px 24px 64px; }}
 h1 {{ font-size:29px; line-height:1.2; margin:0 0 8px; }} h2 {{ font-size:21px; margin:38px 0 10px; padding-top:8px; border-top:1px solid var(--line); }}
 .sub {{ color:var(--muted); margin:0 0 18px; }}
 .note {{ background:#eef4fb; border:1px solid #cfdff2; border-radius:8px; padding:10px 14px; font-size:14px; }}
 .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:22px 0; }}
 .kpi {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:14px; }} .kpi b {{ display:block; font-size:26px; color:var(--accent); }} .kpi span {{ font-size:13px; color:var(--muted); }}
 img {{ width:100%; background:#fff; border:1px solid var(--line); border-radius:10px; margin:8px 0 4px; }}
 table {{ border-collapse:collapse; width:100%; background:#fff; font-size:14px; }} th, td {{ text-align:left; padding:7px 10px; border-bottom:1px solid var(--line); }} th {{ background:#f2f4f8; }}
 .rec {{ background:#fff; border:1px solid var(--line); border-left:4px solid var(--accent); border-radius:8px; padding:12px 16px; margin:12px 0; }} .rec b {{ display:block; margin-bottom:4px; }}
 footer {{ margin-top:40px; color:var(--muted); font-size:14px; }} @media (max-width:640px) {{ .kpis {{ grid-template-columns:repeat(2,1fr); }} }}
</style></head><body><main>
<h1>Vitamin D supplement label audit: a data research and QA method</h1>
<p class="sub">By Jesutofunmi Ajobo · Built for Forbes Advisor's Data Research Analyst, Health role · December 2026</p>
<p class="note"><b>Data:</b> real product labels from the NIH Office of Dietary Supplements' <a href="https://dsld.od.nih.gov/">Dietary
Supplement Label Database</a>: {R['products']} on-market vitamin D products (labels entered 2019 or later). Reference values from
the NIH vitamin D fact sheet: Daily Value 20 mcg (800 IU); adult upper limit (UL) 100 mcg (4,000 IU); 1 mcg = 40 IU.
This is a label and data-quality audit, not medical advice. Product-level results link to each NIH record.</p>

<div class="kpis">
 <div class="kpi"><b>{R['products']}</b><span>products collected, units standardised, checked</span></div>
 <div class="kpi"><b>{pct(R['adult_above_ul'], R['adult_with_daily'])}</b><span>of adult products exceed the UL at the label's maximum dose</span></div>
 <div class="kpi"><b>{R['dv_mismatch']}</b><span>labels where %DV doesn't match the amount</span></div>
 <div class="kpi"><b>{pct(R['third_party'], R['products'])}</b><span>claim third-party testing on the label</span></div>
</div>

<h2>1. The question</h2>
<p>A health comparison is only as trustworthy as the data under each score. Before scoring a product, a data research team
needs to know: is the dose stated clearly and consistently, what does the label tell people to take each day, how does that
compare with reference limits, and which claims can actually be verified?</p>

<h2>2. How the data was built</h2>
<p>I pulled every on-market vitamin D product from the NIH database (excluding multivitamins and combination products), parsed
the Supplement Facts panel, standardised IU and mcg, and calculated the maximum daily dose from the label's directions and
servings per day. Weekly high-dose products are converted to a daily equivalent. {R['excluded']} labels with no readable vitamin D
amount were excluded and logged in <code>qc_exclusions.csv</code>.</p>

<h2>3. What the quality checks caught</h2>
{img('2_qc_issues.png')}
<ul>
<li><b>{R['dv_mismatch']} labels show a %DV that doesn't match the vitamin D amount.</b> {R['dv_mismatch_old_basis']} of them match
the old Daily Value of 400 IU, so the label still uses the outdated basis.</li>
<li><b>{R['iu_only']} labels list vitamin D in IU only.</b> Current FDA labelling uses mcg, so these need converting before any
comparison.</li>
<li><b>{R['conflicting_directions']} labels give conflicting dose instructions.</b> The directions say "daily" while another
part of the label limits use to once a week:</li>
</ul>
<table><tr><th>NIH record</th><th>Product</th><th>Per serving</th></tr>{conf_rows}</table>

<h2>4. Dose against the adult upper limit</h2>
{img('1_dose_vs_ul.png')}
<p>{R['adult_above_ul']} of {R['adult_with_daily']} adult products ({pct(R['adult_above_ul'], R['adult_with_daily'])}) reach more
than 100 mcg (4,000 IU) a day at the label's maximum directions, mostly 5,000 IU softgels ({R['adult_5000iu']} products).
The UL is a reference for long-term daily intake without medical supervision, not a danger line, so the right response in a
review is context, not alarm: say which products exceed it and who they may suit.</p>

<h2>5. A documented scoring rubric</h2>
<table><tr><th>Area</th><th>Points</th><th>What earns them</th></tr>
<tr><td>Label accuracy</td><td>30</td><td>Units agree; %DV matches the amount (half credit when not stated)</td></tr>
<tr><td>Dose at maximum directions</td><td>30</td><td>Within the adult UL (half credit when daily servings are missing)</td></tr>
<tr><td>Transparency</td><td>20</td><td>Amount in mcg; daily servings stated</td></tr>
<tr><td>Quality signal</td><td>20</td><td>Third-party testing claimed on the label (USP, NSF, Informed Choice, etc.)</td></tr></table>
{img('3_scores.png')}
<p>Only {R['third_party']} products ({pct(R['third_party'], R['products'])}) mention third-party testing, so this signal
separates products well. Because it is a label <i>claim</i>, the next step would be checking each one against the certifier's
own directory before it counts in a published score.</p>

<h2>6. How I'd apply this on Forbes Advisor's Health team</h2>
<div class="rec"><b>Run automated checks before anything is scored.</b> Unit conversion, %DV consistency, dose vs reference
limits and conflicting directions are cheap to automate and catch errors an editor would otherwise miss.</div>
<div class="rec"><b>Write the evidence standard down for every attribute.</b> For example: "third-party tested" counts only
when the certifier's directory confirms it; dosage comes from the Supplement Facts panel, not marketing copy.</div>
<div class="rec"><b>Keep a QC log.</b> Every exclusion, override and assumption is recorded, so any score can be traced back
to its source when a reader or brand asks.</div>
<div class="rec"><b>Extend the same method</b> to other categories (magnesium, omega-3, GLP-1 programs, wearables) by adding
price per daily dose, evidence tiers and regulatory status.</div>

<h2>7. Files</h2>
<p><code>fetch_labels.py</code> (NIH API, cached raw JSON) · <code>analyze.py</code> (parsing, unit standardisation, checks,
rubric) · <code>output/vitamin_d_labels_scored.csv</code> (one row per product with every check) ·
<code>output/qc_exclusions.csv</code> · <code>build_report.py</code>.</p>
<footer>Jesutofunmi Ajobo · BSc Biochemistry and Molecular Biology · ajobotofunmi@gmail.com · linkedin.com/in/jesutofunmi-ajobo</footer>
</main></body></html>"""
for n in ("report.html", "index.html"):
    open(os.path.join(HERE, n), "w", encoding="utf-8").write(page)
print("report written")
