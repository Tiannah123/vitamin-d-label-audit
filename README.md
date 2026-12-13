# Vitamin D supplement label audit: a data research and QA method

A worked example of how I'd collect, check and score health-product data, built for Forbes Advisor's
Data Research Analyst, Health role.

**Read the report:** https://tiannah123.github.io/vitamin-d-label-audit/ (one page, charts included). Also in `report.html`.

> **Data:** real labels from the NIH Office of Dietary Supplements'
> [Dietary Supplement Label Database (DSLD)](https://dsld.od.nih.gov/): 604 distinct on-market vitamin D products
> (labels entered 2019 or later, multivitamins and combination products excluded). Reference values from the NIH vitamin D
> fact sheet: Daily Value 20 mcg (800 IU), adult upper limit (UL) 100 mcg (4,000 IU), 1 mcg = 40 IU.
> This is a label and data-quality audit, not medical advice.

## What the checks found
- **257 of 559 adult products (46%)** reach more than 100 mcg (4,000 IU) a day at the label's maximum directions, mostly
  5,000 IU softgels (206 products).
- **107 labels show a %DV that doesn't match the amount**; 82 of them match the old 400 IU Daily Value.
- **82 labels list vitamin D in IU only**, not mcg.
- **3 labels give conflicting dose directions**: "daily" in the directions, "once a week" elsewhere on the label.
- **Only 39 products (6%) claim third-party testing** on the label.

## Method
1. `fetch_labels.py`: search the NIH DSLD API for on-market vitamin D products and cache each full label as JSON.
2. `analyze.py`: find the vitamin D row in the Supplement Facts panel, standardise IU and mcg, compute the maximum daily
   dose from servings and directions (weekly products converted to a daily equivalent), then run the checks:
   units agree, %DV matches the amount, dose vs adult UL, daily servings stated, conflicting directions, third-party claims.
3. Score each product with a documented rubric (label accuracy 30, dose 30, transparency 20, quality signal 20).
4. `build_report.py`: charts and the one-page report.

Every exclusion is logged in `output/qc_exclusions.csv`, and every product row in `output/vitamin_d_labels_scored.csv`
links back to its NIH record.

## Run it
```
pip install pandas matplotlib
python fetch_labels.py
python analyze.py
python build_report.py
```

## About me
Jesutofunmi Ajobo, Data Analyst · BSc Biochemistry and Molecular Biology · nearly 3 years working with clinical,
pharmacy and patient data at a multi-clinic healthcare provider · linkedin.com/in/jesutofunmi-ajobo
