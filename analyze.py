"""
Audit vitamin D supplement labels from NIH DSLD: standardise units, compute the maximum daily dose
from the label directions, run quality-control checks, and score each product with a documented rubric.

Reference values (NIH Office of Dietary Supplements, Vitamin D fact sheet):
  - Daily Value (adults and children 4+): 20 mcg (800 IU)
  - Tolerable Upper Intake Level (UL), adults 19+: 100 mcg (4,000 IU)
  - 1 mcg vitamin D = 40 IU
"""
import json
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)

DV_MCG, UL_MCG, IU_PER_MCG = 20.0, 100.0, 40.0
THIRD_PARTY = re.compile(r"\bUSP\b[^.]{0,20}verified|NSF|Informed (Choice|Sport)|ConsumerLab|"
                         r"third[- ]party (tested|testing|verified|certified)|independently tested|"
                         r"Labdoor|BSCG|Clean Label Project", re.I)
CHILD = re.compile(r"child|kid|infant|baby|toddler|drops for babies|junior|gummy bears", re.I)


def vit_d_rows(rows):
    for r in rows or []:
        name = (r.get("name") or "") + " " + (r.get("ingredientGroup") or "")
        if re.search(r"vitamin d|cholecalciferol|ergocalciferol", name, re.I):
            yield r
        yield from vit_d_rows(r.get("nestedRows"))


records, qc_log = [], []
for f in sorted(os.listdir(RAW)):
    lab = json.load(open(os.path.join(RAW, f), encoding="utf-8"))
    lid = lab.get("id")
    rows = list(vit_d_rows(lab.get("ingredientRows")))
    if not rows:
        qc_log.append((lid, "no vitamin D row found in Supplement Facts; excluded"))
        continue
    row = rows[0]
    qs = [q for q in (row.get("quantity") or []) if q.get("servingSizeOrder", 1) == 1] or (row.get("quantity") or [])
    iu = mcg = None
    pct_dv = None
    for q in qs:
        u = (q.get("unit") or "").lower().replace("µ", "mc").replace("{", "").replace("}", "")
        val = q.get("quantity")
        if val in (None, 0):
            continue
        if u.startswith("iu") or u == "i.u.":
            iu = float(val)
        elif u in ("mcg", "ug", "microgram(s)", "mcg rae", "micrograms"):
            mcg = float(val)
        for g in q.get("dailyValueTargetGroup") or []:
            if g.get("percent") is not None and pct_dv is None:
                pct_dv = float(g["percent"])
    if iu is None and mcg is None:
        qc_log.append((lid, "vitamin D amount missing or in an unrecognised unit; excluded"))
        continue
    per_serving_mcg = mcg if mcg is not None else iu / IU_PER_MCG
    ss = (lab.get("servingSizes") or [{}])[0]
    max_daily = ss.get("maxDailyServings") or None
    forms = " ".join(fm.get("name", "") for fm in (row.get("forms") or []))
    form_text = (row.get("name", "") + " " + forms).lower()
    form = "D3" if re.search(r"d3|cholecalciferol", form_text) else ("D2" if re.search(r"d2|ergocalciferol", form_text) else "Not stated")
    statements = " ".join((s.get("notes") or "") for s in (lab.get("statements") or []))
    directions = " ".join((s.get("notes") or "") for s in (lab.get("statements") or [])
                          if "direction" in (s.get("type") or "").lower() or "suggested" in (s.get("type") or "").lower())
    name = lab.get("fullName") or ""
    # Weekly DOSING language only (not "2 weeks prior to surgery" or "52 weeks ending")
    WEEK = re.compile(r"\b(once|one|1)\s+(a|per|each|every)\s+week\b|\bweekly\b|\bper week\b|\bevery week\b|"
                      r"\bevery (7|seven) days\b|\b(capsule|softgel|tablet|drop|spray|gummy)s?\s+(a|per|each)\s+week\b", re.I)
    serving_notes = (ss.get("notes") or "")
    weekly = bool(WEEK.search(directions) or WEEK.search(serving_notes))
    # Conflict: directions say "daily" but another part of the label limits it to weekly
    conflict = bool(re.search(r"\bdaily\b|every day|per day|a day", directions, re.I)) and \
        bool(WEEK.search(statements.replace(directions, "")) or WEEK.search(serving_notes))
    # A children's product is one named for children, or labelled only for children (not "Adults and children").
    groups = " ".join(str(g.get("dailyValueTargetGroupName") if isinstance(g, dict) else g)
                      for g in (lab.get("userGroups") or []))
    child_only_group = bool(re.search(r"child|infant", groups, re.I)) and not re.search(r"adult", groups, re.I)
    is_child = bool(CHILD.search(name)) or child_only_group

    rec = dict(
        dsld_id=lid, product=name, brand=lab.get("brandName"), entry_date=lab.get("entryDate"),
        form=form, iu_listed=iu, mcg_listed=mcg, per_serving_mcg=round(per_serving_mcg, 2),
        max_daily_servings=max_daily,
        directions_weekly=weekly,
        conflicting_directions=conflict,
        max_daily_mcg=(round(per_serving_mcg * max_daily / (7 if weekly else 1), 2) if max_daily else None),
        pct_dv_listed=pct_dv, child_product=is_child,
        third_party_claim=bool(THIRD_PARTY.search(statements)),
        has_directions=bool(directions.strip()),
        dsld_url=f"https://dsld.od.nih.gov/label/{lid}",
    )
    # ---- quality-control checks ----
    rec["chk_mcg_listed"] = mcg is not None
    rec["chk_units_agree"] = None if (iu is None or mcg is None) else abs(iu - mcg * IU_PER_MCG) <= 0.02 * iu
    exp_dv = per_serving_mcg / DV_MCG * 100
    rec["chk_pct_dv_matches"] = None if pct_dv is None else abs(pct_dv - exp_dv) <= max(2, 0.1 * exp_dv)
    rec["chk_pct_dv_old_basis"] = None if pct_dv is None else abs(pct_dv - per_serving_mcg / 10 * 100) <= max(2, 0.1 * per_serving_mcg * 10)
    rec["chk_within_ul"] = None if rec["max_daily_mcg"] is None or is_child else rec["max_daily_mcg"] <= UL_MCG
    rec["chk_daily_servings_stated"] = max_daily is not None
    records.append(rec)

df = pd.DataFrame(records)
# one row per distinct product version: drop exact duplicates of brand + name + dose
df = df.sort_values("entry_date", ascending=False).drop_duplicates(["brand", "product", "per_serving_mcg"])

# ---- scoring rubric (0-100), documented in README ----
def score(r):
    s = 0.0
    # Label accuracy (30): units agree (15) + %DV correct (15); unknown = half credit
    s += 15 if r.chk_units_agree is True else (7.5 if r.chk_units_agree is None else 0)
    s += 15 if r.chk_pct_dv_matches is True else (7.5 if r.chk_pct_dv_matches is None else 0)
    # Dose safety at the maximum directed amount (30)
    s += 30 if r.chk_within_ul is True else (15 if r.chk_within_ul is None else 0)
    # Transparency (20): mcg on label (10) + daily servings stated (10)
    s += 10 if r.chk_mcg_listed else 0
    s += 10 if r.chk_daily_servings_stated else 0
    # Quality signal (20): third-party testing claimed on the label
    s += 20 if r.third_party_claim else 0
    return round(s)

df["score"] = df.apply(score, axis=1)
df.to_csv(os.path.join(OUT, "vitamin_d_labels_scored.csv"), index=False)
pd.DataFrame(qc_log, columns=["dsld_id", "issue"]).to_csv(os.path.join(OUT, "qc_exclusions.csv"), index=False)

adult = df[~df.child_product]
res = dict(
    labels_fetched=len(os.listdir(RAW)), products=len(df), excluded=len(qc_log),
    adult_products=len(adult), child_products=int(df.child_product.sum()),
    pct_d3=round((df.form == "D3").mean() * 100, 1),
    pct_mcg_listed=round(df.chk_mcg_listed.mean() * 100, 1),
    iu_only=int((~df.chk_mcg_listed).sum()),
    both_units=int(df.chk_units_agree.notna().sum()),
    units_disagree=int((df.chk_units_agree == False).sum()),
    dv_listed=int(df.chk_pct_dv_matches.notna().sum()),
    dv_mismatch=int((df.chk_pct_dv_matches == False).sum()),
    dv_mismatch_old_basis=int(((df.chk_pct_dv_matches == False) & (df.chk_pct_dv_old_basis == True)).sum()),
    adult_with_daily=int(adult.chk_within_ul.notna().sum()),
    adult_above_ul=int((adult.chk_within_ul == False).sum()),
    no_daily_servings=int((~df.chk_daily_servings_stated).sum()),
    weekly_products=int(df.directions_weekly.sum()),
    conflicting_directions=int(df.conflicting_directions.sum()),
    adult_5000iu=int((adult.per_serving_mcg == 125).sum()),
    third_party=int(df.third_party_claim.sum()),
    dose_bands=adult.max_daily_mcg.dropna().pipe(
        lambda s: pd.cut(s, [0, 25, 50, 100, 250, 1e9], labels=["<=25 mcg", "25-50", "50-100", "100-250", ">250"]).value_counts().sort_index().to_dict()),
    score_median=float(df.score.median()),
    score_bands=pd.cut(df.score, [-1, 49, 69, 100], labels=["<50", "50-69", "70+"]).value_counts().sort_index().to_dict(),
)
json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=2, default=str)
print(json.dumps(res, indent=1, default=str))
