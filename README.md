# Fleet Risk Factor Analysis — Az National Trucking (ANT)

Big-data pipeline and analytics project that finds high-risk truck drivers from fleet telematics, using **Hadoop (HDFS, Hive, Pig, Impala)**, **Power BI**, and **Python**.

> Group project for **BUAN 6346 — Big Data**, The University of Texas at Dallas (Group 5).
> The data is a synthetic course dataset (25 drivers, 20 trucks, 8,000 GPS readings, Jan 2009 – Jun 2013).

![Pipeline](images/pipeline.png)

## Business problem

Large-truck crashes cause serious injuries and costs. ANT's trucks record GPS events (overspeeding, lane departure, unsafe following/tail distance) and monthly mileage. Managers needed a way to:

1. **Identify high-risk drivers early** — score each driver on unsafe events per million miles and flag anyone at or above ANT's alert threshold of **7.0**.
2. **Find recurring safety issues** — which behaviors happen most and where they cluster.
3. **Prioritize interventions** — an interactive dashboard for coaching and safety reviews.
4. **Anticipate risk** — predict which drivers are likely to cross the threshold.

**Risk factor = abnormal events ÷ total miles × 1,000,000**

## Pipeline

| Step | Tool | What happens | File |
|---|---|---|---|
| 1 | SCP → HDFS | Copy the 5 CSVs onto the Cloudera VM | — |
| 2 | Hive (HiveQL) | Create and load tables; build `avg_mileage` and `driver_mileage` | [`pipeline/hadoop/ant_risk_factor.sql`](pipeline/hadoop/ant_risk_factor.sql) |
| 3 | Apache Pig (HCatalog) | Count abnormal events per driver, join to miles, compute `riskfactor` | [`pipeline/hadoop/risk_factor.pig`](pipeline/hadoop/risk_factor.pig) |
| 4 | Impala | `INVALIDATE METADATA`, query Hive tables for Power BI | — |
| 5 | Power BI | Data model + dashboard | [`powerbi/`](powerbi/) |
| 6 | Python | Statistical models and predictive model | [`analysis/ANT_Advanced_Analytics.ipynb`](analysis/ANT_Advanced_Analytics.ipynb) |

Hive tables and the Pig output on the Cloudera VM:

| Hive `SHOW TABLES` / `SELECT` | Pig output |
|---|---|
| ![Hive](images/hive_select_riskfactor.png) | ![Pig](images/pig_riskfactor_output.png) |

### Run it without Hadoop

[`pipeline/local/pipeline_duckdb.py`](pipeline/local/pipeline_duckdb.py) reproduces the Hive + Pig steps in DuckDB and gives the same `riskfactor` table:

```bash
pip install -r requirements.txt
python pipeline/local/pipeline_duckdb.py      # writes data/processed/*.csv
cd analysis && jupyter notebook ANT_Advanced_Analytics.ipynb
```

## Data model

`drivers` and `trucks` are lookup (dimension) tables; `geolocation` and `truck_mileage` are fact tables; `riskfactor`, `driver_mileage` (per driver) and `avg_mileage` (per truck) are derived tables.

![ERD](images/erd.png)

## Business questions and findings

| # | Question | Finding |
|---|---|---|
| Q1 | Which locations are tied to high-risk events? | 63 of 91 abnormal events were in California. Stockton (8), Holtville (7), Reno, Hollister and Occidental (6 each) account for about a third. |
| Q2 | At what speeds do risky events happen? | Most happen at everyday highway speeds (peak 50–59 mph). Every reading above 65 mph was abnormal. |
| Q3 | Which driver characteristics are linked with high risk? | Power BI Key Influencers pointed to fuel use and average speed; the Python model found contractor status, idling and years licensed predict best. |
| Q4 | Do drivers who drive more take on more risk? | No — all drivers logged 520k–555k miles; miles vs. risk correlation ≈ −0.09. *How* they drive matters more than *how much*. |
| Q5 | Does employment type affect risk? | 1099 contractors average a risk factor of 21.4 vs. 5.5 for W2 employees (only 2 contractors, so treat with care). |

**7 of 25 drivers are above the 7.0 threshold.** A97 (31.4) and A73 (24.6) are the top coaching priorities.

| Location | Employment type |
|---|---|
| ![Q1](images/q1_locations.png) | ![Q5](images/q5_employment.png) |

## Advanced analytics (Python)

Notebook: [`analysis/ANT_Advanced_Analytics.ipynb`](analysis/ANT_Advanced_Analytics.ipynb)

- **Speed-to-risk curve** (logistic + isotonic regression): the chance a reading is abnormal stays at 1–2% up to 65 mph, then jumps — all 38 readings above 65 mph were abnormal.
- **City funnel plot** (binomial limits, false-discovery-rate correction): Reno (6/211 = 2.8%) is the only city above the 95% line, but no city is significant after correction — the hotspots are mostly about traffic volume.
- **Poisson rate model** with miles as exposure: contractors have **3.9×** the risky-event rate, still **2.7×** after holding experience, idling and truck age equal (p ≈ 0.03, 95% range 1.1×–6.8×). Each extra point of idling raises the rate ~1.7×.
- **Logistic regression to flag high-risk drivers**: Lasso ranked 12 candidate variables and narrowing down kept 3 (contractor, % idling, years licensed). On unseen drivers (cross-validation) it caught 4 of 7 high-risk drivers with 3 false alarms — **balanced accuracy 0.70, ROC AUC 0.79** (guessing = 0.50).

| Speed | Cities |
|---|---|
| ![Speed](images/speed_risk_curve.png) | ![Funnel](images/city_risk_funnel.png) |

![Model](images/logistic_regression_results.png)

## Recommendations

- Coach and review routes in the five cities with the most events, and track the effect.
- Give contractors the same onboarding and coaching as employees and monitor their first 90 days.
- Reward drivers with excellent records; test better driver–truck–route matching.
- Collect more data before acting on small-sample results (2 contractors, 25 drivers).

## Repository layout

```
data/raw/          5 source CSVs
data/processed/    tables produced by the pipeline (incl. riskfactor)
pipeline/hadoop/   Hive SQL and Pig script run on the Cloudera VM
pipeline/local/    DuckDB replica of the pipeline
analysis/          Python notebook (statistics + predictive model)
powerbi/           Power BI file, data workbook, DAX measures
presentation/      Final class presentation
images/            Charts and screenshots used in this README
```

## Team

Group 5 — Allan Flores, Kai Jiang, Gabe Lasut, Jake Lee, Sophy Li, Brooke Nail.
Advanced analytics notebook and local pipeline: Gabe Lasut.

## Tools

Cloudera CDH5 (HDFS, Hive, Pig, Impala) · Power BI · Python (pandas, statsmodels, scikit-learn, matplotlib) · DuckDB
