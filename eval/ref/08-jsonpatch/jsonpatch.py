import copy


class PatchError(Exception):
    pass


MISSING = object()


def _tokens(pointer):
    if not isinstance(pointer, str):
        raise PatchError("pointer")
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PatchError("pointer")
    return [t.replace("~1", "/").replace("~0", "~") for t in pointer[1:].split("/")]


def _index(tok, n, allow_end):
    if tok == "-":
        if allow_end:
            return n
        raise PatchError("index")
    if not tok.isascii() or not tok.isdigit() or (len(tok) > 1 and tok[0] == "0"):
        raise PatchError("index")
    i = int(tok)
    if i > n or (i == n and not allow_end):
        raise PatchError("index")
    return i


def _get(doc, toks):
    for t in toks:
        if isinstance(doc, dict):
            if t not in doc:
                raise PatchError("missing")
            doc = doc[t]
        elif isinstance(doc, list):
            doc = doc[_index(t, len(doc), False)]
        else:
            raise PatchError("missing")
    return doc


def _add(doc, toks, value):
    if not toks:
        return value
    parent = _get(doc, toks[:-1])
    if isinstance(parent, dict):
        parent[toks[-1]] = value
    elif isinstance(parent, list):
        parent.insert(_index(toks[-1], len(parent), True), value)
    else:
        raise PatchError("parent")
    return doc


def _remove(doc, toks):
    if not toks:
        raise PatchError("root")
    parent = _get(doc, toks[:-1])
    if isinstance(parent, dict):
        if toks[-1] not in parent:
            raise PatchError("missing")
        return parent.pop(toks[-1])
    if isinstance(parent, list):
        return parent.pop(_index(toks[-1], len(parent), False))
    raise PatchError("parent")


def _equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return a == b


def apply_patch(doc, patch):
    if not isinstance(patch, list):
        raise PatchError("patch")
    doc = copy.deepcopy(doc)
    for op in patch:
        if not isinstance(op, dict) or "op" not in op or "path" not in op:
            raise PatchError("operation")
        kind, toks = op["op"], _tokens(op["path"])
        if kind in ("add", "replace", "test") and "value" not in op:
            raise PatchError("value")
        if kind in ("move", "copy") and "from" not in op:
            raise PatchError("from")
        if kind == "add":
            doc = _add(doc, toks, copy.deepcopy(op["value"]))
        elif kind == "remove":
            _remove(doc, toks)
        elif kind == "replace":
            if not toks:
                doc = copy.deepcopy(op["value"])
            else:
                _get(doc, toks)
                parent = _get(doc, toks[:-1])
                key = toks[-1] if isinstance(parent, dict) else _index(toks[-1], len(parent), False)
                parent[key] = copy.deepcopy(op["value"])
        elif kind == "test":
            if not _equal(_get(doc, toks), op["value"]):
                raise PatchError("test")
        elif kind == "move":
            src = _tokens(op["from"])
            if src == toks:
                _get(doc, src)
                continue
            if toks[:len(src)] == src:
                raise PatchError("move into child")
            doc = _add(doc, toks, _remove(doc, src))
        elif kind == "copy":
            doc = _add(doc, toks, copy.deepcopy(_get(doc, _tokens(op["from"]))))
        else:
            raise PatchError("op")
    return doc
