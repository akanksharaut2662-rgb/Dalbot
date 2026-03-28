import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import path from "node:path";

const extensionRoot = path.resolve(process.cwd());
const manifestPath = path.join(extensionRoot, "manifest.json");

test("manifest exists and uses Manifest V3", async () => {
  const raw = await readFile(manifestPath, "utf8");
  const manifest = JSON.parse(raw);

  assert.equal(manifest.manifest_version, 3);
  assert.ok(manifest.name);
  assert.ok(manifest.version);
});

test("manifest defines popup UI and required permissions", async () => {
  const raw = await readFile(manifestPath, "utf8");
  const manifest = JSON.parse(raw);

  assert.equal(manifest.action.default_popup, "popup.html");
  assert.ok(Array.isArray(manifest.permissions));
  assert.ok(manifest.permissions.includes("storage"));

  assert.ok(Array.isArray(manifest.host_permissions));
  assert.ok(
    manifest.host_permissions.includes("https://*.dal.ca/*") ||
      manifest.host_permissions.includes("https://*.dalhousie.ca/*") ||
      manifest.host_permissions.includes("http://localhost:3000/*")
  );
});
