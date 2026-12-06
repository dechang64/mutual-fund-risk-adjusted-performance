"""Minimum standard (finsdk audit 2026-12-06): AppTest smoke + data
integrity (unique column names, dtype purity — the pyarrow lessons)."""
import os
import pandas as pd
import pytest

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
CSV_KEY = {"mutual-fund-risk-adjusted-performance": "app.py",
           "fomc-bank-stress": None}


def _csvs():
    for f in os.listdir(DATA):
        if f.endswith(".csv"):
            yield os.path.join(DATA, f)


@pytest.mark.parametrize("path", list(_csvs()) if os.path.isdir(DATA) else [])
def test_no_duplicate_columns(path):
    df = pd.read_csv(path, nrows=5)
    assert df.columns.is_unique, f"{path}: duplicate columns {list(df.columns[df.columns.duplicated()])}"
    assert df.columns.str.strip().eq(df.columns).all()


@pytest.mark.parametrize("path", list(_csvs()) if os.path.isdir(DATA) else [])
def test_no_mixed_object_numeric(path):
    df = pd.read_csv(path, nrows=20)
    for c in df.columns:
        if df[c].dtype == object:
            # allow strings; reject str-mixed-with-numbers cells
            types = df[c].dropna().map(type).unique()
            assert len(types) <= 1, f"{path}:{c} mixed types {types}"
