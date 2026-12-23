const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(
    path.join(__dirname, "../../frontend/auth.js"),
    "utf8"
);

function createHarness({
    apiBase = "http://127.0.0.1:8000",
    initialToken = "",
    promptToken = "operator-token",
    responseStatuses = [401, 200],
} = {}) {
    const values = new Map();
    if (apiBase) {
        values.set("atul_backend_url", apiBase);
    }
    if (initialToken) {
        values.set("atul_api_token", initialToken);
    }

    const storage = {
        getItem(key) {
            return values.has(key) ? values.get(key) : null;
        },
        setItem(key, value) {
            values.set(key, String(value));
        },
        removeItem(key) {
            values.delete(key);
        },
    };

    const calls = [];
    let prompts = 0;

    const window = {
        location: { href: "http://localhost:5500/index.html" },
        prompt() {
            prompts += 1;
            return promptToken;
        },
        async fetch(input, init) {
            calls.push({ input, init });
            return { status: responseStatuses.shift() ?? 200 };
        },
    };

    const context = {
        window,
        localStorage: storage,
        sessionStorage: storage,
        URL,
        Request,
        Headers,
        Promise,
    };

    vm.runInNewContext(source, context);

    return {
        fetch: window.fetch,
        calls,
        values,
        promptCount: () => prompts,
    };
}

test("sends the bearer token only to the configured API origin", async () => {
    const harness = createHarness({
        apiBase: "http://127.0.0.1:8000",
        responseStatuses: [401, 200],
    });

    const response = await harness.fetch(
        "http://127.0.0.1:8000/api/v1/assets"
    );

    assert.equal(response.status, 200);
    assert.equal(harness.calls.length, 2);
    assert.equal(
        new Headers(harness.calls[1].init.headers).get("authorization"),
        "Bearer operator-token"
    );
    assert.equal(harness.promptCount(), 1);
    assert.equal(harness.values.get("atul_api_token"), "operator-token");
});

test("does not send a token to another origin with an API-like path", async () => {
    const harness = createHarness({
        apiBase: "http://127.0.0.1:8000",
        initialToken: "secret-operator-token",
        responseStatuses: [200],
    });

    await harness.fetch("https://third-party.example/api/v1/collect");

    assert.equal(harness.calls.length, 1);
    assert.equal(harness.calls[0].init, undefined);
    assert.equal(harness.promptCount(), 0);
});

test("does not send a token to unrelated paths on the API origin", async () => {
    const harness = createHarness({
        initialToken: "secret-operator-token",
        responseStatuses: [200],
    });

    await harness.fetch("http://127.0.0.1:8000/health");

    assert.equal(harness.calls.length, 1);
    assert.equal(harness.calls[0].init, undefined);
});

test("uses the API origin configured in local storage", async () => {
    const harness = createHarness({
        apiBase: "https://assets-api.example",
        initialToken: "secret-operator-token",
        responseStatuses: [200],
    });

    await harness.fetch("https://assets-api.example/api/v1/intelligence/dashboard");

    assert.equal(
        new Headers(harness.calls[0].init.headers).get("authorization"),
        "Bearer secret-operator-token"
    );
});
