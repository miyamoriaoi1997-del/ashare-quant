from pathlib import Path
import json

from ashare_quant.cli.run_screen import main


def test_run_screen_can_write_json_plan(tmp_path: Path):
    markdown = tmp_path / "watchlist.md"
    json_path = tmp_path / "watchlist.json"

    code = main(["--sample", "--output", str(markdown), "--json-output", str(json_path)])

    assert code == 0
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["kind"] == "ashare_watchlist"
    assert payload["items"]
    assert payload["items"][0]["code"] == "600000"
    assert payload["items"][0]["buy_above"] > 0
