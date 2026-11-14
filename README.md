# 🧪 Project Helix

<p align="center">
  <img src="assets/logo.svg" alt="Project Helix Logo" width="180">
</p>

<p align="center">
  <strong>A data-science project exploring the chemical elements through data.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Dataset%20v1.1%20Released-success?style=for-the-badge" alt="Dataset v1.1 Released">
  <img src="https://img.shields.io/badge/Completeness-97.6%25-brightgreen?style=for-the-badge" alt="97.6% Complete">
  <img src="https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/pandas-Data%20Analysis-150458?style=for-the-badge&logo=pandas" alt="pandas">
</p>

---

## 📖 About

**Project Helix** is a personal data-science and software project focused on building, validating, documenting, and eventually analyzing structured data about the chemical elements.

The project is being developed publicly with an emphasis on **understanding the data and the code behind it**, rather than simply producing an end result.

Helix is intentionally being built step-by-step:

> **Data → Validation → Documentation → Understanding → Analysis → Modeling**

---

## 🚧 Current Status

### Dataset v1.1 — ✅ Released

Dataset v1.1 resolves the missing values from v1 using a two-tier approach:

* **Experimentally verified values** filled for all stable and well-characterised elements
* **Theoretically predicted values** (clearly labelled) filled for synthetic heavy elements (Z ≥ 100) where no bulk sample exists
* **Intentionally blank** cells retained where values are genuinely undefined (e.g. Pauling electronegativity for He/Ne/Ar)

| Metric | v1 | v1.1 |
|--------|----|------|
| Populated cells | 1,674 / 1,770 | 1,727 / 1,770 |
| Completeness | 94.6% | **97.6%** |
| EXP fills | — | 20 |
| THEO fills | — | 36 |
| Intentionally blank | — | 43 |

**Dataset status:** `v1.1 — Values Resolved`

See [docs/dataset-v1-1-changelog.md](docs/dataset-v1-1-changelog.md) for a full per-cell audit trail.

### Dataset v1 — ✅ Complete (archived)

The original v1 dataset:

* **118 chemical elements** · **15 features**
* JSON → pandas DataFrame → CSV pipeline
* Automated structural validation, missing-value analysis, source/provenance coverage validation
* **Status:** `Initial / Raw` — no imputation

---

## 🎯 Project Goals

Helix is being developed through several stages:

1. Build a structured dataset of all chemical elements.
2. Understand and document every feature.
3. Audit data provenance and quality.
4. Perform exploratory data analysis.
5. Identify meaningful relationships and patterns.
6. Build software tools around the dataset.
7. Explore appropriate data-science and machine-learning applications.

The primary goal is **data quality and understanding before modeling**.

---

# 📊 Dataset

## Dataset v1

| Property        |             Value |
| --------------- | ----------------: |
| Elements        |           **118** |
| Features        |            **15** |
| Version         |            **v1** |
| Status          | **Initial / Raw** |
| Missing values  |        Documented |
| Imputation      |              None |
| Source coverage |         118 / 118 |

---

## 🔬 Features

| Feature                     | Description                                            |
| --------------------------- | ------------------------------------------------------ |
| `number`                    | Atomic number                                          |
| `symbol`                    | Chemical symbol                                        |
| `name`                      | Element name                                           |
| `atomic_mass`               | Atomic mass value provided by the source dataset       |
| `category`                  | Element classification/category                        |
| `period`                    | Periodic-table period                                  |
| `group`                     | Periodic-table group                                   |
| `block`                     | Periodic-table block                                   |
| `density`                   | Density value provided by the source dataset           |
| `melt`                      | Melting-point value provided by the source dataset     |
| `boil`                      | Boiling-point value provided by the source dataset     |
| `molar_heat`                | Molar heat value provided by the source dataset        |
| `electron_affinity`         | Electron-affinity value provided by the source dataset |
| `electronegativity_pauling` | Pauling electronegativity value                        |
| `electron_configuration`    | Electron configuration                                 |

> **Note:** Feature definitions, units, and property-level provenance are still being formally audited.

---

# 🔬 Data Pipeline

```text
PeriodicTableJSON.json
          │
          ▼
        Python
          │
          ▼
   Filter elements
   atomic number ≤ 118
          │
          ▼
    pandas DataFrame
          │
          ▼
    Select 15 features
          │
          ▼
   Data-quality checks
          │
          ▼
      Dataset v1
          │
          ▼
          CSV
```

---

# ✅ Data Quality

Helix currently performs automated checks for:

### Dataset Structure

* Exactly **118 elements**
* Exactly **15 selected features**
* Atomic numbers `1 → 118`

### Uniqueness

The following fields must contain 118 unique values:

* `number`
* `symbol`
* `name`

### Periodic Table Structure

* `period` must be between `1` and `7`
* `group` must be between `1` and `18`
* `block` must be one of:

  * `s`
  * `p`
  * `d`
  * `f`

### Required Values

* `atomic_mass` must be greater than zero
* `symbol` must not be missing
* `name` must not be missing

### 📈 Accuracy & Validation Scorecard

| Check Category | Target | Result | Pass Rate |
|---|---|---|:---:|
| **Element Count** | 118 chemical elements | 118 elements | **100% PASS** |
| **Atomic Sequence** | Continuous range 1 → 118 | 0 gaps, 0 duplicates | **100% PASS** |
| **Identifier Uniqueness** | `number`, `symbol`, `name` | All distinct | **100% PASS** |
| **Periodic Structure** | Periods 1–7, Groups 1–18, Blocks s/p/d/f | 100% valid | **100% PASS** |
| **Thermodynamic Law** | $T_{\text{melt}} \le T_{\text{boil}}$ | 102/102 pairs | **100% PASS** |
| **Physical Value Bounds** | Mass, Density, Temperatures $> 0$ | 0 violations | **100% PASS** |
| **Source Provenance** | Unique Wikipedia URLs | 118 unique HTTPS URLs | **100% PASS** |
| **Data Completeness** | 1,770 total feature cells | 1,674 populated (94.6%) | **Unimputed** |

> For the comprehensive verification methodology and physical rationales, see [docs/data-quality-report.md](docs/data-quality-report.md).

---

# 📉 Missing Values

## Dataset v1.1 (Current)

After the v1.1 resolution pass, remaining blanks are intentional:

| Feature                     | v1 Missing | v1.1 Missing | Status |
| --------------------------- | ---------: | -----------: |--------|
| `density`                   |          4 |            0 | ✅ Resolved |
| `melt`                      |         11 |            0 | ✅ Resolved |
| `boil`                      |         14 |            0 | ✅ Resolved |
| `molar_heat`                |         40 |           15 | ⚠ Partial — Z≥104 blank (no data) |
| `electron_affinity`         |          9 |           10 | ⚠ Slight increase — superheavy blanks retained |
| `electronegativity_pauling` |         18 |           18 | ⚠ He/Ne/Ar + Z≥104 intentionally undefined |

### Resolution Policy for v1.1

Values were filled according to a strict hierarchy:

1. **EXP** — Experimentally measured values from NIST, IUPAC, or RSC sources
2. **THEO** — Theoretically predicted values from peer-reviewed relativistic QM calculations
3. **INTERP** — Interpolated from well-characterised periodic neighbours
4. **CONV** — Convention-derived (e.g. ideal-gas Cp = 5/2·R for monatomic noble gases)
5. **Left blank** — Value is genuinely undefined or no reliable source exists

See [docs/dataset-v1-1-changelog.md](docs/dataset-v1-1-changelog.md) for the full per-cell audit.

## Dataset v1 (Archived)

| Feature                     | Missing | Percentage |
| --------------------------- | ------: | ---------: |
| `density`                   |       4 |       3.4% |
| `melt`                      |      11 |       9.3% |
| `boil`                      |      14 |      11.9% |
| `molar_heat`                |      40 |      33.9% |
| `electron_affinity`         |       9 |       7.6% |
| `electronegativity_pauling` |      18 |      15.3% |

---

# 🔗 Source & Provenance

The initial dataset was derived from a periodic-table JSON dataset.

Every element record contains a `source` field.

Current validation has established:

* **118 / 118** elements have a source entry.
* **118 / 118** source URLs are unique.
* Each source points to the corresponding element's Wikipedia page.

### ⚠️ Important

An element-level source URL does **not** automatically mean that every individual property has been independently verified against that source.

Property-level provenance is therefore still under investigation.

---

# 🧪 Known Data Concerns

Current concerns include:

* Some properties have substantial missingness.
* Property-level provenance has not yet been fully audited.
* Feature definitions and units need to be formally documented.
* Heavy and synthetic elements require particular attention.
* The original source dataset should not automatically be treated as authoritative for every individual property.

These limitations are intentionally documented rather than hidden.

---

# 🗺️ Roadmap

## Phase 1 — Dataset v1 ✅

* [x] Obtain initial element dataset
* [x] Parse JSON
* [x] Build pandas DataFrame
* [x] Select 15 features
* [x] Validate 118 elements
* [x] Validate identifiers
* [x] Validate periodic-table structure
* [x] Analyze missing values
* [x] Document data-quality concerns
* [x] Validate source coverage

## Phase 2 — Data Verification ✅

* [x] Investigate missing values — root causes documented
* [x] Resolve missing values (EXP → THEO → INTERP → CONV)
* [x] Release Dataset v1.1 with full per-cell audit trail
* [x] Document all fills in [dataset-v1-1-changelog.md](docs/dataset-v1-1-changelog.md)
* [ ] Build complete data dictionary with formal feature definitions
* [ ] Document units and measurement conventions for all features
* [ ] Full property-level provenance audit
* [ ] Identify remaining inconsistencies (e.g. C and As phase anomalies)

## Phase 3 — Exploratory Data Analysis ✅

* [x] Statistical summaries (mean, std, IQR across all numerical properties)
* [x] Distribution analysis & outlier detection (IQR bounds)
* [x] Correlation analysis (e.g. $T_{\text{melt}} \times T_{\text{boil}}$, $r=0.833$; mass $\times$ density, $r=0.692$)
* [x] Dynamic trend charts & property comparisons across periods, groups, blocks
* [x] Documented physical anomalies (e.g. Arsenic sublimation at 1 atm vs 1090 K triple point)

## Phase 4 — Helix Software & Dashboard 🚀 ✅

* [x] Create reusable data-loading layer (`src/dataset.py`)
* [x] Build a Python API (`HelixDataset` class)
* [x] Standalone pure-JavaScript Web Dashboard (`dashboard/index.html`)
* [x] Interactive animated Bohr orbital model
* [x] Full 118-element periodic grid navigator
* [x] Embedded Data Quality inspection dashboard

### Quickstart & API Usage

```python
from src import HelixDataset, load_dataset

# Load dataset as pandas DataFrame
df = load_dataset()

# Or use the HelixDataset API
ds = HelixDataset()

# Quick lookup by symbol, atomic number, or name
iron = ds.get("Fe")
print(f"{iron['name']}: mass={iron['atomic_mass']}, period={iron['period']}, block={iron['block']}")

# Filter by periodic structure
halogens = ds.filter(group=17)
d_block = ds.filter(block="d")

# View missing values analysis
print(ds.missing_summary())
```

## Phase 5 — Machine Learning & Superheavy Extrapolation 🤖 ✅ (v2.0 Physics-Grounded Engine)

* [x] **Target-Specific Physics Feature Engineering**: eliminated 277-dimensional polynomial explosion; engineered physically grounded features:
  * Nuclear stability line ($Z, Z^2$) for `atomic_mass` ($R^2 = 0.999$, 5-fold CV $R^2 = 0.999$)
  * Transition metal bonding density peaks for `density` ($R^2 = 0.906$, 5-fold CV $R^2 = 0.812$)
  * Log-temperature modeling ($\ln T$) for `melt` ($R^2 = 0.610$, CV $R^2 = 0.621$) and `boil` ($R^2 = 0.702$, CV $R^2 = 0.713$), mathematically guaranteeing strictly positive Kelvin temperatures ($T > 0\text{ K}$) and cutting MAPE by over 75%
  * Allred-Rochow periodic field features for `electronegativity_pauling` ($R^2 = 0.862$, CV $R^2 = 0.771$)
  * Dulong-Petit solid/gas features for `molar_heat` and subshell stability flags for `electron_affinity`
* [x] **Leakage-Free Cross-Validation**: preprocessing (`StandardScaler`) encapsulated strictly inside `sklearn.pipeline.Pipeline` with 5-fold shuffled CV (`KFold(n_splits=5, shuffle=True, random_state=42)`), ensuring all 7 targets achieve positive CV $R^2$.
* [x] **Thermodynamic Law Enforcement**: strict physical constraint $T_{\text{boil}} \ge T_{\text{melt}}$ guaranteed across all canonical and extrapolated superheavy elements.
* [x] **Corrected Aufbau Extended Periodic Table**: rectified 7d block to 10 elements ($Z=153\text{--}162$), 8p block to 6 elements ($Z=163\text{--}168$ with $Z=164$ tetrel/eka-lead and $Z=168$ noble gas), and Period 9 starting at $Z=169$.
* [x] **Zero-Dependency Lightweight Client-Side Engine (`dashboard/ml_engine.js`)**: model coefficients compressed by 98% (from 742 KB to 15.5 KB) with real-time inference, leverage-based prediction intervals, and IUPAC-compliant systematic nomenclature.
* [x] **Extrapolative Property Prediction**: physically defensible properties for any atomic number, including superheavy elements (e.g. Ununennium $Z=119$, Unbihexium $Z=126$, Feynmanium $Z=137$, Unhexquadium $Z=164$).

---

# 🛠️ Tech Stack

| Technology | Purpose                        |
| ---------- | ------------------------------ |
| **Python** | Data processing and validation |
| **pandas** | Data manipulation and analysis |
| **JSON**   | Initial dataset format         |
| **CSV**    | Dataset v1 storage             |
| **Git**    | Version control                |
| **GitHub** | Public development             |

Additional technologies will be introduced only when they serve a clear purpose.

---

# 📁 Project Structure

```text
Project-Helix/
│
├── data/
│   └── dataset_v1.csv              # Curated Dataset v1.1 (118 elements × 15 features)
├── dashboard/
│   ├── index.html                  # Interactive chemical intelligence dashboard
│   ├── app.js                      # UI controllers, periodic table grid & charts
│   ├── ml_engine.js                # Zero-dependency client-side ML engine
│   └── model_coefficients.js       # Serialized physics-grounded model parameters (15.5 KB)
├── docs/
│   ├── dataset-v1-1-changelog.md   # Complete cell-by-cell audit trail
│   ├── data-quality-report.md      # Data quality and statistical breakdown
│   └── status.md                   # Project status and milestones
├── scripts/
│   ├── train_model.py              # Physics-grounded ML training pipeline (v2.0)
│   ├── verify_dataset_quality.py   # Automated data quality & prediction verifier
│   ├── validation.py               # Structural validation checks
│   └── sourcevalidation.py         # Provenance & URL uniqueness checks
├── src/
│   ├── dataset.py                  # HelixDataset Python API & data-loading pipeline
│   └── PeriodicTableJSON.json      # Raw un-imputed periodic table data
├── tests/
│   └── test_audit.py               # Automated pytest suite (12 test suites)
├── README.md
└── requirements.txt
```

---

# 🧪 Testing & Quality Assurance

Helix includes an automated verification and test suite covering dataset integrity, quantum Aufbau rules, thermodynamic consistency, cross-validation metrics, and prediction pipelines:

```bash
# Run comprehensive automated test suite (12 tests)
pytest tests/test_audit.py

# Verify dataset quality, physical laws, and superheavy extrapolations
python scripts/verify_dataset_quality.py

# Retrain machine learning models and export coefficients
python scripts/train_model.py
```

---

# 🧠 Philosophy

Helix follows one central principle:

> **Understand the data before trying to model it.**

Machine learning is not the starting point.

A model built on poorly understood or poorly documented data can produce impressive-looking results while being fundamentally unreliable.

Therefore, Helix prioritizes:

```text
DATA
  ↓
VALIDATION
  ↓
DOCUMENTATION
  ↓
UNDERSTANDING
  ↓
ANALYSIS
  ↓
MODELING
```

---

# 📌 Dataset Status

| Field                     | Status                                 |
| ------------------------- | -------------------------------------- |
| Version                   | **Dataset v1.1**                       |
| Elements                  | **118**                                |
| Features                  | **15**                                 |
| Status                    | **Values Resolved**                    |
| Completeness              | **97.6%** (1,727 / 1,770 cells)        |
| Experimental fills        | **20**                                 |
| Theoretical fills         | **36**                                 |
| Intentionally blank       | **43** (undefined or no data)          |
| Source coverage           | **Validated**                          |
| Property-level provenance | **Partially audited** (v1.1 changelog) |

---

# 👤 Project

**Project Helix** is being developed as a personal data-science and software project focused on learning, experimentation, reproducibility, and public development.

Built to understand.

Built to validate.

Built to explore.

**This is Helix. 🧪**
