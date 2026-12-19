Create `jsonpatch.py` in this directory with `apply_patch(doc, patch)` implementing JSON Patch (RFC 6902) over JSON Pointer (RFC 6901) for Python values as `json.loads` returns them (dict, list, str, int, float, bool, None).

- `patch` is a list of operation objects with `"op"` in `add`, `remove`, `replace`, `move`, `copy`, `test`, a `"path"`, and `"value"` or `"from"` where the RFC requires them.
- Return the patched document. The input `doc` and the values inside `patch` must not be modified (work on copies), and the result must not share mutable objects with `patch`.
- Operations apply in order; if any operation fails, raise `PatchError` (define it in the module as a subclass of `Exception`) and leave the caller's `doc` untouched.
- Pointer rules: `""` is the whole document; tokens are separated by `/`; `~1` decodes to `/` and `~0` to `~` (decode `~1` first, then `~0`); a non-empty pointer that does not start with `/` is an error.
- Array indexes are `0` or digits without a leading zero; `-` means "after the last element" and is valid only as the target of `add` (also for the destination of `move`/`copy`). `add` at an index inserts before that position, and an index equal to the length appends. An index out of range is an error.
- `add` to an existing object member replaces it; `add` with path `""` replaces the whole document. `remove` and `replace` need the target to exist. `test` compares by JSON equality: `1` and `1.0` are equal numbers, but `true` is not equal to `1`, and object member order does not matter.
- `move` into one of its own children (the `from` location is a proper prefix of `path`) is an error. `move` where `from` equals `path` is a no-op.
- A missing required member, an unknown `op`, or a patch that is not a list of objects is an error.

Standard library only.
