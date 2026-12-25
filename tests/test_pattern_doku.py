"""Die Token-Angaben der Baustein-Doku nennen nur Tokens, die es gibt."""

import re
from pathlib import Path

import pytest

from mn_design_system import TOKENS

PATTERNS = (
    Path(__file__).resolve().parents[1]
    / "mn_design_system"
    / "components"
    / "_patterns"
)


@pytest.mark.parametrize("datei", sorted(PATTERNS.glob("*.md")), ids=lambda p: p.stem)
def test_token_abschnitt_nennt_nur_vorhandene_tokens(datei):
    abschnitt = re.search(
        r"^## (?:Verwendete )?Tokens.*?(?=^## |\Z)",
        datei.read_text(encoding="utf-8"),
        re.DOTALL | re.MULTILINE,
    )
    if abschnitt is None:
        return
    genannt = set(
        re.findall(
            r"`((?:color|web|font|space|radius|stroke|shadow|bedien|desk)(?:\.[a-z0-9-]+)+)`",
            abschnitt[0],
        )
    )
    assert sorted(genannt - set(TOKENS)) == []
