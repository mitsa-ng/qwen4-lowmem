"""JSON Patch (RFC 6902) over JSON Pointer (RFC 6901)."""

import copy


class PatchError(Exception):
    pass


def _pointer_tokens(pointer):
    if not isinstance(pointer, str):
        raise PatchError("path must be a string")
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PatchError("pointer must start with '/'")
    return [t.replace("~1", "/").replace("~0", "~") for t in pointer.split("/")[1:]]


def _index(token, length, allow_dash):
    if token == "-":
        if allow_dash:
            return length
        raise PatchError("'-' is not valid here")
    if not token.isascii() or not token.isdigit() or (len(token) > 1 and token[0] == "0"):
        raise PatchError("invalid array index %r" % token)
    idx = int(token)
    if idx > length:
        raise PatchError("index out of range")
    return idx


def _step(node, token, allow_dash=False):
    if isinstance(node, dict):
        if token not in node:
            raise PatchError("member %r not found" % token)
        return node[token]
    if isinstance(node, list):
        return node[_index(token, len(node), allow_dash)]
    raise PatchError("cannot descend into %s" % type(node).__name__)


def _parent(root, tokens):
    node = root
    for token in tokens[:-1]:
        node = _step(node, token)
    return node, tokens[-1]


def _get(root, tokens):
    node = root
    for token in tokens:
        node = _step(node, token)
    return node


def _remove(root, tokens):
    if not tokens:
        raise PatchError("cannot remove the whole document")
    parent, key = _parent(root, tokens)
    if isinstance(parent, dict):
        del parent[key]
    elif isinstance(parent, list):
        del parent[_index(key, len(parent), False)]
    else:
        raise PatchError("cannot remove from %s" % type(parent).__name__)


def _add(root, tokens, value):
    if not tokens:
        return value
    parent, key = _parent(root, tokens)
    if isinstance(parent, dict):
        parent[key] = value
    elif isinstance(parent, list):
        idx = _index(key, len(parent), True)
        parent.insert(idx, value)
    else:
        raise PatchError("cannot add to %s" % type(parent).__name__)
    return root


def _equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    if a is None and b is None:
        return True
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return False


def _require(op, key):
    try:
        return op[key]
    except KeyError:
        raise PatchError("missing %r" % key)


def apply_patch(doc, patch):
    result = copy.deepcopy(doc)
    if not isinstance(patch, list):
        raise PatchError("patch must be a list")
    for op in patch:
        if not isinstance(op, dict):
            raise PatchError("operation must be an object")
        name = op.get("op")
        if not isinstance(name, str):
            raise PatchError("missing or invalid 'op'")
        tokens = _pointer_tokens(op.get("path"))
        if name == "add":
            result = _add(result, tokens, copy.deepcopy(_require(op, "value")))
        elif name == "remove":
            _remove(result, tokens)
        elif name == "replace":
            result = _replace(result, tokens, copy.deepcopy(_require(op, "value")))
        elif name in ("move", "copy"):
            from_tokens = _pointer_tokens(_require(op, "from"))
            if name == "move":
                if from_tokens == tokens:
                    continue
                if len(from_tokens) < len(tokens) and tokens[:len(from_tokens)] == from_tokens:
                    raise PatchError("move into own child")
            value = copy.deepcopy(_get(result, from_tokens))
            if name == "move":
                _remove(result, from_tokens)
            result = _add(result, tokens, value)
        elif name == "test":
            if not _equal(_get(result, tokens), _require(op, "value")):
                raise PatchError("test failed at %r" % op["path"])
        else:
            raise PatchError("unknown op %r" % name)
    return result


def _replace(result, tokens, value):
    if not tokens:
        return value
    parent, key = _parent(result, tokens)
    if isinstance(parent, dict):
        if key not in parent:
            raise PatchError("member %r not found" % key)
        parent[key] = value
    elif isinstance(parent, list):
        parent[_index(key, len(parent), False)] = value
    else:
        raise PatchError("cannot replace in %s" % type(parent).__name__)
    return result


if __name__ == "__main__":
    doc = {"a": [1, {"b": 2}], "c": True}
    assert apply_patch(doc, [{"op": "replace", "path": "/a/1/b", "value": 3}]) == {"a": [1, {"b": 3}], "c": True}
    assert doc == {"a": [1, {"b": 2}], "c": True}  # input untouched
    assert apply_patch(doc, [{"op": "add", "path": "/a/-", "value": 4}]) == {"a": [1, {"b": 2}, 4], "c": True}
    assert apply_patch(doc, [{"op": "move", "from": "/a/0", "path": "/a/1"}]) == {"a": [{"b": 2}, 1], "c": True}
    assert apply_patch(doc, [{"op": "copy", "from": "/a", "path": "/d"}])["d"] == [1, {"b": 2}]
    assert apply_patch(doc, [{"op": "test", "path": "/c", "value": True}]) == doc
    assert apply_patch(doc, [{"op": "add", "path": "", "value": 5}]) == 5
    assert apply_patch(doc, [{"op": "replace", "path": "/c", "value": 1}]) == {"a": [1, {"b": 2}], "c": 1}
    for bad in (
        [{"op": "replace", "path": "/x", "value": 1}],
        [{"op": "nope", "path": "", "value": 1}],
        [{"op": "add", "path": "a", "value": 1}],
        [{"op": "add", "path": "/a/01", "value": 1}],
        [{"op": "move", "from": "/a", "path": "/a/0"}],
        [{"op": "add", "path": "/a/9", "value": 1}],
        [{"op": "remove", "path": "/c/d"}],
        {"op": "test", "path": "/c", "value": True},
        [{"op": "test", "path": "/c", "value": 1}],
    ):
        try:
            apply_patch(doc, bad)
        except PatchError:
            pass
        else:
            raise AssertionError("expected PatchError for %r" % (bad,))
    # equality rules: 1 == 1.0, True != 1, key order irrelevant
    assert apply_patch(doc, [{"op": "test", "path": "/a/1", "value": {"b": 2.0}}]) == doc
    print("ok")
