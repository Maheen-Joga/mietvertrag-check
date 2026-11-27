from pathlib import Path

from mietcheck import analyze

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def found(text, **kw):
    """{code: level} for a contract text."""
    return {f.code: f.level for f in analyze(text, **kw).findings}


def one(clause, heading="Allgemeines", **kw):
    """Findings for a single clause under a § heading."""
    return found(f"§ 1 {heading}\n{clause}\n", **kw)
