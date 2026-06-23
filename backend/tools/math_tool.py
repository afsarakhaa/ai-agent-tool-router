"""Math Tool — safe expression evaluation via SymPy (never raw ``eval()``).

Turns a natural-language math query into a SymPy-parseable expression and
evaluates it. Per SymPy's own guidance, user input is parsed with
``parse_expr`` and a **restricted namespace** (only numbers, the basic
operators, and ``sqrt`` are reachable) rather than ``sympify``/``eval`` — so no
arbitrary names or functions can be evaluated.

Supported: ``+ - * / ** %``, ``sqrt()``, "X% of Y", "to the power of",
"squared"/"cubed", "divided by"/"times"/"plus"/"minus".

``evaluate()`` returns ``None`` when there is nothing to compute (no expression,
a bare number, or an unparseable string); callers can then escalate to the LLM.
``run()`` is the user-facing wrapper with a friendly fallback message.
"""

import re
from tokenize import TokenError

from sympy import Float, Integer, Rational, Symbol, sqrt
from sympy.core.sympify import SympifyError
from sympy.parsing.sympy_parser import parse_expr, standard_transformations

# Restricted namespace given to the parser: the number/symbol constructors its
# transformations need, plus sqrt as the only callable. No other SymPy function
# is reachable, and the input is already whitelisted to digits/operators/sqrt.
_ALLOWED_NAMES = {
    "Integer": Integer,
    "Float": Float,
    "Rational": Rational,
    "Symbol": Symbol,
    "sqrt": sqrt,
}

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
# A bare number (optionally signed/decimal) is not a calculation.
_LONE_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _extract(query: str):
    """Return ``(display, eval_expr)`` or ``None`` if no real expression is found."""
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
    # A bare number ("100", "-5") is not something to "calculate".
    if _LONE_NUMBER.fullmatch(q.replace(" ", "")):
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


def evaluate(query: str):
    """Evaluate the math in ``query``.

    Returns the result string (including "Cannot divide by zero." for a valid
    division by zero), or ``None`` when there is nothing computable — letting
    the caller escalate to the LLM.
    """
    extracted = _extract(query)
    if not extracted:
        return None

    display, expr_str = extracted
    try:
        # parse_expr with a restricted namespace — the safe path for user input.
        expr = parse_expr(
            expr_str,
            global_dict=_ALLOWED_NAMES,
            transformations=standard_transformations,
            evaluate=True,
        )
    except ZeroDivisionError:
        return "Cannot divide by zero."
    except (SympifyError, SyntaxError, TokenError, TypeError, ValueError):
        return None

    # Division by zero surfaces as a non-finite value (e.g. sympy's zoo/oo).
    if expr.is_finite is False:
        return "Cannot divide by zero."
    if expr.is_finite is None:  # e.g. nan / symbolic
        return None

    try:
        return f"{display} = {_format_number(expr)}"
    except (TypeError, ValueError):
        return None


def run(query: str) -> str:
    """User-facing wrapper: a friendly message when nothing is computable."""
    return evaluate(query) or "Could not extract a math expression from your query."
