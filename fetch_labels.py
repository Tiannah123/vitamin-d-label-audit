"""
Collect vitamin D supplement labels from the NIH Office of Dietary Supplements' Dietary Supplement
Label Database (DSLD), a public, primary source of label data: https://dsld.od.nih.gov/

Scope: products whose name is a vitamin D product (not a multivitamin), still on the market, with a
label entered from 2019 onwards. Raw JSON is cached in ./data/raw so the analysis is reproducible.
"""
import json
import os
import time
import urllib.parse
import urllib.request

BASE = "https://api.ods.od.nih.gov/dsld/v9"
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
os.makedirs(RAW, exist_ok=True)


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "label-audit/1.0"}),
                                        timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(2 * (i + 1))
    return None


# 1) search candidates
cands = {}
for q in ("vitamin d3", "vitamin d", "cholecalciferol", "vitamin d2"):
    for start in range(0, 1500, 100):
        res = get(f"{BASE}/search-filter?q={urllib.parse.quote(q)}&status=1&size=100&from={start}")
        hits = (res or {}).get("hits", [])
        if not hits:
            break
        for h in hits:
            s = h["_source"]
            name = (s.get("fullName") or "").lower()
            n_ing = len(s.get("allIngredients") or [])
            if ("vitamin d" in name or "d3" in name or "cholecalciferol" in name) \
                    and not any(w in name for w in ("multi", "prenatal", "calcium", "magnesium", "omega", "fish oil",
                                                     "b complex", "zinc", "iron", "probiotic", "collagen", "elderberry")) \
                    and s.get("offMarket") == 0 and (s.get("entryDate") or "") >= "2019-01-01" and n_ing <= 8:
                cands[h["_id"]] = s.get("fullName")
        time.sleep(0.2)
print("candidates:", len(cands))

# 2) fetch full labels
ids = sorted(cands, key=int)
for i, lid in enumerate(ids):
    path = os.path.join(RAW, f"{lid}.json")
    if os.path.exists(path):
        continue
    lab = get(f"{BASE}/label/{lid}")
    if lab:
        json.dump(lab, open(path, "w", encoding="utf-8"))
    time.sleep(0.15)
    if i % 50 == 0:
        print(i, "/", len(ids))
print("labels cached:", len(os.listdir(RAW)))
