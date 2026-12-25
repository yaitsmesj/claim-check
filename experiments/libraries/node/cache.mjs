// Connects three caches from npm to the names used by the cache pack. Usage: node cache.mjs <library>
import readline from "node:readline";

let now = 1_000_000;
Date.now = () => now;
globalThis.performance = { now: () => now };

const lines = {
  "node-cache": async () => {
    const { default: NodeCache } = await import("node-cache");
    const c = new NodeCache({ checkperiod: 0 });
    return { set: (k, v, s) => c.set(k, v, s), get: (k) => c.get(k), delete: (k) => c.del(k), reset: () => c.flushAll() };
  },
  "lru-cache": async () => {
    const { LRUCache } = await import("lru-cache");
    const c = new LRUCache({ max: 1000, ttlResolution: 0 });
    return { set: (k, v, s) => c.set(k, v, { ttl: s * 1000 }), get: (k) => c.get(k), delete: (k) => c.delete(k), reset: () => c.clear() };
  },
  "memory-cache": async () => {
    const { default: m } = await import("memory-cache");
    const c = new m.Cache();
    return { set: (k, v, s) => c.put(k, v, s * 1000), get: (k) => c.get(k), delete: (k) => c.del(k), reset: () => c.clear() };
  },
};
const cache = await lines[process.argv[2]]();
cache.advance = (s) => { now += s * 1000; };

for await (const line of readline.createInterface({ input: process.stdin })) {
  const { call, args } = JSON.parse(line);
  try {
    const value = cache[call](...args);
    console.log(JSON.stringify({ value: call === "get" ? value ?? null : null }));
  } catch (e) {
    console.log(JSON.stringify({ error: e.name, message: e.message }));
  }
}
