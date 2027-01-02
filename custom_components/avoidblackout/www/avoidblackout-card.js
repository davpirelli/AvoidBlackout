const TRANSLATIONS = {
  it: {
    status_monitoring: "Protetto",
    status_waiting: "Attesa...",
    status_shedding: "Emergenza",
    entity_not_found: "Entità non trovata",
    current_consumption: "Consumo attuale",
    limit_threshold: "Soglia limite",
    disconnected_loads: "CARICHI SGANCIATI",
    restore_all: "RIPRISTINA TUTTO",
    restore_one: "Riaccendi",
    forget: "Dimentica",
    forget_confirm: "Dimenticare i carichi sganciati senza riaccenderli?",
    restore_off: "Ripristino automatico disattivato",
    restore_next: "Prossimo ripristino",
    restore_in: "tra",
    restore_waiting: "in attesa di {w} W liberi",
    restore_soon: "a breve",
    restore_blocked: "ripristino sospeso",
    manual_only: "solo ripristino manuale",
    manual_only_line: "Da riaccendere a mano: {names}",
    attempts: "tentativi falliti: {n}",
    ago_s: "{n}s fa",
    ago_m: "{n} min fa",
    ago_h: "{n} h fa",
    ago_d: "{n} g fa",
    last_overload: "Ultimo sovraccarico",
    current_overload: "Sovraccarico in corso",
    possible_blackout: "Possibile blackout",
    cause_unidentified: "dispositivo non monitorato",
    cause_unknown: "causa non determinata",
    test_mode: "MODALITÀ TEST",
    mode_timed: "a tempo",
    mode_smart: "intelligente",
    error_no_entity: "Devi definire un'entità di stato AvoidBlackout",
    card_description: "Card per monitorare il sovraccarico e gestire sgancio e ripristino dei carichi."
  },
  en: {
    status_monitoring: "Protected",
    status_waiting: "Waiting...",
    status_shedding: "Emergency",
    entity_not_found: "Entity not found",
    current_consumption: "Current consumption",
    limit_threshold: "Limit threshold",
    disconnected_loads: "SHED LOADS",
    restore_all: "RESTORE ALL",
    restore_one: "Turn on",
    forget: "Forget",
    forget_confirm: "Forget shed loads without turning them back on?",
    restore_off: "Automatic restore disabled",
    restore_next: "Next restore",
    restore_in: "in",
    restore_waiting: "waiting for {w} W of headroom",
    restore_soon: "soon",
    restore_blocked: "restore suspended",
    manual_only: "manual restore only",
    manual_only_line: "To turn on manually: {names}",
    attempts: "failed attempts: {n}",
    ago_s: "{n}s ago",
    ago_m: "{n} min ago",
    ago_h: "{n} h ago",
    ago_d: "{n} d ago",
    last_overload: "Last overload",
    current_overload: "Overload in progress",
    possible_blackout: "Possible blackout",
    cause_unidentified: "unmonitored device",
    cause_unknown: "cause not determined",
    test_mode: "TEST MODE",
    mode_timed: "timed",
    mode_smart: "smart",
    error_no_entity: "You must define an AvoidBlackout state entity",
    card_description: "Card to monitor overload and manage load shedding and restore."
  }
};

const escapeHtml = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));

const fmt = (template, values) =>
  template.replace(/\{(\w+)\}/g, (_, k) => (values[k] ?? ""));

class AvoidBlackoutCard extends HTMLElement {
  constructor() {
    super();
    this._renderKey = null;
    this._timer = null;
  }

  setConfig(config) {
    if (!config.entity) {
      const lang = (navigator.language || "en").split("-")[0];
      throw new Error((TRANSLATIONS[lang] || TRANSLATIONS.en).error_no_entity);
    }
    this.config = config;
    this._renderKey = null;
  }

  connectedCallback() {
    // Aggiorna countdown e "x min fa" senza ridisegnare tutta la card
    this._timer = setInterval(() => this._updateTimes(), 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
  }

  get _t() {
    const lang = (this._hass?.language || "en").split("-")[0];
    return TRANSLATIONS[lang] || TRANSLATIONS.en;
  }

  _ensureSkeleton() {
    if (this.content) return;
    this.innerHTML = `
      <ha-card>
        <div class="card-content"></div>
      </ha-card>
      <style>
        avoidblackout-card .card-header-container { display: flex; justify-content: space-between; align-items: center; padding-bottom: 16px; gap: 8px; }
        avoidblackout-card .card-name { font-weight: bold; font-size: 1.1em; color: var(--primary-text-color); }
        avoidblackout-card .badges { display: flex; gap: 6px; align-items: center; }
        avoidblackout-card .status-badge { padding: 4px 12px; border-radius: 12px; font-size: 0.8em; font-weight: bold; text-transform: uppercase; }
        avoidblackout-card .monitoring { background: rgba(76, 175, 80, 0.12); color: #4caf50; }
        avoidblackout-card .waiting { background: rgba(255, 152, 0, 0.12); color: #ff9800; animation: ab-blink 1.5s infinite; }
        avoidblackout-card .shedding { background: rgba(244, 67, 54, 0.12); color: #f44336; }
        avoidblackout-card .test-badge { padding: 4px 8px; border-radius: 12px; font-size: 0.7em; font-weight: bold; background: rgba(33, 150, 243, 0.12); color: #2196f3; }

        avoidblackout-card .power-info { display: flex; flex-direction: column; gap: 8px; margin-bottom: 8px; }
        avoidblackout-card .power-row { display: flex; justify-content: space-between; align-items: baseline; font-size: 0.9em; color: var(--secondary-text-color); }
        avoidblackout-card .power-total { font-size: 1.5em; font-weight: bold; color: var(--primary-text-color); }
        avoidblackout-card .progress-container { background: var(--secondary-background-color); height: 8px; border-radius: 4px; overflow: hidden; }
        avoidblackout-card .progress-bar { height: 100%; transition: width 0.5s ease, background-color 0.5s ease; }

        avoidblackout-card .entities-list { margin-top: 16px; border-top: 1px solid var(--divider-color); padding-top: 12px; }
        avoidblackout-card .entities-title { font-weight: bold; font-size: 0.85em; margin-bottom: 8px; color: #f44336; letter-spacing: 0.04em; }
        avoidblackout-card .load-row { display: flex; align-items: center; gap: 10px; padding: 6px 0; }
        avoidblackout-card .load-row + .load-row { border-top: 1px dashed var(--divider-color); }
        avoidblackout-card .load-icon { color: #f44336; --mdc-icon-size: 20px; flex: none; }
        avoidblackout-card .load-main { flex: 1; min-width: 0; }
        avoidblackout-card .load-name { color: var(--primary-text-color); font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        avoidblackout-card .load-meta { font-size: 0.8em; color: var(--secondary-text-color); }
        avoidblackout-card .load-meta .warn { color: #ff9800; font-weight: 500; }

        avoidblackout-card .restore-info { display: flex; align-items: center; gap: 6px; margin-top: 10px; font-size: 0.85em; color: var(--secondary-text-color); }
        avoidblackout-card .restore-info ha-icon { --mdc-icon-size: 16px; }
        avoidblackout-card .restore-info b { color: var(--primary-text-color); font-weight: 500; }

        avoidblackout-card .last-overload { width: 100%; background: none; border: none; padding: 0; font: inherit; font-size: 0.85em; text-align: left; cursor: pointer; }
        avoidblackout-card .last-overload:hover b { text-decoration: underline; }

        avoidblackout-card .actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
        avoidblackout-card button.ab-btn { display: inline-flex; align-items: center; gap: 4px; border: none; cursor: pointer; font: inherit; font-size: 0.85em; font-weight: 500;
          border-radius: 18px; padding: 6px 14px; background: var(--secondary-background-color); color: var(--primary-text-color); }
        avoidblackout-card button.ab-btn:hover { filter: brightness(0.95); }
        avoidblackout-card button.ab-btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        avoidblackout-card button.ab-btn.small { padding: 4px 10px; font-size: 0.8em; }
        avoidblackout-card button.ab-btn.link { background: none; color: var(--secondary-text-color); }
        avoidblackout-card button.ab-btn ha-icon { --mdc-icon-size: 16px; }

        @keyframes ab-blink { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
      </style>
    `;
    this.content = this.querySelector(".card-content");
    // Event delegation: i pulsanti sopravvivono ai re-render
    this.content.addEventListener("click", (ev) => this._onClick(ev));
  }

  set hass(hass) {
    this._hass = hass;
    this._ensureSkeleton();

    const stateObj = hass.states[this.config.entity];
    if (!stateObj) {
      this.content.innerHTML = `<div style="color: red;">${this._t.entity_not_found}: ${escapeHtml(this.config.entity)}</div>`;
      this._renderKey = null;
      return;
    }

    // Ridisegna solo se lo stato è cambiato (evita di perdere click/hover)
    const key = JSON.stringify([stateObj.state, stateObj.attributes, hass.language, this.config]);
    if (key === this._renderKey) return;
    this._renderKey = key;
    this._render(stateObj);
  }

  _render(stateObj) {
    const t = this._t;
    const state = stateObj.state;
    const attr = stateObj.attributes;
    const power = Math.round(attr.total_power || 0);
    // Number(): la card accetta qualsiasi entità, un attributo testuale non deve finire nell'HTML
    const threshold = Number(attr.threshold) || 1;
    const pct = Math.min((power / threshold) * 100, 100);
    const loads = attr.shed_loads
      || (attr.shutdown_entities || []).map((e) => ({ entity_id: e }));
    const restore = attr.restore || { mode: "off" };

    let color = "#4caf50";
    if (pct > 70) color = "#ff9800";
    if (pct > 90 || state === "shedding") color = "#f44336";

    const stateMap = {
      monitoring: t.status_monitoring,
      waiting: t.status_waiting,
      shedding: t.status_shedding,
    };

    const loadRows = loads.map((load) => {
      const name = load.name || this._hass.states[load.entity_id]?.attributes?.friendly_name || load.entity_id;
      const meta = [];
      if (load.power != null) meta.push(`${Math.round(load.power)} W`);
      if (load.shed_at) meta.push(`<span class="ago" data-since="${escapeHtml(load.shed_at)}"></span>`);
      if (load.manual_only) meta.push(`<span class="warn">${t.manual_only}</span>`);
      else if (load.blocked) meta.push(`<span class="warn">${t.restore_blocked}</span>`);
      else if (load.attempts) meta.push(`<span class="warn">${fmt(t.attempts, { n: escapeHtml(load.attempts) })}</span>`);
      return `
        <div class="load-row">
          <ha-icon class="load-icon" icon="mdi:power-plug-off"></ha-icon>
          <div class="load-main">
            <div class="load-name">${escapeHtml(name)}</div>
            <div class="load-meta">${meta.join(" · ")}</div>
          </div>
          <button class="ab-btn small" data-action="restore-one" data-entity="${escapeHtml(load.entity_id)}">
            <ha-icon icon="mdi:power"></ha-icon>${t.restore_one}
          </button>
        </div>`;
    }).join("");

    this.content.innerHTML = `
      <div class="card-header-container">
        <div class="card-name">${escapeHtml(this.config.name || "AvoidBlackout")}</div>
        <div class="badges">
          ${attr.test_mode ? `<span class="test-badge">${t.test_mode}</span>` : ""}
          <div class="status-badge ${escapeHtml(state)}">${stateMap[state] || escapeHtml(state)}</div>
        </div>
      </div>

      <div class="power-info">
        <div class="power-row">${t.current_consumption} <span class="power-total">${power} W</span></div>
        <div class="progress-container">
          <div class="progress-bar" style="width: ${pct}%; background-color: ${color};"></div>
        </div>
        <div class="power-row">${t.limit_threshold}: ${threshold} W <span>${Math.round(pct)}%</span></div>
      </div>

      ${loads.length > 0 ? `
        <div class="entities-list">
          <div class="entities-title">${t.disconnected_loads}</div>
          ${loadRows}
          ${this._restoreLine(restore)}
        </div>
        <div class="actions">
          <button class="ab-btn link" data-action="forget">${t.forget}</button>
          <button class="ab-btn primary" data-action="restore-all">
            <ha-icon icon="mdi:restore"></ha-icon>${t.restore_all}
          </button>
        </div>
      ` : ""}
      ${this._lastOverloadLine(attr.last_overload)}
    `;
    this._updateTimes();
  }

  /** Ultimo sovraccarico e causa probabile; apre il registro nel pannello. */
  _lastOverloadLine(episode) {
    if (!episode) return "";
    const t = this._t;
    const label = { open: t.current_overload, interrupted: t.possible_blackout }[episode.outcome] || t.last_overload;
    const cause = episode.cause ? episode.cause.name || t.cause_unidentified : t.cause_unknown;
    return `
      <button class="restore-info last-overload" data-action="open-log">
        <ha-icon icon="mdi:flash-alert"></ha-icon>
        <span>${label} <span class="ago" data-since="${escapeHtml(episode.started_at)}"></span>: <b>${escapeHtml(cause)}</b></span>
      </button>`;
  }

  _restoreLine(restore) {
    const t = this._t;
    if (!restore || restore.mode === "off") {
      return `<div class="restore-info"><ha-icon icon="mdi:timer-off-outline"></ha-icon>${t.restore_off}</div>`;
    }
    if (!restore.next_entity) {
      if (!restore.manual_only?.length) return "";
      return `
        <div class="restore-info">
          <ha-icon icon="mdi:hand-back-right"></ha-icon>
          <span>${escapeHtml(fmt(t.manual_only_line, { names: restore.manual_only.join(", ") }))}</span>
        </div>`;
    }
    const modeLabel = restore.mode === "smart" ? t.mode_smart : t.mode_timed;
    let when;
    if (restore.eta) {
      when = `${t.restore_in} <b class="eta" data-eta="${escapeHtml(restore.eta)}"></b>`;
    } else if (restore.waiting_for_headroom) {
      when = fmt(t.restore_waiting, { w: escapeHtml(restore.needed_power) });
    } else {
      when = t.restore_soon;
    }
    return `
      <div class="restore-info">
        <ha-icon icon="mdi:timer-sand"></ha-icon>
        <span>${t.restore_next} (${modeLabel}): <b>${escapeHtml(restore.next_name)}</b> ${when}</span>
      </div>`;
  }

  _updateTimes() {
    if (!this.content) return;
    const t = this._t;
    const now = Date.now();
    this.content.querySelectorAll(".ago").forEach((el) => {
      const s = Math.max(0, Math.round((now - Date.parse(el.dataset.since)) / 1000));
      el.textContent = s < 60 ? fmt(t.ago_s, { n: s })
        : s < 3600 ? fmt(t.ago_m, { n: Math.floor(s / 60) })
        : s < 172800 ? fmt(t.ago_h, { n: Math.floor(s / 3600) })
        : fmt(t.ago_d, { n: Math.floor(s / 86400) });
    });
    this.content.querySelectorAll(".eta").forEach((el) => {
      const s = Math.round((Date.parse(el.dataset.eta) - now) / 1000);
      if (s <= 0) { el.textContent = t.restore_soon; return; }
      const m = Math.floor(s / 60);
      el.textContent = `${m}:${String(s % 60).padStart(2, "0")}`;
    });
  }

  _onClick(ev) {
    const btn = ev.target.closest("button[data-action]");
    if (!btn || !this._hass) return;
    const stateObj = this._hass.states[this.config.entity];
    const data = {};
    if (stateObj?.attributes?.entry_id) data.entry_id = stateObj.attributes.entry_id;

    switch (btn.dataset.action) {
      case "open-log":
        history.pushState(null, "", "/avoidblackout");
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
        break;
      case "restore-one":
        this._hass.callService("avoidblackout", "restore_loads", { ...data, entity_id: [btn.dataset.entity] });
        break;
      case "restore-all":
        this._hass.callService("avoidblackout", "restore_loads", data);
        break;
      case "forget":
        if (confirm(this._t.forget_confirm)) {
          this._hass.callService("avoidblackout", "reset_history", data);
        }
        break;
    }
  }

  getCardSize() {
    return 3;
  }

  static getStubConfig() {
    return {
      entity: "sensor.avoidblackout_status",
      name: "Monitor Energetico"
    };
  }
}

// Registrazione elemento custom con controllo per evitare duplicati.
// Se il define avviene DOPO che Lovelace ha tentato di renderizzare la card,
// HA mostra "Custom element doesn't exist". Dispatch di ll-rebuild forza
// Lovelace a ricostruire le card che hanno fallito al primo render.
if (!customElements.get("avoidblackout-card")) {
  customElements.define("avoidblackout-card", AvoidBlackoutCard);
  window.dispatchEvent(new Event("ll-rebuild"));
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "avoidblackout-card")) {
  const lang = (navigator.language || "en").split("-")[0];
  window.customCards.push({
    type: "avoidblackout-card",
    name: "AvoidBlackout Card",
    description: (TRANSLATIONS[lang] || TRANSLATIONS.en).card_description,
    preview: true,
  });
}
