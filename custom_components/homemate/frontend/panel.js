const catalog = {
  menumate: ["MenuMate", "Madplan og indkøb", "silverware-fork-knife", "#147a59"],
  barmate: ["BarMate", "Drinks og hjemmebar", "glass-cocktail", "#ae3773"],
  fixmate: ["FixMate", "Service og garantier", "tools", "#a4561e"],
  postmate: ["PostMate", "Pakker, affald og aftaler", "package-variant", "#3b60b1"],
  printmate: ["PrintMate", "3D-print og filament", "printer-3d", "#7751ad"],
  roommate: ["RoomMate", "Rum og enheder", "floor-plan", "#207387"],
  wattmate: ["WattMate", "Energi og elpriser", "lightning-bolt", "#956807"]
};

class HomeMatePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
  }

  set hass(value) {
    const changed = this.h?.connection !== value.connection || this.h?.user?.id !== value.user?.id;
    this.h = value;
    if (changed && this.isConnected) this.refresh();
    if (this.card) this.card.hass = value;
  }

  connectedCallback() {
    this.refresh();
    this.timer = setInterval(() => this.refresh(), 15000);
  }

  disconnectedCallback() { clearInterval(this.timer); }

  async refresh() {
    if (!this.h || this.busy) return;
    const seq = this.seq = (this.seq || 0) + 1;
    try {
      const data = await this.h.callWS({type:"homemate/modules"});
      if (seq !== this.seq || this.busy) return;
      if (this.data && JSON.stringify(data) === JSON.stringify(this.data)) return;
      this.data = data;
      if (!data.menumate?.loaded) this.menu = false;
      this.render();
    } catch {
      this.data = null;
      this.shadowRoot.textContent = "Kan ikke hente HomeMate. Prøver igen om lidt.";
    }
  }

  async toggle(entry) {
    if (this.busy) return;
    this.busy = true;
    try {
      const result = await this.h.callWS({
        type:"config_entries/disable", entry_id:entry.id,
        disabled_by:entry.disabled ? null : "user"
      });
      this.note = result.require_restart ? "Genstart Home Assistant for at afslutte ændringen." : "";
    } catch {
      this.note = "Ændringen mislykkedes. Tjek integrationen i Indstillinger.";
    } finally {
      this.busy = false;
      this.data = null;
      await this.refresh();
    }
  }

  render() {
    const root = this.shadowRoot;
    const admin = this.h.user.is_admin;
    const manage = admin && this.manage;
    const active = Object.keys(catalog).filter(id => this.data[id]?.loaded);
    root.innerHTML = `<style>
      :host{display:block;height:100%;overflow:auto;background:var(--primary-background-color);color:var(--primary-text-color)}
      main{max-width:860px;margin:auto;padding:20px}
      header,article{display:flex;align-items:center;gap:14px}
      header{margin-bottom:26px} h1{font-size:25px;margin:0;flex:1}
      section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px}
      article{background:var(--card-background-color);padding:20px;border-radius:20px;flex-wrap:wrap}
      ha-icon{color:white;padding:12px;border-radius:15px}
      strong{font-size:18px} small{display:block;margin-top:5px;color:var(--secondary-text-color);font-size:14px}
      button,a{font:inherit;border:0;border-radius:22px;padding:10px 15px;background:#156757;color:white;cursor:pointer;text-decoration:none}
      div{flex:1} footer{margin-top:22px}
    </style><main><header><ha-menu-button></ha-menu-button><h1>HomeMate</h1></header>
    <p role="status"></p><section></section><footer></footer></main>`;
    root.querySelector("ha-menu-button").hass = this.h;
    const action = (parent, name, target) => {
      const link = typeof target === "string";
      const el = document.createElement(link ? "a" : "button");
      el.textContent = name;
      if (link) el.href = target;
      else el.onclick = target;
      parent.append(el);
    };
    if (admin || this.menu) action(root.querySelector("header"), manage || this.menu ? "Hjem" : "Moduler", () => {
      this.manage = !this.menu && !manage;
      this.menu = false;
      this.render();
    });
    root.querySelector("p").textContent = this.note || (manage ?
      "Slå moduler til eller fra. Dine data bevares. Ændringer gælder hele hjemmet." :
      this.menu ? "Madplan" : active.length ? "Dit hjem i dag" :
      admin ? "Velkommen! Vælg Moduler for at komme i gang." : "Der er ingen aktive moduler.");
    const section = root.querySelector("section");
    for (const id of this.menu ? [] : manage ? Object.keys(catalog) : active) {
      const [name, desc, icon, color] = catalog[id];
      const row = document.createElement("article");
      row.innerHTML = `<ha-icon style="background:${color}" icon="mdi:${icon}"></ha-icon><div><strong>${name}</strong><small>${desc}</small></div>`;
      section.append(row);
      if (!manage) {
        action(row,"Åbn", id === "menumate" ? () => {this.menu=true;this.render();} : "/"+id);
        continue;
      }
      const entries = this.data[id]?.entries || [];
      if (!entries.length) action(row,"Tilføj","/_my_redirect/config_flow_start?domain="+id);
      for (const entry of entries) {
        if (!entry.disabled && entry.state !== "loaded") action(row,"Tjek","/config/integrations/integration/"+id);
        if (!entry.disabled || entry.disabled === "user") action(row,entry.disabled ? "Slå til" : "Slå fra",()=>this.toggle(entry));
      }
    }
    this.card = null;
    if (!manage && active.length) {
      const tag = this.menu ? "menumate-card" : "mates-card";
      const footer = root.querySelector("footer");
      if (this.menu) footer.textContent = "Indlæser MenuMate… Genindlæs siden, hvis kortet mangler.";
      customElements.whenDefined(tag).then(() => {
        if (!footer.isConnected) return;
        const card = document.createElement(tag);
        card.setConfig({type:"custom:"+tag});
        card.hass = this.h;
        footer.replaceChildren(card);
        this.card = card;
      });
    }
  }
}
if (!customElements.get("homemate-panel")) customElements.define("homemate-panel", HomeMatePanel);
