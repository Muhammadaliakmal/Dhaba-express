import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const source = readFileSync(new URL("../src/lib/api.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
});
process.env.NEXT_PUBLIC_API_URL ??= "http://localhost:8000";
const { api, ApiRequestError, isTemporaryApiFailure } = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

function deferred() {
  let resolve;
  const promise = new Promise((finish) => { resolve = finish; });
  return { promise, resolve };
}

function browserSession(testContext) {
  const entries = new Map();
  const globals = {
    window: {},
    localStorage: {
      getItem: (name) => entries.get(name) ?? null,
      setItem: (name, value) => entries.set(name, value),
    },
  };
  for (const [name, value] of Object.entries(globals)) {
    const previous = Object.getOwnPropertyDescriptor(globalThis, name);
    Object.defineProperty(globalThis, name, { value, configurable: true });
    testContext.after(() => {
      if (previous) Object.defineProperty(globalThis, name, previous);
      else Reflect.deleteProperty(globalThis, name);
    });
  }
  return (access, refresh) => {
    entries.set("access_token", access);
    entries.set("refresh_token", refresh);
  };
}

test("an expired write is not retried after another account signs in", async (t) => {
  const signIn = browserSession(t);
  signIn("access-first", "refresh-first");
  const response = deferred();
  const fetch = t.mock.method(globalThis, "fetch", () => response.promise);

  const mutation = api.cancelOrder("first-order");
  signIn("access-second", "refresh-second");
  response.resolve(Response.json({ detail: "Session expired" }, { status: 401 }));

  await assert.rejects(mutation, { status: 401 });
  assert.equal(fetch.mock.callCount(), 1);
  assert.equal(localStorage.getItem("access_token"), "access-second");
});

test("requests for one signed-in session share renewal and retry with its updated token", async (t) => {
  const signIn = browserSession(t);
  signIn("access-old", "refresh-current");
  const refresh = deferred();
  const renewalStarted = deferred();
  const authorizations = [];
  let renewals = 0;
  t.mock.method(globalThis, "fetch", async (url, options) => {
    if (url.endsWith("/auth/refresh-token")) {
      renewals++;
      assert.equal(JSON.parse(options.body).refresh_token, "refresh-current");
      renewalStarted.resolve();
      return refresh.promise;
    }
    const authorization = options.headers.get("Authorization");
    authorizations.push(authorization);
    return authorization === "Bearer access-new" ? Response.json({ id: "current-user" })
      : Response.json({ detail: "Session expired" }, { status: 401 });
  });

  const first = api.profile();
  const second = api.profile();
  await renewalStarted.promise;
  refresh.resolve(Response.json({ access_token: "access-new" }));
  assert.deepEqual(await Promise.all([first, second]), [{ id: "current-user" }, { id: "current-user" }]);
  assert.equal(renewals, 1);
  assert.deepEqual(authorizations, ["Bearer access-old", "Bearer access-old", "Bearer access-new", "Bearer access-new"]);
});

test("an old renewal cannot overwrite the new account or replay the old request", async (t) => {
  const signIn = browserSession(t);
  signIn("access-first", "refresh-first");
  const refresh = deferred();
  const renewalStarted = deferred();
  const fetch = t.mock.method(globalThis, "fetch", async (url) => {
    if (url.endsWith("/auth/refresh-token")) {
      renewalStarted.resolve();
      return refresh.promise;
    }
    return Response.json({ detail: "Session expired" }, { status: 401 });
  });

  const request = api.profile();
  await renewalStarted.promise;
  signIn("access-second", "refresh-second");
  refresh.resolve(Response.json({ access_token: "access-first-renewed" }));
  await assert.rejects(request, { status: 401 });
  assert.equal(localStorage.getItem("access_token"), "access-second");
  assert.equal(fetch.mock.callCount(), 2);
});

test("tracking retries temporary API failures without retrying authorization denials", () => {
  assert.equal(isTemporaryApiFailure(new TypeError("Network unavailable")), true);
  for (const status of [429, 502, 503]) assert.equal(isTemporaryApiFailure(new ApiRequestError("Retry", status)), true);
  for (const status of [400, 401, 403, 404]) assert.equal(isTemporaryApiFailure(new ApiRequestError("Denied", status)), false);
});

test("production client refuses to fall back to localhost without configuration", async () => {
  const previousApiUrl = process.env.NEXT_PUBLIC_API_URL;
  const previousNodeEnv = process.env.NODE_ENV;
  delete process.env.NEXT_PUBLIC_API_URL;
  process.env.NODE_ENV = "production";
  try {
    const productionModule = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}#production`);
    assert.equal(productionModule.API_BASE_URL, "");
    await assert.rejects(productionModule.api.profile(), { status: 503 });
  } finally {
    if (previousApiUrl === undefined) delete process.env.NEXT_PUBLIC_API_URL;
    else process.env.NEXT_PUBLIC_API_URL = previousApiUrl;
    if (previousNodeEnv === undefined) delete process.env.NODE_ENV;
    else process.env.NODE_ENV = previousNodeEnv;
  }
});
