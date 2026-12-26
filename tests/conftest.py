"""Shared access to site/model.js, run under Node so tests cover the file the page uses."""

import json
import subprocess
from pathlib import Path

import pytest

SITE = Path(__file__).parent.parent / "site"


@pytest.fixture(scope="session")
def js():
    def run(expression: str):
        source = (SITE / "model.js").read_text()
        code = f"{source}\nconsole.log(JSON.stringify((() => {{ {expression} }})()))"
        out = subprocess.run(
            ["node", "-e", code], capture_output=True, text=True, check=True
        )
        return json.loads(out.stdout)

    return run
