/** Abonnementer, der skal siges op i tide, og gavekort, der skal bruges. */
import { say, when } from "./text.js";

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const PER = ["month", "quarter", "half", "year"];

/** Et gavekort, der er brugt eller udløbet. */
export const isDone = (card) => card.left === 0 || (card.days !== null && card.days < 0);

/** Det, der er tilbage på de gavekort, der stadig kan bruges. */
export const toSpend = (cards) => Math.round(cards.reduce((sum, c) => sum + (isDone(c) ? 0 : c.left || 0), 0) * 100) / 100;

export const withPapers = (Base) => class extends Base {
  paperButtons() {
    return `<button class="btn" data-act="contracts">📑 ${this.t("contracts")}</button><button class="btn" data-act="cards">🎁 ${this.t("cards")}</button>`;
  }

  /** På forsiden: det, der skal tages stilling til nu. */
  paperRows() {
    const contracts = this.data.contracts.filter((c) => c.ask);
    const cards = this.data.cards.filter((c) => !isDone(c) && c.days !== null && c.days <= 30);
    if (!contracts.length && !cards.length) return "";
    return `<h2>${this.t("papersSoon")}</h2>${contracts.map((c) => this.contractRow(c)).join("")}${cards.map((c) => this.cardRow(c)).join("")}`;
  }

  // --- abonnementer ---

  contractRow(c) {
    const until = c.until && this.day(c.until);
    let end = this.t("freeAlways");
    if (c.until && c.days >= 0) end = `${this.t("callOff", { day: this.day(c.last) })} · ${esc(when(this.lang, c.days))}`;
    else if (c.until && c.until >= this.data.today) end = this.t("tooLate", { day: until });
    else if (c.until) end = this.t("freeNow");
    if (c.renew && !c.ask) end += ` · 🔁 ${this.t(`per_${c.renew}`)}`;
    const price = c.price === null ? "" : `${this.t(`paid_${c.per}`, { cost: this.money(c.price) })} · `;
    const call = c.phone ? this.call(c) : "";
    return `<div class="row"><span class="ico" aria-hidden="true">📑</span><button class="link t" data-act="contract" data-id="${esc(c.id)}"><b>${esc(c.name)}</b><small>${price}${end}</small>${c.note ? `<br><small>${esc(c.note)}</small>` : ""}</button>${call}${c.ask ? `<button class="btn" data-act="keep" data-id="${esc(c.id)}" aria-label="${this.t("keepIt")}: ${esc(c.name)}">${this.t("keepIt")}</button>` : ""}</div>`;
  }

  contracts() {
    const { contracts: rows, monthly } = this.data;
    this.open(`${this.head(`📑 ${this.t("contracts")}`)}${rows.length ? "" : `<p>${this.t("noContracts")}</p>`}<div class="acts" style="margin-bottom:12px"><button class="btn go" data-act="contract">＋ ${this.t("addContract")}</button></div>
      ${monthly ? `<p><b>💰 ${this.t("monthly", { cost: this.money(monthly) })}</b></p>` : ""}${rows.map((c) => this.contractRow(c)).join("")}`, () => this.contracts());
  }

  contractForm(id) {
    const c = this.data.contracts.find((x) => x.id === id) || {};
    const per = PER.map((k) => [k, say(this.lang, `per_${k}`)]);
    this.open(`${this.head(this.t(c.id ? "editContract" : "addContract"))}<form>
      <label>${this.t("contractName")}<input name="name" maxlength="80" required value="${esc(c.name)}"></label>
      <label>${this.t("price")}<input name="price" inputmode="decimal" value="${esc(c.price)}"></label>
      <label>${this.t("perPay")}<select name="per">${this.options(per, c.per || "month")}</select></label>
      <label>${this.t("until")}<input type="date" name="until" value="${esc(c.until)}"></label><small>${this.t("untilHint")}</small>
      <label>${this.t("notice")}<input name="notice" inputmode="numeric" value="${esc(c.id ? c.notice : 30)}"></label><small>${this.t("noticeHint")}</small>
      <label>🔁 ${this.t("renew")}<select name="renew">${this.options([["", say(this.lang, "renewNot")], ...per], c.renew || "")}</select></label>
      <label>${this.t("phone")}<input name="phone" type="tel" maxlength="30" value="${esc(c.phone)}"></label>
      <label>${this.t("note")}<input name="note" maxlength="300" value="${esc(c.note)}"></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="contracts">${this.t("cancel")}</button>${c.id ? `<button class="btn bad" type="button" data-act="remove_contract" data-id="${esc(c.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      if (await this.do("contract", { contract: { ...Object.fromEntries(data), id: c.id || "" } })) this.contracts();
    };
  }

  // --- gavekort ---

  cardRow(c) {
    const over = c.days !== null && c.days < 0;
    let money = "";
    if (c.left === 0) money = this.t("cardUsed");
    else if (c.left !== null) money = c.amount > c.left ? this.t("ofAmount", { left: this.money(c.left), amount: this.money(c.amount) }) : esc(this.money(c.left));
    const end = c.until ? this.t(over ? "cardOver" : "cardEnds", { day: this.day(c.until) }) + (over ? "" : ` · ${esc(when(this.lang, c.days))}`) : "";
    return `<div class="row"${isDone(c) ? ' style="opacity:.7"' : ""}><span class="ico" aria-hidden="true">🎁</span><button class="link t" data-act="card" data-id="${esc(c.id)}"><b>${esc(c.name)}</b><small>${[money, end].filter(Boolean).join(" · ")}</small>${c.note ? `<br><small>${esc(c.note)}</small>` : ""}</button>${isDone(c) ? "" : `<button class="btn" data-act="use-card" data-id="${esc(c.id)}" aria-label="${this.t("useCard")}: ${esc(c.name)}">${this.t("useCard")}</button>`}</div>`;
  }

  cards() {
    const rows = this.data.cards;
    const sum = toSpend(rows);
    this.open(`${this.head(`🎁 ${this.t("cards")}`)}${rows.length ? "" : `<p>${this.t("noCards")}</p>`}<div class="acts" style="margin-bottom:12px"><button class="btn go" data-act="card">＋ ${this.t("addCard")}</button></div>
      ${sum ? `<p><b>💰 ${this.t("cardsSum", { cost: this.money(sum) })}</b></p>` : ""}${rows.map((c) => this.cardRow(c)).join("")}`, () => this.cards());
  }

  cardForm(id) {
    const c = this.data.cards.find((x) => x.id === id) || {};
    this.open(`${this.head(this.t(c.id ? "editCard" : "addCard"))}<form>
      <label>${this.t("cardName")}<input name="name" maxlength="80" required value="${esc(c.name)}"></label>
      <label>${this.t("cardLeft")}<input name="left" inputmode="decimal" value="${esc(c.left)}"></label>
      <label>${this.t("cardUntil")}<input type="date" name="until" value="${esc(c.until)}"></label>
      <label>${this.t("cardCode")}<input name="code" maxlength="120" autocomplete="off" value="${esc(c.code)}"></label><small>${this.t("cardCodeHint")}</small>
      <label>${this.t("note")}<input name="note" maxlength="300" value="${esc(c.note)}"></label>
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("save")}</button><button class="btn" type="button" data-act="cards">${this.t("cancel")}</button>${c.id ? `<button class="btn bad" type="button" data-act="remove_card" data-id="${esc(c.id)}">${this.t("remove")}</button>` : ""}</div></form>`);
    this.onSave = async (data) => {
      if (await this.do("card", { card: { ...Object.fromEntries(data), id: c.id || "" } })) this.cards();
    };
  }

  /** Ved kassen: koden stort, og hvor meget der blev brugt. */
  useCard(id) {
    const c = this.data.cards.find((x) => x.id === id);
    if (!c) return;
    this.open(`${this.head(`🎁 ${esc(c.name)}`)}${c.code ? `<details><summary>${this.t("showCode")}</summary><p style="font-size:22px;font-weight:700;overflow-wrap:anywhere;user-select:all">${esc(c.code)}</p></details>` : ""}<form>
      ${c.left === null ? "" : `<label>${this.t("usedAmount")}<input name="cost" inputmode="decimal" placeholder="${esc(this.money(c.left))}"></label><small>${this.t("usedHint")}</small>`}
      <p class="err" role="alert"></p><div class="acts"><button class="btn go">${this.t("cardUsed")}</button><button class="btn" type="button" data-act="cards">${this.t("cancel")}</button></div></form>`);
    this.onSave = async (data) => {
      if (await this.do("spend", { id, cost: data.get("cost") })) this.cards();
    };
  }

  act(act, data, el) {
    const { id } = data;
    if (act === "contracts") this.contracts();
    else if (act === "contract") this.contractForm(id);
    else if (act === "keep") this.do(act, { id }).then((ok) => ok && this.toast(say(this.lang, "keptIt")));
    else if (act === "remove_contract") this.armed(el) && this.do(act, { id }).then((ok) => ok && this.contracts());
    else if (act === "cards") this.cards();
    else if (act === "card") this.cardForm(id);
    else if (act === "use-card") this.useCard(id);
    else if (act === "remove_card") this.armed(el) && this.do(act, { id }).then((ok) => ok && this.cards());
    else return super.act(act, data, el);
    return true;
  }
};
