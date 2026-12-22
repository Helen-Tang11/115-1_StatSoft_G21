"""測試：資料（清理結果）、計算（已知答案）、邊界（非法輸入）。

執行：python -m pytest tests -v   （需先跑過 python/01_clean.py）
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from budget_sim import brier, daily_allowance, linear_forecast, simulate_month  # noqa: E402

PROC = ROOT / "data" / "processed"


# ---------- T01–T05 資料層 ----------
@pytest.fixture(scope="module")
def daily():
    return pd.read_csv(PROC / "daily.csv", parse_dates=["date"])


def test_T01_category_map_has_no_duplicate_keys():
    cmap = pd.read_csv(ROOT / "data" / "category_map.csv")
    assert not cmap.duplicated(["source", "category_raw"]).any()


def test_T02_every_day_appears_once(daily):
    assert not daily.duplicated(["source", "date"]).any()
    for src, d in daily.groupby("source"):
        span = pd.date_range(d["date"].min(), d["date"].max())
        assert len(d) == len(span), f"{src} 有缺漏的日期"


def test_T03_no_negative_and_total_is_sum(daily):
    assert (daily[["essential", "nonessential", "total"]] >= 0).all().all()
    assert np.allclose(daily["total"], daily["essential"] + daily["nonessential"])


def test_T04_daily_matches_transactions(daily):
    """每日表的加總要等於交易明細中變動支出的加總（合併沒有遺失或膨脹）。"""
    tx = pd.read_csv(PROC / "transactions.csv")
    var = tx[tx["group"].isin(["essential", "nonessential"])].groupby("source")["amount"].sum()
    assert np.allclose(daily.groupby("source")["total"].sum().sort_index(), var.sort_index())


def test_T05_only_full_months(daily):
    for _, d in daily.groupby("source"):
        per_month = d.groupby("month").size()
        dim = d.groupby("month")["days_in_month"].first()
        assert (per_month == dim).all()


# ---------- T06–T10 計算層：已知答案 ----------
def test_T06_constant_spending_is_deterministic():
    pool = np.column_stack([np.full(5, 4.0), np.full(5, 6.0)])  # 每天固定 10
    assert simulate_month(pool, 299, 30, n_sims=100).p_exceed == 1.0
    assert simulate_month(pool, 300, 30, n_sims=100).p_exceed == 0.0  # 剛好用完 ≠ 超過
    dep = simulate_month(pool, 95, 30, n_sims=50).depletion_day
    assert np.all(dep == 10)  # 第 10 天累計 100 > 95


def test_T07_binomial_known_answer():
    """每天 0 或 20 各半 → 30 天總額 = 20 × Bin(30, 0.5)；P(總額 > 300) = P(Bin > 15)。"""
    pool = np.column_stack([np.zeros(2), [0.0, 20.0]])
    theory = 1 - stats.binom.cdf(15, 30, 0.5)
    sim = simulate_month(pool, 300, 30, n_sims=40000, rng=np.random.default_rng(1)).p_exceed
    se = np.sqrt(theory * (1 - theory) / 40000)
    assert abs(sim - theory) < 4 * se


def test_T08_spent_so_far_is_added():
    pool = np.column_stack([np.zeros(3), np.ones(3)])  # 未來每天 1
    r = simulate_month(pool, 100, 30, spent_by_day=np.full(10, 5.0), n_sims=50)
    assert np.allclose(r.totals, 50 + 20)


def test_T09_cut_and_cap():
    pool = np.column_stack([np.full(3, 2.0), np.full(3, 10.0)])
    r = simulate_month(pool, 1e9, 30, n_sims=10, nonessential_cut=0.1)
    assert np.allclose(r.totals, 30 * (2 + 9))
    r = simulate_month(pool, 1e9, 30, n_sims=10, daily_cap=4.0)
    assert np.allclose(r.totals, 30 * (2 + 4))


def test_T10_baselines():
    assert linear_forecast(np.full(10, 10.0), 30) == 300
    assert brier([1, 0], [1, 0]) == 0 and brier([1, 0], [0, 1]) == 1
    assert daily_allowance(300, 100, 10, 30) == 10


# ---------- T11–T13 邊界與失敗情境 ----------
@pytest.mark.parametrize("kwargs", [
    {"budget": 0}, {"budget": -5}, {"nonessential_cut": 1.5},
    {"spent_by_day": np.ones(31)},
])
def test_T11_invalid_inputs_raise(kwargs):
    base = {"pool": np.ones((3, 2)), "budget": 10, "days_in_month": 30}
    base.update(kwargs)
    with pytest.raises(ValueError):
        simulate_month(**base)


def test_T12_bad_pool_raises():
    with pytest.raises(ValueError):
        simulate_month(np.empty((0, 2)), 10, 30)
    with pytest.raises(ValueError):
        simulate_month(np.array([[1.0, -1.0]]), 10, 30)


def test_T13_edge_last_day_and_empty_history():
    with pytest.raises(ValueError):
        linear_forecast([], 30)
    with pytest.raises(ValueError):
        daily_allowance(300, 100, 30, 30)
    # 月底最後一天：已無剩餘天數，結果完全由已發生支出決定
    r = simulate_month(np.ones((3, 2)), 10, 3, spent_by_day=[5, 5, 5], n_sims=10)
    assert r.p_exceed == 1.0
