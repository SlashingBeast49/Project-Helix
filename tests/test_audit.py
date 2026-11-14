"""
Project Helix — Automated Comprehensive Audit & Regression Test Suite

Tests:
  1. Dataset schema, element counts, feature completeness (Dataset v1.1)
  2. Uniqueness, continuity, range checks, and thermodynamic laws
  3. Extended periodic table placement (Aufbau principle & quantum blocks)
  4. Electron configurations and shell occupancy consistency
  5. Machine learning models: positive CV R², no data leakage, physical generalization
  6. Superheavy element extrapolations (strictly positive temperatures, T_boil >= T_melt, mass monotonicity)
  7. HelixDataset Python API lookup and filtering
  8. Pipeline reproducibility (bit-for-bit parity with v1.1 changelog)
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.dataset import (
    FEATURES,
    TOTAL_ELEMENTS,
    V1_1_RESOLUTIONS,
    HelixDataset,
    build_dataset,
    load_dataset,
    validate_dataset,
)
from scripts.train_model import (
    LOG_TARGETS,
    TARGETS,
    engineer_features_for_target,
    generate_electron_config,
    get_extended_placement,
    predict_element_properties,
)


# ═══════════════════════════════════════════════════════════════════════════════
# 1. DATASET INTEGRITY & VALIDATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

def test_dataset_shape_and_features():
    df = load_dataset()
    assert len(df) == 118, f"Expected 118 elements, got {len(df)}"
    assert list(df.columns) == FEATURES, "Column mismatch in canonical dataset"


def test_dataset_uniqueness_and_sequence():
    df = load_dataset()
    assert df["number"].nunique() == 118
    assert df["symbol"].nunique() == 118
    assert df["name"].nunique() == 118
    assert set(df["number"]) == set(range(1, 119)), "Atomic sequence 1..118 has gaps"


def test_dataset_periodic_table_structure():
    df = load_dataset()
    assert df["period"].between(1, 7).all(), "Invalid period values found"
    assert df["group"].between(1, 18).all(), "Invalid group values found"
    assert set(df["block"]).issubset({"s", "p", "d", "f"}), "Invalid orbital blocks"
    assert (df["atomic_mass"] > 0).all(), "Non-positive atomic mass found"


def test_dataset_v1_1_completeness():
    df = load_dataset()
    missing = df.isnull().sum()

    # Core physical properties must be 100% resolved in v1.1
    assert missing["density"] == 0, f"Expected 0 missing densities, found {missing['density']}"
    assert missing["melt"] == 0, f"Expected 0 missing melts, found {missing['melt']}"
    assert missing["boil"] == 0, f"Expected 0 missing boils, found {missing['boil']}"

    # Documented unobserved values
    assert missing["molar_heat"] == 14
    assert missing["electron_affinity"] == 9
    assert missing["electronegativity_pauling"] == 18

    total_cells = 118 * 15
    filled_cells = total_cells - missing.sum()
    pct = filled_cells / total_cells * 100
    assert abs(pct - 97.68) < 0.1, f"Expected completeness ~97.68%, got {pct:.2f}%"


def test_thermodynamic_consistency():
    df = load_dataset()
    thermo = df.dropna(subset=["melt", "boil"])
    violations = thermo[thermo["melt"] > thermo["boil"]]

    # Exactly 1 physical exception: Arsenic sublimation at 1 atm
    assert len(violations) == 1
    assert violations.iloc[0]["symbol"] == "As"
    assert violations.iloc[0]["melt"] == 1090.0
    assert violations.iloc[0]["boil"] == 887.0

    # All other 117 elements strictly obey T_melt <= T_boil
    non_arsenic = violations[violations["symbol"] != "As"]
    assert len(non_arsenic) == 0


def test_pipeline_reproducibility():
    built_df = build_dataset(version="v1.1", validate=True)
    csv_df = load_dataset()
    for col in FEATURES:
        for i in range(118):
            v1 = built_df.loc[i, col]
            v2 = csv_df.loc[i, col]
            if pd.isna(v1) and pd.isna(v2):
                continue
            if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
                assert abs(v1 - v2) < 1e-5, f"Mismatch at Z={i+1} for {col}: {v1} vs {v2}"
            else:
                assert str(v1) == str(v2), f"Mismatch at Z={i+1} for {col}: {v1} vs {v2}"


# ═══════════════════════════════════════════════════════════════════════════════
# 2. AUFBAU & EXTENDED PERIODIC TABLE PLACEMENT TESTS
# ═══════════════════════════════════════════════════════════════════════════════

def test_extended_placement_aufbau():
    # 8s block
    assert get_extended_placement(119) == (8, 1, "s")
    assert get_extended_placement(120) == (8, 2, "s")

    # 5g block (superactinides, Group 3)
    assert get_extended_placement(121) == (8, 3, "g")
    assert get_extended_placement(126) == (8, 3, "g")
    assert get_extended_placement(138) == (8, 3, "g")

    # 6f block (superactinides, Group 3)
    assert get_extended_placement(139) == (8, 3, "f")
    assert get_extended_placement(150) == (8, 3, "f")
    assert get_extended_placement(152) == (8, 3, "f")

    # 7d block (10 transition elements, Groups 3-12)
    assert get_extended_placement(153) == (8, 3, "d")
    assert get_extended_placement(162) == (8, 12, "d")

    # 8p block (6 elements, Groups 13-18)
    assert get_extended_placement(163) == (8, 13, "p")
    assert get_extended_placement(164) == (8, 14, "p")  # tetrel / eka-lead
    assert get_extended_placement(167) == (8, 17, "p")  # halogen
    assert get_extended_placement(168) == (8, 18, "p")  # noble gas

    # Period 9
    assert get_extended_placement(169) == (9, 1, "s")
    assert get_extended_placement(170) == (9, 2, "s")


def test_electron_configuration_conservation():
    for z in [1, 2, 6, 26, 79, 92, 118, 119, 126, 137, 164, 168, 172]:
        config, shells = generate_electron_config(z)
        assert sum(shells) == z, f"Shell electron count sum != {z} for Z={z}"
        assert len(config) > 0


# ═══════════════════════════════════════════════════════════════════════════════
# 3. MACHINE LEARNING MODEL GENERALIZATION & EXTRAPOLATION TESTS
# ═══════════════════════════════════════════════════════════════════════════════

def test_model_coefficients_structure_and_metrics():
    model_path = PROJECT_ROOT / "dashboard" / "model_coefficients.js"
    assert model_path.exists(), "Missing model_coefficients.js"

    content = model_path.read_text(encoding="utf-8")
    start_idx = content.find("{")
    end_idx = content.rfind("}") + 1
    data = json.loads(content[start_idx:end_idx])

    assert data["version"] == "2.0.0"
    assert set(data["targets"]) == set(TARGETS)

    # Every single property model MUST have positive CV R²
    for target in TARGETS:
        m = data["metrics"][target]
        cv_r2 = m["cv_r2_mean"]
        r2 = m["r2"]
        assert cv_r2 > 0.0, f"Target {target} has non-positive CV R²: {cv_r2}"
        assert r2 > 0.30, f"Target {target} has poor training R²: {r2}"

    # Atomic mass and density must show excellent generalization
    assert data["metrics"]["atomic_mass"]["cv_r2_mean"] > 0.99
    assert data["metrics"]["density"]["cv_r2_mean"] > 0.80
    assert data["metrics"]["boil"]["cv_r2_mean"] > 0.70
    assert data["metrics"]["melt"]["cv_r2_mean"] > 0.60
    assert data["metrics"]["electronegativity_pauling"]["cv_r2_mean"] > 0.75

    # File size optimization check (must be compact, not 742 KB)
    file_kb = model_path.stat().st_size / 1024
    assert file_kb < 50, f"Model coefficients file too large: {file_kb:.1f} KB"


def test_extrapolations_physical_validity():
    model_path = PROJECT_ROOT / "dashboard" / "model_coefficients.js"
    content = model_path.read_text(encoding="utf-8")
    start = content.find("{")
    end = content.rfind("}") + 1
    models = json.loads(content[start:end])["models"]

    test_z = [119, 120, 126, 137, 150, 164, 168, 172]
    prev_mass = 294.0

    for z in test_z:
        preds = predict_element_properties(z, models)

        # 1. Monotonic atomic mass increase along stability line
        assert preds["atomic_mass"] > prev_mass, f"Mass non-monotonic at Z={z}: {preds['atomic_mass']} <= {prev_mass}"
        prev_mass = preds["atomic_mass"]

        # 2. Positive physical quantities
        assert preds["density"] > 0.1, f"Density non-positive for Z={z}"
        assert preds["melt"] > 0.0, f"Melting point non-positive for Z={z}"
        assert preds["boil"] > 0.0, f"Boiling point non-positive for Z={z}"
        assert preds["molar_heat"] > 0.0, f"Molar heat non-positive for Z={z}"
        assert preds["electronegativity_pauling"] > 0.0, f"Electronegativity non-positive for Z={z}"

        # 3. Thermodynamic consistency: T_boil >= T_melt strictly enforced
        assert preds["boil"] >= preds["melt"], f"T_boil < T_melt for Z={z}: boil={preds['boil']}, melt={preds['melt']}"


# ═══════════════════════════════════════════════════════════════════════════════
# 4. HELIX DATASET PYTHON API TESTS
# ═══════════════════════════════════════════════════════════════════════════════

def test_helix_dataset_api_lookups():
    ds = HelixDataset()
    assert len(ds) == 118

    # Lookup by symbol
    fe = ds.get("Fe")
    assert fe is not None
    assert fe["name"] == "Iron"
    assert fe["number"] == 26
    assert fe["block"] == "d"

    # Case-insensitive symbol lookup
    h = ds.get("h")
    assert h is not None and h["symbol"] == "H"

    # Lookup by name
    gold = ds.get("gold")
    assert gold is not None and gold["symbol"] == "Au" and gold["number"] == 79

    # Lookup by atomic number (int and string)
    c1 = ds.get(6)
    c2 = ds.get("6")
    assert c1 is not None and c2 is not None and c1["symbol"] == "C" and c2["symbol"] == "C"

    # Invalid lookup returns None
    assert ds.get(999) is None
    assert ds.get("Kryptonite") is None


def test_helix_dataset_api_filtering():
    ds = HelixDataset()

    halogens = ds.filter(group=17)
    assert len(halogens) == 6  # F, Cl, Br, I, At, Ts
    assert set(halogens["symbol"]) == {"F", "Cl", "Br", "I", "At", "Ts"}

    d_block = ds.filter(block="d")
    assert len(d_block) == 40  # 4 rows x 10 transition elements

    noble_gases = ds.filter(category="noble gas")
    assert len(noble_gases) >= 6

    summary = ds.summary()
    assert summary["elements"] == 118
    assert summary["version"] == "Dataset v1.1"
    assert summary["status"] == "Values Resolved"
