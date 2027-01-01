"""PII (personally identifiable information) redaction: a pure function over JSON-shaped values.

The gateway applies it to tool results, resource reads and prompts (see `gateway.policies`).

E-mail matching rules:

- Local part: the whole run of RFC 5322 (Internet Message Format) atext characters (letters, digits,
  `!#$%&'*+/=?^_`{|}~-`, Unicode letters through `\\w`) and dots that ends at the `@`. The run is matched
  from its start, so the regex never starts inside it, which keeps matching linear. A run longer than the
  RFC's 64 characters is still redacted in full, and so are atext neighbours such as `?to=` in
  `?to=jane@example.com`: the redaction errs toward hiding too much of the local part.
- Domain: one or more labels of 1-63 word characters or hyphens, each followed by a dot, then a top-level
  domain (TLD) of 2-63 letters with no digits. Version specs such as `lodash@4.17.21` are therefore left
  alone.
- Combining marks count as part of the letter they follow, in the local part, the labels and the TLD.
  `\\w` does not match them, so without this an address in NFD (Normalization Form D, where `é` is `e`
  plus U+0301) or in a script that always uses marks, such as Devanagari, would stay visible. A mark
  uses one of a label's 63 characters. In the TLD a mark uses one of the 63 characters too, but it is
  not one of the two letters the TLD needs: `x@a.b` plus U+0301 is left alone, like `x@a.b`.

Out of scope:

- IP-literal domains (`user@[10.0.0.1]`) and dotless hosts (`user@localhost`).
- Quoted local parts, labels longer than 63 characters, and percent-encoded `@` (`user%40example.com`).
- Punycode TLD tails: in `jane@example.xn--p1ai` the TLD match stops at `xn`, so `--p1ai` stays visible.
- TLDs glued to digits: `jane@example.com2` keeps the trailing `2`, and `jane@example.c0m` is not
  redacted at all.

`redact` recurses through str, dict values and list items. Dict keys are schema, not data, so the plan
leaves them alone. Tuples, sets and other containers are not recursed: the input is assumed JSON-shaped.
"""

import re
import sys
import unicodedata
from typing import Any, cast

REDACTED_EMAIL = "[REDACTED:email]"


def _combining_marks() -> str:
    """Character-class ranges for every Unicode combining mark (the general categories M*)."""
    ranges: list[tuple[int, int]] = []
    for code in range(sys.maxunicode + 1):
        if not unicodedata.category(chr(code)).startswith("M"):
            continue
        if ranges and ranges[-1][1] == code - 1:
            ranges[-1] = (ranges[-1][0], code)
        else:
            ranges.append((code, code))
    return "".join(f"\\U{first:08x}-\\U{last:08x}" for first, last in ranges)


_MARKS = _combining_marks()
_WORD = rf"\w{_MARKS}"
_ATEXT = _WORD + r"!#$%&'*+/=?^`{|}~.-"
EMAIL = re.compile(
    rf"(?<![{_ATEXT}])[{_ATEXT}]++"  # local part: the full atext run, entered only at its start
    rf"@(?:[{_WORD}-]{{1,63}}+\.)+"  # domain labels, each followed by a dot
    rf"(?=[^\W\d_][{_MARKS}]*+[^\W\d_])"  # TLD: two letters at least, whatever marks the first carries
    rf"[^\W\d_](?:[^\W\d_]|[{_MARKS}]){{1,62}}+"  # and no digits, so `pkg@1.2.3` does not match
)


def redact(value: Any) -> Any:
    """Return a copy of `value` with e-mail addresses replaced by `[REDACTED:email]`.

    Recurses through str, dict values and list items; every other type is returned unchanged.
    Dict keys are left alone.
    """
    if isinstance(value, str):
        return EMAIL.sub(REDACTED_EMAIL, value)
    if isinstance(value, dict):
        return {k: redact(v) for k, v in cast(dict[Any, Any], value).items()}
    if isinstance(value, list):
        return [redact(v) for v in cast(list[Any], value)]
    return value
