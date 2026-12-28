"""Check configured credentials in structured values and fragmented JSON text."""
import json
import re

_ESCAPE = re.compile(r'\\(?:u[0-9a-fA-F]{4}|["\\/bfnrt])')
_PARTIAL = re.compile(r'\\(?:u[0-9a-fA-F]{0,3})?\Z')


def _cut(text, secret, streaming, depth=0):
    """Return the safe boundary in original characters, including nested escapes."""
    if depth > 16 or secret in text:
        raise ValueError
    cut = len(text)
    if streaming:
        partial = _PARTIAL.search(text)
        end = partial.start() if partial else cut
        cut = end
        for length in range(min(end, len(secret)-1), 0, -1):
            if text.endswith(secret[:length], 0, end):
                cut = end-length
                break
    if "\\" not in text:
        return cut
    # Decode one JSON layer while preserving offsets for a withheld SSE suffix.
    pieces, changes = [], []
    start = 0
    for match in _ESCAPE.finditer(text):
        pieces.extend((text[start:match.start()], json.loads('"'+match.group()+'"')))
        changes.append((match.start(), len(match.group())-1))
        start = match.end()
    if not changes:
        return cut
    pieces.append(text[start:])
    decoded_cut = _cut("".join(pieces), secret, streaming, depth+1)
    for pos, extra in changes:
        if pos >= decoded_cut:
            break
        decoded_cut += extra
    return min(cut, decoded_cut)


def safe_prefix(text, secret):
    cut = _cut(text, secret, True)
    return text[:cut], text[cut:]


def check(value, secret):
    if isinstance(value, str):
        _cut(value, secret, False)
    elif isinstance(value, dict):
        for key, item in value.items():
            check(key, secret)
            check(item, secret)
    elif isinstance(value, (list, tuple)):
        for item in value:
            check(item, secret)
