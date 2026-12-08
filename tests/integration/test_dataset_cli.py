import json
import subprocess
import sys

import pymupdf


def test_pdf_cli_end_to_end(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    with pymupdf.open() as document:
        document.new_page().insert_text(
            (72, 72), "SYNTHETIC CLI TEST FIXTURE - not academic content."
        )
        document.save(raw / "fixture.pdf")
    output, report = tmp_path / "pages.jsonl", tmp_path / "report.json"
    command = [
        sys.executable,
        "-m",
        "chitti_ai.datasets.cli",
        str(raw),
        "--output",
        str(output),
        "--report",
        str(report),
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["pages_written"] == 1
    assert json.loads(output.read_text())["text"].startswith("SYNTHETIC")
    assert json.loads(report.read_text())["statistics"]["documents_processed"] == 1
    refused = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert refused.returncode == 1
    (raw / "corrupt.pdf").write_bytes(b"SYNTHETIC corrupt fixture")
    partial = subprocess.run(
        [*command, "--overwrite"], capture_output=True, text=True, timeout=10
    )
    assert partial.returncode == 2
    assert json.loads(partial.stdout)["documents_failed"] == 1
