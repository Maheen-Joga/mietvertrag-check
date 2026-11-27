"""mietcheck: flag clauses in German residential leases that are often invalid."""

from .analyze import Finding, Report, analyze
from .rules import RULES, Facts, Rule
from .text import Clause, clauses, fold

__all__ = ["Clause", "Facts", "Finding", "RULES", "Report", "Rule", "analyze", "clauses", "fold"]
__version__ = "0.1.0"
