/**
 * Pannello AvoidBlackout nella barra laterale: registro dei sovraccarichi,
 * statistiche, ordine di sgancio e soglie. I dati arrivano dai comandi websocket
 * avoidblackout/*, i consumi live dagli stati di Home Assistant.
 */
const TRANSLATIONS = {
  it: {
    tab_log: "Registro",
    tab_stats: "Statistiche",
    tab_limits: "Soglie",
    no_chart: "Il grafico è conservato solo per i 100 sovraccarichi più recenti.",
    stats_empty: "Nessun sovraccarico nel periodo scelto.",
    stats_basis: "{n} sovraccarichi dal {date}.",
    stats_basis_one: "1 sovraccarico, il {date}.",
    stat_overloads: "Sovraccarichi",
    stat_time: "Tempo oltre la soglia",
    stat_sheds: "Spegnimenti",
    stat_failed: "Spegnimenti falliti",
    stat_blackouts: "Possibili blackout",
    stats_causes: "Cosa li causa",
    stats_sheds: "Cosa viene spento",
    stats_no_sheds: "Nessuno spegnimento nel periodo.",
    stats_hours: "Quando succedono",
    stats_peak_slot: "Fascia più critica: {slot}, {n} su {total}.",
    stats_day: "Giorno",
    stats_cell: "{day}, {slot}: {n}",
    show_in_log: "Mostra nel registro",
    limits_intro: "Consumo delle ultime 24 ore. Trascina la soglia sul grafico o usa i cursori.",
    limits_readonly: "Solo un amministratore può modificare le soglie.",
    limits_no_history: "Nessuno storico disponibile per i sensori di potenza. Puoi comunque modificare i valori.",
    limits_threshold: "Soglia",
    limits_debounce: "Attesa prima di intervenire",
    whatif_title: "Nelle ultime 24 ore",
    whatif_current: "Con i valori attuali",
    whatif_new: "Con i nuovi valori",
    whatif_trips: "{n} interventi",
    whatif_trips_one: "1 intervento",
    whatif_trips_none: "nessun intervento",
    whatif_time: "{s} oltre la soglia",
    whatif_hint: "Stima sul consumo registrato, che risente già dei carichi spenti in quel periodo.",
    over_now: "Il consumo attuale ({w} W) supera questa soglia: dopo {s} s inizierà lo spegnimento dei carichi.",
    limits_saved: "Soglie salvate",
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
    tab_stats: "Statistics",
    tab_limits: "Thresholds",
    no_chart: "The chart is kept only for the 100 most recent overloads.",
    stats_empty: "No overloads in the selected period.",
    stats_basis: "{n} overloads since {date}.",
    stats_basis_one: "1 overload, on {date}.",
    stat_overloads: "Overloads",
    stat_time: "Time over threshold",
    stat_sheds: "Loads turned off",
    stat_failed: "Failed turn-offs",
    stat_blackouts: "Possible blackouts",
    stats_causes: "What causes them",
    stats_sheds: "What gets turned off",
    stats_no_sheds: "Nothing was turned off in this period.",
    stats_hours: "When they happen",
    stats_peak_slot: "Most critical time: {slot}, {n} of {total}.",
    stats_day: "Day",
    stats_cell: "{day}, {slot}: {n}",
    show_in_log: "Show in log",
    limits_intro: "Consumption over the last 24 hours. Drag the threshold on the chart or use the sliders.",
    limits_readonly: "Only an administrator can change the thresholds.",
    limits_no_history: "No history available for the power sensors. You can still change the values.",
    limits_threshold: "Threshold",
    limits_debounce: "Wait before acting",
    whatif_title: "Over the last 24 hours",
    whatif_current: "With the current values",
    whatif_new: "With the new values",
    whatif_trips: "{n} interventions",
    whatif_trips_one: "1 intervention",
    whatif_trips_none: "no interventions",
    whatif_time: "{s} over the threshold",
    whatif_hint: "Estimated from recorded consumption, which already reflects loads turned off in that period.",
    over_now: "Current consumption ({w} W) is above this threshold: loads will start turning off after {s} s.",
    limits_saved: "Thresholds saved",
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
  .tabs { display: flex; padding: 0 12px; overflow-x: auto; }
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
  .chart text { fill: var(--secondary-text-color); font-size: 11px; paint-order: stroke; stroke: var(--card-background-color); stroke-width: 4px; }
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

  .tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin: 12px 0; }
  .tiles .box { margin: 0; padding: 12px 16px; }
  .tiles .number { font-size: 24px; font-weight: 500; }
  .pad { padding: 12px 16px; }
  .pad h2 { margin: 0 0 8px; }
  .rank { display: block; width: 100%; background: none; border: none; color: inherit; font: inherit; text-align: left; padding: 2px 0; }
  button.rank { cursor: pointer; }
  button.rank:hover .grow { text-decoration: underline; }
  .hours { width: 100%; border-collapse: separate; border-spacing: 2px; table-layout: fixed; font-size: 11px; color: var(--secondary-text-color); }
  .hours th { font-weight: 400; padding: 0; text-align: left; white-space: nowrap; }
  .hours th:first-child { width: 32px; }
  .hours td { height: 22px; padding: 0; border-radius: 3px; background: var(--secondary-background-color); position: relative; }
  .hours td div { position: absolute; inset: 0; border-radius: 3px; background: var(--primary-color); }
  .hours td span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }

  .history { position: relative; }
  .history svg { display: block; width: 100%; height: 260px; }
  .history text { fill: var(--secondary-text-color); font-size: 11px; }
  .history .area { fill: var(--primary-color); opacity: .25; }
  .history .line { fill: none; stroke: var(--primary-color); stroke-width: 1.5; }
  .history .limit { stroke: var(--ab-interrupted); stroke-width: 2; }
  .history .saved { stroke: var(--secondary-text-color); stroke-dasharray: 5 4; }
  .history .cursor { stroke: var(--secondary-text-color); }
  .grip { position: absolute; left: 0; right: 0; height: 32px; margin-top: -16px; cursor: ns-resize; touch-action: none; display: flex; align-items: center; justify-content: flex-end; }
  .grip span { background: var(--ab-interrupted); color: #fff; font-size: 12px; font-weight: 500; padding: 3px 10px; border-radius: 12px; font-variant-numeric: tabular-nums; }
  .grip.fixed { cursor: default; pointer-events: none; }
  .control { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 4px 12px; margin-top: 16px; font-size: 14px; }
  .control input[type="range"] { grid-column: 1 / -1; width: 100%; height: 24px; margin: 0; background: none; appearance: none; -webkit-appearance: none; cursor: pointer; }
  .control input[type="range"]::-webkit-slider-runnable-track { height: 4px; border-radius: 2px; background: var(--divider-color); }
  .control input[type="range"]::-moz-range-track { height: 4px; border-radius: 2px; background: var(--divider-color); }
  .control input[type="range"]::-webkit-slider-thumb { -webkit-appearance: none; width: 20px; height: 20px; margin-top: -8px; border-radius: 50%; background: var(--primary-color); }
  .control input[type="range"]::-moz-range-thumb { width: 20px; height: 20px; border: none; border-radius: 50%; background: var(--primary-color); }
  .control input:disabled { opacity: .5; cursor: default; }
  .control input[type="number"] { font: inherit; width: 90px; text-align: right; color: inherit; background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 8px; padding: 6px 8px; }

  .savebar { position: sticky; bottom: 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 16px; box-shadow: 0 2px 10px rgba(0, 0, 0, .25); }
  [hidden] { display: none !important; }
  @media (max-width: 600px) {
    main { padding: 12px; }
    .filters label { flex: 1 1 40%; }
    select { max-width: none; width: 100%; }
    .move { display: none; }
    .tabs { padding: 0; }
    .tabs button { padding: 12px; }
    .hours { border-spacing: 1px; }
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
    this._limits = null; // soglia e attesa in modifica
    this._history = null; // consumo delle ultime 24 ore
    this._gripping = false;
    this._saveMessage = "";
    this._lastKey = null;
    this._loading = false;
    this._resize = new ResizeObserver(() => this._drawCharts());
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
        this._resetLimits();
        this._history = null;
        if (this._tab === "limits") this._loadLimits();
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
    if (this._tab === "log" || this._tab === "stats") this._render();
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
          <button role="tab" data-tab="stats">${t.tab_stats}</button>
          <button role="tab" data-tab="priority">${t.tab_priority}</button>
          <button role="tab" data-tab="limits">${t.tab_limits}</button>
        </div>
      </header>
      <main><div class="message">${t.loading}</div></main>`;
    this._main = this.shadowRoot.querySelector("main");
    this._syncMenuButton();
    this._syncTabs();
    this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
    this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
    this.shadowRoot.addEventListener("input", (ev) => this._onInput(ev));
    this.shadowRoot.addEventListener("pointerdown", (ev) => this._onDragStart(ev));
    this.shadowRoot.addEventListener("pointerover", (ev) => this._onPointerOver(ev));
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
    const views = {
      log: () => this._logHtml(),
      stats: () => this._statsHtml(),
      priority: () => this._priorityHtml(),
      limits: () => this._limitsHtml(),
    };
    this._main.innerHTML = views[this._tab]();
    if (focused) this._main.querySelector(`[data-focus="${CSS.escape(focused)}"]`)?.focus();
    this._drawCharts();
    this._updateLive();
  }

  _drawCharts() {
    if (!this._overview) return;
    if (this._tab === "log") this._drawChart();
    else if (this._tab === "limits" && this._main.querySelector(".savebar")) this._updateLimits();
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
    const episodes = this._filteredEpisodes();
    return `
      <div class="filters">
        ${this._instanceSelect()}
        ${this._select("days", t.period, this._periodOptions(), this._filters.days)}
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
        ${episode.samples.length
          ? `<div class="chart"><svg role="img" aria-label="${t.chart_label}"></svg><div class="readout"></div></div>`
          : `<div class="notice">${t.no_chart}</div>`}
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

  // ─── Statistiche ─────────────────────────────────────────────────────────

  _periodOptions() {
    const t = this._t;
    return [["", t.period_all], ...[7, 30, 90].map((n) => [String(n), fmt(t.period_days, { n })])];
  }

  /** Conta gli elementi per chiave, dal più frequente. */
  _ranking(items) {
    const counts = new Map();
    items.forEach(({ key, name }) => {
      const entry = counts.get(key) || { key, name, n: 0 };
      entry.n += 1;
      counts.set(key, entry);
    });
    return [...counts.values()].sort((a, b) => b.n - a.n);
  }

  _rankingHtml(rows, clickable) {
    const max = rows[0]?.n || 1;
    return rows.map((row) => {
      const content = `<span class="row"><span class="grow">${escapeHtml(row.name)}</span><span class="value">${row.n}</span></span>
        <div class="meter"><div style="width:${(row.n / max) * 100}%"></div></div>`;
      return clickable
        ? `<button class="rank" data-action="show-cause" data-cause="${escapeHtml(row.key)}" title="${this._t.show_in_log}">${content}</button>`
        : `<div class="rank">${content}</div>`;
    }).join("");
  }

  _statsHtml() {
    const t = this._t;
    const days = this._filters.days;
    const since = days ? Date.now() - Number(days) * 86400000 : 0;
    const episodes = this._episodes.filter((e) => Date.parse(e.started_at) >= since);
    const filters = `<div class="filters">${this._instanceSelect()}
      ${this._select("days", t.period, this._periodOptions(), days)}</div>`;
    if (!episodes.length) return `${filters}<div class="box message">${t.stats_empty}</div>`;

    // La durata di un episodio interrotto da un blackout non è nota
    const seconds = episodes
      .filter((e) => e.ended_at && e.outcome !== "interrupted")
      .reduce((sum, e) => sum + (Date.parse(e.ended_at) - Date.parse(e.started_at)) / 1000, 0);
    // In modalità test gli spegnimenti sono solo simulati
    const actions = episodes.filter((e) => !e.test_mode).flatMap((e) => e.actions);
    const sheds = actions.filter((a) => a.type === "shed");
    const failed = actions.length - sheds.length;
    const blackouts = episodes.filter((e) => e.outcome === "interrupted").length;
    const tiles = [
      [t.stat_overloads, episodes.length],
      [t.stat_time, this._duration(seconds)],
      [t.stat_sheds, sheds.length],
      ...(failed ? [[t.stat_failed, failed]] : []),
      [t.stat_blackouts, blackouts],
    ];
    const causes = this._ranking(episodes.map((e) => ({
      key: e.cause ? e.cause.entity_id || UNIDENTIFIED : "", name: this._causeName(e.cause),
    })));
    const shedRanking = this._ranking(sheds.map((a) => ({ key: a.entity_id, name: a.name })));
    const first = new Date(episodes[episodes.length - 1].started_at)
      .toLocaleDateString(this._lang, { day: "numeric", month: "long", year: "numeric" });
    return `${filters}
      <p class="hint">${escapeHtml(fmt(episodes.length === 1 ? t.stats_basis_one : t.stats_basis, { n: episodes.length, date: first }))}</p>
      <div class="tiles">${tiles.map(([label, value]) => `
        <div class="box"><div class="number">${value}</div><div class="meta">${label}</div></div>`).join("")}</div>
      <div class="box pad"><h2>${t.stats_causes}</h2>
        ${this._rankingHtml(causes.filter((c) => c.key), true)}${this._rankingHtml(causes.filter((c) => !c.key), false)}</div>
      <div class="box pad"><h2>${t.stats_sheds}</h2>
        ${this._rankingHtml(shedRanking, false) || `<div class="meta">${t.stats_no_sheds}</div>`}</div>
      <div class="box pad"><h2>${t.stats_hours}</h2>${this._hoursHtml(episodes)}</div>`;
  }

  /** Mappa giorno × ora: una tabella vera, leggibile anche dagli screen reader. */
  _hoursHtml(episodes) {
    const t = this._t;
    const grid = Array.from({ length: 7 }, () => Array(24).fill(0));
    const byHour = Array(24).fill(0);
    episodes.forEach((e) => {
      const date = new Date(e.started_at);
      grid[(date.getDay() + 6) % 7][date.getHours()] += 1; // settimana da lunedì
      byHour[date.getHours()] += 1;
    });
    const max = Math.max(...grid.flat());
    const peak = byHour.indexOf(Math.max(...byHour));
    const slot = (h) => `${String(h).padStart(2, "0")}:00–${String((h + 1) % 24).padStart(2, "0")}:00`;
    // 1 gennaio 2024 era un lunedì
    const day = (i, weekday) => new Date(2024, 0, 1 + i).toLocaleDateString(this._lang, { weekday });
    const rows = grid.map((hours, i) => `<tr><th scope="row">${day(i, "short")}</th>${hours.map((n, h) => {
      const label = fmt(t.stats_cell, { day: day(i, "long"), slot: slot(h), n });
      return `<td data-cell="${escapeHtml(label)}">${n ? `<div style="opacity:${0.25 + 0.75 * (n / max)}"></div>` : ""}<span>${n}</span></td>`;
    }).join("")}</tr>`).join("");
    return `
      <p class="hint">${fmt(t.stats_peak_slot, { slot: slot(peak), n: byHour[peak], total: episodes.length })}</p>
      <table class="hours"><thead><tr><th scope="col"><span hidden>${t.stats_day}</span></th>
        ${[0, 6, 12, 18].map((h) => `<th scope="colgroup" colspan="6">${String(h).padStart(2, "0")}:00</th>`).join("")}</tr></thead>
        <tbody>${rows}</tbody></table>
      <div class="readout"></div>`;
  }

  _onPointerOver(ev) {
    const readout = this._tab === "stats" && this.shadowRoot.querySelector(".readout");
    if (readout) readout.textContent = ev.target.closest?.("[data-cell]")?.dataset.cell ?? "";
  }

  // ─── Soglie ──────────────────────────────────────────────────────────────

  get _limitsDirty() {
    return this._limits.threshold !== this._overview.threshold
      || this._limits.debounce !== this._overview.debounce;
  }

  /** Ricarica valori e storico: possono essere cambiati dalle entità number. */
  async _loadLimits() {
    const entryId = this._entryId;
    if (!entryId) return;
    try {
      const data = { entry_id: entryId };
      const [overview, history] = await Promise.all([this._ws("overview", data), this._ws("history", data)]);
      if (entryId !== this._entryId) return;
      const dirty = this._limitsDirty;
      this._overview.threshold = overview.threshold;
      this._overview.debounce = overview.debounce;
      if (!dirty) this._resetLimits();
      this._history = history;
    } catch (err) {
      if (entryId !== this._entryId) return;
      this._history = { points: [] };
      console.warn("AvoidBlackout:", err.message || err);
    }
    if (this._tab === "limits" && !this._gripping) this._render();
  }

  _resetLimits() {
    this._limits = { threshold: this._overview.threshold, debounce: this._overview.debounce };
  }

  /** Fondo scala del grafico: fisso durante il trascinamento. */
  _historyTop() {
    const peak = (this._history?.points || []).reduce((max, p) => Math.max(max, p[2]), 0);
    const max = this._overview.limits.threshold[1];
    return Math.min(max, Math.ceil((Math.max(peak, this._overview.threshold) * 1.25) / 500) * 500);
  }

  _limitsHtml() {
    const t = this._t;
    const admin = this._isAdmin;
    const disabled = admin ? "" : "disabled";
    const control = (key, label, unit, step) => {
      const [min, max] = this._overview.limits[key];
      const value = this._limits[key];
      const attrs = `data-limit="${key}" min="${min}" value="${value}" ${disabled}`;
      const top = key === "threshold" ? Math.max(this._historyTop(), value) : max;
      return `<div class="control">
        <span id="label-${key}">${label}</span>
        <span><input type="number" ${attrs} max="${max}" step="1" data-focus="number-${key}" aria-labelledby="label-${key}"> ${unit}</span>
        <input type="range" ${attrs} max="${top}" step="${step}" data-focus="range-${key}" aria-labelledby="label-${key}"></div>`;
    };
    const chart = !this._history ? `<div class="message">${t.loading}</div>`
      : !this._history.points.length ? `<div class="message">${t.limits_no_history}</div>`
      : `<div class="history"><svg role="img" aria-label="${t.limits_intro}"></svg>
          <div class="grip ${admin ? "" : "fixed"}"><span></span></div></div><div class="readout"></div>`;
    return `
      ${this._instances.length > 1 ? `<div class="filters">${this._instanceSelect()}</div>` : ""}
      <p class="hint">${admin ? t.limits_intro : t.limits_readonly}</p>
      <div class="box pad">${chart}
        ${control("threshold", t.limits_threshold, "W", 50)}
        ${control("debounce", t.limits_debounce, "s", 1)}
        <div class="notice over-now" role="status" hidden><ha-icon icon="mdi:alert"></ha-icon><span></span></div>
      </div>
      ${this._history?.points.length ? `<div class="box pad"><h2>${t.whatif_title}</h2><div class="whatif"></div>
        <p class="hint">${t.whatif_hint}</p></div>` : ""}
      <div class="box savebar" role="status" hidden><span class="grow"></span>
        <button class="button quiet" data-action="cancel-limits">${t.cancel}</button>
        <button class="button primary" data-action="save-limits">${t.save}</button></div>`;
  }

  /**
   * Superamenti che avrebbero fatto intervenire AvoidBlackout con questi valori.
   * Un intervallo in parte sopra e in parte sotto soglia interrompe l'attesa:
   * si stima che metà appartenga al superamento prima e metà a quello dopo.
   */
  _simulate({ threshold, debounce }) {
    const { points, duration, bucket } = this._history;
    let trips = 0;
    let over = 0;
    let run = 0;
    const close = () => {
      if (run >= debounce) trips += 1;
      run = 0;
    };
    points.forEach(([at, low, high], i) => {
      const length = (points[i + 1]?.[0] ?? duration) - at;
      if (high <= threshold) {
        close();
      } else if (low > threshold) {
        run += length;
        over += length;
      } else {
        run += bucket / 2;
        close();
        run = bucket / 2;
        over += length / 2;
      }
    });
    close();
    return { trips, over };
  }

  /** Allinea controlli, grafico e stima senza ricreare gli elementi in uso. */
  _updateLimits(source) {
    const t = this._t;
    const root = this._main;
    root.querySelectorAll("[data-limit]").forEach((input) => {
      const value = this._limits[input.dataset.limit];
      if (input === source) return;
      if (input.type === "range" && value > Number(input.max)) input.max = value;
      input.value = value;
    });
    if (this._history?.points.length) {
      this._drawHistory();
      const line = (label, limits) => {
        const { trips, over } = this._simulate(limits);
        const text = trips === 0 ? t.whatif_trips_none : fmt(trips === 1 ? t.whatif_trips_one : t.whatif_trips, { n: trips });
        return `<div class="row"><span class="grow">${label}</span>
          <span class="when">${fmt(t.whatif_time, { s: this._duration(over) })}</span><span class="value">${text}</span></div>`;
      };
      root.querySelector(".whatif").innerHTML = line(t.whatif_current, this._overview)
        + (this._limitsDirty ? line(t.whatif_new, this._limits) : "");
    }
    const bar = root.querySelector(".savebar");
    bar.hidden = !this._limitsDirty && !this._saveMessage;
    bar.querySelector(".grow").textContent = this._saveMessage || t.unsaved;
    bar.querySelectorAll("button").forEach((b) => { b.hidden = !this._limitsDirty; });
    this._updateOverNow();
  }

  /** Avvisa se la nuova soglia farebbe spegnere subito qualcosa. */
  _updateOverNow() {
    const notice = this.shadowRoot.querySelector(".over-now");
    if (!notice) return;
    const power = Number(this._hass.states[this._overview.status_entity]?.attributes.total_power);
    const show = this._limitsDirty && power > this._limits.threshold;
    notice.hidden = !show;
    const text = show ? fmt(this._t.over_now, { w: this._watts(power), s: this._limits.debounce }) : "";
    const label = notice.querySelector("span");
    if (label.textContent !== text) label.textContent = text;
  }

  _drawHistory() {
    const svg = this.shadowRoot.querySelector(".history svg");
    const width = svg?.clientWidth;
    if (!width) return;
    const height = svg.clientHeight;
    const { points, duration } = this._history;
    const pad = { top: 12, right: 8, bottom: 20, left: 8 };
    const top = Math.max(this._historyTop(), this._limits.threshold);
    const low = points.reduce((min, p) => Math.min(min, p[1]), 0); // negativo con il fotovoltaico
    const plot = height - pad.top - pad.bottom;
    const x = (s) => pad.left + (s / duration) * (width - pad.left - pad.right);
    const y = (w) => height - pad.bottom - ((w - low) / (top - low)) * plot;
    this._historyScale = (py) => low + ((height - pad.bottom - py) / plot) * (top - low);

    // Un punto per pixel, tenendo il massimo: 17280 intervalli non sono distinguibili
    const columns = [];
    points.forEach(([at, , high], i) => {
      const from = Math.round(x(at));
      const to = Math.round(x(points[i + 1]?.[0] ?? duration));
      for (let px = from; px <= to; px += 1) columns[px] = Math.max(columns[px] ?? -Infinity, high);
    });
    const line = Object.keys(columns).map((px, i) => `${i ? "L" : "M"}${px},${y(columns[px]).toFixed(1)}`).join("");
    const firstX = Object.keys(columns)[0];
    const start = Date.parse(this._history.start);
    const clock = (s) => new Date(start + s * 1000).toLocaleTimeString(this._lang, { hour: "2-digit", minute: "2-digit" });
    const labels = [0, 0.25, 0.5, 0.75, 1].map((f) =>
      `<text x="${x(f * duration)}" y="${height - 4}" text-anchor="${f === 0 ? "start" : f === 1 ? "end" : "middle"}">${clock(f * duration)}</text>`).join("");
    const limit = y(this._limits.threshold);
    const saved = y(this._overview.threshold);
    svg.innerHTML = `
      <path class="area" d="${line}L${columns.length - 1},${y(0)}L${firstX},${y(0)}Z"></path>
      <path class="line" d="${line}"></path>
      ${this._limits.threshold !== this._overview.threshold ? `<line class="saved" x1="${pad.left}" x2="${width - pad.right}" y1="${saved}" y2="${saved}"></line>` : ""}
      <line class="limit" x1="${pad.left}" x2="${width - pad.right}" y1="${limit}" y2="${limit}"></line>
      ${labels}
      <line class="cursor" y1="${pad.top}" y2="${height - pad.bottom}" visibility="hidden"></line>`;
    const grip = this.shadowRoot.querySelector(".grip");
    grip.style.top = `${limit}px`;
    grip.firstElementChild.textContent = `${this._watts(this._limits.threshold)} W`;

    const readout = this.shadowRoot.querySelector(".readout");
    const cursor = svg.querySelector(".cursor");
    svg.onpointermove = (ev) => {
      const px = Math.round(ev.clientX - svg.getBoundingClientRect().left);
      if (columns[px] === undefined) return;
      cursor.setAttribute("x1", px);
      cursor.setAttribute("x2", px);
      cursor.setAttribute("visibility", "visible");
      const at = ((px - pad.left) / (width - pad.left - pad.right)) * duration;
      readout.textContent = `${clock(at)} · ${fmt(this._t.peak, { w: this._watts(columns[px]) })}`;
    };
    svg.onpointerleave = () => {
      cursor.setAttribute("visibility", "hidden");
      readout.textContent = "";
    };
  }

  _setLimit(key, value, source) {
    const [min, max] = this._overview.limits[key];
    this._limits[key] = Math.min(max, Math.max(min, Math.round(value)));
    this._saveMessage = "";
    this._updateLimits(source);
  }

  /** Trascinamento della soglia sul grafico, a passi di 50 W. */
  _onGripStart(ev, grip) {
    ev.preventDefault();
    this._gripping = true;
    grip.setPointerCapture(ev.pointerId);
    const svg = grip.parentElement.querySelector("svg");
    const shift = ev.clientY - svg.getBoundingClientRect().top - parseFloat(grip.style.top);
    const scale = this._historyScale; // fissa: la scala non deve muoversi sotto il dito
    const initial = this._limits.threshold;
    const onMove = (move) => {
      const watts = scale(move.clientY - svg.getBoundingClientRect().top - shift);
      this._setLimit("threshold", Math.min(this._historyTop(), Math.round(watts / 50) * 50));
    };
    const finish = (end) => {
      grip.removeEventListener("pointermove", onMove);
      grip.removeEventListener("pointerup", finish);
      grip.removeEventListener("pointercancel", finish);
      this._gripping = false;
      if (end.type === "pointercancel") this._setLimit("threshold", initial);
    };
    grip.addEventListener("pointermove", onMove);
    grip.addEventListener("pointerup", finish);
    grip.addEventListener("pointercancel", finish);
  }

  async _saveLimits() {
    const limits = { ...this._limits };
    try {
      await this._ws("limits/set", { entry_id: this._entryId, ...limits });
      Object.assign(this._overview, limits);
      this._flashSaved(this._t.limits_saved);
    } catch (err) {
      this._saveMessage = fmt(this._t.save_error, { error: err.message || err });
    }
    if (this._tab === "limits") this._updateLimits();
  }

  /** Conferma temporanea; nasconde solo la barra per non interrompere altre azioni. */
  _flashSaved(message) {
    this._saveMessage = message;
    setTimeout(() => {
      if (this._saveMessage !== message) return;
      this._saveMessage = "";
      const dirty = this._tab === "limits" ? this._limitsDirty : this._dirty;
      if (!dirty) this.shadowRoot.querySelector(".savebar")?.setAttribute("hidden", "");
    }, 3000);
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
    if (this._tab === "limits" && this._limits) this._updateOverNow();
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
    if (ev.button !== 0) return;
    const grip = ev.target.closest?.(".grip");
    if (grip) {
      this._onGripStart(ev, grip);
      return;
    }
    const handle = ev.target.closest?.(".handle");
    if (!handle) return;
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
      this._flashSaved(t.saved);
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
      this._saveMessage = "";
      if (this._instances || this._error) this._render();
      else this._syncTabs();
      if (this._tab === "limits" && this._limits) this._loadLimits();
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
      case "show-cause":
        this._filters = { ...this._filters, cause: el.dataset.cause, outcome: "" };
        this._tab = "log";
        this._render();
        break;
      case "cancel-limits":
        this._saveMessage = "";
        this._resetLimits();
        this._updateLimits();
        break;
      case "save-limits":
        this._saveLimits();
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

  /** Durante la digitazione si accettano solo valori completi e validi. */
  _onInput(ev) {
    const key = ev.target.dataset.limit;
    if (!key) return;
    const value = ev.target.valueAsNumber;
    const [min, max] = this._overview.limits[key];
    if (value >= min && value <= max) this._setLimit(key, value, ev.target);
  }

  _onChange(ev) {
    const { filter, manual, limit } = ev.target.dataset;
    if (limit) {
      // Campo lasciato vuoto o fuori limite: torna un valore valido
      const value = ev.target.valueAsNumber;
      this._setLimit(limit, Number.isNaN(value) ? this._limits[limit] : value);
      return;
    }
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
