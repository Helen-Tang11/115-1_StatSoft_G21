"""T16–T17：驗證 budget-data-check skill 本身有效：正常資料通過、做壞的資料被擋下。"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "budget-data-check"
spec = importlib.util.spec_from_file_location("check_data", SKILL / "scripts" / "check_data.py")
check_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_data)


def test_T16_clean_project_data_passes():
    assert check_data.main(["--root", str(ROOT)]) == 0


def test_T17_broken_inputs_are_blocked(capsys):
    code = check_data.main(["--root", str(ROOT),
                            "--map", str(SKILL / "examples" / "broken_category_map.csv"),
                            "--daily", str(SKILL / "examples" / "broken_daily.csv")])
    out = capsys.readouterr().out
    assert code == 1
    assert "停止分析" in out
    assert "| C02 | 對照表沒有重複鍵 | FAIL | 重複的鍵：B/Cafe |" in out
    assert "膨脹 169 列" in out
    assert "A/Sport（32 筆）" in out
    assert "A 缺 1 天（如 2023-03-15）" in out
    assert "| D04 | 沒有負的日支出 | FAIL |" in out
