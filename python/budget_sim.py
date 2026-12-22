"""budget_sim.py — 預算模擬的核心函數（被 02_backtest.py、03_scenarios.py 與測試共用）。

模型：把歷史上的「一天」當作抽樣單位，每天的（必要, 非必要）支出成對抽出（i.i.d. bootstrap），
接在本月已發生的支出後面，模擬出很多個可能的月底結果。
假設：日與日之間獨立、未來的日支出分布與訓練期間相同。這兩個假設都在 README 的限制中說明。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SimResult:
    p_exceed: float            # P(月底總支出 > 預算)
    totals: np.ndarray         # 每次模擬的月底總支出
    depletion_day: np.ndarray  # 每次模擬中預算用完的日期（沒用完 = np.nan）


def _positive_int(value, name: str, maximum: int | None = None) -> int:
    """Validate an integer-valued count without silently truncating floats."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} 必須是正整數")
    value = int(value)
    if value <= 0 or (maximum is not None and value > maximum):
        suffix = f"且不得大於 {maximum}" if maximum is not None else ""
        raise ValueError(f"{name} 必須是正整數{suffix}")
    return value


def _finite_scalar(value, name: str) -> float:
    """Convert a numeric scalar and reject NaN / +/- infinity."""
    if isinstance(value, (bool, np.bool_)) or not np.isscalar(value):
        raise ValueError(f"{name} 必須是有限數值")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} 必須是有限數值") from exc
    if not np.isfinite(result):
        raise ValueError(f"{name} 必須是有限數值")
    return result


def simulate_month(pool: np.ndarray, budget: float, days_in_month: int,
                   spent_by_day: np.ndarray | None = None, n_sims: int = 5000,
                   nonessential_cut: float = 0.0, daily_cap: float | None = None,
                   rng: np.random.Generator | None = None) -> SimResult:
    """Simulate the remaining days in a month.

    pool: (n_days, 2) array of historical essential / nonessential daily expenses.
    budget: positive monthly variable-expense budget.
    days_in_month: integer in [1, 31].
    spent_by_day: one-dimensional, finite, non-negative observed daily spending.
    """
    budget = _finite_scalar(budget, "budget")
    if budget <= 0:
        raise ValueError("budget 必須為正數")
    days_in_month = _positive_int(days_in_month, "days_in_month", maximum=31)
    n_sims = _positive_int(n_sims, "n_sims")
    nonessential_cut = _finite_scalar(nonessential_cut, "nonessential_cut")
    if not 0 <= nonessential_cut <= 1:
        raise ValueError("nonessential_cut 必須介於 0 與 1")

    try:
        pool = np.asarray(pool, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("pool 必須是數值陣列") from exc
    if pool.ndim != 2 or pool.shape[1] != 2 or len(pool) == 0:
        raise ValueError("pool 必須是非空、兩欄（必要, 非必要）的陣列")
    if not np.isfinite(pool).all():
        raise ValueError("pool 不可包含 NaN 或無限值")
    if np.any(pool < 0):
        raise ValueError("pool 不能有負的支出")

    if daily_cap is not None:
        daily_cap = _finite_scalar(daily_cap, "daily_cap")
        if daily_cap < 0:
            raise ValueError("daily_cap 不能為負數")

    try:
        spent_by_day = np.asarray([] if spent_by_day is None else spent_by_day, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("spent_by_day 必須是數值陣列") from exc
    if spent_by_day.ndim != 1:
        raise ValueError("spent_by_day 必須是一維每日支出陣列")
    if not np.isfinite(spent_by_day).all():
        raise ValueError("spent_by_day 不可包含 NaN 或無限值")
    if np.any(spent_by_day < 0):
        raise ValueError("spent_by_day 不能有負的支出")
    t = len(spent_by_day)
    if t > days_in_month:
        raise ValueError("已發生天數不能超過本月天數")
    if rng is not None and not isinstance(rng, np.random.Generator):
        raise ValueError("rng 必須是 numpy.random.Generator")

    remaining = days_in_month - t
    rng = rng or np.random.default_rng()
    idx = rng.integers(0, len(pool), size=(n_sims, remaining))
    ess = pool[idx, 0]
    non = pool[idx, 1] * (1.0 - nonessential_cut)
    if daily_cap is not None:
        non = np.minimum(non, daily_cap)
    future = ess + non
    path = np.concatenate([np.broadcast_to(spent_by_day, (n_sims, t)), future], axis=1)
    cum = np.cumsum(path, axis=1)
    totals = cum[:, -1]
    over = cum > budget
    depletion = np.where(over.any(axis=1), over.argmax(axis=1) + 1.0, np.nan)
    return SimResult(float(np.mean(totals > budget)), totals, depletion)


def linear_forecast(spent_by_day: np.ndarray, days_in_month: int) -> float:
    """Baseline: current mean daily spending multiplied by month length."""
    days_in_month = _positive_int(days_in_month, "days_in_month", maximum=31)
    try:
        spent_by_day = np.asarray(spent_by_day, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("spent_by_day 必須是數值陣列") from exc
    if spent_by_day.ndim != 1 or len(spent_by_day) == 0:
        raise ValueError("至少需要一天的一維資料")
    if not np.isfinite(spent_by_day).all() or np.any(spent_by_day < 0):
        raise ValueError("每日支出必須有限且非負")
    if len(spent_by_day) > days_in_month:
        raise ValueError("已發生天數不能超過本月天數")
    return float(spent_by_day.sum() / len(spent_by_day) * days_in_month)


def brier(p: np.ndarray, y: np.ndarray) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def daily_allowance(budget: float, spent: float, day_t: int, days_in_month: int) -> float:
    """第 t 天結束時，剩下每天平均最多還能花多少（可能為負 = 已經超支）。"""
    left = days_in_month - day_t
    if left <= 0:
        raise ValueError("本月已沒有剩餘天數")
    return (budget - spent) / left


# ======================================================================
# 第二版新增：改進的抽樣方式（回應分析報告的問題 9、10、14）
# 原版 simulate_month() 保持不變（03_scenarios.py 與原測試仍使用它）。
# ======================================================================
import pandas as pd

METHODS = ["iid", "weekday", "week", "month"]   # 逐日 / 平日週末分開 / 整週 / 逐月
WINDOWS = [None, 12, 6]                          # 使用的歷史長度：全部 / 最近 12 個月 / 最近 6 個月


def recent(hist: pd.DataFrame, window):
    """只保留最近 window 個月的歷史（None = 全部）。hist 需有 month 欄位。"""
    if window is None:
        return hist
    return hist[hist.month.isin(sorted(hist.month.unique())[-window:])]


def future_days(hist: pd.DataFrame, dates, method="iid", n=5000, rng=None) -> np.ndarray:
    """Simulate daily totals for dates; return an (n, len(dates)) array.

    iid     : sample historical days independently.
    weekday : sample from matching weekday / weekend groups.
    week    : sample contiguous seven-day historical blocks; if none exist,
              explicitly fall back to iid daily sampling.
    month   : month-conditioned daily bootstrap; select a historical month,
              then sample individual days from it with replacement. It does
              not preserve the original day order or entire monthly sequence.
    """
    n = _positive_int(n, "n")
    if method not in METHODS:
        raise ValueError(f"未知的抽樣方式：{method}")
    required = {"date", "total", "month"}
    if not isinstance(hist, pd.DataFrame) or not required.issubset(hist.columns):
        raise ValueError("hist 必須包含 date、total、month 欄位")
    if hist.empty:
        raise ValueError("歷史資料不可為空")
    hist = hist.copy()
    hist["date"] = pd.to_datetime(hist["date"], errors="coerce")
    hist["total"] = pd.to_numeric(hist["total"], errors="coerce")
    if hist["date"].isna().any() or hist["total"].isna().any() or hist["month"].isna().any():
        raise ValueError("歷史資料不可包含缺失或無法解析的日期／支出／月份")
    x = hist["total"].to_numpy(dtype=float)
    if not np.isfinite(x).all() or (x < 0).any():
        raise ValueError("歷史支出必須有限且非負")
    hist = hist.sort_values("date", kind="stable").reset_index(drop=True)
    dates = pd.DatetimeIndex(pd.to_datetime(dates, errors="coerce"))
    if dates.isna().any():
        raise ValueError("dates 必須是有效日期")
    if len(dates) > 1 and not dates.is_monotonic_increasing:
        raise ValueError("dates 必須依時間遞增")
    out = np.zeros((n, len(dates)))
    if len(dates) == 0:
        return out
    rng = rng or np.random.default_rng()
    if not isinstance(rng, np.random.Generator):
        raise ValueError("rng 必須是 numpy.random.Generator")

    if method == "iid":
        return rng.choice(x, out.shape)
    if method == "weekday":
        we_hist = hist.date.dt.dayofweek.to_numpy() >= 5
        we_new = dates.dayofweek >= 5
        for flag in (False, True):
            cols = np.where(we_new == flag)[0]
            if len(cols):
                pool = x[we_hist == flag]
                out[:, cols] = rng.choice(pool if len(pool) else x, (n, len(cols)))
        return out
    if method == "week":
        hist_dates = pd.DatetimeIndex(hist.date)
        dow = hist_dates.dayofweek.to_numpy()
        starts = []
        for i in range(max(0, len(hist_dates) - 6)):
            block = hist_dates[i:i + 7]
            if (block.dayofweek[0] == dates[0].dayofweek and
                    np.all(np.diff(block.values).astype("timedelta64[D]") == np.timedelta64(1, "D"))):
                starts.append(i)
        if not starts:
            return rng.choice(x, out.shape)
        for i in range(0, len(dates), 7):
            valid = [j for j in starts if dow[j] == dates[i].dayofweek]
            if not valid:
                out[:, i:i + min(7, len(dates) - i)] = rng.choice(x, (n, min(7, len(dates) - i)))
                continue
            length = min(7, len(dates) - i)
            chosen = rng.choice(valid, n)
            out[:, i:i + length] = x[chosen[:, None] + np.arange(length)]
        return out
    if method == "month":
        groups = [g.total.to_numpy(dtype=float) for _, g in hist.groupby("month", sort=True)]
        groups = [g for g in groups if len(g)]
        if not groups:
            raise ValueError("歷史資料至少需要一個完整月份群組")
        pick = rng.integers(len(groups), size=n)
        for k, group in enumerate(groups):
            rows = np.where(pick == k)[0]
            if len(rows):
                out[rows] = rng.choice(group, (len(rows), len(dates)))
        return out
    raise ValueError(f"未知的抽樣方式：{method}")


def forecast(hist, budget, month_start, spent_by_day=(), method="iid", window=None, n=5000, rng=None) -> dict:
    """Forecast whether this month's variable expenses will exceed the budget."""
    budget = _finite_scalar(budget, "budget")
    if budget <= 0:
        raise ValueError("budget 必須為正數")
    n = _positive_int(n, "n")
    if window is not None:
        window = _positive_int(window, "window")
    try:
        start = pd.Timestamp(month_start)
    except Exception as exc:
        raise ValueError("month_start 必須是有效日期") from exc
    if pd.isna(start) or start.day != 1:
        raise ValueError("month_start 必須是該月份的第一天")
    days = int(start.days_in_month)
    try:
        spent = np.asarray(spent_by_day, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("spent_by_day 必須是數值陣列") from exc
    if spent.ndim != 1 or not np.isfinite(spent).all() or (spent < 0).any():
        raise ValueError("已花金額必須是一維、有限且非負的每日支出")
    if len(spent) > days:
        raise ValueError("已發生天數不能超過本月天數")
    if rng is not None and not isinstance(rng, np.random.Generator):
        raise ValueError("rng 必須是 numpy.random.Generator")
    if method not in METHODS:
        raise ValueError(f"未知的抽樣方式：{method}")
    if not isinstance(hist, pd.DataFrame) or hist.empty:
        raise ValueError("歷史資料不可為空")
    if not {"date", "total", "month"}.issubset(hist.columns):
        raise ValueError("hist 必須包含 date、total、month 欄位")

    days_index = pd.date_range(start, periods=days)
    fut = future_days(recent(hist, window), days_index[len(spent):], method, n, rng)
    path = np.cumsum(np.hstack([np.tile(spent, (n, 1)), fut]), axis=1)
    if path.shape[1] != days or not np.isfinite(path).all():
        raise ValueError("模擬路徑長度或數值無效")
    over = path > budget
    dep = np.where(over.any(1), over.argmax(1) + 1.0, np.nan)
    return dict(p=float(over[:, -1].mean()), totals=path[:, -1], depletion=dep)

