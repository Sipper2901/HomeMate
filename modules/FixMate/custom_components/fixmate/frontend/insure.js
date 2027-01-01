/** Listen til forsikringen: tingene samlet efter rum med priser, og et regneark med det samme. */

/** [[rum, ting, sum]] med rummene i rækkefølge. Uden rum står sidst. */
export function byRoom(things, room, none) {
  const rooms = new Map();
  for (const t of things) {
    const name = room(t);
    rooms.set(name, [...(rooms.get(name) || []), t]);
  }
  return [...rooms].sort(([a], [b]) => (a ? 0 : 1) - (b ? 0 : 1) || a.localeCompare(b))
    .map(([name, rows]) => [name || none, rows.sort((a, b) => a.name.localeCompare(b.name)), worth(rows)]);
}

/** Priser lagt sammen uden de skæve decimaler, som 0,1 + 0,2 giver. */
export const worth = (things) => Math.round(things.reduce((sum, t) => sum + (t.price || 0), 0) * 100) / 100;

/** En fil til et regneark. Dansk Excel vil have semikolon og komma i tallene. */
export function csv(rows, danish) {
  const cell = (x) => {
    if (typeof x === "number") return danish ? String(x).replace(".", ",") : String(x);
    const text = String(x ?? "").replace(/\s+/g, " ").trim();
    // Et navn, der begynder med = eller +, må regnearket ikke regne på
    return `"${(/^[=+\-@]/.test(text) ? `'${text}` : text).replace(/"/g, '""')}"`;
  };
  return `\ufeff${rows.map((row) => row.map(cell).join(danish ? ";" : ",")).join("\r\n")}\r\n`;
}
