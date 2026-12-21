// 12 identical model-direct calls must cancel the agent's turn once; 11 must not; a different call resets the run
import assert from "node:assert";
const { apply, Config } = await import(process.argv[2]);
const handlers = {};
const ctx = { on: (ev, fn) => { handlers[ev] = fn; } };
apply(ctx, { thresholds: [3, 5, 8], include: [], exclude: [], restartCountAfter: [], argumentsPreviewChars: 500 });
const post = handlers["tools/post-execute"];
let cancels = 0;
const agent = { cancel: () => { cancels++; } };
const call = (name, args) => post({ agent, name, arguments: args }, { isError: false }, async () => ({}));
for (let i = 0; i < 11; i++) await call("acp_status", {});
assert.equal(cancels, 0, "no cancel before 12");
await call("acp_status", {});
assert.equal(cancels, 1, "cancel at 12");
await call("bash", { command: "ls" });
for (let i = 0; i < 5; i++) await call("acp_status", {});
assert.equal(cancels, 1, "a different call resets the run");
console.log("loop guard ok");
