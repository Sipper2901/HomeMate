// Læs en stregkode på et foto, når browseren ikke selv kan: EAN-13, EAN-8 og de amerikanske på 12 tal.
// Hver linje i billedet laves om til bredder af sorte og hvide streger, som sammenlignes med tallenes mønstre.
const L = ["3211", "2221", "2122", "1411", "1132", "1231", "1114", "1312", "1213", "3112"].map((s) => [...s].map(Number)), G = L.map((p) => [...p].reverse());
const FIRST = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"];
// Tal med rigtigt kontrolciffer, ellers "". Den på 12 tal får et nul foran, som bar.py også gør.
export function cleanCode(text) {
  const code = String(text ?? "").replace(/[\s-]/g, ""); if (!/^(\d{8}|\d{12,14})$/.test(code)) return "";
  const sum = [...code].reverse().reduce((a, n, i) => a + +n * (i % 2 ? 3 : 1), 0); return sum % 10 ? "" : code.length === 12 ? `0${code}` : code;
}
function digit(runs, at, both) {
  const w = runs.slice(at, at + 4), sum = w[0] + w[1] + w[2] + w[3]; let best = null;
  for (const [set, list] of both ? [["L", L], ["G", G]] : [["L", L]]) for (let n = 0; n < 10; n++) { let d = 0; for (let i = 0; i < 4; i++) d += Math.abs((w[i] * 7) / sum - list[n][i]); if (!best || d < best.d) best = { n, set, d }; }
  return best.d < 1.7 ? best : null;
}
// runs[at] er en sort streg. half er antal tal på hver side af midten.
function read(runs, at, half) {
  const parts = 11 + half * 8, unit = runs.slice(at, at + parts).reduce((a, b) => a + b, 0) / (half * 14 + 11), one = (i) => runs[at + i] > unit * 0.35 && runs[at + i] < unit * 1.9, mid = 3 + half * 4;
  if (![0, 1, 2, mid, mid + 1, mid + 2, mid + 3, mid + 4, parts - 3, parts - 2, parts - 1].every(one)) return "";
  let left = "", sets = "", right = "";
  for (let i = 0; i < half; i++) { const a = digit(runs, at + 3 + i * 4, half === 6), b = digit(runs, at + mid + 5 + i * 4, false); if (!a || !b) return ""; left += a.n; sets += a.set; right += b.n; }
  if (half === 4) return cleanCode(left + right); const first = FIRST.indexOf(sets); return first < 0 ? "" : cleanCode(first + left + right);
}
export function readLine(gray) {
  const n = gray.length, sum = new Float64Array(n + 1), reach = Math.max(12, Math.round(n / 24)), runs = []; for (let i = 0; i < n; i++) sum[i + 1] = sum[i] + gray[i];
  const over = (i) => { const a = Math.max(0, i - reach), b = Math.min(n, i + reach + 1); return gray[i] - (sum[b] - sum[a]) / (b - a); };
  let from = 0, was = over(0), black = was < 0; const starts = black;
  for (let i = 1; i < n; i++) { const now = over(i); if (now < 0 !== black) { const at = i - 1 + Math.abs(was) / (Math.abs(was) + Math.abs(now) || 1); runs.push(at - from); from = at; black = !black; } was = now; }
  runs.push(n - from);
  for (const [list, first] of [[runs, starts ? 0 : 1], [[...runs].reverse(), black ? 0 : 1]]) for (const half of [6, 4]) for (let at = first; at + 11 + half * 8 <= list.length; at += 2) {
    const quiet = at ? list[at - 1] : 0, code = quiet >= list[at] * 2 && read(list, at, half); if (code) return code; // der skal være lyst før koden
  }
  return "";
}
// To linjer skal være enige, for et enkelt tilfældigt mønster kan godt ligne en kode
export function readImage({ data, width, height }) {
  const seen = {}, gray = (x, y) => { let s = 0; const i = (y * width + x) * 4; s = data[i] * 0.3 + data[i + 1] * 0.59 + data[i + 2] * 0.11; return s; };
  for (const [long, across, at] of [[width, height, (i, j) => gray(i, j)], [height, width, (i, j) => gray(j, i)]]) for (let k = 0; k < 90; k++) {
    const j = Math.round(across / 2 + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (across / 94)); if (j < 1 || j >= across - 1) continue;
    const line = new Float64Array(long); for (let i = 0; i < long; i++) line[i] = (at(i, j - 1) + at(i, j) + at(i, j + 1)) / 3;
    const code = readLine(line); if (code && (seen[code] = (seen[code] || 0) + 1) > 1) return code;
  }
  return "";
}
// Billede -> tekst. qr: også QR-koder, når browseren selv kan læse dem.
export const canReadQr = () => typeof BarcodeDetector !== "undefined";
export async function readFile(file, qr = false) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error("photo")); i.src = url; });
    if (canReadQr()) try { const hit = (await new BarcodeDetector({ formats: qr ? ["qr_code"] : ["ean_13", "ean_8", "upc_a"] }).detect(img)).map((x) => (qr ? x.rawValue : cleanCode(x.rawValue))).find(Boolean); if (hit) return hit; } catch { /* så læser vi den selv */ }
    if (qr) return "";
    for (const max of [1600, 900]) {
      const f = Math.min(1, max / Math.max(img.width, img.height)), c = document.createElement("canvas"); c.width = Math.max(1, Math.round(img.width * f)); c.height = Math.max(1, Math.round(img.height * f));
      const x = c.getContext("2d", { willReadFrequently: true }); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); const code = readImage(x.getImageData(0, 0, c.width, c.height)); if (code) return code;
    }
    return "";
  } finally { URL.revokeObjectURL(url); }
}
// Home Assistants app har sin egen scanner. Svaret kommer på appens kanal, som resten af skærmen også lytter på,
// så vi kigger kun med og sender alt videre.
export const appScanner = (hass) => { const app = hass?.auth?.external; return app?.config?.hasBarCodeScanner ? app : null; };
export function scanWithApp(app, title, description, other) {
  return new Promise((ok) => {
    const before = window.externalBus; if (typeof before !== "function") return ok({ aborted: true });
    const done = (x) => { if (window.externalBus === peek) window.externalBus = before; ok(x); };
    const peek = (msg) => { before(msg); if (msg?.command === "bar_code/scan_result") { app.fireMessage({ type: "bar_code/close" }); done({ text: String(msg.payload?.rawValue ?? "") }); } else if (msg?.command === "bar_code/aborted") done({ aborted: true, other: msg.payload?.reason === "alternative_options" }); };
    window.externalBus = peek; app.fireMessage({ type: "bar_code/scan", payload: { title, description, alternative_option_label: other } });
  });
}
