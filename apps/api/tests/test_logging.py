import json
import os
import re
import subprocess
import sys
import urllib.request
from collections.abc import Iterable
from pathlib import Path

import pytest


def read_until_listening(output: Iterable[str]) -> tuple[list[str], str]:
    lines: list[str] = []
    for line in output:
        lines.append(line)
        if address := re.search(r"running on (http://[\d.]+:\d+)", line):
            return lines, address[1]
    pytest.fail(f"Server exited before listening:\n{''.join(lines)}")


def test_server_writes_every_log_line_as_json(tmp_path: Path, migrated_database_url: str) -> None:
    server = subprocess.Popen(
        [
            *(sys.executable, "-m", "uvicorn"),
            *("--factory", "flashcards_api.main:create_app"),
            *("--port", "0"),
        ],
        cwd=tmp_path,
        env={
            **os.environ,
            "ENVIRONMENT": "ci",
            "DATABASE_URL": migrated_database_url,
            "PYTHONUNBUFFERED": "1",
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert server.stdout is not None
    try:
        startup_lines, base_url = read_until_listening(server.stdout)
        with urllib.request.urlopen(f"{base_url}/api/health", timeout=5):
            pass
    finally:
        server.terminate()
        remaining_output, _ = server.communicate(timeout=10)
    lines = startup_lines + remaining_output.splitlines()

    entries: list[dict[str, str]] = [json.loads(line) for line in lines]
    assert any("/api/health" in entry["event"] for entry in entries)
    for entry in entries:
        assert entry["environment"] == "ci"
        assert entry["level"] == "info"
        assert entry["timestamp"].endswith("Z")
