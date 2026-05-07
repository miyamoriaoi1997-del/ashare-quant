from pathlib import Path

from ashare_quant.cli.watch_realtime import main


def test_watch_realtime_sample_runs_once_and_writes_alert_log(tmp_path: Path):
    alert_log = tmp_path / "alerts.log"

    code = main(["--sample", "--once", "--alert-log", str(alert_log)])

    assert code == 0
    text = alert_log.read_text(encoding="utf-8")
    assert "buy_trigger" in text
