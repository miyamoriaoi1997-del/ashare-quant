from pathlib import Path

from ashare_quant.cli.run_screen import main


def test_run_screen_sample_writes_markdown_report(tmp_path: Path):
    output = tmp_path / "watchlist.md"

    code = main(["--sample", "--output", str(output)])

    assert code == 0
    text = output.read_text(encoding="utf-8")
    assert "A股观察池" in text
    assert "交易方式：手动确认" in text
    assert "止损" in text
