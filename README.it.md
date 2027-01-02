<div align="center">

<img src="logo.png" alt="Logo di AvoidBlackout" width="440"/>

# AvoidBlackout ⚡

**Gestione intelligente dei carichi per Home Assistant**

Evita che salti la corrente, in automatico.

[English](README.md) · **Italiano**

[![Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg?style=for-the-badge)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=davpirelli&repository=AvoidBlackout&category=integration)
![HA](https://img.shields.io/badge/Home%20Assistant-2024.12+-blue.svg?style=for-the-badge)
![Licenza](https://img.shields.io/badge/licenza-MIT-green.svg?style=for-the-badge)

</div>

---

**AvoidBlackout** controlla in tempo reale i consumi di casa e spegne i carichi meno importanti prima che salti la corrente. Tu imposti la soglia e decidi cosa si spegne per primo, al resto pensa l'integrazione.

<div align="center">

| Tutto nella norma | Carichi sganciati |
|:---:|:---:|
| <img src="assets/card.png" alt="Card con consumi nella norma" width="340"/> | <img src="assets/card-carichi-off.png" alt="Card con carichi sganciati" width="340"/> |

</div>

---

## ✨ Funzioni

- **Protezione attiva**: controlla i sensori di potenza e interviene prima che salti la corrente.
- **Priorità**: decidi tu in che ordine si spengono i dispositivi.
- **Registro dei sovraccarichi**: cosa era acceso, cosa ha causato il sovraccarico e cosa è stato spento, in un pannello nella barra laterale.
- **Debounce**: ignora i picchi momentanei, per evitare spegnimenti inutili.
- **Ripristino automatico**: riaccende i carichi dopo un tempo fisso o quando c'è abbastanza margine, evitando accensioni e spegnimenti continui.
- **Notifiche**: su telefono, smart speaker o in Home Assistant, con i carichi spenti e riaccesi.
- **Automazioni**: trigger dispositivo, entità evento e sensori da usare nelle tue automazioni.
- **Modifiche immediate**: soglia, debounce e modalità di ripristino si cambiano dalla dashboard, senza riavviare.
- **Card**: mostra i carichi sganciati e il prossimo ripristino. Li riaccendi con un tocco.
- **Memoria**: l'elenco dei carichi sganciati resta anche dopo un riavvio di Home Assistant.
- **Modalità Test**: simula gli sganci senza spegnere davvero nulla.
- **Lingue**: italiano e inglese.

---

## 📦 Installazione

AvoidBlackout è nel **Marketplace** di Home Assistant, incluso dalla versione 2026.11.

1. Vai in **Impostazioni → Marketplace** e cerca **AvoidBlackout**, oppure [aprilo direttamente](https://my.home-assistant.io/redirect/marketplace_repository/?owner=davpirelli&repository=AvoidBlackout&category=integration).
2. Seleziona il pulsante per installarlo.
3. Riavvia Home Assistant, se richiesto.

Con le versioni precedenti (dalla 2024.12) cerca **AvoidBlackout** in **HACS**, scaricalo e riavvia Home Assistant.

---

## ⚙️ Configurazione

Aggiungi l'integrazione da **Impostazioni → Dispositivi e servizi**, cercando **AvoidBlackout**:

1. **Sensori di potenza**: uno o più sensori. Se ne scegli più di uno, i valori vengono sommati.
2. **Soglia massima**: il limite di potenza, per esempio `3300` per un contratto da 3 kW.
3. **Tempo di debounce**: i secondi da aspettare prima di intervenire quando la soglia è superata.
4. **Dispositivi in ordine di priorità**: quali dispositivi gestire e in che ordine spegnerli.
   Puoi anche scegliere i **Dispositivi da osservare**: non vengono mai spenti (forno, piano cottura…), ma possono causare un sovraccarico.
5. **Ripristino automatico**: come riaccendere i carichi (vedi sotto).
6. **Notifiche**: dove inviarle (facoltativo).

In seguito, **Configura** apre un menu con *Generale*, *Ripristino automatico*, *Notifiche*, *Smart speaker*, *Testi delle notifiche* e *Riordina la priorità dei dispositivi*.

> 💡 Se un sensore di potenza diventa `unavailable`, viene usato il suo ultimo valore noto: così il consumo non viene sottostimato.

### 🔁 Ripristino automatico

I carichi vengono riaccesi uno alla volta e **in ordine inverso**: l'ultimo spento, cioè il più importante, torna per primo.

| Modalità | Comportamento |
|----------|---------------|
| **Disattivato** | Solo ripristino manuale, dalla card o con `avoidblackout.restore_loads`. Predefinita per le installazioni nate prima della 1.3.0. |
| **A tempo** | Dopo l'attesa impostata, il carico torna acceso se il consumo è sotto la soglia. |
| **Intelligente** *(predefinita)* | Il carico torna acceso quando `consumo + potenza del carico + margine ≤ soglia` resta vero per il tempo impostato. |

| Opzione | Predefinito | Descrizione |
|---------|-------------|-------------|
| Tempo minimo di spegnimento | 180 s | Il carico non viene mai riacceso prima. Protegge compressori e pompe di calore. |
| Attesa ripristino | 10 min | Solo modalità a tempo. |
| Margine di sicurezza | 200 W | Solo modalità intelligente. |
| Durata del margine | 60 s | Solo modalità intelligente. |
| Tentativi massimi | 3 | Se un carico riacceso viene sganciato di nuovo entro 5 minuti, il tentativo è fallito e l'attesa raddoppia (5, 10, 20 min…). Raggiunto il massimo, il ripristino automatico di quel carico viene sospeso e ricevi una notifica. |
| Solo ripristino manuale | — | I dispositivi scelti vengono sganciati normalmente, ma **mai riaccesi in automatico**. Utile per una stufetta o un piano cottura. |

La potenza del carico viene letta dal sensore dello **stesso dispositivo**, trovato in automatico. Se manca, viene stimata dal calo dei consumi subito dopo lo sgancio.

Se riaccendi tu un carico, AvoidBlackout lo toglie dall'elenco e non lo tocca fino al prossimo sovraccarico.

### 📋 Pannello e registro

Il pannello **AvoidBlackout** nella barra laterale ha quattro schede:

- **Registro**: per ogni sovraccarico mostra causa probabile, dispositivi accesi con i loro consumi, carichi spenti e grafico della potenza. Si filtra per periodo, causa ed esito.
- **Statistiche**: cause più frequenti, carichi spenti più spesso, tempo oltre la soglia e mappa per giorno e ora.
- **Priorità**: trascini i dispositivi per cambiare l'ordine e scegli quali riaccendere solo a mano. Può modificarla solo chi amministra Home Assistant.
- **Soglie**: trascini la soglia sui consumi delle ultime 24 ore e vedi quante volte AvoidBlackout sarebbe intervenuto. Può modificarla solo chi amministra Home Assistant. I sensori di potenza devono essere nella cronologia (`recorder`).

<div align="center">

| Registro | Statistiche |
|:---:|:---:|
| <img src="assets/panel-log.png" alt="Registro con causa probabile, dispositivi accesi e grafico della potenza" width="400"/> | <img src="assets/panel-statistics.png" alt="Statistiche con cause, carichi spenti e mappa per giorno e ora" width="400"/> |
| **Priorità** | **Soglie** |
| <img src="assets/panel-priority.png" alt="Ordine di sgancio con i consumi in tempo reale" width="400"/> | <img src="assets/panel-thresholds.png" alt="Soglia trascinabile sui consumi delle ultime 24 ore" width="400"/> |

*Le immagini sono in inglese, il pannello è anche in italiano.*

</div>

La **causa probabile** è l'ultimo aumento di consumo senza il quale saresti rimasto sotto la soglia. Nomi e watt sono precisi per i dispositivi con un sensore di potenza e stimati per quelli senza. Tutto il resto risulta come *dispositivo non monitorato*. Per risultati migliori aggiungi i grandi consumi ai **Dispositivi da osservare** (Configura → Generale).

Se Home Assistant si spegne di colpo durante un sovraccarico, dopo il riavvio il registro segnala un **Possibile blackout**. Se la corrente salta prima che il sensore comunichi il picco, non c'è nulla da registrare.

### 🔔 Notifiche

Da **Configura → Notifiche** puoi combinare:

- **Entità notify** (`notify.*`, nuovo tipo);
- **Servizi notify**, come `notify.mobile_app_mio_telefono` (app Companion);
- **Notifica in Home Assistant**, che si aggiorna e sparisce quando tutti i carichi sono stati ripristinati;
- **Notifica al ripristino**, per sapere anche quando un carico viene riacceso.

Gli **smart speaker** (**Configura → Smart speaker**) leggono frasi brevi pensate per la voce. Scegli lettori multimediali (Google, Sonos, Alexa Media Player…) o entità notify che parlano. I lettori diversi da Alexa Media Player richiedono anche un motore vocale (`tts.*`).

I **testi** (**Configura → Testi delle notifiche**) si personalizzano separatamente per gli speaker e per gli altri canali. Un campo vuoto mantiene il testo predefinito.

| Evento | Segnaposto |
|--------|------------|
| Carico spento | `{name}` `{power}` `{total}` `{threshold}` `{cause}` `{shed_loads}` |
| Carico riacceso | `{name}` `{total}` `{threshold}` `{shed_loads}` |
| Ripristino sospeso | `{name}` `{attempts}` |

Esempio: `Ho spento {name} per colpa di {cause}`.

---

## 🔌 Entità

Tutte le entità appartengono al dispositivo **AvoidBlackout PowerManager**.

| Entità | Descrizione |
|--------|-------------|
| `sensor.avoidblackout_status` | Stato del sistema (`monitoring`, `waiting`, `shedding`) con attributi dettagliati, usati dalla card. |
| `sensor.avoidblackout_shed_loads` | Numero di carichi sganciati. Attributi: `names`, `entity_ids`, `loads`, `shed_power`, `restore`. |
| `binary_sensor.avoidblackout_overload` | `on` quando il consumo supera la soglia. |
| `event.avoidblackout_activity` | Scatta a ogni `load_shed`, `load_restored`, `overload_started`, `overload_ended`, `restore_blocked`. |
| `select.avoidblackout_restore_mode` | Modalità di ripristino (`off`, `timed`, `smart`). |
| `number.avoidblackout_max_threshold` | Soglia massima (W). |
| `number.avoidblackout_debounce_time` | Tempo di debounce (s). |

---

## 🤖 Automazioni

Nell'editor delle automazioni scegli **Dispositivo → AvoidBlackout PowerManager** e uno dei trigger: *Carico sganciato*, *Carico ripristinato*, *Sovraccarico iniziato*, *Sovraccarico terminato*, *Ripristino automatico sospeso*.

```yaml
actions:
  - action: notify.mobile_app_mio_telefono
    data:
      message: >
        Spento {{ trigger.event.data.name }}.
        Carichi sganciati: {{ trigger.event.data.shed_loads | join(', ') }}
```

Ogni evento compare anche nel registro attività di Home Assistant. Nomi e dati degli eventi sono elencati nel [README in inglese](README.md#events).

È disponibile anche un blueprint per le notifiche. Non viene installato con l'integrazione, si importa da qui:

[![Importa il blueprint in Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fdavpirelli%2FAvoidBlackout%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Favoidblackout%2Fload_shedding_notification.yaml)

---

## 🃏 Card per la dashboard

La card viene registrata in automatico. Sceglila dall'elenco delle card o incolla questo YAML:

```yaml
type: custom:avoidblackout-card
entity: sensor.avoidblackout_status
name: "Consumi di casa"  # Facoltativo
```

Mostra ogni carico sganciato con potenza e tempo trascorso, il pulsante **Riaccendi**, il prossimo ripristino automatico, **Ripristina tutto** e **Dimentica**.

<div align="center">
<img src="assets/animation.gif" alt="Animazione della card" width="500"/>
</div>

---

## 🛠️ Servizi

| Servizio | Descrizione |
|----------|-------------|
| `avoidblackout.restore_loads` | Riaccende subito i carichi sganciati: tutti, o solo gli `entity_id` indicati. |
| `avoidblackout.reset_history` | Dimentica i carichi sganciati **senza** riaccenderli. |
| `avoidblackout.simulate_overload` | Simula un sovraccarico, utile per provare le automazioni. Richiede la **Modalità Test**. |

---

## 📄 Novità

**v1.7.0**: pannello con registro dei sovraccarichi, statistiche, priorità e soglie, smart speaker e testi delle notifiche personalizzabili.

Tutte le versioni sono nel [CHANGELOG](CHANGELOG.md) (in inglese).

## 🤝 Contributor

- [@davpirelli](https://github.com/davpirelli): ideazione, sviluppo e manutenzione
- [@MazzMat](https://github.com/MazzMat): sensori non disponibili, correzioni a Modalità Test e configurazione, ambiente di sviluppo e test ([#1](https://github.com/davpirelli/AvoidBlackout/pull/1)); ripristino automatico ([#2](https://github.com/davpirelli/AvoidBlackout/pull/2)); notifiche, trigger dispositivo, nuove entità, registro attività e card ([#3](https://github.com/davpirelli/AvoidBlackout/pull/3))

Vuoi partecipare? Apri una issue o una pull request.

---

<div align="center">

Fatto con ❤️ per la community di Home Assistant.

*Se il progetto ti è utile, lascia una ⭐ su GitHub o [offrimi un caffè](https://buymeacoffee.com/davpirelli) ☕*

</div>
