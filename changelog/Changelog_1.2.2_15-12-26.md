# Changelog 1.2.2 — 15/12/2026

Patch release: solo correzioni, nessuna nuova funzionalità.
Contributo di @MazzMat (PR #1).

## Fix: sensori di potenza `unavailable` / `unknown` (sicurezza)

### Problema
Un sensore non disponibile veniva escluso dalla somma, cioè contato come 0 W.
Se un misuratore si disconnetteva durante un sovraccarico, il consumo totale
risultava sottostimato e il sovraccarico poteva non essere rilevato.

### Soluzione
`PowerCoordinator` memorizza l'ultimo valore valido di ogni sensore
(`_last_known`) e lo usa finché il sensore non torna disponibile.
- I sensori in questa condizione sono elencati nel nuovo attributo
  `stale_sensors` del sensore di stato.
- Se nessun sensore ha mai riportato un valore (es. subito dopo l'avvio),
  `available` è `False` e `PowerManager` non prende decisioni.
- Il ricalcolo è ora sincrono (`@callback` + `async_set_updated_data`)
  invece di creare un task per ogni cambio di stato.

## Fix: modalità test

In test mode i dispositivi restano accesi, quindi a ogni ciclo veniva scelto
sempre il primo della lista. Ora i dispositivi già sganciati nel ciclo
corrente (`_shutdown_entities`) vengono saltati.

## Fix: step di conferma del config flow

La condizione `if user_input is not None or user_input is None` era sempre
vera, quindi il riepilogo non veniva mai mostrato. Ora compare, con le
traduzioni IT/EN.

## Fix: soglia e debounce

- Step portato a 1 W / 1 s: prima valori come 3950 W venivano rifiutati
  dal frontend (step 100 W / 5 s).
- I valori sono salvati come interi (prima il riepilogo mostrava `3950.0`).

## Fix: attributo `threshold` del sensore di stato

Dopo una modifica dall'entità number, l'attributo mostrava la soglia vecchia
fino al successivo aggiornamento di potenza: il coordinator notificava il
sensore prima che il manager avesse la nuova soglia. Ora il manager viene
aggiornato per primo.

## Refactoring: registrazione della card

La registrazione del frontend è spostata nell'helper
`_async_register_frontend`, eseguito una sola volta per avvio di HA
(i reload della entry non la ripetono). URL e parametro `?v=` invariati
nella logica, aggiornati alla versione 1.2.2.

## Ambiente di sviluppo e test

- `dev/docker-compose.yml`: HA di test con impianto elettrico simulato
  (integrazione `fakeplant`).
- `dev/Dockerfile.test`: immagine per eseguire i test con
  `pytest-homeassistant-custom-component`.
- `tests/test_fixes.py`: 8 test, tutti passati.

## File da caricare sul server

1. `custom_components/avoidblackout/__init__.py` — registrazione card nell'helper `_async_register_frontend`, ordine aggiornamento soglia manager→coordinator, versione card `?v=1.2.2`.
2. `custom_components/avoidblackout/coordinator.py` — ultimo valore noto per sensori non disponibili, `stale_sensors`, `available`, ricalcolo sincrono.
3. `custom_components/avoidblackout/power_manager.py` — nessuna decisione senza dati, salto dei dispositivi già sganciati.
4. `custom_components/avoidblackout/sensor.py` — nuovo attributo `stale_sensors`.
5. `custom_components/avoidblackout/number.py` — ordine aggiornamento soglia manager→coordinator.
6. `custom_components/avoidblackout/config_flow.py` — step di conferma funzionante, valori salvati come interi.
7. `custom_components/avoidblackout/const.py` — step soglia 1 W, debounce 1 s.
8. `custom_components/avoidblackout/strings.json` — testi dello step di conferma.
9. `custom_components/avoidblackout/translations/en.json` — testi dello step di conferma (EN).
10. `custom_components/avoidblackout/translations/it.json` — testi dello step di conferma (IT).
11. `custom_components/avoidblackout/manifest.json` — versione 1.2.2.

### Note di deploy
- Caricare insieme 1–5: `power_manager.py` e `sensor.py` leggono le chiavi
  `available` e `stale_sensors` prodotte dal nuovo `coordinator.py`;
  `__init__.py` e `number.py` dipendono dal nuovo ordine di aggiornamento.
- Caricare insieme 6–10: lo step di conferma richiede i testi nelle traduzioni.
- `manifest.json` e `__init__.py` vanno rilasciati insieme (versione
  allineata per il cache-busting della card).
- Nessuna migrazione: config entry e `unique_id` delle entità invariati.
- Le cartelle `dev/` e `tests/` e il file `pytest.ini` NON vanno caricati
  sul server: servono solo in sviluppo.
- Riavviare Home Assistant dopo il caricamento (o aggiornare da HACS e
  riavviare), poi hard refresh del browser.
- Nessuno script SQL.
