"""Tiny YAML subset reader (stdlib only) for request.yaml and sut/*.yaml.

Supported: comments, block mappings, block sequences (scalar / flow / mapping items), flow
collections ({k: v}, [a, b]), quoted and plain scalars, ints/floats/true/false/null.
Anything else (anchors, multi-line scalars, tags) raises YamlError with the line number.
"""
import json
import re


class YamlError(Exception):
    pass


def _strip_comment(line):
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(s):
    s = s.strip()
    if s[:1] == '"':
        return json.loads(s)
    if s[:1] == "'":
        return s[1:-1].replace("''", "'")
    if s in ("true", "false"):
        return s == "true"
    if s in ("null", "~", ""):
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+\.\d*(e-?\d+)?", s):
        return float(s)
    if s[:1] in "&*!|>":
        raise YamlError(f"unsupported YAML construct '{s}'")
    return s


def _flow(s, i):
    """Parse a flow value starting at s[i]; return (value, next index)."""
    while s[i] == " ":
        i += 1
    if s[i] in "[{":
        close, seq = ("]", []) if s[i] == "[" else ("}", {})
        i += 1
        while True:
            while s[i] == " ":
                i += 1
            if s[i] == close:
                return seq, i + 1
            if isinstance(seq, list):
                v, i = _flow(s, i)
                seq.append(v)
            else:
                m = re.compile(r"\s*([^:,{}\[\]]+?)\s*:\s").match(s, i)
                if not m:
                    raise YamlError(f"bad flow mapping near '{s[i:]}'")
                v, i = _flow(s, m.end())
                seq[_scalar(m.group(1))] = v
            while s[i] == " ":
                i += 1
            if s[i] == ",":
                i += 1
            elif s[i] != close:
                raise YamlError(f"expected ',' or '{close}' near '{s[i:]}'")
    if s[i] in "\"'":
        j = s.index(s[i], i + 1)
        return _scalar(s[i:j + 1]), j + 1
    m = re.compile(r"[^,\]}]*").match(s, i)
    return _scalar(m.group(0)), m.end()


def _value(text):
    text = text.strip()
    if text[:1] in "[{":
        v, i = _flow(text + " ", 0)
        if text[i:].strip():
            raise YamlError(f"trailing text after flow value '{text}'")
        return v
    return _scalar(text)


def _block(lines, pos, indent):
    """Parse the block at lines[pos] (all with exactly `indent`); return (value, next pos)."""
    if lines[pos][1].startswith("- ") or lines[pos][1] == "-":
        out = []
        while pos < len(lines) and lines[pos][0] == indent and lines[pos][1][:1] == "-":
            no, ind, text = lines[pos][2], lines[pos][0], lines[pos][1][1:].strip()
            if re.match(r"[^\[{\"']+?:(\s|$)", text):  # "- key: value" starts a mapping item
                sub = [(ind + 2, text, no)]
                pos += 1
                while pos < len(lines) and lines[pos][0] > indent:
                    sub.append(lines[pos])
                    pos += 1
                out.append(_block(sub, 0, ind + 2)[0])
            else:
                out.append(_value(text))
                pos += 1
        return out, pos
    out = {}
    while pos < len(lines) and lines[pos][0] == indent:
        ind, text, no = lines[pos]
        m = re.fullmatch(r"([^\[{\"'#][^:]*?|\"[^\"]*\")\s*:(\s+(.*))?", text)
        if not m:
            raise YamlError(f"line {no}: expected 'key: value'")
        key = _scalar(m.group(1))
        pos += 1
        if m.group(3) is not None and m.group(3).strip():
            out[key] = _value(m.group(3))
        elif pos < len(lines) and (lines[pos][0] > indent or
                                   (lines[pos][0] == indent and lines[pos][1][:1] == "-")):
            out[key], pos = _block(lines, pos, lines[pos][0])
        else:
            out[key] = None
    if pos < len(lines) and lines[pos][0] > indent:
        raise YamlError(f"line {lines[pos][2]}: unexpected indentation")
    return out, pos


def loads(text):
    lines = []
    for no, raw in enumerate(text.splitlines(), 1):
        if "\t" in raw[:len(raw) - len(raw.lstrip())]:
            raise YamlError(f"line {no}: tabs are not allowed")
        s = _strip_comment(raw)
        if s.strip() and s.strip() not in ("---", "..."):
            lines.append((len(s) - len(s.lstrip(" ")), s.strip(), no))
    if not lines:
        return None
    try:
        value, pos = _block(lines, 0, lines[0][0])
    except (IndexError, ValueError) as e:
        raise YamlError(f"malformed YAML: {e}") from None
    if pos != len(lines):
        raise YamlError(f"line {lines[pos][2]}: unexpected content")
    return value
