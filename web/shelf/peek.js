// The staff shelf, the part that anyone may read: that a list is kept, on which day, for how many people. It holds no
// code to open the list, and it is the only file of the shelf that a tool reading anonymous answers may have.
//
//   peek()        -> null | { saved: "2026-12-23", asOf: "2026-11-30", people: 240, keys: ["department", ...] }
//                    asOf: the day the list describes; people: how many were in the company that day
//   onChange(fn)     called when another tab keeps or deletes a list
const NAME = "staff-shelf", STORE = "kept";
export const DAYS = 90;

export function db() {
  return new Promise((done, fail) => {
    const ask = indexedDB.open(NAME, 1);
    ask.onupgradeneeded = () => ask.result.createObjectStore(STORE);
    ask.onsuccess = () => { ask.result.onversionchange = () => ask.result.close(); done(ask.result); };
    ask.onerror = () => fail(ask.error);
    ask.onblocked = () => fail(new Error("blocked"));
  });
}
// One visit to the shelf: work(store) asks, and the answer of the request it returns comes back once all is written.
export async function visit(mode, work) {
  const open = await db();
  try {
    return await new Promise((done, fail) => {
      const tx = open.transaction(STORE, mode), ask = work(tx.objectStore(STORE));
      tx.oncomplete = () => done(ask?.result);
      tx.onerror = tx.onabort = () => fail(tx.error || new Error("aborted"));
    });
  } finally { open.close(); }
}

const channel = typeof indexedDB === "undefined" || typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel(NAME);
export const tell = () => channel?.postMessage("changed");
export const onChange = (fn) => channel?.addEventListener("message", fn);

// The shelf works only where the browser lets a page keep something; elsewhere it reads as empty.
export async function record(key) {
  let x;
  try { x = await visit("readonly", (s) => s.get(key)); } catch { return null; }
  if (!x) return null;
  if (!(x.expires > Date.now())) { await visit("readwrite", (s) => s.clear()).catch(() => {}); return null; }
  return x;
}
export async function peek() {
  const x = await record("list");
  return x && { saved: x.saved, asOf: x.asOf, people: x.people, keys: x.keys };
}
