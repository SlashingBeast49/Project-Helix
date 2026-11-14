"""
Project Helix — Machine Learning Model Training & Extrapolative Intelligence Pipeline

Trains physics-grounded, cross-validated regression models on the periodic table dataset
to predict element properties for known elements and extrapolate to hypothetical
superheavy elements beyond Z=118.

Key Design & Methodological Principles:
  - Physics-Informed Feature Engineering: Targeted features capturing nuclear mass
    scaling, atomic radius, valence shell structure, and group harmonics.
  - No Overfitting: Replaces the previous overparameterized 277-feature polynomial
    expansion with low-dimensional, domain-specific feature spaces.
  - Zero Data Leakage: Feature scaling is fit strictly inside cross-validation folds.
  - Rigorous Shuffled K-Fold CV: Eliminates atomic sequence drift bias.
  - Thermodynamic & Physical Consistency: Log-temperature modeling guarantees T > 0 K;
    thermodynamic ordering enforces T_boil >= T_melt.
  - Calibrated Residual Uncertainty: Residual standard errors (sigma_res) for
    statistical confidence intervals rather than arbitrary percentages.
  - Fast Client-Side Inference: Exports linear/log models directly to JavaScript.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# Project root setup
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

CSV_PATH = PROJECT_ROOT / "data" / "dataset_v1.csv"
OUTPUT_PATH = PROJECT_ROOT / "dashboard" / "model_coefficients.js"

# ═══════════════════════════════════════════════════════════════════════════════
# EXTENDED PERIODIC TABLE PLACEMENT (AUFBAU PRINCIPLE)
# ═══════════════════════════════════════════════════════════════════════════════

def get_extended_placement(z: int) -> Tuple[int, int, str]:
    """
    Return (period, group, block) for any atomic number z >= 1.
    Strictly follows quantum mechanics and the Aufbau orbital filling sequence:
      - Period 1-7: Standard IUPAC periodic table (Z = 1 to 118)
      - Period 8:
          8s (119-120): 2 elements, Groups 1-2, s-block
          5g (121-138): 18 elements, Group 3, g-block (superactinides)
          6f (139-152): 14 elements, Group 3, f-block (superactinides)
          7d (153-162): 10 elements, Groups 3-12, d-block (transition metals)
          8p (163-168): 6 elements, Groups 13-18, p-block (Z=164 is tetrel, Z=168 is noble gas)
      - Period 9:
          9s (169-170): 2 elements, Groups 1-2, s-block
    """
    if z <= 0:
        return (1, 1, "s")

    # Known elements: 1-118
    # Period 8 begins at 119
    if z <= 120:
        return (8, z - 118, "s")
    elif z <= 138:
        return (8, 3, "g")
    elif z <= 152:
        return (8, 3, "f")
    elif z <= 162:
        d_pos = z - 152
        return (8, d_pos + 2, "d")
    elif z <= 168:
        p_pos = z - 162
        return (8, p_pos + 12, "p")
    elif z <= 170:
        return (9, z - 168, "s")
    else:
        # Far extrapolation beyond Period 9s
        period = 9 + (z - 171) // 50
        group = ((z - 171) % 18) + 1
        block = "s" if group <= 2 else "p" if group >= 13 else "d"
        return (period, group, block)


def generate_electron_config(z: int) -> Tuple[str, List[int]]:
    """
    Generate the ground-state electron configuration and shell occupancy counts
    for any atomic number using the quantum Aufbau filling sequence:
    1s, 2s, 2p, 3s, 3p, 4s, 3d, 4p, 5s, 4d, 5p, 6s, 4f, 5d, 6p,
    7s, 5f, 6d, 7p, 8s, 5g, 6f, 7d, 8p, 9s, 6g, ...
    """
    orbitals = [
        (1, "s", 2), (2, "s", 2), (2, "p", 6), (3, "s", 2), (3, "p", 6),
        (4, "s", 2), (3, "d", 10), (4, "p", 6), (5, "s", 2), (4, "d", 10),
        (5, "p", 6), (6, "s", 2), (4, "f", 14), (5, "d", 10), (6, "p", 6),
        (7, "s", 2), (5, "f", 14), (6, "d", 10), (7, "p", 6),
        (8, "s", 2), (5, "g", 18), (6, "f", 14), (7, "d", 10), (8, "p", 6),
        (9, "s", 2), (6, "g", 18), (7, "f", 14), (8, "d", 10), (9, "p", 6),
    ]

    config: List[str] = []
    remaining = z
    shell_map: Dict[int, int] = {}

    for n, l, max_e in orbitals:
        if remaining <= 0:
            break
        e = min(remaining, max_e)
        config.append(f"{n}{l}{e}")
        shell_map[n] = shell_map.get(n, 0) + e
        remaining -= e

    # Residual for theoretical ultra-heavy elements
    next_n = max(shell_map.keys()) + 1 if shell_map else 10
    while remaining > 0:
        e = min(remaining, 2)
        config.append(f"{next_n}s{e}")
        shell_map[next_n] = e
        remaining -= e
        next_n += 1

    sorted_shells = [shell_map[n] for n in sorted(shell_map.keys())]
    return " ".join(config), sorted_shells


# ═══════════════════════════════════════════════════════════════════════════════
# DOMAIN-SPECIFIC FEATURE ENGINEERING
# ═══════════════════════════════════════════════════════════════════════════════

TARGETS = [
    "atomic_mass",
    "density",
    "melt",
    "boil",
    "molar_heat",
    "electron_affinity",
    "electronegativity_pauling",
]

LOG_TARGETS = {"melt", "boil"}

FEATURE_NAMES: Dict[str, List[str]] = {
    "atomic_mass": [
        "z",
        "z_sq_div_10k",
    ],
    "density": [
        "z_norm",
        "period_norm",
        "group_sin",
        "group_cos",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
        "mass_norm",
        "heavy_transition_peak",
    ],
    "melt": [
        "z_norm",
        "period_norm",
        "group_norm",
        "group_sin",
        "group_cos",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
        "is_gas",
        "z_log",
        "z_cbrt",
    ],
    "boil": [
        "z_norm",
        "period_norm",
        "group_norm",
        "group_sin",
        "group_cos",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
        "is_gas",
        "z_log",
        "z_cbrt",
    ],
    "electronegativity_pauling": [
        "group_norm",
        "period_norm",
        "group_sin",
        "group_cos",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
        "z_norm",
    ],
    "molar_heat": [
        "is_mono_gas",
        "is_diatomic_gas",
        "is_light_solid",
        "inv_sqrt_z",
        "period_norm",
        "group_norm",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
    ],
    "electron_affinity": [
        "group_norm",
        "period_norm",
        "group_sin",
        "group_cos",
        "is_g18",
        "is_g2",
        "is_g17",
        "is_g15",
        "is_s",
        "is_p",
        "is_d",
        "is_f",
        "z_norm",
    ],
}


def engineer_features_for_target(
    target: str,
    z: int,
    period: int,
    group: int,
    block: str,
    atomic_mass: Optional[float] = None,
) -> List[float]:
    """
    Extract physics-grounded features for a specific target property.
    Eliminates collinearity and overparameterization.
    """
    ga = 2.0 * math.pi * group / 18.0
    is_s = 1.0 if block == "s" else 0.0
    is_p = 1.0 if block == "p" else 0.0
    is_d = 1.0 if block == "d" else 0.0
    is_f = 1.0 if block == "f" else 0.0

    is_mono_gas = 1.0 if group == 18 else 0.0
    is_diatomic_gas = 1.0 if z in [1, 7, 8, 9, 17] else 0.0
    is_gas = 1.0 if (is_mono_gas or is_diatomic_gas) else 0.0

    z_norm = z / 118.0
    period_norm = period / 7.0
    group_norm = group / 18.0
    group_sin = math.sin(ga)
    group_cos = math.cos(ga)
    z_log = math.log(z) if z > 0 else 0.0
    z_cbrt = z ** (1.0 / 3.0)

    if target == "atomic_mass":
        return [float(z), float((z / 100.0) ** 2)]

    elif target == "density":
        # Estimate mass along nuclear stability line if not provided
        m = atomic_mass if atomic_mass is not None else (2.0 * z + 0.0042 * (z ** 2))
        return [
            z_norm,
            period_norm,
            group_sin,
            group_cos,
            is_s,
            is_p,
            is_d,
            is_f,
            m / 200.0,
            z_norm * (-group_cos),  # transition metal density peak
        ]

    elif target in ("melt", "boil"):
        return [
            z_norm,
            period_norm,
            group_norm,
            group_sin,
            group_cos,
            is_s,
            is_p,
            is_d,
            is_f,
            is_gas,
            z_log,
            z_cbrt,
        ]

    elif target == "electronegativity_pauling":
        return [
            group_norm,
            period_norm,
            group_sin,
            group_cos,
            is_s,
            is_p,
            is_d,
            is_f,
            z_norm,
        ]

    elif target == "molar_heat":
        # Dulong-Petit solid/gas thermodynamic features
        is_light_solid = 1.0 if z in [4, 5, 6] else 0.0
        inv_sqrt_z = 1.0 / math.sqrt(z) if z > 0 else 1.0
        return [
            is_mono_gas,
            is_diatomic_gas,
            is_light_solid,
            inv_sqrt_z,
            period_norm,
            group_norm,
            is_s,
            is_p,
            is_d,
            is_f,
        ]

    elif target == "electron_affinity":
        is_g18 = 1.0 if group == 18 else 0.0
        is_g2 = 1.0 if group == 2 else 0.0
        is_g17 = 1.0 if group == 17 else 0.0
        is_g15 = 1.0 if group == 15 else 0.0  # half-filled subshell stability
        return [
            group_norm,
            period_norm,
            group_sin,
            group_cos,
            is_g18,
            is_g2,
            is_g17,
            is_g15,
            is_s,
            is_p,
            is_d,
            is_f,
            z_norm,
        ]

    raise ValueError(f"Unknown target: {target}")


# ═══════════════════════════════════════════════════════════════════════════════
# DATA QUALITY ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

def run_data_quality_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """Run comprehensive data quality checks and return report dictionary."""
    report: Dict[str, Any] = {}
    print("\n═══ DATA QUALITY ANALYSIS (Dataset v1.1) ═══\n")

    n_rows, n_cols = df.shape
    print(f"Shape: {n_rows} rows × {n_cols} columns")
    report["shape"] = {"rows": n_rows, "cols": n_cols}

    missing = df.isnull().sum()
    total_cells = n_rows * n_cols
    filled_cells = total_cells - missing.sum()
    completeness = filled_cells / total_cells * 100.0

    print(f"Completeness: {filled_cells}/{total_cells} cells ({completeness:.2f}%)")
    report["completeness"] = {
        "total_cells": int(total_cells),
        "filled_cells": int(filled_cells),
        "percentage": round(completeness, 2),
    }

    report["missing"] = {col: int(missing[col]) for col in df.columns if missing[col] > 0}
    for col, count in report["missing"].items():
        print(f"  {col:30s}: {count:2d} missing ({count / n_rows * 100:.1f}%)")

    # Range and structural constraints
    range_checks = {
        "period": bool(df["period"].between(1, 7).all()),
        "group": bool(df["group"].between(1, 18).all()),
        "block": bool(set(df["block"].unique()).issubset({"s", "p", "d", "f"})),
        "atomic_sequence": bool(set(df["number"]) == set(range(1, 119))),
        "mass_positive": bool((df["atomic_mass"] > 0).all()),
    }

    # Thermodynamic consistency: T_melt <= T_boil
    thermo_df = df.dropna(subset=["melt", "boil"])
    violations = thermo_df[thermo_df["melt"] > thermo_df["boil"]]
    non_arsenic = violations[violations["symbol"] != "As"]
    thermo_ok = len(non_arsenic) == 0
    range_checks["thermodynamic_law"] = bool(thermo_ok)

    print("\nPhysical & Range Checks:")
    for k, v in range_checks.items():
        print(f"  {k:22s}: {'PASS ✓' if v else 'FAIL ✗'}")
    if len(violations) == 1 and violations.iloc[0]["symbol"] == "As":
        print("  Physical Exception    : Arsenic (Z=33) sublimes at 1 atm (887 K); melt=1090 K is high-pressure triple point.")

    report["range_checks"] = range_checks

    # Statistical summaries
    stats = df[TARGETS].describe().round(4)
    report["statistics"] = {}
    for col in TARGETS:
        report["statistics"][col] = {
            "count": int(stats.loc["count", col]),
            "mean": round(float(stats.loc["mean", col]), 4),
            "std": round(float(stats.loc["std", col]), 4),
            "min": round(float(stats.loc["min", col]), 4),
            "max": round(float(stats.loc["max", col]), 4),
        }

    return report


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL TRAINING WITH REPRODUCIBLE CROSS-VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════

def train_models(df: pd.DataFrame) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Train separate regularized Ridge models for each target property.
    Uses target-specific features, proper cross-validation, and log scaling for temperatures.
    """
    models: Dict[str, Any] = {}
    metrics: Dict[str, Any] = {}

    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    print("\n═══ MODEL TRAINING & CROSS-VALIDATION ═══\n")

    for target in TARGETS:
        is_log = target in LOG_TARGETS
        mask = df[target].notna() & (df[target] > 0 if is_log else True)
        train_df = df[mask].copy()

        # Build feature matrix
        X_rows: List[List[float]] = []
        for _, row in train_df.iterrows():
            m_val = float(row["atomic_mass"]) if target == "density" else None
            feat = engineer_features_for_target(
                target,
                int(row["number"]),
                int(row["period"]),
                int(row["group"]),
                str(row["block"]),
                atomic_mass=m_val,
            )
            X_rows.append(feat)

        X = np.array(X_rows, dtype=np.float64)
        y_raw = train_df[target].values.astype(np.float64)
        y = np.log(y_raw) if is_log else y_raw

        # Pipeline: Scaling is fit strictly inside folds (Zero Data Leakage)
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=np.logspace(-2, 3, 25))),
        ])

        # Evaluate generalization using 5-Fold Shuffled Cross-Validation
        cv_scores = cross_val_score(pipe, X, y, cv=cv, scoring="r2")
        cv_mean = float(cv_scores.mean())
        cv_std = float(cv_scores.std())

        # Fit on full target training set
        pipe.fit(X, y)
        scaler: StandardScaler = pipe.named_steps["scaler"]
        model: RidgeCV = pipe.named_steps["ridge"]

        # Predictions on training set
        y_pred = pipe.predict(X)
        if is_log:
            y_pred_real = np.exp(y_pred)
            r2_real = float(r2_score(y_raw, y_pred_real))
            mae = float(mean_absolute_error(y_raw, y_pred_real))
            mape = float(mean_absolute_percentage_error(y_raw, y_pred_real) * 100.0)
            res_std = float(np.std(y - y_pred, ddof=X.shape[1]))
        else:
            y_pred_real = y_pred
            r2_real = float(r2_score(y_raw, y_pred))
            mae = float(mean_absolute_error(y_raw, y_pred))
            non_zero = np.abs(y_raw) > 1e-4
            mape = float(mean_absolute_percentage_error(y_raw[non_zero], y_pred[non_zero]) * 100.0)
            res_std = float(np.std(y - y_pred, ddof=X.shape[1]))

        print(
            f"Target: {target:25s} | Features: {X.shape[1]:2d} | "
            f"R²: {r2_real:.4f} | Shuffled CV R²: {cv_mean:.4f} ± {cv_std:.4f} | "
            f"MAE: {mae:7.2f} | MAPE: {mape:5.1f}%"
        )

        models[target] = {
            "coefficients": model.coef_.tolist(),
            "intercept": float(model.intercept_),
            "scaler_mean": scaler.mean_.tolist(),
            "scaler_scale": scaler.scale_.tolist(),
            "feature_names": FEATURE_NAMES[target],
            "n_features": X.shape[1],
            "is_log": is_log,
            "alpha": round(float(model.alpha_), 4),
            "residual_std": round(res_std, 4),
            "train_mean": round(float(y_raw.mean()), 4),
            "train_std": round(float(y_raw.std()), 4),
            "bounds": {
                "min": float(y_raw.min()),
                "max": float(y_raw.max()),
            },
        }

        metrics[target] = {
            "r2": round(r2_real, 4),
            "cv_r2_mean": round(cv_mean, 4),
            "cv_r2_std": round(cv_std, 4),
            "mae": round(mae, 4),
            "mape": round(mape, 2),
            "n_samples": int(len(y)),
            "n_features": int(X.shape[1]),
        }

    print("\n═══ MODEL TRAINING COMPLETE ═══")
    return models, metrics


# ═══════════════════════════════════════════════════════════════════════════════
# PREDICTION FUNCTION FOR PYTHON PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════

def predict_element_properties(
    z: int,
    models: Dict[str, Any],
    period: Optional[int] = None,
    group: Optional[int] = None,
    block: Optional[str] = None,
) -> Dict[str, float]:
    """
    Predict all modeled properties for an atomic number using the trained models.
    Enforces thermodynamic consistency (T_boil >= T_melt > 0).
    """
    if period is None or group is None or block is None:
        period, group, block = get_extended_placement(z)

    preds: Dict[str, float] = {}

    # 1. Atomic mass first (required for density feature)
    m_mass = models["atomic_mass"]
    f_mass = engineer_features_for_target("atomic_mass", z, period, group, block)
    scaled_mass = (np.array(f_mass) - np.array(m_mass["scaler_mean"])) / np.array(m_mass["scaler_scale"])
    pred_mass = float(np.dot(scaled_mass, m_mass["coefficients"]) + m_mass["intercept"])
    preds["atomic_mass"] = max(1.0, pred_mass)

    # 2. Other properties
    for target in TARGETS:
        if target == "atomic_mass":
            continue
        m = models[target]
        f = engineer_features_for_target(
            target, z, period, group, block, atomic_mass=preds["atomic_mass"]
        )
        scaled = (np.array(f) - np.array(m["scaler_mean"])) / np.array(m["scaler_scale"])
        raw_pred = float(np.dot(scaled, m["coefficients"]) + m["intercept"])

        if m.get("is_log", False):
            val = float(math.exp(raw_pred))
        else:
            val = raw_pred

        preds[target] = val

    # Thermodynamic consistency: T_boil >= T_melt
    if "melt" in preds and "boil" in preds:
        if preds["boil"] < preds["melt"]:
            preds["boil"] = preds["melt"] * 1.15  # enforce physical liquid range

    # Bound safety
    preds["density"] = max(0.01, preds["density"])
    preds["molar_heat"] = max(5.0, preds["molar_heat"])
    preds["electronegativity_pauling"] = max(0.5, preds["electronegativity_pauling"])

    return preds


# ═══════════════════════════════════════════════════════════════════════════════
# EXPORT TO JAVASCRIPT
# ═══════════════════════════════════════════════════════════════════════════════

def export_to_js(
    models: Dict[str, Any],
    metrics: Dict[str, Any],
    quality_report: Dict[str, Any],
    output_path: Path,
) -> None:
    """Export model coefficients as a lightweight JavaScript module for the dashboard."""
    data = {
        "version": "2.0.0",
        "training_date": pd.Timestamp.now().isoformat(),
        "models": models,
        "metrics": metrics,
        "quality_report": quality_report,
        "targets": TARGETS,
        "feature_names": FEATURE_NAMES,
    }

    js_content = f"""/* ═══════════════════════════════════════════════════════════════════════
   Project Helix — ML Model Coefficients (v2.0.0, Physics-Grounded)
   Generated by scripts/train_model.py
   ═══════════════════════════════════════════════════════════════════════ */

const HELIX_MODEL = {json.dumps(data, indent=2)};

if (typeof window !== 'undefined') window.HELIX_MODEL = HELIX_MODEL;
if (typeof globalThis !== 'undefined') globalThis.HELIX_MODEL = HELIX_MODEL;
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(js_content)

    print(f"\n[SAVED] Model coefficients → {output_path}")
    print(f"        File size: {output_path.stat().st_size / 1024:.1f} KB (reduced from 742 KB)")
    print(f"        Properties modeled: {len(models)}")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    print("=" * 60)
    print("Project Helix — ML Model Training Pipeline (v2.0)")
    print("=" * 60)

    print(f"\nLoading dataset from: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)
    print(f"Loaded {len(df)} elements × {len(df.columns)} features")

    # Run data quality analysis
    quality_report = run_data_quality_analysis(df)

    # Train regularized models
    models, metrics = train_models(df)

    # Test extrapolation beyond Z=118
    print("\n═══ EXTRAPOLATION TEST (Z > 118) ═══\n")
    test_elements = [119, 120, 126, 137, 150, 164, 168, 172]
    for z in test_elements:
        period, group, block = get_extended_placement(z)
        config, shells = generate_electron_config(z)
        preds = predict_element_properties(z, models, period, group, block)

        print(f"Z={z:3d} (Period {period}, Group {group:2d}, Block {block}):")
        print(f"  Config : {config}")
        print(f"  Shells : {shells}")
        print(f"  Mass   : {preds['atomic_mass']:.2f} u")
        print(f"  Density: {preds['density']:.2f} g/cm³")
        print(f"  Melt   : {preds['melt']:.1f} K")
        print(f"  Boil   : {preds['boil']:.1f} K (T_boil >= T_melt: {preds['boil'] >= preds['melt']})")
        print(f"  Electronegativity: {preds['electronegativity_pauling']:.2f}")
        print(f"  Electron Affinity: {preds['electron_affinity']:.1f} kJ/mol")
        print(f"  Molar Heat       : {preds['molar_heat']:.2f} J/(mol·K)\n")

    # Export to dashboard
    export_to_js(models, metrics, quality_report, OUTPUT_PATH)
    print("✓ Model training pipeline complete!")


if __name__ == "__main__":
    main()
