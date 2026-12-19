"""JSON Patch (RFC 6902) over JSON Pointer (RFC 6901)."""
import copy
import re

_INDEX = re.compile(r"0|[1-9][0-9]*")
_REQUIRED = {
    "add": ("path", "value"),
    "remove": ("path",),
    "replace": ("path", "value"),
    "move": ("from", "path"),
    "copy": ("from", "path"),
    "test": ("path", "value"),
}


class PatchError(Exception):
    pass


def _parse_pointer(ptr):
    if not isinstance(ptr, str):
        raise PatchError(f"pointer must be a string: {ptr!r}")
    if ptr == "":
        return []
    if not ptr.startswith("/"):
        raise PatchError(f"pointer must start with '/': {ptr!r}")
    return [t.replace("~1", "/").replace("~0", "~") for t in ptr[1:].split("/")]


def _index(container, token, allow_end):
    """Array index for token; allow_end permits '-' and len(container) (insert positions)."""
    if allow_end and token == "-":
        return len(container)
    if not _INDEX.fullmatch(token):
        raise PatchError(f"invalid array index {token!r}")
    i = int(token)
    if i > len(container) or (i == len(container) and not allow_end):
        raise PatchError(f"array index {i} out of range")
    return i


def _child(node, token):
    if isinstance(node, dict):
        if token not in node:
            raise PatchError(f"member {token!r} not found")
        return node[token]
    if isinstance(node, list):
        return node[_index(node, token, False)]
    raise PatchError(f"cannot index into {type(node).__name__} with {token!r}")


def _resolve(doc, tokens):
    for t in tokens:
        doc = _child(doc, t)
    return doc


def _add(doc, tokens, value):
    if not tokens:
        return value
    parent = _resolve(doc, tokens[:-1])
    last = tokens[-1]
    if isinstance(parent, dict):
        parent[last] = value
    elif isinstance(parent, list):
        parent.insert(_index(parent, last, True), value)
    else:
        raise PatchError(f"cannot add to {type(parent).__name__}")
    return doc


def _remove(doc, tokens):
    if not tokens:
        # shortcut: removing the root has no defined result in RFC 6902, so it is rejected
        raise PatchError("cannot remove the whole document")
    parent = _resolve(doc, tokens[:-1])
    last = tokens[-1]
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError(f"member {last!r} not found")
        return parent.pop(last)
    if isinstance(parent, list):
        return parent.pop(_index(parent, last, False))
    raise PatchError(f"cannot remove from {type(parent).__name__}")


def _replace(doc, tokens, value):
    if not tokens:
        return value
    parent = _resolve(doc, tokens[:-1])
    last = tokens[-1]
    if isinstance(parent, dict):
        if last not in parent:
            raise PatchError(f"member {last!r} not found")
        parent[last] = value
    elif isinstance(parent, list):
        parent[_index(parent, last, False)] = value
    else:
        raise PatchError(f"cannot replace in {type(parent).__name__}")
    return doc


def _json_equal(a, b):
    # bool is a subclass of int in Python, but JSON true != 1
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if type(a) is not type(b):
        return False
    return a == b


def apply_patch(doc, patch):
    if not isinstance(patch, list):
        raise PatchError("patch must be a list")
    doc = copy.deepcopy(doc)
    for op in patch:
        if not isinstance(op, dict):
            raise PatchError(f"operation must be an object: {op!r}")
        name = op.get("op")
        if not isinstance(name, str) or name not in _REQUIRED:
            raise PatchError(f"unknown op {name!r}")
        for member in _REQUIRED[name]:
            if member not in op:
                raise PatchError(f"{name} requires {member!r}")
        path = _parse_pointer(op["path"])

        if name == "add":
            doc = _add(doc, path, copy.deepcopy(op["value"]))
        elif name == "remove":
            _remove(doc, path)
        elif name == "replace":
            doc = _replace(doc, path, copy.deepcopy(op["value"]))
        elif name == "test":
            if not _json_equal(_resolve(doc, path), op["value"]):
                raise PatchError(f"test failed at {op['path']!r}")
        else:
            src = _parse_pointer(op["from"])
            if name == "move":
                if src == path:
                    _resolve(doc, src)  # from must still exist
                    continue
                if src == path[: len(src)]:
                    raise PatchError("cannot move a value into one of its children")
                value = _remove(doc, src)
            else:
                value = copy.deepcopy(_resolve(doc, src))
            doc = _add(doc, path, value)
    return doc


if __name__ == "__main__":
    def ok(doc, patch, want):
        orig = copy.deepcopy(doc)
        got = apply_patch(doc, patch)
        assert got == want, (patch, got, want)
        assert doc == orig, "input doc modified"

    def bad(doc, patch):
        orig = copy.deepcopy(doc)
        try:
            apply_patch(doc, patch)
        except PatchError:
            assert doc == orig
            return
        raise AssertionError(f"expected PatchError: {patch}")

    # RFC 6902 appendix A examples
    ok({"foo": "bar"}, [{"op": "add", "path": "/baz", "value": "qux"}], {"baz": "qux", "foo": "bar"})
    ok({"foo": ["bar", "baz"]}, [{"op": "add", "path": "/foo/1", "value": "qux"}], {"foo": ["bar", "qux", "baz"]})
    ok({"baz": "qux", "foo": "bar"}, [{"op": "remove", "path": "/baz"}], {"foo": "bar"})
    ok({"foo": ["bar", "qux", "baz"]}, [{"op": "remove", "path": "/foo/1"}], {"foo": ["bar", "baz"]})
    ok({"baz": "qux", "foo": "bar"}, [{"op": "replace", "path": "/baz", "value": "boo"}], {"baz": "boo", "foo": "bar"})
    ok({"foo": {"bar": "baz", "waldo": "fred"}, "qux": {"corge": "grault"}},
       [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}],
       {"foo": {"bar": "baz"}, "qux": {"corge": "grault", "thud": "fred"}})
    ok({"foo": ["all", "grass", "cows", "eat"]}, [{"op": "move", "from": "/foo/1", "path": "/foo/3"}],
       {"foo": ["all", "cows", "eat", "grass"]})
    ok({"baz": "qux", "foo": ["a", 2, "c"]},
       [{"op": "test", "path": "/baz", "value": "qux"}, {"op": "test", "path": "/foo/1", "value": 2}],
       {"baz": "qux", "foo": ["a", 2, "c"]})
    bad({"baz": "qux"}, [{"op": "test", "path": "/baz", "value": "bar"}])
    ok({"foo": "bar"}, [{"op": "add", "path": "/child", "value": {"grandchild": {}}}],
       {"foo": "bar", "child": {"grandchild": {}}})
    ok({"foo": "bar"}, [{"op": "add", "path": "/baz", "value": "qux", "xyz": 123}], {"foo": "bar", "baz": "qux"})
    bad({"foo": "bar"}, [{"op": "add", "path": "/baz/bat", "value": "qux"}])
    ok({"/": 9, "~1": 10}, [{"op": "test", "path": "/~01", "value": 10}], {"/": 9, "~1": 10})
    bad({"/": 9, "~1": 10}, [{"op": "test", "path": "/~01", "value": "10"}])
    ok({"foo": ["bar"]}, [{"op": "add", "path": "/foo/-", "value": ["abc", "def"]}], {"foo": ["bar", ["abc", "def"]]})

    # pointer escapes, root ops, indexes
    ok({"a/b": 1}, [{"op": "remove", "path": "/a~1b"}], {})
    ok({"m~n": 1}, [{"op": "replace", "path": "/m~0n", "value": 2}], {"m~n": 2})
    ok({"": 1}, [{"op": "replace", "path": "/", "value": 2}], {"": 2})
    ok({"a": 1}, [{"op": "add", "path": "", "value": [1]}], [1])
    ok({"a": 1}, [{"op": "replace", "path": "", "value": 5}], 5)
    ok([1, 2], [{"op": "add", "path": "/2", "value": 3}], [1, 2, 3])
    ok([1, 2], [{"op": "add", "path": "/0", "value": 0}], [0, 1, 2])
    bad([1, 2], [{"op": "add", "path": "/3", "value": 3}])
    bad([1, 2], [{"op": "add", "path": "/01", "value": 3}])
    bad([1, 2], [{"op": "add", "path": "/-1", "value": 3}])
    bad([1, 2], [{"op": "remove", "path": "/2"}])
    bad([1, 2], [{"op": "remove", "path": "/-"}])
    bad([1, 2], [{"op": "replace", "path": "/-", "value": 1}])
    bad([1, 2], [{"op": "test", "path": "/-", "value": 1}])
    bad([1, 2], [{"op": "copy", "from": "/-", "path": "/0"}])
    bad({"a": 1}, [{"op": "remove", "path": "a"}])
    bad({"a": 1}, [{"op": "remove", "path": "/b"}])
    bad({"a": 1}, [{"op": "replace", "path": "/b", "value": 1}])
    bad({"a": "str"}, [{"op": "add", "path": "/a/0", "value": 1}])
    bad({"a": 1}, [{"op": "add", "path": "/a/b", "value": 1}])

    # copy/move
    ok({"a": {"b": [1]}}, [{"op": "copy", "from": "/a", "path": "/c"}], {"a": {"b": [1]}, "c": {"b": [1]}})
    r = apply_patch({"a": {"b": [1]}}, [{"op": "copy", "from": "/a", "path": "/c"}])
    assert r["a"] is not r["c"] and r["a"]["b"] is not r["c"]["b"]
    ok([1, 2, 3], [{"op": "copy", "from": "/0", "path": "/-"}], [1, 2, 3, 1])
    ok([1, 2, 3], [{"op": "move", "from": "/0", "path": "/-"}], [2, 3, 1])
    ok({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a"}], {"a": {"b": 1}})
    bad({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a/b"}])
    bad({"a": {"b": 1}}, [{"op": "move", "from": "", "path": "/a"}])
    bad({"a": 1}, [{"op": "move", "from": "/x", "path": "/x"}])
    ok({"a": 1, "ab": {}}, [{"op": "move", "from": "/a", "path": "/ab/x"}], {"ab": {"x": 1}})
    ok({"x": {"y": 1}}, [{"op": "move", "from": "/x/y", "path": ""}], 1)

    # test equality
    ok({"a": 1}, [{"op": "test", "path": "/a", "value": 1.0}], {"a": 1})
    bad({"a": True}, [{"op": "test", "path": "/a", "value": 1}])
    bad({"a": 1}, [{"op": "test", "path": "/a", "value": True}])
    bad({"a": 0}, [{"op": "test", "path": "/a", "value": False}])
    ok({"a": {"x": 1, "y": [1, 2.0]}}, [{"op": "test", "path": "/a", "value": {"y": [1.0, 2], "x": 1}}],
       {"a": {"x": 1, "y": [1, 2.0]}})
    bad({"a": [True]}, [{"op": "test", "path": "/a", "value": [1]}])
    bad({"a": None}, [{"op": "test", "path": "/a", "value": False}])
    bad({"a": "1"}, [{"op": "test", "path": "/a", "value": 1}])
    ok([1], [{"op": "test", "path": "", "value": [1.0]}], [1])

    # malformed patches
    bad({}, {"op": "add"})
    bad({}, ["nope"])
    bad({}, [{"op": "frobnicate", "path": "/a"}])
    bad({}, [{"path": "/a", "value": 1}])
    bad({}, [{"op": "add", "path": "/a"}])
    bad({}, [{"op": "add", "value": 1}])
    bad({}, [{"op": "move", "path": "/a"}])
    bad({}, [{"op": "add", "path": 5, "value": 1}])
    ok({}, [{"op": "add", "path": "/a", "value": None}], {"a": None})

    # atomicity and no sharing with patch
    d = {"a": [1, 2]}
    bad(d, [{"op": "add", "path": "/a/-", "value": 3}, {"op": "remove", "path": "/zzz"}])
    v = {"deep": [1]}
    p = [{"op": "add", "path": "/v", "value": v}]
    r = apply_patch({}, p)
    r["v"]["deep"].append(2)
    assert v == {"deep": [1]} and p[0]["value"] is v
    r = apply_patch({}, [{"op": "add", "path": "", "value": v}])
    assert r is not v and r["deep"] is not v["deep"]
    print("jsonpatch ok")
