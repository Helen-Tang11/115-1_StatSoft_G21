"""第二版與「消費類別」功能的測試：抽樣方式、類別資料、網頁與 Python 的一致性。"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from budget_sim import METHODS, forecast  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("category_mode_check", ROOT / "python/08_category_mode_check.py")
_category_mode = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_category_mode)
eligible_donor_data = _category_mode.eligible_donor_data


def history(value=10.0, days=90):
    d = pd.date_range("2025-01-01", periods=days)
    return pd.DataFrame(dict(date=d, total=value, month=d.strftime("%Y-%m")))


@pytest.mark.parametrize("method", METHODS)
def test_budget_exactly_reached_is_not_over(method):          # 剛好等於預算不算超支
    assert forecast(history(), 300, "2025-04-01", method=method, n=50)["p"] == 0
    assert forecast(history(), 299, "2025-04-01", method=method, n=50)["p"] == 1


def test_spent_so_far_is_added():
    assert forecast(history(), 400, "2025-04-01", [50] * 5, n=20)["totals"][0] == 500


@pytest.mark.parametrize("bad", [dict(budget=0), dict(budget=10, spent_by_day=[-1])])
def test_bad_input_raises(bad):                                # 邊界：非法輸入
    with pytest.raises(ValueError):
        forecast(history(), month_start="2025-04-01", **bad)


def test_matches_binomial_theory():                           # 理論值：每天 0 或 1 各半，30 天總和 > 15 的機率 = 0.4278
    h = history(); h["total"] = np.arange(len(h)) % 2
    assert forecast(h, 15, "2025-04-01", n=40000, rng=np.random.default_rng(1))["p"] == pytest.approx(0.4278, abs=0.012)


def test_category_rows_sum_to_daily_total():                  # 類別加總 = 每日總支出（標準化後）
    dc = pd.read_csv(ROOT / "data/processed/daily_category.csv")
    d = pd.read_csv(ROOT / "data/processed/daily.csv")
    unit = d.groupby(["source", "month"]).total.sum().groupby("source").median()
    cats = [c for c in dc.columns if c not in ("source", "date", "month")]
    assert np.allclose(dc[cats].sum(axis=1).to_numpy(), (d.total / d.source.map(unit)).to_numpy(), atol=1e-3)


def test_typical_reference_and_positive_mu():
    p = pd.read_csv(ROOT / "output/category_presets.csv")
    assert {"small", "medium", "large"}.isdisjoint(p.columns) and (p.typical > 0).all() and (p.mu > 0).all()


def test_category_map_has_unique_keys():
    m = pd.read_csv(ROOT / "data/consumption_category_map.csv")
    assert not m.duplicated(["source", "key"]).any()


@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_calculator_js_matches_python():                      # 網頁 JavaScript 與 Python 的月底超支機率一致
    html = (ROOT / "site/calculator.html").read_text(encoding="utf-8")
    P = json.loads(re.search(r"const PROFILES = (.*);\r?\n", html).group(1))
    amt = [c["typ"] for c in P["cats"]]
    js = ("const s=require('fs').readFileSync('site/calculator.html','utf8');"
          "eval(s.match(/const PROFILES = .*;/)[0].replace('const','var')+s.split('// SIM-START')[1].split('// SIM-END')[0].replace(/^[^\\n]*\\n/,''));"
          f"const a={json.dumps(amt)};const t=series(PROFILES,a);"
          "console.log(simulate({ess:t.ess,non:t.non,months:PROFILES.months,scale:1,budget:30000,spent:9000,day:10,days:30,cut:0,n:40000,seed:1}).p)")
    p_js = float(subprocess.check_output(["node", "-e", js], cwd=ROOT))
    total = sum(np.array(P["y"][i]) * (amt[i] / c["mu"]) for i, c in enumerate(P["cats"]))
    rows = [pd.DataFrame({"date": pd.date_range("2025-01-01", periods=len(ix)), "month": f"m{k}", "total": total[ix]}) for k, ix in enumerate(P["months"])]
    p_py = forecast(pd.concat(rows), 30000, "2025-04-01", [900] * 10, "month", None, 40000, np.random.default_rng(2))["p"]
    assert p_js == pytest.approx(p_py, abs=0.015)


@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_calculator_js_rejects_bad_budget():                  # 邊界：預算為 0 會丟出錯誤
    js = ("const s=require('fs').readFileSync('site/calculator.html','utf8');"
          "eval(s.split('// SIM-START')[1].split('// SIM-END')[0].replace(/^[^\\n]*\\n/,''));"
          "try{simulate({budget:0,spent:0,day:1,days:30});console.log('no error')}catch(e){console.log('error')}")
    assert subprocess.check_output(["node", "-e", js], cwd=ROOT).decode().strip() == "error"


def test_category_mode_donor_pool_excludes_test_month_and_future():
    d = pd.DataFrame({
        "source": ["A", "B", "B", "C"],
        "date": pd.to_datetime(["2024-12-31", "2024-12-15", "2025-01-01", "2025-02-01"]),
        "month": ["2024-12", "2024-12", "2025-01", "2025-02"],
        "x": [1, 2, 3, 4],
    })
    eligible = eligible_donor_data(d, "A", "2025-01")
    assert set(eligible.source) == {"B"}
    assert eligible.date.max() < pd.Timestamp("2025-01-01")

@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_calculator_basic_metrics_recalculate_from_budget_spent_and_date():
    html = (ROOT / "site/template.html").read_text(encoding="utf-8")
    js = re.search(r"// SIM-START.*?\n(.*?)// SIM-END", html, flags=re.S).group(1)
    script = js + "\n"
    script += "const a=basicMetrics(10000,3000,10,30);"
    script += "const b=basicMetrics(10000,5000,10,30);"
    script += "const c=basicMetrics(10000,3000,15,30);"
    script += "console.log(JSON.stringify([a.dailyAllowance,a.projectedMonthEnd,b.dailyAllowance,b.projectedMonthEnd,c.dailyAllowance,c.projectedMonthEnd]));"
    actual = json.loads(subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True))
    assert actual == pytest.approx([350, 9000, 250, 15000, 7000 / 15, 6000])


@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_calculator_daily_allowance_shows_negative_when_over_budget():
    html = (ROOT / "site/template.html").read_text(encoding="utf-8")
    js = re.search(r"// SIM-START.*?\n(.*?)// SIM-END", html, flags=re.S).group(1)
    script = js + "\nconst x=basicMetrics(10000,12000,10,30);console.log(x.dailyAllowance);"
    actual = float(subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True))
    assert actual == pytest.approx(-100)


def _cat_js(expr):
    html = (ROOT / "site/template.html").read_text(encoding="utf-8")
    js = re.search(r"// SIM-START.*?\n(.*?)// SIM-END", html, flags=re.S).group(1)
    js += ("const cats=[{n:'餐飲外食',typ:5000,mu:2},{n:'服飾與購物',typ:2000,mu:1},{n:'交通',typ:1000,mu:1}];"
           f"try{{console.log(JSON.stringify({expr}))}}catch(e){{console.log(JSON.stringify('error'))}}")
    return json.loads(subprocess.check_output(["node", "-e", js], cwd=ROOT).decode())


@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_unselected_categories_keep_typical_amounts():          # 只勾一類時，其他類別不會變成 0
    assert _cat_js("categoryAmounts(cats,{'餐飲外食':0},0)") == [0, 2000, 1000]
    assert _cat_js("categoryAmounts(cats,{},0)") == [5000, 2000, 1000]


@pytest.mark.skipif(not shutil.which("node"), reason="需要 Node.js")
def test_custom_category_split_by_mean_and_bad_input_rejected():
    assert _cat_js("categoryAmounts(cats,{'服飾與購物':3000},400)") == [5200, 3100, 1100]
    assert _cat_js("categoryAmounts(cats,{'餐飲外食':-1},0)") == "error"
    assert _cat_js("categoryAmounts(cats,{'不存在':10},0)") == "error"


def test_backtest_by_source_uses_every_eligible_month():          # 滾動起點回測：每個來源前 4 個月之後的月份全部用於測試
    f = ROOT / "output/improved/backtest_by_source.csv"
    if not f.exists():
        pytest.skip("先執行 python/11_backtest_by_source.py")
    t = pd.read_csv(f, index_col=0)
    n = pd.read_csv(ROOT / "data/processed/daily.csv").groupby("source").month.nunique()
    for s in n.index:
        assert t.loc[s, "test_months"] == n[s] - 4
        assert t.loc[s, "forecasts"] == t.loc[s, "test_months"] * 4
    assert t.loc["全部", "test_months"] == (n - 4).sum()
