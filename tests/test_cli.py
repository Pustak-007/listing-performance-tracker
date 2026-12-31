from pathlib import Path

from listing_tracker.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_offline_report_is_labelled_synthetic(tmp_path):
    main(["report", str(ROOT / "tokens" / "example_synthetic.yaml"), "--offline", "--out", str(tmp_path)])
    text = (tmp_path / "example_synthetic" / "report.md").read_text()
    assert "SYNTHETIC / ILLUSTRATIVE DATA" in text
    assert "MEXC `/api/v3/depth`" not in text
