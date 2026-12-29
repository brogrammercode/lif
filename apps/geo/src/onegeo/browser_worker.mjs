import { spawn } from "node:child_process";
import { once } from "node:events";

const [browser, profile] = process.argv.slice(2);
const inputs = [];
let length = 0;
for await (const block of process.stdin) {
  length += block.length;
  if (length > 800_000) process.exit(2);
  inputs.push(block);
}
const { url, html } = JSON.parse(Buffer.concat(inputs).toString("utf8"));
const child = spawn(browser, [
  "--headless=new", "--no-first-run", "--no-default-browser-check",
  "--disable-background-networking", "--disable-component-update", "--disable-sync",
  "--disable-extensions", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND",
  "--remote-debugging-pipe", "--user-data-dir=" + profile, "about:blank",
], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"], windowsHide: true });

const pending = new Map();
let sequence = 0;
let eventHandler = () => {};
let input = "";
const stopped = () => {
  for (const { reject } of pending.values()) reject(new Error("Browser process stopped."));
  pending.clear();
};
child.on("error", stopped);
child.on("exit", stopped);
child.stdio[3].on("error", stopped);
child.stdio[4].on("error", stopped);
child.stdio[4].setEncoding("utf8");
child.stdio[4].on("data", (chunk) => {
  input += chunk;
  let end;
  while ((end = input.indexOf("\0")) !== -1) {
    const message = JSON.parse(input.slice(0, end));
    input = input.slice(end + 1);
    if (!message.id) {
      eventHandler(message);
      continue;
    }
    const operation = pending.get(message.id);
    if (!operation) continue;
    pending.delete(message.id);
    if (message.error) operation.reject(new Error("Browser operation rejected."));
    else operation.resolve(message.result);
  }
});

function send(method, params = {}, sessionId) {
  const id = ++sequence;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    child.stdio[3].write(JSON.stringify({ id, method, params, sessionId }) + "\0");
  });
}

const deadline = setTimeout(() => {
  stopped();
  child.kill();
  process.exit(3);
}, 14_000);

try {
  const { browserContextId } = await send("Target.createBrowserContext", { disposeOnDetach: true });
  await send("Browser.setDownloadBehavior", { behavior: "deny", browserContextId });
  const { targetId } = await send("Target.createTarget", { url: "about:blank", browserContextId });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const call = (method, params) => send(method, params, sessionId);
  await call("Page.enable");
  await call("Emulation.setScriptExecutionDisabled", { value: true });
  await call("Fetch.enable", { patterns: [{ urlPattern: "*", requestStage: "Request" }] });
  let supplied = false;
  let offScopeBlocked = 0;
  const loaded = new Promise((resolve, reject) => {
    eventHandler = ({ method, params }) => {
      if (method === "Page.loadEventFired" && supplied) resolve();
      if (method !== "Fetch.requestPaused") return;
      const { requestId, request, resourceType } = params;
      if (!supplied && resourceType === "Document" && request.method === "GET" && request.url === url) {
        supplied = true;
        call("Fetch.fulfillRequest", {
          requestId, responseCode: 200, body: html,
          responseHeaders: [
            { name: "Content-Type", value: "text/html; charset=utf-8" },
            { name: "Cache-Control", value: "no-store" },
            { name: "Content-Security-Policy", value: "default-src 'none'; form-action 'none'; base-uri 'none'; sandbox" },
          ],
        }).catch(reject);
      } else {
        offScopeBlocked += 1;
        call("Fetch.failRequest", { requestId, errorReason: "BlockedByClient" }).catch(reject);
      }
    };
  });
  const navigation = await call("Page.navigate", { url });
  if (navigation.errorText || navigation.isDownload) throw new Error("Browser navigation failed.");
  await loaded;
  const { root } = await call("DOM.getDocument", { depth: 0 });
  const { nodeIds } = await call("DOM.querySelectorAll", { nodeId: root.nodeId, selector: "table" });
  const { nodeId } = await call("DOM.querySelector", {
    nodeId: root.nodeId, selector: "input[type=password], [id*=captcha i], [name*=captcha i]",
  });
  await send("Target.disposeBrowserContext", { browserContextId });
  process.stdout.write(JSON.stringify({ table_count: nodeIds.length, challenge: !!nodeId, off_scope_blocked: offScopeBlocked }));
} catch {
  process.exitCode = 2;
} finally {
  try {
    if (child.exitCode === null) {
      child.stdio[3].write(JSON.stringify({ id: ++sequence, method: "Browser.close" }) + "\0");
      await Promise.race([once(child, "exit"), new Promise((resolve) => setTimeout(resolve, 1500))]);
    }
  } finally {
    child.kill();
    clearTimeout(deadline);
  }
}
