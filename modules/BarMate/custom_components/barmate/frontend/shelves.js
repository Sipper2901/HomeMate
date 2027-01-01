// Hylderne og viden om vinen. Uden skærm, så det kan testes direkte med Node.
import { norm } from "./logic.js";

export const WINES = ["red", "white", "rose", "bubbles", "sweetwine"];
export const homeOf = (cat, item) => cat.cats[cat.kinds[item.kind].c]?.s || "strong";
export const isWine = (cat, item) => WINES.includes(cat.kinds[item.kind].c);

// Hylderne i rækkefølge med deres ting. Det, ingen selv har flyttet, står på sin egen hylde sidst.
export function layout(cat, saved, items) {
  const order = Object.fromEntries(Object.keys(cat.kinds).map((k, n) => [k, n])), by = new Map(items.map((i) => [i.id, i]));
  const rows = (saved || []).map((s) => ({ id: s.id, name: s.name || "", custom: !cat.shelves[s.id], ids: s.items || [], items: [] }));
  for (const id of Object.keys(cat.shelves)) if (!rows.some((r) => r.id === id)) rows.push({ id, name: "", custom: false, ids: [], items: [] });
  for (const r of rows) for (const id of r.ids) if (by.has(id)) { r.items.push(by.get(id)); by.delete(id); }
  const rest = [...by.values()].sort((a, b) => order[a.kind] - order[b.kind] || a.name.localeCompare(b.name));
  for (const i of rest) rows.find((r) => r.id === homeOf(cat, i)).items.push(i);
  return rows;
}
// Det, der gemmes: kun hylder og rækkefølge
const save = (rows) => rows.map((r) => ({ id: r.id, ...(r.name ? { name: r.name } : {}), items: r.ids }));
// Stil en ting på en hylde, foran en anden ting eller sidst. Hyldens rækkefølge ligger fast fra nu af.
export function moveItem(rows, id, to, before = "") {
  const target = rows.find((r) => r.id === to); if (!target || id === before) return save(rows);
  return save(rows.map((r) => {
    if (r !== target) return { ...r, ids: r.ids.filter((x) => x !== id) };
    const shown = r.items.map((i) => i.id), away = r.ids.filter((x) => !shown.includes(x)), ids = shown.filter((x) => x !== id), at = before ? ids.indexOf(before) : -1;
    ids.splice(at < 0 ? ids.length : at, 0, id); return { ...r, ids: [...ids, ...away.filter((x) => x !== id)] };
  }));
}
export function moveShelf(rows, id, step) {
  const list = [...rows], at = list.findIndex((r) => r.id === id), to = at + step; if (at < 0 || to < 0 || to >= list.length) return save(rows);
  [list[at], list[to]] = [list[to], list[at]]; return save(list);
}
export const renameShelf = (rows, id, name) => save(rows.map((r) => (r.id === id ? { ...r, name: name.trim() } : r)));
// En ny hylde kommer øverst, hvor man ser den
export const addShelf = (rows, id, name) => [{ id, name: name.trim(), items: [] }, ...save(rows)];
// Tingene fra en fjernet hylde går hjem til deres egen
export const dropShelf = (rows, id) => save(rows.filter((r) => r.id !== id));

const LETTER = /[\p{L}\p{N}]/u;
const has = (text, word) => { for (let at = text.indexOf(word); at >= 0; at = text.indexOf(word, at + 1)) if (!LETTER.test(text[at - 1] || " ") && !LETTER.test(text[at + word.length] || " ")) return true; return false; };
export const yearOf = (item) => item.year || +(/\b(19[5-9]\d|20[0-4]\d)\b/.exec(item.name)?.[1] || 0) || null;
// Hvad er vinen, hvad er den god til, og hvornår skal den drikkes? Det længste ord, der passer, vinder.
export function wineInfo(cat, item, now) {
  const c = cat.kinds[item.kind]?.c; if (!WINES.includes(c)) return null;
  // Navnet siger mest, så drue og kind, og til sidst landet
  let row = null, size = 0;
  for (const text of [norm(item.name), norm(`${item.grape || ""} ${cat.kinds[item.kind].en}`), norm(item.from)]) {
    if (row) break;
    for (const w of cat.wines) if (w.c.includes(c)) for (const word of w.w) if (word.length > size && has(text, word)) { row = w; size = word.length; }
  }
  const info = row || cat.wine[c], year = yearOf(item), out = { ...info, known: !!row, year };
  if (year) {
    out.first = year + info.keep[0]; out.last = year + info.keep[1];
    out.state = now < out.first ? "young" : now > out.last ? "late" : now >= out.last - Math.max(0, Math.floor((info.keep[1] - info.keep[0]) / 4)) ? "soon" : "now";
  }
  return out;
}
