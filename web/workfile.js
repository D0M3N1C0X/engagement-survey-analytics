// The working file: everything on the page, saved to the person's own disk and locked with a password, so a
// survey can be put away and opened again a year later, beside the next one. AES-256-GCM with a key drawn from the password by
// PBKDF2 (SHA-256, 600,000 rounds, OWASP's 2023 figure), both from the browser's own WebCrypto. The password is not
// stored anywhere: whoever loses it loses the file.
const FORMAT = "employee-survey", VERSION = 1, ROUNDS = 600000;
export const MIN_PASSWORD = 10;

const b64 = (bytes) => { let s = ""; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s); };
const bytesOf = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
const through = async (bytes, stream) => new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());

async function keyFor(password, salt, rounds) {
  const raw = await crypto.subtle.importKey("raw", new TextEncoder().encode(password.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt, iterations: rounds }, raw,
    { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}
// The readable header is bound to the content: changing it makes the file refuse to open.
const header = (h) => new TextEncoder().encode(JSON.stringify([h.format, h.version, h.rounds]));

export async function lock(state, password) {
  if (password.length < MIN_PASSWORD) throw new Error("short");
  const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
  const h = { format: FORMAT, version: VERSION, rounds: ROUNDS };
  const packed = await through(new TextEncoder().encode(JSON.stringify(state)), new CompressionStream("gzip"));
  const data = await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: header(h) }, await keyFor(password, salt, ROUNDS), packed);
  return JSON.stringify({ ...h, salt: b64(salt), iv: b64(iv), data: b64(new Uint8Array(data)) });
}

// Throws "format", "version" or "password"; anything else would be a defect.
export async function unlock(text, password) {
  let f;
  try { f = JSON.parse(text); } catch { throw new Error("format"); }
  if (f?.format !== FORMAT || typeof f.data !== "string" || !Number.isInteger(f.rounds) || f.rounds < 100000 || f.rounds > 5000000) throw new Error("format");
  if (f.version !== VERSION) throw new Error("version");
  try {
    const packed = await crypto.subtle.decrypt({ name: "AES-GCM", iv: bytesOf(f.iv), additionalData: header(f) },
      await keyFor(password, bytesOf(f.salt), f.rounds), bytesOf(f.data));
    return JSON.parse(new TextDecoder().decode(await through(new Uint8Array(packed), new DecompressionStream("gzip"))));
  } catch { throw new Error("password"); }
}
