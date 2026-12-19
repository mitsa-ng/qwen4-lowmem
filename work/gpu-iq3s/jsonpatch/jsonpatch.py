"""JSON Patch (RFC 6902) over JSON Pointer (RFC 6901) for json.loads values."""

import copy


class PatchError(Exception):
    pass


def _decode_pointer(pointer):
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PatchError(f"pointer must be empty or start with '/': {pointer!r}")
    return [t.replace("~1", "/").replace("~0", "~") for t in pointer[1:].split("/")]


def _parse_index(token):
    """'0' or digits without a leading zero; None if invalid."""
    if token == "0" or (token.isascii() and token.isdigit() and token[0] != "0"):
        return int(token)
    return None


def _array_index(token, length, allow_dash):
    """Parse an array index token; '-' appends (only for add-style targets)."""
    if token == "-":
        if allow_dash:
            return length
        raise PatchError("'-' is only valid as an add target")
    idx = _parse_index(token)
    if idx is None:
        raise PatchError(f"invalid array index token: {token!r}")
    if idx > length:
        raise PatchError(f"array index {idx} out of range (length {length})")
    return idx


def _resolve(doc, tokens):
    """Walk to the parent of the target location; return (parent, last_token)."""
    cur = doc
    for tok in tokens[:-1]:
        if isinstance(cur, dict):
            if tok not in cur:
                raise PatchError(f"member not found: {tok!r}")
            cur = cur[tok]
        elif isinstance(cur, list):
            if tok == "-" or _parse_index(tok) is None:
                raise PatchError(f"invalid array index while descending: {tok!r}")
            idx = _parse_index(tok)
            if idx >= len(cur):
                raise PatchError(f"array index {idx} out of range")
            cur = cur[idx]
        else:
            raise PatchError("cannot descend into scalar")
    return cur, tokens[-1]


def _remove_at(doc, tokens):
    if not tokens:
        raise PatchError("cannot remove the whole document")
    parent, token = _resolve(doc, tokens)
    if isinstance(parent, dict):
        if token not in parent:
            raise PatchError(f"member not found: {token!r}")
        del parent[token]
    else:
        idx = _parse_index(token)
        if token == "-" or idx is None or idx >= len(parent):
            raise PatchError(f"invalid array index: {token!r}")
        del parent[idx]


def _get(doc, tokens):
    """Return the value at tokens; must exist."""
    if not tokens:
        return doc
    parent, token = _resolve(doc, tokens)
    if isinstance(parent, dict):
        if token not in parent:
            raise PatchError(f"member not found: {token!r}")
        return parent[token]
    if isinstance(parent, list):
        if token == "-":
            raise PatchError("'-' does not reference an existing element")
        if _parse_index(token) is None:
            raise PatchError(f"invalid array index: {token!r}")
        idx = _parse_index(token)
        if idx >= len(parent):
            raise PatchError(f"array index {idx} out of range")
        return parent[idx]
    raise PatchError("cannot descend into scalar")


def _json_eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if a is None and b is None:
        return True
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_eq(a[k], b[k]) for k in a)
    return False


def apply_patch(doc, patch):
    if not isinstance(patch, list) or any(not isinstance(op, dict) for op in patch):
        raise PatchError("patch must be a list of objects")

    doc = copy.deepcopy(doc)

    for op in patch:
        name = op.get("op")
        if name not in ("add", "remove", "replace", "move", "copy", "test"):
            raise PatchError(f"unknown or missing op: {name!r}")
        path = op.get("path")
        if not isinstance(path, str):
            raise PatchError("missing or invalid 'path'")
        tokens = _decode_pointer(path)

        if name == "test":
            if "value" not in op:
                raise PatchError("test requires 'value'")
            if not _json_eq(_get(doc, tokens), op["value"]):
                raise PatchError(f"test failed at {path!r}")
        elif name == "add":
            if "value" not in op:
                raise PatchError("add requires 'value'")
            if not tokens:
                doc = copy.deepcopy(op["value"])
                continue
            parent, token = _resolve(doc, tokens)
            if isinstance(parent, dict):
                parent[token] = copy.deepcopy(op["value"])
            elif isinstance(parent, list):
                idx = _array_index(token, len(parent), allow_dash=True)
                parent.insert(idx, copy.deepcopy(op["value"]))
            else:
                raise PatchError("cannot add into scalar")
        elif name == "replace":
            if "value" not in op:
                raise PatchError("replace requires 'value'")
            if not tokens:
                doc = copy.deepcopy(op["value"])
                continue
            parent, token = _resolve(doc, tokens)
            if isinstance(parent, dict):
                if token not in parent:
                    raise PatchError(f"member not found: {token!r}")
                parent[token] = copy.deepcopy(op["value"])
            elif isinstance(parent, list):
                idx = _array_index(token, len(parent) - 1, allow_dash=False)
                parent[idx] = copy.deepcopy(op["value"])
            else:
                raise PatchError("cannot replace into scalar")
        elif name == "remove":
            if not tokens:
                raise PatchError("cannot remove the whole document")
            _remove_at(doc, tokens)
        elif name in ("move", "copy"):
            if "from" not in op:
                raise PatchError(f"{name} requires 'from'")
            from_path = op["from"]
            if not isinstance(from_path, str):
                raise PatchError("missing or invalid 'from'")
            from_tokens = _decode_pointer(from_path)
            if name == "move" and from_tokens == tokens:
                _get(doc, from_tokens)  # must exist; moving onto itself is a no-op
                continue
            if name == "move" and len(from_tokens) < len(tokens) \
                    and from_tokens == tokens[:len(from_tokens)]:
                raise PatchError("move target is inside the moved location")
            value = _get(doc, from_tokens)
            if name == "move":
                _remove_at(doc, from_tokens)
            value = copy.deepcopy(value)
            if not tokens:
                doc = value
                continue
            parent, token = _resolve(doc, tokens)
            if isinstance(parent, dict):
                parent[token] = value
            elif isinstance(parent, list):
                idx = _array_index(token, len(parent), allow_dash=True)
                parent.insert(idx, value)
            else:
                raise PatchError("cannot add into scalar")

    return doc
