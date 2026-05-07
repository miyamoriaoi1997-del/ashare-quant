from pathlib import Path

from ashare_quant.cli.download_daily import main


class FakeAkshare:
    def __init__(self):
        self.requested_symbols: list[str] = []

    def stock_info_a_code_name(self):
        return [
            {"code": "600000", "name": "浦发银行"},
            {"code": "000001", "name": "平安银行"},
        ]

    def stock_zh_a_hist(self, symbol: str, period: str, start_date: str, end_date: str, adjust: str):
        self.requested_symbols.append(symbol)
        return [
            {"日期": "2026-01-01", "开盘": 10, "最高": 10.5, "最低": 9.8, "收盘": 10.2, "成交量": 1000, "成交额": 10200},
            {"日期": "2026-01-02", "开盘": 10.2, "最高": 10.8, "最低": 10.1, "收盘": 10.7, "成交量": 1200, "成交额": 12840},
        ]


class FailingSymbolListAkshare(FakeAkshare):
    def stock_info_a_code_name(self):
        raise ConnectionError("reset")


def test_download_daily_all_market_uses_symbol_list_and_writes_each_csv(tmp_path: Path):
    output_dir = tmp_path / "raw"
    ak = FakeAkshare()

    code = main([
        "--all-market",
        "--start", "20260101",
        "--end", "20260102",
        "--output-dir", str(output_dir),
    ], akshare_client=ak)

    assert code == 0
    assert ak.requested_symbols == ["600000", "000001"]
    text_600000 = (output_dir / "600000.csv").read_text(encoding="utf-8")
    text_000001 = (output_dir / "000001.csv").read_text(encoding="utf-8")
    assert "600000" in text_600000
    assert "000001" in text_000001
    assert "2026-01-01" in text_600000


def test_download_daily_all_market_can_fallback_to_symbol_file_when_remote_list_fails(tmp_path: Path):
    output_dir = tmp_path / "raw"
    symbol_file = tmp_path / "symbols.txt"
    symbol_file.write_text("600000\n000001\n", encoding="utf-8")
    ak = FailingSymbolListAkshare()

    code = main([
        "--all-market",
        "--symbol-file", str(symbol_file),
        "--start", "20260101",
        "--end", "20260102",
        "--output-dir", str(output_dir),
    ], akshare_client=ak)

    assert code == 0
    assert ak.requested_symbols == ["600000", "000001"]
    assert (output_dir / "600000.csv").exists()
    assert (output_dir / "000001.csv").exists()
