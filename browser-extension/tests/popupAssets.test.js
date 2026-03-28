import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";

const extensionRoot = path.resolve(process.cwd());

test("popup assets exist for extension UI", async () => {
  const html = await readFile(path.join(extensionRoot, "popup.html"), "utf8");
  const css = await readFile(path.join(extensionRoot, "popup.css"), "utf8");
  const js = await readFile(path.join(extensionRoot, "popup.js"), "utf8");

  assert.ok(html.includes("id=\"chatForm\""));
  assert.ok(html.includes("id=\"chatMessages\""));
  assert.ok(css.includes(".messages"));
  assert.ok(js.includes("requestChatReply"));
});
