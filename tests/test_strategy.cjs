"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const elements = new Map();

const context = {
  HTMLElement: class {},
  customElements: {
    get: name => elements.get(name),
    define: (name, value) => {
      assert(!elements.has(name));
      elements.set(name, value);
    },
  },
  window: {},
};

vm.createContext(context);

const code = fs.readFileSync(
  path.join(
    __dirname,
    "../custom_components/windows2mqtt/strategy.js"
  ),
  "utf8"
);

vm.runInContext(code, context);
vm.runInContext(code, context);

assert.equal(elements.size, 1);
assert.equal(context.window.customStrategies.length, 1);

const strategy = elements.get(
  "ll-strategy-dashboard-windows2mqtt-intelligence"
);

assert(strategy);

async function main() {
  let called = false;

  const response = {
    views: [{title: "Overview"}],
  };

  const result = await strategy.generate({}, {
    callWS: async message => {
      called = true;

      assert.equal(
        message.type,
        "windows2mqtt/dashboard"
      );

      return response;
    },
  });

  assert(called);
  assert.equal(result, response);

  const error = await strategy.generate({}, {
    callWS: async () => {
      throw new Error("Unauthorized");
    },
  });

  assert.equal(error.views[0].path, "setup");

  const invalid = await strategy.generate({}, {
    callWS: async () => null,
  });

  assert.equal(invalid.views[0].path, "setup");

  console.log("PASS: Native strategy registration");
  console.log("PASS: Duplicate resource load");
  console.log("PASS: WebSocket configuration");
  console.log("PASS: Authorization failure fallback");
  console.log("PASS: Invalid response fallback");
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
