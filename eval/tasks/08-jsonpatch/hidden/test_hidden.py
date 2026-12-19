import copy
import unittest
from jsonpatch import PatchError, apply_patch


class T(unittest.TestCase):
    def ok(self, doc, patch, want):
        d0, p0 = copy.deepcopy(doc), copy.deepcopy(patch)
        got = apply_patch(doc, patch)
        self.assertEqual(got, want)
        self.assertEqual(doc, d0, "doc was modified")
        self.assertEqual(patch, p0, "patch was modified")

    def bad(self, doc, patch):
        d0 = copy.deepcopy(doc)
        with self.assertRaises(PatchError):
            apply_patch(doc, patch)
        self.assertEqual(doc, d0, "doc was modified by a failed patch")

    def test_rfc_examples(self):
        self.ok({"foo": "bar"}, [{"op": "add", "path": "/baz", "value": "qux"}], {"baz": "qux", "foo": "bar"})
        self.ok({"foo": ["bar", "baz"]}, [{"op": "add", "path": "/foo/1", "value": "qux"}], {"foo": ["bar", "qux", "baz"]})
        self.ok({"baz": "qux", "foo": "bar"}, [{"op": "remove", "path": "/baz"}], {"foo": "bar"})
        self.ok({"foo": ["bar", "qux", "baz"]}, [{"op": "remove", "path": "/foo/1"}], {"foo": ["bar", "baz"]})
        self.ok({"baz": "qux", "foo": "bar"}, [{"op": "replace", "path": "/baz", "value": "boo"}], {"baz": "boo", "foo": "bar"})
        self.ok({"foo": {"bar": "baz", "waldo": "fred"}, "qux": {"corge": "grault"}},
                [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}],
                {"foo": {"bar": "baz"}, "qux": {"corge": "grault", "thud": "fred"}})
        self.ok({"foo": ["all", "grass", "cows", "eat"]}, [{"op": "move", "from": "/foo/1", "path": "/foo/3"}],
                {"foo": ["all", "cows", "eat", "grass"]})
        self.ok({"foo": "bar"}, [{"op": "add", "path": "/child", "value": {"grandchild": {}}}],
                {"foo": "bar", "child": {"grandchild": {}}})
        self.ok({"foo": ["bar"]}, [{"op": "add", "path": "/foo/-", "value": ["abc", "def"]}], {"foo": ["bar", ["abc", "def"]]})
        self.bad({"foo": "bar"}, [{"op": "add", "path": "/baz/bat", "value": "qux"}])
        self.bad({"baz": "qux"}, [{"op": "test", "path": "/baz", "value": "bar"}])

    def test_pointer_escapes(self):
        doc = {"/": 9, "~1": 10, "a/b": 1, "m~n": 2, "": 3, " ": 4}
        self.ok(doc, [{"op": "test", "path": "/~1", "value": 9}, {"op": "test", "path": "/~01", "value": 10},
                      {"op": "test", "path": "/a~1b", "value": 1}, {"op": "test", "path": "/m~0n", "value": 2},
                      {"op": "test", "path": "/", "value": 3}, {"op": "test", "path": "/ ", "value": 4}], doc)
        self.bad(doc, [{"op": "test", "path": "a~1b", "value": 1}])

    def test_root(self):
        self.ok({"a": 1}, [{"op": "add", "path": "", "value": [1, 2]}], [1, 2])
        self.ok({"a": 1}, [{"op": "replace", "path": "", "value": None}], None)
        self.ok([1, 2], [{"op": "test", "path": "", "value": [1, 2]}], [1, 2])
        self.ok({"a": {"b": 1}}, [{"op": "copy", "from": "", "path": "/c"}], {"a": {"b": 1}, "c": {"a": {"b": 1}}})

    def test_array_indexes(self):
        self.ok([1, 2], [{"op": "add", "path": "/2", "value": 3}], [1, 2, 3])
        self.ok([1, 2], [{"op": "add", "path": "/0", "value": 0}], [0, 1, 2])
        self.bad([1, 2], [{"op": "add", "path": "/3", "value": 3}])
        self.bad([1, 2], [{"op": "add", "path": "/01", "value": 3}])
        self.bad([1, 2], [{"op": "add", "path": "/-1", "value": 3}])
        self.bad([1, 2], [{"op": "add", "path": "/x", "value": 3}])
        self.bad([1, 2], [{"op": "remove", "path": "/2"}])
        self.bad([1, 2], [{"op": "remove", "path": "/-"}])
        self.bad([1, 2], [{"op": "replace", "path": "/-", "value": 1}])
        self.bad([1, 2], [{"op": "test", "path": "/-", "value": 1}])
        self.bad([1, 2], [{"op": "copy", "from": "/-", "path": "/0"}])
        self.ok([1, 2], [{"op": "copy", "from": "/0", "path": "/-"}], [1, 2, 1])
        self.ok({"1": "x"}, [{"op": "replace", "path": "/1", "value": "y"}], {"1": "y"})

    def test_existence(self):
        self.bad({"a": 1}, [{"op": "remove", "path": "/b"}])
        self.bad({"a": 1}, [{"op": "replace", "path": "/b", "value": 2}])
        self.bad({"a": 1}, [{"op": "move", "from": "/b", "path": "/c"}])
        self.bad({"a": 1}, [{"op": "copy", "from": "/b", "path": "/c"}])
        self.bad({"a": 1}, [{"op": "add", "path": "/a/b", "value": 2}])
        self.ok({"a": 1}, [{"op": "add", "path": "/a", "value": 2}], {"a": 2})

    def test_test_equality(self):
        self.ok({"a": 1}, [{"op": "test", "path": "/a", "value": 1.0}], {"a": 1})
        self.bad({"a": 1}, [{"op": "test", "path": "/a", "value": True}])
        self.bad({"a": False}, [{"op": "test", "path": "/a", "value": 0}])
        self.bad({"a": [1, True]}, [{"op": "test", "path": "/a", "value": [1, 1]}])
        self.ok({"a": {"x": 1, "y": [None]}}, [{"op": "test", "path": "/a", "value": {"y": [None], "x": 1}}],
                {"a": {"x": 1, "y": [None]}})
        self.bad({"a": [1, 2]}, [{"op": "test", "path": "/a", "value": [2, 1]}])
        self.bad({"a": None}, [{"op": "test", "path": "/b", "value": None}])
        self.bad({"a": "1"}, [{"op": "test", "path": "/a", "value": 1}])

    def test_move_copy(self):
        self.bad({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a/b"}])
        self.bad({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a/c/d"}])
        self.ok({"a": {"b": 1}}, [{"op": "move", "from": "/a", "path": "/a"}], {"a": {"b": 1}})
        self.ok({"a": {"b": 1}, "ab": 2}, [{"op": "move", "from": "/a", "path": "/ab"}], {"ab": {"b": 1}})
        self.ok({"a": [1, 2, 3]}, [{"op": "move", "from": "/a/0", "path": "/a/-"}], {"a": [2, 3, 1]})
        got = apply_patch({"a": {"b": [1]}}, [{"op": "copy", "from": "/a", "path": "/c"}])
        got["c"]["b"].append(2)
        self.assertEqual(got["a"], {"b": [1]})

    def test_no_sharing_and_atomic(self):
        value = {"k": [1]}
        patch = [{"op": "add", "path": "/x", "value": value}]
        got = apply_patch({}, patch)
        got["x"]["k"].append(2)
        self.assertEqual(value, {"k": [1]})
        doc = {"a": [1, 2, 3]}
        self.bad(doc, [{"op": "remove", "path": "/a/0"}, {"op": "replace", "path": "/zzz", "value": 1}])

    def test_malformed(self):
        for patch in ([{"op": "add", "path": "/a"}], [{"op": "move", "path": "/a"}], [{"path": "/a", "value": 1}],
                      [{"op": "frob", "path": "/a", "value": 1}], [{"op": "remove"}], ["remove"], {"op": "remove", "path": "/a"},
                      [{"op": "copy", "path": "/b"}], [{"op": "test", "path": "/a"}]):
            self.bad({"a": 1}, patch)

    def test_sequence(self):
        self.ok({"a": [], "n": 0},
                [{"op": "add", "path": "/a/-", "value": 1}, {"op": "add", "path": "/a/-", "value": 2},
                 {"op": "test", "path": "/a/1", "value": 2}, {"op": "copy", "from": "/a", "path": "/b"},
                 {"op": "remove", "path": "/a/0"}, {"op": "replace", "path": "/n", "value": {"deep": [None]}},
                 {"op": "move", "from": "/n/deep/0", "path": "/b/1"}],
                {"a": [2], "n": {"deep": []}, "b": [1, None, 2]})


if __name__ == "__main__":
    unittest.main()
