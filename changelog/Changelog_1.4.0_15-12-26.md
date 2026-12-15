# Changelog 1.4.0 — 15/12/2026

Notifiche, automazioni, nuove entità e card rinnovata.
Contributo di @MazzMat (PR #3).

## Notifiche

Nuovo modulo `notifier.py`, configurabile dallo step "Notifiche" del config
flow e del menu opzioni.
- **Destinazioni:** entità `notify.*`, servizi notify legacy (es.
  `notify.mobile_app_…` della Companion app) e notifica persistente di HA.
- **Notifica persistente unica:** aggiornata a ogni evento e chiusa quando
  tutti i carichi sono stati ripristinati.
- **Notifica al ripristino:** opzionale.
- **Contenuto:** messaggi in italiano e inglese con l'elenco dei carichi
  sganciati; per i carichi "solo ripristino manuale" il messaggio avvisa che
  non verranno riaccesi in automatico.

**Attenzione per chi aggiorna:** la notifica persistente e la notifica al
ripristino sono attive di default (`DEFAULT_NOTIFY_PERSISTENT = True`,
`DEFAULT_NOTIFY_ON_RESTORE = True`), anche sulle installazioni esistenti. Si
disattivano da Configura → Notifiche.

## Automazioni

- **Eventi sul bus:** `avoidblackout_load_shed`, `avoidblackout_load_restored`
  (con `source` = `automatic` / `manual` / `external`),
  `avoidblackout_overload_started`, `avoidblackout_overload_ended`,
  `avoidblackout_restore_blocked`. L'evento storico
  `powermanager_load_shedding` continua a essere emesso per compatibilità.
- **Device trigger** (`device_trigger.py`) per gli stessi eventi, selezionabili
  dall'editor delle automazioni.
- **Logbook** (`logbook.py`): voci leggibili collegate al carico, es. "Forno
  sganciato da AvoidBlackout (1800 W): consumo 3650 W, soglia 3300 W".
- **Blueprint** aggiornato alla sintassi `triggers:` e con l'elenco dei carichi
  sganciati.

## Entità

Tutte le entità sono raggruppate sotto il device "AvoidBlackout PowerManager"
(classe base `AvoidBlackoutEntity` in `entity.py`). Gli `unique_id` storici
sono mantenuti, quindi gli `entity_id` già registrati non cambiano.

Nuove entità:
- `sensor.avoidblackout_shed_loads`
- `binary_sensor.avoidblackout_overload`
- `event.avoidblackout_activity`
- `select.avoidblackout_restore_mode`

Le entità number scrivono direttamente nelle opzioni della config entry e
l'update listener applica la modifica a caldo: i flag `_updating_*` usati per
evitare cicli non servono più. Il reload completo avviene solo se cambiano
sensori, dispositivi gestiti o test mode (`RELOAD_KEYS`).

## Card

- Per ogni carico sganciato: potenza, da quanto tempo è spento, tentativi
  falliti, flag "solo manuale" e bottone **Accendi**.
- Prossimo ripristino: conto alla rovescia oppure "in attesa di X W di margine".
- Bottoni separati **Ripristina tutto** (`restore_loads`) e **Dimentica**
  (`reset_history`): prima c'era un solo bottone "RIPRISTINA" che in realtà
  dimenticava l'elenco senza riaccendere nulla.
- I nomi dei carichi sono passati da `escapeHtml` prima di finire nell'HTML.

## Altro

- **Servizi:** senza `entry_id` si applicano a tutte le istanze (prima solo
  alla prima). Nomi e descrizioni spostati nelle traduzioni.
- **Manifest:** aggiunti `notify` e `persistent_notification` in
  `after_dependencies`.
- **Test:** 13 nuovi test (eventi, entità, notifiche, logbook), 41 in totale,
  tutti passati sul branch unito a `main`.

## File da caricare sul server

1. `custom_components/avoidblackout/__init__.py` — setup riorganizzato, `RELOAD_KEYS`, servizi su tutte le istanze, notifier, versione card `?v=1.4.0`.
2. `custom_components/avoidblackout/power_manager.py` — emissione eventi (bus, entità event, logbook, notifiche).
3. `custom_components/avoidblackout/notifier.py` — **nuovo**, invio notifiche.
4. `custom_components/avoidblackout/entity.py` — **nuovo**, classe base delle entità e device condiviso.
5. `custom_components/avoidblackout/sensor.py` — basato su `entity.py`, nuovo sensore `shed_loads`.
6. `custom_components/avoidblackout/binary_sensor.py` — **nuovo**, `binary_sensor.avoidblackout_overload`.
7. `custom_components/avoidblackout/event.py` — **nuovo**, `event.avoidblackout_activity`.
8. `custom_components/avoidblackout/select.py` — **nuovo**, `select.avoidblackout_restore_mode`.
9. `custom_components/avoidblackout/number.py` — scrittura diretta nelle opzioni.
10. `custom_components/avoidblackout/device_trigger.py` — **nuovo**, trigger di device.
11. `custom_components/avoidblackout/logbook.py` — **nuovo**, descrizione eventi nel logbook.
12. `custom_components/avoidblackout/const.py` — costanti di notifiche ed eventi.
13. `custom_components/avoidblackout/config_flow.py` — step "Notifiche" nel config flow e nel menu opzioni.
14. `custom_components/avoidblackout/services.yaml` — servizi senza testi (spostati nelle traduzioni).
15. `custom_components/avoidblackout/strings.json` — testi di notifiche, entità, trigger e servizi.
16. `custom_components/avoidblackout/translations/en.json` — traduzioni EN.
17. `custom_components/avoidblackout/translations/it.json` — traduzioni IT.
18. `custom_components/avoidblackout/www/avoidblackout-card.js` — card rinnovata.
19. `custom_components/avoidblackout/manifest.json` — `after_dependencies` e versione 1.4.0.
20. `custom_components/blueprints/automation/avoidblackout/load_shedding_notification.yaml` — blueprint aggiornato.

### Note di deploy
- Caricare **insieme** tutti i file 1–13: `__init__.py` registra le nuove
  piattaforme (`binary_sensor`, `select`, `event`) e importa `notifier.py`;
  tutte le entità dipendono da `entity.py` e dalle costanti di `const.py`.
  Un caricamento parziale impedisce l'avvio dell'integrazione.
- Caricare insieme 13–17: i nuovi step e le entità richiedono i testi.
- `manifest.json`, `__init__.py` e `avoidblackout-card.js` vanno rilasciati
  insieme: il parametro `?v=1.4.0` forza il browser a scaricare la card nuova.
- Il blueprint (20) va copiato in `/config/blueprints/automation/avoidblackout/`
  sull'istanza HA, non in `custom_components`. Le automazioni già create dal
  blueprint vanno ricontrollate.
- Nessuna migrazione: `unique_id` e config entry invariati.
- Non sovrascrivere `.storage/avoidblackout.<entry_id>`.
- Riavviare Home Assistant, poi hard refresh del browser.
- Nessuno script SQL.
