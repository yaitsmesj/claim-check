// Lets claim-check call the shop: one line of JSON in, one line of JSON out.
// The provider is a pretend one that remembers what really moved.
import readline from "node:readline";
import { Shop } from "./shop.js";

let shop, provider;

class PretendProvider {
  moved = {}; decline = false; next = 1;
  charge(order, amount) {
    if (this.decline) { this.decline = false; throw new Error("declined"); }
    this.moved[order] = (this.moved[order] ?? 0) + amount;
    return `charge-${this.next++}`;
  }
  refund(order, amount) { this.moved[order] = (this.moved[order] ?? 0) - amount; return `refund-${this.next++}`; }
}

const actions = {
  reset() { provider = new PretendProvider(); shop = new Shop(provider); },
  charge: (order, amount, key) => shop.charge(order, amount, key),
  refund: (order, amount, key) => shop.refund(order, amount, key),
  total: (order) => provider.moved[order] ?? 0,
  decline_next() { provider.decline = true; },
};

for await (const line of readline.createInterface({ input: process.stdin })) {
  const { call, args } = JSON.parse(line);
  if (!actions[call]) throw new Error(`no action called ${call}`);  // a mistake here must not look like a refusal
  try {
    console.log(JSON.stringify({ value: actions[call](...args) ?? null }));
  } catch (e) {
    console.log(JSON.stringify({ error: e.name, message: e.message }));
  }
}
