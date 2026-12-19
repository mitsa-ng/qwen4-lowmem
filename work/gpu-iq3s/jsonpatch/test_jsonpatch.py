import copy
from jsonpatch import PatchError, apply_patch


def ok(doc, patch, expected):
    result = apply_patch(doc, patch)
    assert result == expected, f"{result!r} != {expected!r}"


def fails(doc, patch):
    try:
        apply_patch(doc, patch)
    except PatchError:
        return
    raise AssertionError(f"expected PatchError for {patch!r}")


# basics
ok({"a": 1}, [{"op": "add", "path": "/b", "value": 2}], {"a": 1, "b": 2})
ok({"a": 1}, [{"op": "add", "path": "/a", "value": 2}], {"a": 2})  # add replaces member
ok({"a": 1}, [{"op": "replace", "path": "/a", "value": 2}], {"a": 2})
ok({"a": {"b": [1, 2]}}, [{"op": "add", "path": "/a/b/1", "value": 9}],
   {"a": {"b": [1, 9, 2]}})
ok([1, 2, 3], [{"op": "add", "path": "/-", "value": 4}], [1, 2, 3, 4])
ok([1, 2], [{"op": "add", "path": "/2", "value": 3}], [1, 2, 3])
ok({"a": 1}, [{"op": "remove", "path": "/a"}], {})
ok([1, 2], [{"op": "remove", "path": "/0"}], [2])
ok(1, [{"op": "replace", "path": "", "value": {"x": 1}}], {"x": 1})
ok({"a": 1}, [{"op": "add", "path": "", "value": [1]}], [1])

# pointer escaping: ~1 -> /, ~0 -> ~, decode ~1 first
ok({"a/b": 1}, [{"op": "replace", "path": "/a~1b", "value": 2}], {"a/b": 2})
ok({"a~b": 1}, [{"op": "replace", "path": "/a~0b", "value": 2}], {"a~b": 2})
ok({"a~1b": 1}, [{"op": "replace", "path": "/a~01b", "value": 2}], {"a~1b": 2})
ok({"": 1}, [{"op": "replace", "path": "/", "value": 2}], {"": 2})

# test op
ok({"a": 1}, [{"op": "test", "path": "/a", "value": 1.0}], {"a": 1})
fails({"a": 1}, [{"op": "test", "path": "/a", "value": True}])
fails({"a": 1}, [{"op": "test", "path": "/a", "value": 2}])
ok({"a": 1}, [{"op": "test", "path": "", "value": {"a": 1}}], {"a": 1})

# move / copy
ok({"a": {"b": 1}, "c": 2}, [{"op": "move", "from": "/a/b", "path": "/d"}],
   {"a": {}, "c": 2, "d": 1})
ok({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a"}], {"a": {"b": 1}})
fails({"a": {"b": {"c": 1}}}, [{"op": "move", "from": "/a", "path": "/a/b/c"}])
fails({"a": {"b": 1}, "c": 2}, [{"op": "move", "from": "/missing", "path": "/d"}])
ok({"a": [1, {"x": 1}]}, [{"op": "copy", "from": "/a/1", "path": "/a/-"}],
   {"a": [1, {"x": 1}, {"x": 1}]})
ok({"a": 1}, [{"op": "move", "from": "/a", "path": ""}], 1)  # move to root

# errors
fails({"a": 1}, [{"op": "bogus", "path": "/a"}])
fails({"a": 1}, [{"op": "add", "path": "a"}])  # no leading slash
fails({"a": 1}, [{"op": "replace", "path": "/missing", "value": 1}])
fails({"a": 1}, [{"op": "remove", "path": "/missing"}])
fails({"a": [1]}, [{"op": "add", "path": "/a/5", "value": 0}])
fails({"a": [1]}, [{"op": "remove", "path": "/a/1"}])
fails({"a": [1]}, [{"op": "add", "path": "/a/-01", "value": 0}])
fails({"a": [1]}, [{"op": "add", "path": "/a/01", "value": 0}])
fails({"a": [1]}, [{"op": "replace", "path": "/a/01", "value": 0}])
fails({"a": {"b": 1}}, "not a list")
fails({"a": 1}, ["not an object"])
fails({"a": 1}, [{"path": "/a", "value": 1}])  # missing op
fails({"a": 1}, [{"op": "add", "path": "/a"}])  # missing value
fails({"a": 1}, [{"op": "copy", "path": "/a"}])  # missing from
fails({"a": [1]}, [{"op": "test", "path": "/-", "value": 1}])  # '-' not existing

# mutation isolation
doc = {"a": {"b": [1]}}
patch = [{"op": "add", "path": "/c", "value": {"d": [2]}}]
doc_snapshot, patch_snapshot = copy.deepcopy(doc), copy.deepcopy(patch)
result = apply_patch(doc, patch)
assert doc == doc_snapshot and patch == patch_snapshot
result["c"]["d"].append(3)
assert patch[0]["value"] == {"d": [2]}
try:
    apply_patch({"a": 1}, [{"op": "add", "path": "/x", "value": 1},
                           {"op": "replace", "path": "/missing", "value": 2}])
except PatchError:
    pass
assert doc == {"a": {"b": [1]}}  # failed patch left caller doc untouched

# sequential ops see earlier results
ok({"a": 1}, [{"op": "add", "path": "/b", "value": 2},
              {"op": "test", "path": "/b", "value": 2}], {"a": 1, "b": 2})

print("all tests passed")
