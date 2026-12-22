"""Architectural rule 1 and 6: a solver writes no French word, not even inside `\\text{...}` of a formula.

Words go through the locale (`text("key")`, `words("key")`). A `\\text{}` whose content is built at run time
(`\\text{{{label}}}`, a name typed by the user) is not a literal and is not read here.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "szpmath_core"
TEXT = re.compile(r"\\text\{\{?([^{}\\]*)\}")
WORD = re.compile(r"[^\W\d_]{3,}")
# Letter-words of three letters or more that are symbols and not language: none today. Add `(file, word)` with a reason.
ALLOWED: set[tuple[str, str]] = set()


def test_no_letter_word_in_a_text_command_of_a_solver():
    found = []
    for path in sorted(ROOT.rglob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            for match in TEXT.finditer(line):
                for word in WORD.findall(match.group(1)):
                    if (path.name, word) not in ALLOWED:
                        found.append(f"{path.relative_to(ROOT)}:{number}: \\text{{{word}}}")
    assert not found, "French words inside LaTeX (move them to a locale key):\n" + "\n".join(found)
