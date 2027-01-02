/**
 * Pannello AvoidBlackout nella barra laterale: registro dei sovraccarichi e
 * ordine di sgancio dei dispositivi. I dati arrivano dai comandi websocket
 * avoidblackout/*, i consumi live dagli stati di Home Assistant.
 */
const TRANSLATIONS = {
  it: {
    tab_log: "Registro",
    tab_priority: "Priorità",
    loading: "Caricamento…",
    no_instance: "AvoidBlackout non è attivo. Controlla l'integrazione in Impostazioni → Dispositivi e servizi.",
    load_error: "Dati non disponibili: {error}",
    retry: "Riprova",
    instance: "Impianto",
    period: "Periodo",
    period_all: "Tutto",
    period_days: "Ultimi {n} giorni",
    cause: "Causa",
    cause_all: "Tutte",
    outcome: "Esito",
    outcome_all: "Tutti",
    outcome_open: "In corso",
    outcome_resolved: "Rientrato",
    outcome_stopped: "Interrotto da un riavvio",
    outcome_interrupted: "Possibile blackout",
    interrupted_hint: "Home Assistant si è spento di colpo durante il sovraccarico. I dati si fermano all'ultimo salvataggio.",
    clear: "Svuota registro",
    clear_confirm: "Eliminare tutti i sovraccarichi registrati? Non si può annullare.",
    empty: "Nessun sovraccarico registrato. Il prossimo superamento della soglia comparirà qui.",
    empty_filtered: "Nessun sovraccarico corrisponde ai filtri.",
    unidentified: "Dispositivo non monitorato",
    cause_unknown: "Causa non determinata",
    estimated: "stimato",
    peak: "picco {w} W",
    threshold: "soglia {w} W",
    test: "Test",
    active_title: "Accesi durante il superamento",
    unidentified_power: "Non identificato",
    unmeasured: "non misurato",
    contributors_title: "Aumenti di consumo recenti",
    before: "{s} prima",
    after: "{s} dopo",
    at_start: "al superamento",
    actions_title: "Interventi",
    shed: "Spento {name}",
    shed_test: "Spegnimento simulato di {name}",
    shed_failed: "Spegnimento di {name} fallito: {error}",
    no_actions: "Nessuno: il consumo è rientrato da solo.",
    no_actions_open: "Nessuno finora.",
    no_actions_lost: "Nessuno registrato.",
    no_load: "Nessun altro carico da spegnere: tutti spenti, inattivi o già sganciati.",
    chart_label: "Consumo in Watt durante il sovraccarico",
    priority_intro: "In caso di sovraccarico i dispositivi vengono spenti dall'alto verso il basso. Trascina per cambiare l'ordine.",
    priority_readonly: "Solo un amministratore può modificare l'ordine.",
    manual_only: "Solo ripristino manuale",
    move_up: "Sposta su {name}",
    move_down: "Sposta giù {name}",
    drag: "Trascina",
    off: "spento",
    on: "acceso",
    unavailable: "non disponibile",
    save: "Salva",
    cancel: "Annulla",
    unsaved: "Modifiche non salvate",
    saved: "Ordine salvato",
    save_error: "Salvataggio non riuscito: {error}",
    observed_title: "Solo osservati",
    observed_intro: "Mai spenti da AvoidBlackout, ma considerati nella ricerca della causa. Si scelgono in Configura → Generale.",
    observed_empty: "Nessuno. Aggiungi forno, piano cottura e altri grandi consumi per avere cause più precise.",
    configure: "Apri configurazione",
  },
  en: {
    tab_log: "Log",
    tab_priority: "Priority",
    loading: "Loading…",
    no_instance: "AvoidBlackout is not running. Check the integration in Settings → Devices & services.",
    load_error: "Data not available: {error}",
    retry: "Retry",
    instance: "System",
    period: "Period",
    period_all: "All",
    period_days: "Last {n} days",
    cause: "Cause",
    cause_all: "All",
    outcome: "Outcome",
    outcome_all: "All",
    outcome_open: "In progress",
    outcome_resolved: "Resolved",
    outcome_stopped: "Interrupted by a restart",
    outcome_interrupted: "Possible blackout",
    interrupted_hint: "Home Assistant went down suddenly during the overload. Data stops at the last save.",
    clear: "Clear log",
    clear_confirm: "Delete all recorded overloads? This cannot be undone.",
    empty: "No overloads recorded. The next time the threshold is exceeded, it will show up here.",
    empty_filtered: "No overloads match the filters.",
    unidentified: "Unmonitored device",
    cause_unknown: "Cause not determined",
    estimated: "estimated",
    peak: "peak {w} W",
    threshold: "threshold {w} W",
    test: "Test",
    active_title: "On during the overload",
    unidentified_power: "Unidentified",
    unmeasured: "not measured",
    contributors_title: "Recent consumption increases",
    before: "{s} before",
    after: "{s} after",
    at_start: "at the overload",
    actions_title: "Actions",
    shed: "Turned off {name}",
    shed_test: "Simulated turning off {name}",
    shed_failed: "Turning off {name} failed: {error}",
    no_actions: "None: consumption dropped on its own.",
    no_actions_open: "None so far.",
    no_actions_lost: "None recorded.",
    no_load: "No other load to turn off: all off, idle or already shed.",
    chart_label: "Consumption in Watts during the overload",
    priority_intro: "During an overload, devices are turned off from top to bottom. Drag to change the order.",
    priority_readonly: "Only an administrator can change the order.",
    manual_only: "Manual restore only",
    move_up: "Move {name} up",
    move_down: "Move {name} down",
    drag: "Drag",
    off: "off",
    on: "on",
    unavailable: "unavailable",
    save: "Save",
    cancel: "Cancel",
    unsaved: "Unsaved changes",
    saved: "Order saved",
    save_error: "Could not save: {error}",
    observed_title: "Observed only",
    observed_intro: "Never turned off by AvoidBlackout, but considered when looking for the cause. Choose them in Configure → General.",
    observed_empty: "None. Add the oven, hob and other large consumers to get more accurate causes.",
    configure: "Open configuration",
  },
};

const OUTCOME_ICONS = {
  open: "mdi:flash-alert",
  resolved: "mdi:shield-check",
  stopped: "mdi:restart",
  interrupted: "mdi:power-plug-off",
};

// Valore del filtro per le cause senza un dispositivo
const UNIDENTIFIED = "__unidentified__";
const WATT_FACTORS = { mW: 0.001, W: 1, kW: 1000, MW: 1e6 };

const escapeHtml = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

const fmt = (template, values) => template.replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");

const STYLES = `
  :host { display: block; min-height: 100%; background: var(--primary-background-color); color: var(--primary-text-color);
    --ab-open: var(--warning-color, #ff9800); --ab-resolved: var(--success-color, #4caf50);
    --ab-stopped: var(--secondary-text-color); --ab-interrupted: var(--error-color, #f44336); }
  * { box-sizing: border-box; }
  header { position: sticky; top: 0; z-index: 2; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
  .bar { display: flex; align-items: center; gap: 8px; height: var(--header-height, 56px); padding: 0 12px; font-size: 20px; }
  .tabs { display: flex; padding: 0 12px; }
  .tabs button { background: none; border: none; border-bottom: 2px solid transparent; color: inherit; font: inherit; font-size: 14px; font-weight: 500; padding: 12px 16px; cursor: pointer; opacity: .75; }
  .tabs button[aria-selected="true"] { border-color: currentColor; opacity: 1; }
  main { max-width: 860px; margin: 0 auto; padding: 16px; }
  .box { background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px); margin-bottom: 12px; overflow: hidden; }
  .message { padding: 32px 16px; text-align: center; color: var(--secondary-text-color); }
  .hint { color: var(--secondary-text-color); font-size: 14px; line-height: 1.45; margin: 0 0 12px; }
  h2 { font-size: 16px; font-weight: 500; margin: 24px 0 4px; }
  h3 { font-size: 13px; font-weight: 500; color: var(--secondary-text-color); margin: 18px 0 6px; }

  .filters { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; margin-bottom: 16px; }
  .filters label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--secondary-text-color); min-width: 0; }
  select { font: inherit; font-size: 14px; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 8px; padding: 8px; max-width: 220px; }
  .button { display: inline-flex; align-items: center; gap: 6px; font: inherit; font-size: 14px; font-weight: 500; border: none; border-radius: 18px; padding: 8px 16px; cursor: pointer; background: var(--secondary-background-color); color: var(--primary-text-color); text-decoration: none; }
  .button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .button.quiet { background: none; color: var(--secondary-text-color); }
  .filters .button { margin-left: auto; }
  button:focus-visible, select:focus-visible, a:focus-visible, input:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .tabs button:focus-visible { outline-color: currentColor; outline-offset: -4px; }

  .episode-head { display: flex; align-items: center; gap: 12px; width: 100%; padding: 12px 16px; background: none; border: none; color: inherit; font: inherit; text-align: left; cursor: pointer; }
  .episode-head > ha-icon { flex: none; }
  .open > .episode-head > ha-icon:first-child { color: var(--ab-open); }
  .resolved > .episode-head > ha-icon:first-child { color: var(--ab-resolved); }
  .stopped > .episode-head > ha-icon:first-child { color: var(--ab-stopped); }
  .interrupted > .episode-head > ha-icon:first-child { color: var(--ab-interrupted); }
  .grow { flex: 1; min-width: 0; }
  .title { font-weight: 500; overflow-wrap: anywhere; }
  .meta { font-size: 13px; color: var(--secondary-text-color); margin-top: 2px; }
  .chevron { color: var(--secondary-text-color); transition: transform .15s; }
  [aria-expanded="true"] .chevron { transform: rotate(180deg); }
  .details { padding: 0 16px 16px; border-top: 1px solid var(--divider-color); }
  .notice { display: flex; gap: 8px; margin-top: 12px; font-size: 14px; line-height: 1.4; }
  .notice ha-icon { color: var(--ab-interrupted); flex: none; }

  .chart { margin-top: 12px; }
  .chart svg { display: block; width: 100%; height: 180px; touch-action: pan-y; }
  .chart text { fill: var(--secondary-text-color); font-size: 11px; }
  .chart .line { fill: none; stroke: var(--primary-color); stroke-width: 2; stroke-linejoin: round; }
  .chart .limit { stroke: var(--ab-interrupted); stroke-dasharray: 5 4; }
  .chart .action { stroke: var(--primary-text-color); stroke-dasharray: 2 3; }
  .chart .cursor { stroke: var(--secondary-text-color); }
  .readout { min-height: 18px; font-size: 12px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }

  .row { display: flex; align-items: baseline; gap: 12px; font-size: 14px; padding: 4px 0; }
  .row .value { white-space: nowrap; font-variant-numeric: tabular-nums; }
  .row .when { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; }
  .meter { height: 4px; border-radius: 2px; background: var(--secondary-background-color); margin-bottom: 4px; }
  .meter div { height: 100%; border-radius: 2px; background: var(--primary-color); }
  .meter.unknown div { background: var(--secondary-text-color); }

  .device { display: flex; align-items: center; gap: 12px; padding: 10px 12px; background: var(--card-background-color); }
  .device + .device { border-top: 1px solid var(--divider-color); }
  .device.dragging { position: relative; z-index: 1; box-shadow: 0 2px 10px rgba(0, 0, 0, .3); }
  .handle { flex: none; cursor: grab; touch-action: none; color: var(--secondary-text-color); padding: 8px 4px; }
  .position { flex: none; width: 20px; text-align: center; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .move { flex: none; background: none; border: none; border-radius: 50%; color: var(--secondary-text-color); cursor: pointer; padding: 4px; }
  .move:disabled { opacity: .3; cursor: default; }
  .manual { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--secondary-text-color); margin-top: 4px; width: fit-content; }
  .manual input { accent-color: var(--primary-color); margin: 0; width: 16px; height: 16px; }
  .live { flex: none; font-size: 14px; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .savebar { position: sticky; bottom: 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 16px; box-shadow: 0 2px 10px rgba(0, 0, 0, .25); }
  [hidden] { display: none !important; }
  @media (max-width: 600px) {
    main { padding: 12px; }
    .filters label { flex: 1 1 40%; }
    select { max-width: none; width: 100%; }
    .move { display: none; }
  }
  @media (prefers-reduced-motion: reduce) { .chevron { transition: none; } }
`;

class AvoidBlackoutPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "log";
    this._entryId = null;
    this._instances = null;
    this._overview = null;
    this._episodes = null;
    this._details = null; // episodio aperto, completo di campioni
    this._expanded = null;
    this._error = null;
    this._filters = { days: "", cause: "", outcome: "" };
    this._draft = null; // ordine in modifica: [{entity_id, manual_only, ...}]
    this._saveMessage = "";
    this._lastKey = null;
    this._loading = false;
    this._resize = new ResizeObserver(() => this._drawChart());
  }

  connectedCallback() {
    this._resize.observe(this);
  }

  disconnectedCallback() {
    this._resize.disconnect();
  }

  set narrow(value) {
    this._narrow = value;
    this._syncMenuButton();
  }

  /** Chiamato da HA a ogni cambio di stato: aggiorna solo ciò che serve. */
  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    this._syncMenuButton();
    if (first) {
      this._renderShell();
      this._load();
      return;
    }
    this._updateLive();
    const key = this._overloadKey();
    if (this._overview && key !== this._lastKey) {
      this._lastKey = key;
      this._loadLog();
    }
  }

  get _lang() {
    return this._hass?.locale?.language || this._hass?.language || "en";
  }

  get _t() {
    return TRANSLATIONS[this._lang.split("-")[0]] || TRANSLATIONS.en;
  }

  get _isAdmin() {
    return Boolean(this._hass?.user?.is_admin);
  }

  // ─── Dati ────────────────────────────────────────────────────────────────

  _ws(command, data = {}) {
    return this._hass.callWS({ type: `avoidblackout/${command}`, ...data });
  }

  /** Cambia quando un episodio inizia, finisce o cambia causa. */
  _overloadKey() {
    const state = this._hass.states[this._overview?.status_entity];
    return JSON.stringify(state?.attributes?.last_overload ?? null);
  }

  async _load() {
    if (this._loading) return;
    this._loading = true;
    this._error = null;
    try {
      this._instances = await this._ws("instances");
      if (!this._instances.some((i) => i.entry_id === this._entryId)) {
        this._entryId = this._instances[0]?.entry_id ?? null;
      }
      if (this._entryId) {
        const data = { entry_id: this._entryId };
        [this._overview, this._episodes] = await Promise.all([
          this._ws("overview", data),
          this._ws("log/list", data),
        ]);
        this._lastKey = this._overloadKey();
        this._resetDraft();
      }
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._loading = false;
    this._render();
  }

  async _loadLog() {
    const entryId = this._entryId;
    try {
      const episodes = await this._ws("log/list", { entry_id: entryId });
      if (entryId !== this._entryId) return;
      this._episodes = episodes;
      if (this._expanded) await this._loadDetails(this._expanded);
    } catch (err) {
      // Integrazione in ricarica: i dati già mostrati restano validi
      console.warn("AvoidBlackout:", err.message || err);
      return;
    }
    if (this._tab === "log") this._render();
  }

  async _loadDetails(id) {
    try {
      const details = await this._ws("log/get", { entry_id: this._entryId, episode_id: id });
      if (this._expanded === id) this._details = details;
    } catch (err) {
      if (this._expanded === id) this._expanded = this._details = null;
    }
  }

  _resetDraft() {
    this._draft = this._overview.managed.map((d) => ({ ...d }));
  }

  get _dirty() {
    const view = (list) => JSON.stringify(list.map((d) => [d.entity_id, d.manual_only]));
    return view(this._draft) !== view(this._overview.managed);
  }

  // ─── Struttura ───────────────────────────────────────────────────────────

  _renderShell() {
    const t = this._t;
    this.shadowRoot.innerHTML = `
      <style>${STYLES}</style>
      <header>
        <div class="bar"><ha-menu-button></ha-menu-button><span>AvoidBlackout</span></div>
        <div class="tabs" role="tablist">
          <button role="tab" data-tab="log">${t.tab_log}</button>
          <button role="tab" data-tab="priority">${t.tab_priority}</button>
        </div>
      </header>
      <main><div class="message">${t.loading}</div></main>`;
    this._main = this.shadowRoot.querySelector("main");
    this._syncMenuButton();
    this._syncTabs();
    this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
    this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
    this.shadowRoot.addEventListener("pointerdown", (ev) => this._onDragStart(ev));
  }

  _syncMenuButton() {
    const button = this.shadowRoot.querySelector("ha-menu-button");
    if (!button) return;
    button.hass = this._hass;
    button.narrow = this._narrow;
  }

  _syncTabs() {
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((tab) =>
      tab.setAttribute("aria-selected", String(tab.dataset.tab === this._tab)));
  }

  _render() {
    const t = this._t;
    this._syncTabs();
    if (this._error) {
      this._main.innerHTML = `<div class="message"><p>${escapeHtml(fmt(t.load_error, { error: this._error }))}</p>
        <button class="button" data-action="retry">${t.retry}</button></div>`;
      return;
    }
    if (!this._entryId) {
      this._main.innerHTML = `<div class="message">${t.no_instance}</div>`;
      return;
    }
    // Il re-render ricrea i controlli: si rimette il focus su quello in uso
    const focused = this.shadowRoot.activeElement?.dataset?.focus;
    this._main.innerHTML = this._tab === "log" ? this._logHtml() : this._priorityHtml();
    if (focused) this._main.querySelector(`[data-focus="${CSS.escape(focused)}"]`)?.focus();
    this._drawChart();
    this._updateLive();
  }

  _select(name, label, options, value) {
    return `<label>${label}<select data-filter="${name}" data-focus="filter-${name}">${options.map(([v, text]) =>
      `<option value="${escapeHtml(v)}" ${v === value ? "selected" : ""}>${escapeHtml(text)}</option>`).join("")}
    </select></label>`;
  }

  _instanceSelect() {
    if (this._instances.length < 2) return "";
    return this._select("instance", this._t.instance,
      this._instances.map((i) => [i.entry_id, i.title]), this._entryId);
  }

  // ─── Registro ────────────────────────────────────────────────────────────

  _causeName(cause) {
    if (!cause) return this._t.cause_unknown;
    return cause.name || this._t.unidentified;
  }

  _filteredEpisodes() {
    const { days, cause, outcome } = this._filters;
    const since = days ? Date.now() - Number(days) * 86400000 : 0;
    return this._episodes.filter((e) =>
      Date.parse(e.started_at) >= since
      && (!outcome || e.outcome === outcome)
      && (!cause || (e.cause && (e.cause.entity_id || UNIDENTIFIED) === cause)));
  }

  _logHtml() {
    const t = this._t;
    if (!this._episodes.length) {
      return `${this._instances.length > 1 ? `<div class="filters">${this._instanceSelect()}</div>` : ""}
        <div class="box message">${t.empty}</div>`;
    }
    const causes = new Map();
    this._episodes.forEach((e) => {
      if (e.cause) causes.set(e.cause.entity_id || UNIDENTIFIED, this._causeName(e.cause));
    });
    const outcomes = ["resolved", "open", "interrupted", "stopped"].map((o) => [o, t[`outcome_${o}`]]);
    const periods = [7, 30].map((n) => [String(n), fmt(t.period_days, { n })]);
    const episodes = this._filteredEpisodes();
    return `
      <div class="filters">
        ${this._instanceSelect()}
        ${this._select("days", t.period, [["", t.period_all], ...periods], this._filters.days)}
        ${this._select("cause", t.cause, [["", t.cause_all], ...causes], this._filters.cause)}
        ${this._select("outcome", t.outcome, [["", t.outcome_all], ...outcomes], this._filters.outcome)}
        ${this._isAdmin ? `<button class="button quiet" data-action="clear">${t.clear}</button>` : ""}
      </div>
      ${episodes.map((e) => this._episodeHtml(e)).join("") || `<div class="box message">${t.empty_filtered}</div>`}`;
  }

  _episodeHtml(episode) {
    const t = this._t;
    const expanded = this._expanded === episode.id;
    const rise = episode.cause?.rise != null
      ? ` +${this._watts(episode.cause.rise)} W${episode.cause.estimated && episode.cause.entity_id ? ` (${t.estimated})` : ""}` : "";
    const date = new Date(episode.started_at).toLocaleString(this._lang, {
      day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
      ...(new Date(episode.started_at).getFullYear() !== new Date().getFullYear() && { year: "numeric" }),
    });
    const meta = [
      date,
      fmt(t.peak, { w: this._watts(episode.peak_power) }),
      fmt(t.threshold, { w: this._watts(episode.threshold) }),
      // Dopo un blackout la durata reale non è nota
      episode.ended_at && episode.outcome !== "interrupted" && this._duration((Date.parse(episode.ended_at) - Date.parse(episode.started_at)) / 1000),
      t[`outcome_${episode.outcome}`],
      episode.test_mode && t.test,
    ].filter(Boolean);
    return `
      <div class="box ${escapeHtml(episode.outcome)}">
        <button class="episode-head" data-action="toggle" data-id="${escapeHtml(episode.id)}" data-focus="episode-${escapeHtml(episode.id)}" aria-expanded="${expanded}">
          <ha-icon icon="${OUTCOME_ICONS[episode.outcome] || OUTCOME_ICONS.open}"></ha-icon>
          <span class="grow">
            <div class="title">${escapeHtml(this._causeName(episode.cause) + rise)}</div>
            <div class="meta">${escapeHtml(meta.join(" · "))}</div>
          </span>
          <ha-icon class="chevron" icon="mdi:chevron-down"></ha-icon>
        </button>
        ${expanded && this._details?.id === episode.id ? this._detailsHtml(this._details) : ""}
      </div>`;
  }

  _detailsHtml(episode) {
    const t = this._t;
    const start = Date.parse(episode.started_at);
    const max = Math.max(episode.peak_power, 1);
    const meter = (power, unknown) =>
      `<div class="meter ${unknown ? "unknown" : ""}"><div style="width:${Math.min(100, (power / max) * 100)}%"></div></div>`;

    const active = episode.active.map((d) => `
      <div class="row"><span class="grow">${escapeHtml(d.name)}</span>
        <span class="value">${d.power == null ? t.unmeasured : `${this._watts(d.power)} W`}</span></div>
      ${d.power == null ? "" : meter(d.power)}`).join("");
    const unidentified = episode.unidentified_power > 0 ? `
      <div class="row"><span class="grow">${t.unidentified_power}</span>
        <span class="value">${this._watts(episode.unidentified_power)} W</span></div>
      ${meter(episode.unidentified_power, true)}` : "";

    const contributors = episode.contributors.map((c) => `
      <div class="row"><span class="grow">${escapeHtml(this._causeName(c))}</span>
        <span class="when">${c.at ? this._relative((Date.parse(c.at) - start) / 1000) : ""}</span>
        <span class="value">${c.rise == null ? t.unmeasured : `+${this._watts(c.rise)} W`}</span></div>`).join("");

    const actions = episode.actions.map((a) => {
      const key = a.type === "shed_failed" ? "shed_failed" : episode.test_mode ? "shed_test" : "shed";
      return `<div class="row"><span class="grow">${escapeHtml(fmt(t[key], a))}</span>
        <span class="when">${this._relative((Date.parse(a.at) - start) / 1000)}</span>
        <span class="value">${a.power == null ? "" : `${this._watts(a.power)} W`}</span></div>`;
    }).join("");
    const none = { resolved: t.no_actions, open: t.no_actions_open }[episode.outcome] || t.no_actions_lost;

    return `
      <div class="details">
        ${episode.outcome === "interrupted" ? `<div class="notice"><ha-icon icon="mdi:alert"></ha-icon><span>${t.interrupted_hint}</span></div>` : ""}
        <div class="chart"><svg role="img" aria-label="${t.chart_label}"></svg><div class="readout"></div></div>
        ${active || unidentified ? `<h3>${t.active_title}</h3>${active}${unidentified}` : ""}
        ${contributors ? `<h3>${t.contributors_title}</h3>${contributors}` : ""}
        <h3>${t.actions_title}</h3>
        ${actions || (episode.no_load_available ? "" : `<div class="row">${none}</div>`)}
        ${episode.no_load_available ? `<div class="row">${t.no_load}</div>` : ""}
      </div>`;
  }

  /** Curva del consumo con la soglia e gli istanti di sgancio. */
  _drawChart() {
    const svg = this.shadowRoot.querySelector(".chart svg");
    const episode = this._details;
    if (!svg || !episode?.samples.length) return;
    const width = svg.clientWidth;
    const height = svg.clientHeight;
    if (!width) return;
    const samples = episode.samples;
    const pad = { top: 16, right: 8, bottom: 20, left: 8 };
    const t0 = Math.min(samples[0][0], 0);
    const t1 = Math.max(samples[samples.length - 1][0], t0 + 1);
    const top = Math.max(episode.threshold, ...samples.map((s) => s[1])) * 1.08;
    const low = Math.min(0, ...samples.map((s) => s[1])); // negativo con il fotovoltaico
    const x = (s) => pad.left + ((s - t0) / (t1 - t0)) * (width - pad.left - pad.right);
    const y = (w) => height - pad.bottom - ((w - low) / (top - low)) * (height - pad.top - pad.bottom);

    // A gradini: il contatore mantiene il valore fino alla lettura successiva
    const path = samples.map(([s, w], i) =>
      i ? `H${x(s).toFixed(1)}V${y(w).toFixed(1)}` : `M${x(s).toFixed(1)},${y(w).toFixed(1)}`).join("");
    const start = Date.parse(episode.started_at);
    const clock = (s) => new Date(start + s * 1000).toLocaleTimeString(this._lang);
    const actions = episode.actions
      .map((a) => (Date.parse(a.at) - start) / 1000)
      .filter((s) => s >= t0 && s <= t1)
      .map((s) => `<line class="action" x1="${x(s)}" x2="${x(s)}" y1="${pad.top}" y2="${height - pad.bottom}"></line>`).join("");
    const limit = y(episode.threshold);
    svg.innerHTML = `
      ${actions}
      <line class="limit" x1="${pad.left}" x2="${width - pad.right}" y1="${limit}" y2="${limit}"></line>
      <path class="line" d="${path}"></path>
      <text x="${pad.left}" y="${limit - 5}">${fmt(this._t.threshold, { w: this._watts(episode.threshold) })}</text>
      <text x="${pad.left}" y="${height - 5}">${clock(t0)}</text>
      <text x="${width - pad.right}" y="${height - 5}" text-anchor="end">${clock(t1)}</text>
      <line class="cursor" y1="${pad.top}" y2="${height - pad.bottom}" visibility="hidden"></line>`;

    const cursor = svg.querySelector(".cursor");
    const readout = this.shadowRoot.querySelector(".readout");
    svg.onpointermove = (ev) => {
      const at = t0 + ((ev.clientX - svg.getBoundingClientRect().left - pad.left) / (width - pad.left - pad.right)) * (t1 - t0);
      const sample = samples.filter((s) => s[0] <= at).pop() || samples[0];
      const time = Math.min(Math.max(at, t0), t1);
      cursor.setAttribute("x1", x(time));
      cursor.setAttribute("x2", x(time));
      cursor.setAttribute("visibility", "visible");
      readout.textContent = `${clock(time)} · ${this._watts(sample[1])} W`;
    };
    svg.onpointerleave = () => {
      cursor.setAttribute("visibility", "hidden");
      readout.textContent = "";
    };
  }

  // ─── Priorità ────────────────────────────────────────────────────────────

  _priorityHtml() {
    const t = this._t;
    const admin = this._isAdmin;
    const last = this._draft.length - 1;
    const rows = this._draft.map((d, i) => `
      <div class="device" data-entity="${escapeHtml(d.entity_id)}">
        ${admin ? `<ha-icon class="handle" icon="mdi:drag" title="${t.drag}"></ha-icon>` : ""}
        <span class="position">${i + 1}</span>
        <div class="grow">
          <div class="title">${escapeHtml(d.name)}</div>
          <label class="manual"><input type="checkbox" data-manual="${escapeHtml(d.entity_id)}" data-focus="manual-${escapeHtml(d.entity_id)}" ${d.manual_only ? "checked" : ""} ${admin ? "" : "disabled"}>${t.manual_only}</label>
        </div>
        <span class="live" data-live="${escapeHtml(d.entity_id)}" data-sensor="${escapeHtml(d.power_sensor)}"></span>
        ${admin ? `
          <button class="move" data-action="up" data-index="${i}" data-focus="up-${escapeHtml(d.entity_id)}" ${i === 0 ? "disabled" : ""} aria-label="${escapeHtml(fmt(t.move_up, d))}"><ha-icon icon="mdi:chevron-up"></ha-icon></button>
          <button class="move" data-action="down" data-index="${i}" data-focus="down-${escapeHtml(d.entity_id)}" ${i === last ? "disabled" : ""} aria-label="${escapeHtml(fmt(t.move_down, d))}"><ha-icon icon="mdi:chevron-down"></ha-icon></button>` : ""}
      </div>`).join("");
    const observed = this._overview.observed.map((d) => `
      <div class="device"><span class="grow title">${escapeHtml(d.name)}</span>
        <span class="live" data-live="${escapeHtml(d.entity_id)}" data-sensor="${escapeHtml(d.power_sensor)}"></span></div>`).join("");
    return `
      ${this._instances.length > 1 ? `<div class="filters">${this._instanceSelect()}</div>` : ""}
      <p class="hint">${t.priority_intro}${admin ? "" : ` ${t.priority_readonly}`}</p>
      <div class="box devices">${rows}</div>
      <div class="box savebar" role="status" ${this._dirty || this._saveMessage ? "" : "hidden"}>
        <span class="grow">${escapeHtml(this._saveMessage || t.unsaved)}</span>
        ${this._dirty ? `<button class="button quiet" data-action="cancel">${t.cancel}</button>
          <button class="button primary" data-action="save" data-focus="save">${t.save}</button>` : ""}
      </div>
      <h2>${t.observed_title}</h2>
      <p class="hint">${t.observed_intro}</p>
      <div class="box">${observed || `<div class="message">${t.observed_empty}</div>`}</div>
      ${admin ? `<a class="button" href="/config/integrations/integration/avoidblackout" data-action="configure">${t.configure}</a>` : ""}`;
  }

  /** Aggiorna solo i consumi, senza toccare i controlli che l'utente sta usando. */
  _updateLive() {
    this.shadowRoot.querySelectorAll("[data-live]").forEach((el) => {
      const text = this._liveText(el.dataset.live, el.dataset.sensor);
      if (el.textContent !== text) el.textContent = text;
    });
  }

  _liveText(entityId, sensorId) {
    const t = this._t;
    const sensor = this._hass.states[sensorId];
    const watts = Number(sensor?.state) * (WATT_FACTORS[sensor?.attributes.unit_of_measurement] ?? 1);
    if (sensor && sensor.state !== "" && Number.isFinite(watts)) return `${this._watts(watts)} W`;
    const state = this._hass.states[entityId]?.state;
    if (!state || state === "unavailable" || state === "unknown") return t.unavailable;
    return state === "off" ? t.off : t.on;
  }

  _move(from, to) {
    const [item] = this._draft.splice(from, 1);
    this._draft.splice(to, 0, item);
    this._saveMessage = "";
  }

  /** Trascinamento con pointer events: funziona con mouse e touch. */
  _onDragStart(ev) {
    const handle = ev.target.closest?.(".handle");
    if (!handle || ev.button !== 0) return;
    ev.preventDefault();
    const row = handle.closest(".device");
    const list = row.parentElement;
    const from = [...list.children].indexOf(row);
    let startY = ev.clientY;
    row.classList.add("dragging");
    handle.setPointerCapture(ev.pointerId);

    const onMove = (move) => {
      const shift = (sibling, before) => {
        // Spostare la riga nel DOM ne cambia la posizione: si compensa l'origine
        const old = row.offsetTop;
        list.insertBefore(row, before);
        startY += row.offsetTop - old;
      };
      const prev = row.previousElementSibling;
      const next = row.nextElementSibling;
      const middle = (el) => el.getBoundingClientRect().top + el.offsetHeight / 2;
      if (prev && move.clientY < middle(prev)) shift(prev, prev);
      else if (next && move.clientY > middle(next)) shift(next, next.nextElementSibling);
      row.style.transform = `translateY(${move.clientY - startY}px)`;
    };
    const finish = (end) => {
      handle.removeEventListener("pointermove", onMove);
      handle.removeEventListener("pointerup", finish);
      handle.removeEventListener("pointercancel", finish);
      const to = [...list.children].indexOf(row);
      if (end.type === "pointerup" && to !== from) this._move(from, to);
      this._render();
    };
    handle.addEventListener("pointermove", onMove);
    handle.addEventListener("pointerup", finish);
    handle.addEventListener("pointercancel", finish);
  }

  async _save() {
    const t = this._t;
    const draft = this._draft.map((d) => ({ ...d }));
    try {
      await this._ws("priority/set", {
        entry_id: this._entryId,
        managed_entities: draft.map((d) => d.entity_id),
        manual_restore_only: draft.filter((d) => d.manual_only).map((d) => d.entity_id),
      });
      this._overview.managed = draft;
      this._saveMessage = t.saved;
      setTimeout(() => {
        if (this._saveMessage !== t.saved) return;
        this._saveMessage = "";
        // Nasconde solo la barra: un re-render interromperebbe un trascinamento
        if (!this._dirty) this.shadowRoot.querySelector(".savebar")?.setAttribute("hidden", "");
      }, 3000);
    } catch (err) {
      this._saveMessage = fmt(t.save_error, { error: err.message || err });
    }
    this._render();
  }

  // ─── Eventi ──────────────────────────────────────────────────────────────

  async _onClick(ev) {
    const tab = ev.target.closest("[data-tab]");
    if (tab) {
      this._tab = tab.dataset.tab;
      if (this._instances || this._error) this._render();
      else this._syncTabs();
      return;
    }
    const el = ev.target.closest("[data-action]");
    if (!el) return;
    const index = Number(el.dataset.index);
    switch (el.dataset.action) {
      case "retry":
        this._load();
        break;
      case "toggle": {
        const id = el.dataset.id;
        this._details = null;
        this._expanded = this._expanded === id ? null : id;
        if (this._expanded) await this._loadDetails(id);
        this._render();
        break;
      }
      case "clear":
        if (!confirm(this._t.clear_confirm)) return;
        try {
          await this._ws("log/clear", { entry_id: this._entryId });
          this._expanded = this._details = null;
          this._filters = { days: "", cause: "", outcome: "" };
          await this._loadLog();
        } catch (err) {
          this._error = err.message || String(err);
          this._render();
        }
        break;
      case "up":
      case "down":
        this._move(index, index + (el.dataset.action === "up" ? -1 : 1));
        this._render();
        break;
      case "cancel":
        this._saveMessage = "";
        this._resetDraft();
        this._render();
        break;
      case "save":
        this._save();
        break;
      case "configure":
        // Navigazione interna di HA, senza ricaricare la pagina
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
        ev.preventDefault();
        history.pushState(null, "", el.getAttribute("href"));
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
        break;
    }
  }

  _onChange(ev) {
    const { filter, manual } = ev.target.dataset;
    if (filter === "instance") {
      this._entryId = ev.target.value;
      this._expanded = this._details = null;
      this._filters = { days: "", cause: "", outcome: "" };
      this._load();
    } else if (filter) {
      this._filters[filter] = ev.target.value;
      this._render();
    } else if (manual) {
      this._draft.find((d) => d.entity_id === manual).manual_only = ev.target.checked;
      this._saveMessage = "";
      this._render();
    }
  }

  // ─── Formattazione ───────────────────────────────────────────────────────

  _watts(value) {
    return Math.round(value).toLocaleString(this._lang);
  }

  _duration(seconds) {
    const s = Math.max(0, Math.round(seconds));
    if (s < 60) return `${s} s`;
    if (s < 3600) return `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ""}`;
    return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} min`;
  }

  _relative(seconds) {
    if (Math.abs(seconds) < 1) return this._t.at_start;
    return fmt(seconds < 0 ? this._t.before : this._t.after, { s: this._duration(Math.abs(seconds)) });
  }
}

if (!customElements.get("avoidblackout-panel")) {
  customElements.define("avoidblackout-panel", AvoidBlackoutPanel);
}
