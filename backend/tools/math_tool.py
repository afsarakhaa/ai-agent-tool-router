"""Math Tool — safe expression evaluation via sympy (never raw ``eval()``).

The tool turns a natural-language math query into a sympy-parseable
expression, evaluates it, and returns a ``"<expression> = <result>"`` string.

Supported: ``+ - * / ** %``, ``sqrt()``, "X% of Y", "to the power of",
"squared"/"cubed", "divided by"/"times"/"plus"/"minus", and basic algebra.
"""

import re

from sympy import sympify
from sympy.core.sympify import SympifyError

# --- Natural-language patterns handled before generic extraction -------------

# "15% of 200" / "15 percent of 200"  ->  display "15% of 200", eval "(15/100)*200"
_PERCENT_OF = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent)\s*of\s*(\d+(?:\.\d+)?)")
# "square root of 16" / "sqrt of 16"  ->  "sqrt(16)"
_SQRT_OF = re.compile(r"(?:square\s*root|sqrt)\s*of\s*(\d+(?:\.\d+)?)")
# "5 squared" -> "(5)**2", "5 cubed" -> "(5)**3"
_SQUARED = re.compile(r"(\d+(?:\.\d+)?)\s*squared\b")
_CUBED = re.compile(r"(\d+(?:\.\d+)?)\s*cubed\b")

# Word operators -> symbols (order matters: longest phrases first).
_WORD_OPS = [
    (r"\bto the power of\b", "**"),
    (r"\braised to(?: the power of)?\b", "**"),
    (r"\bpower of\b", "**"),
    (r"\bmultiplied by\b", "*"),
    (r"\bdivided by\b", "/"),
    (r"\btimes\b", "*"),
    (r"\bplus\b", "+"),
    (r"\bminus\b", "-"),
    (r"\bmodulo\b", "%"),
    (r"\bmod\b", "%"),
]

# Characters that make up an evaluable expression (plus the letters of "sqrt").
_KEEP = re.compile(r"[^0-9.+\-*/%()sqrt ]")


def _extract(query: str):
    """Return ``(display, eval_expr)`` or ``None`` if no expression is found."""
    q = query.strip().lower().replace("^", "**")

    # Percentage: keep a friendly display string.
    m = _PERCENT_OF.search(q)
    if m:
        a, b = m.group(1), m.group(2)
        return f"{a}% of {b}", f"({a}/100)*{b}"

    # Square root: "square root of 16" / "sqrt of 16".
    m = _SQRT_OF.search(q)
    if m:
        return f"sqrt({m.group(1)})", f"sqrt({m.group(1)})"

    q = _SQUARED.sub(r"(\1)**2", q)
    q = _CUBED.sub(r"(\1)**3", q)
    for pattern, replacement in _WORD_OPS:
        q = re.sub(pattern, replacement, q)

    # Drop filler words, but protect the function name "sqrt".
    q = q.replace("sqrt", "\x00")
    q = re.sub(r"[a-z]+", " ", q)
    q = q.replace("\x00", "sqrt")
    q = _KEEP.sub(" ", q)
    q = re.sub(r"\s+", " ", q).strip()

    if not re.search(r"\d", q):
        return None
    return q, q


def _format_number(value) -> str:
    """Render a sympy number cleanly (integers without a trailing ``.0``)."""
    if value.is_Integer:
        return str(value)
    f = float(value)
    if f.is_integer():
        return str(int(f))
    return f"{f:.6f}".rstrip("0").rstrip(".")


def run(query: str) -> str:
    """Evaluate the math expression in ``query`` and return a result string."""
    extracted = _extract(query)
    if not extracted:
        return "Could not extract a math expression from your query."

    display, expr_str = extracted
    try:
        expr = sympify(expr_str, evaluate=True)
    except ZeroDivisionError:
        return "Cannot divide by zero."
    except (SympifyError, SyntaxError, TypeError, ValueError):
        return "Invalid mathematical expression."

    # Keep symbolic results as-is (basic algebra, e.g. "x + x = 2*x").
    if getattr(expr, "free_symbols", set()):
        return f"{display} = {expr}"

    # Division by zero surfaces as a non-finite value (e.g. sympy's zoo/oo).
    if expr.is_finite is False:
        return "Cannot divide by zero."
    if expr.is_finite is None:  # e.g. nan
        return "Invalid mathematical expression."

    try:
        return f"{display} = {_format_number(expr)}"
    except (TypeError, ValueError):
        return "Invalid mathematical expression."
