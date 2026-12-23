"""The documents: what a reader would take for a loose end."""

import re
from pathlib import Path

import pytest

DOCS = sorted(Path(__file__).parent.parent.joinpath("docs").glob("*.md"))
METHOD = Path(__file__).parent.parent / "docs" / "METHOD.md"


def paragraphs(text):
    """(line number, first line) of each block that follows an empty line, outside code fences."""
    fenced, before = False, ""
    for number, line in enumerate(text.split("\n"), 1):
        if line.strip().startswith("```"):
            fenced = not fenced
        elif not fenced and before.strip() == "" and line.strip():
            yield number, line
        before = line


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_no_paragraph_begins_in_lower_case(path):
    wrong = [f"{number}: {line[:60]}" for number, line in paragraphs(path.read_text()) if re.match(r"[a-z`]", line)]
    assert not wrong, wrong


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_every_row_of_a_table_has_the_columns_of_its_heading(path):
    wrong, columns = [], None
    for number, line in enumerate(path.read_text().split("\n"), 1):
        row = line.strip()
        if row.startswith("|"):
            count = row.count("|") - row.count("\\|")
            columns = columns or count
            if count != columns:
                wrong.append(number)
        else:
            columns = None
    assert not wrong, wrong


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_sections_referred_to_exist(path):
    numbered = set(re.findall(r"^#+ (\d+(?:\.\d+)*)\.? ", METHOD.read_text(), re.M))
    wrong = []
    for match in re.finditer(r"[Ss]ections? ((?:\d+(?:\.\d+)*)(?:(?: to |, | and )\d+(?:\.\d+)*)*)", path.read_text()):
        wrong += [f"{match.group(0)}: {n}" for n in re.findall(r"\d+(?:\.\d+)*", match.group(1)) if n not in numbered]
    assert not wrong, wrong


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_terms(path):
    text = path.read_text()
    for term in ("short way", "long way", "Port Stanley", "Falkland"):
        assert term.lower() not in text.lower(), term
    assert not re.search(r"[−+]0\.000\b", text), "a difference that rounds to zero carries a sign"
