"""Machine verification: quotes must exist in the source; numbers must come from tools or the source."""
import re
import unicodedata

from tier2.schemas import Label

TEXT_RISK = {Label.CONFIRMED_RISK, Label.CONTRADICTION_ALERT}
_NUM = re.compile(r"(?<![\w.])-?\d+(?:,\d{3})*(?:\.\d+)?")


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t)).strip().casefold()


def verify_claims(verdict, source_id, source_text, source_ts):
    """Mark each claim valid/invalid; downgrade text-risk verdicts that end with no valid claim."""
    src = norm(source_text)
    for c in verdict.claims:
        c.valid = bool(c.quote.strip()) and norm(c.quote) in src and c.timestamp == source_ts and c.source_id == source_id
    flags = []
    if any(c.valid is False for c in verdict.claims):
        flags.append("invalid_citation")
    if verdict.label in TEXT_RISK and not any(c.valid for c in verdict.claims):
        verdict.label, verdict.evidence_score = Label.INSUFFICIENT_EVIDENCE, round(verdict.evidence_score * 0.5, 3)
        flags.append("downgraded_no_valid_citation")
    return verdict, flags


def _floats(x):
    if isinstance(x, bool):
        return
    if isinstance(x, (int, float)):
        yield float(x)
    elif isinstance(x, dict):
        for v in x.values():
            yield from _floats(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _floats(v)


def numbers_in(text: str):
    return [(float(m.group().replace(",", "")), len(m.group().split(".")[1]) if "." in m.group() else 0)
            for m in _NUM.finditer(text)]


def check_numbers(narrative: str, tool_outputs, source_texts=()):
    """Return numbers in `narrative` that match no tool output (also x100 for percentages) and no source number."""
    allowed = set(_floats(tool_outputs))
    allowed |= {v * 100 for v in list(allowed)}
    for s in source_texts:
        allowed |= {v for v, _ in numbers_in(s)}
    bad = []
    for v, dec in numbers_in(narrative):
        tol = 0.5 * 10 ** -dec + 1e-9
        if not any(abs(a - v) <= tol for a in allowed):
            bad.append(v)
    return bad
