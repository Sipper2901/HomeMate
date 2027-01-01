// Opskriften trin for trin, ud fra de samme data som resten af baren bruger
import { required } from "./logic.js";
const COLD = ["martini", "margarita", "flute"];
export const amountText = (t, cat, ing, servings = 1) => {
  const [kind, amount, , unit] = ing, k = cat.kinds[kind], v = amount * servings, f = (n) => n.toLocaleString(t.lang === "da" ? "da-DK" : "en-GB", { maximumFractionDigits: 2 });
  if (unit && unit !== "cl") return t(`u_${unit}`, { n: f(v) });
  if (kind === "water" || k?.u === "cl" || unit === "cl") return t("u_cl", { n: f(v) });
  if (amount <= 0.2) return t("u_slice", { n: f(Math.max(1, Math.round(v * 10))) }); // en tiendedel frugt er en skive
  const whole = Math.floor(v), part = { 0.25: "¼", 0.5: "½", 0.75: "¾" }[Math.round((v - whole) * 100) / 100];
  return part ? `${whole || ""}${part}` : f(v);
};
const PROPER = ["aperol", "campari", "jagermeister", "southern_comfort", "blue_curacao", "bourbon", "bitters", "fortified"];
// Navnet midt i en sætning: lille begyndelsesbogstav, medmindre det er et egennavn
export const kindText = (t, cat, kind) => { const s = cat.kinds[kind][t.lang]; return PROPER.includes(kind) || (t.lang === "en" && kind === "irish_whiskey") ? s : s.charAt(0).toLowerCase() + s.slice(1); };
export function steps(t, cat, r, lines, nameOf, servings = 1) {
  const out = [], label = (kind) => (kind === "water" ? t("hot_water") : kindText(t, cat, kind));
  const into = t(r.how === "shake" ? "v_shaker" : r.how === "stir" ? "v_mixing" : r.how === "hot" && !r.ing.some((i) => i[2] === "hot") ? "v_pot" : "v_glass");
  const rows = r.ing.map((ing, i) => ({ ing, kind: lines?.[i]?.via || ing[0], line: lines?.[i], role: ing[2] || "", amt: amountText(t, cat, ing, servings) }));
  const use = rows.filter((x) => x.role !== "opt" || x.line?.via), role = (...w) => use.filter((x) => w.includes(x.role));
  const what = (x) => (x.kind === "water" || x.kind === x.ing[0] ? label(x.ing[0]) : `${label(x.ing[0])} (${label(x.kind)})`);
  const push = (key, x, extra = {}) => out.push({ text: t(key, x && { a: x.amt, x: what(x), v: into }), kind: x?.kind, bottle: x ? nameOf(x) : "", note: "", ...extra });
  const pour = (x) => {
    const u = cat.kinds[x.kind]?.u, measured = x.kind === "water" || cat.kinds[x.ing[0]].u === "cl" || x.ing[3] === "cl";
    const note = x.kind === "overproof_rum" ? t("p_strong") : x.ing[0] === "egg" ? t("p_egg") : "";
    if (measured && u !== "stk") push("p_pour", x, { note }); else out.push({ text: t("p_add", { x: `${x.amt} ${what(x)}`, v: into }), kind: x.kind, bottle: nameOf(x), note });
  };
  const list = (xs) => { const s = xs.map((x) => `${x.amt} ${what(x)}`); return s.length > 1 ? `${s.slice(0, -1).join(", ")} ${t.lang === "da" ? "og" : "and"} ${s.at(-1)}` : s[0]; };
  const iced = ["low", "high"].includes(r.glass) || (r.glass === "wine"), muddles = ["shake", "build"].includes(r.how), mud = muddles ? role("mud") : [], main = muddles ? role("", "opt") : role("", "opt", "mud"), gar = role("gar").filter((x) => x.ing[3] !== "rim"), rim = rows.find((x) => x.ing[3] === "rim");
  const g = servings > 1 ? t("g_many", { n: servings }) : t(`g_${r.glass}`);
  out.push({ text: t("p_glass", { g }), glass: true, note: [rim && t("p_rim"), COLD.includes(r.glass) && t("p_cold"), servings > 1 && t("p_scale", { n: servings })].filter(Boolean).join(" ") });
  const muddle = () => mud.length && out.push({ text: t("p_muddle", { x: list(mud) }), kind: mud[0].kind, bottle: "", note: mud.some((x) => ["mint", "basil"].includes(x.kind)) ? t("p_muddle_note") : "" });
  if (r.how === "shake") {
    muddle(); main.forEach(pour); out.push({ text: t("p_shaker"), kind: "ice", bottle: "", note: "" });
    out.push({ text: t("p_shake"), timer: 12, shaker: true, bottle: "", note: use.some((x) => x.ing[0] === "egg") ? t("p_dry") : t("p_shake_note") });
    out.push({ text: t(iced ? "p_strain_ice" : "p_strain"), glass: true, bottle: "", note: "" });
  } else if (r.how === "stir") {
    out.push({ text: t("p_mixing"), kind: "ice", bottle: "", note: "" }); main.forEach(pour);
    out.push({ text: t("p_stir"), timer: 25, bottle: "", note: "", glass: true }); out.push({ text: t(iced ? "p_strain_ice" : "p_strain"), glass: true, bottle: "", note: "" });
  } else if (r.how === "layer") main.forEach((x, i) => (i ? push("p_layer", x, { note: t("p_float_note") }) : pour(x)));
  else if (r.how === "hot") { main.forEach(pour); if (!role("hot").length) out.push({ text: t("p_boil"), glass: true, bottle: "", note: t("p_boil_note") }); }
  else { muddle(); if (iced) out.push({ text: t("p_ice"), kind: "ice", bottle: "", note: "" }); main.forEach(pour); }
  // Glasset, ikke shakeren, når der hældes på til sidst
  role("hot").forEach((x) => push("p_hot", x)); role("top").forEach((x) => push("p_top", x));
  if (r.how === "build" && !role("sink", "float").length && main.length + role("top").length > 1) out.push({ text: t("p_stir"), glass: true, bottle: "", note: "" });
  role("float").forEach((x) => push("p_float", x, { note: t("p_float_note") })); role("sink").forEach((x) => push("p_sink", x, { note: t("p_sink_note") }));
  out.push({ text: gar.length ? t("p_garnish", { x: list(gar) }) : t("p_serve"), glass: true, last: true, bottle: "", note: "" });
  return out;
}
export { required };
