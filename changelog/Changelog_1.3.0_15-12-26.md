# Changelog 1.3.0 — 15/12/2026

Nuova funzionalità: **ripristino automatico dei carichi sganciati**.
Contributo di @MazzMat (PR #2).

## Modalità di ripristino

| Modalità | Comportamento |
|---|---|
| `off` | Solo ripristino manuale. Default per le installazioni esistenti: all'aggiornamento non cambia nulla. |
| `timed` | Riaccende il carico dopo X minuti (default 10), se il consumo è sotto soglia. |
| `smart` | Riaccende quando `consumo + potenza carico + margine ≤ soglia` per almeno N secondi (default margine 200 W, 60 s). Default per le nuove installazioni. |

### Logica comune
- **Ordine LIFO:** i carichi tornano uno alla volta, a partire dall'ultimo
  sganciato, che è quello a priorità più alta tra quelli spenti.
- **Tempo minimo di spegnimento:** 180 s di default, per proteggere
  compressori e pompe di calore.
- **Intervallo tra ripristini:** almeno 30 s tra due riaccensioni.
- **Anti-flapping:** se un carico riacceso viene sganciato di nuovo entro
  5 minuti, il tentativo conta come fallito e l'attesa raddoppia
  (5, 10, 20 min…). Dopo N tentativi falliti (default 3) il ripristino
  automatico per quel carico viene sospeso.
- **"Solo ripristino manuale":** flag per dispositivo. Il carico viene
  sganciato normalmente ma mai riacceso in automatico (es. stufette).
- **Potenza del carico:** letta dal sensore di potenza dello stesso device
  (auto-discovery già presente). In mancanza, stimata dal calo del consumo
  totale 10 s dopo lo sgancio; fallback 1000 W.

### Riconoscimento delle azioni esterne
AvoidBlackout riconosce le proprie accensioni/spegnimenti dal `Context`.
- Un carico sganciato e riacceso a mano esce dall'elenco, senza contare come
  tentativo fallito. Se succede durante un sovraccarico, il consumo viene
  rivalutato subito.
- Un carico spento a mano (non da AvoidBlackout) non entra nell'elenco: si
  ripristina solo ciò che l'integrazione ha spento.

## Refactoring di `PowerManager`
- Il debounce usa i timer di HA (`async_call_later`) invece di `asyncio.sleep`.
- `shedding` è uno stato esplicito della macchina a stati; dopo l'ultimo
  sgancio si torna subito a `monitoring`.
- **Ordine di avvio corretto:** il coordinator parte prima del manager. Prima
  il controllo iniziale non veniva mai eseguito perché `coordinator.data` era
  ancora `None`.

## Persistenza e riavvio di HA
L'elenco dei carichi sganciati (ora di sgancio, potenza, tentativi falliti) è
salvato in `.storage/avoidblackout.<entry_id>` e cancellato quando si rimuove
l'integrazione. Al riavvio:
- i carichi già accesi o non più gestiti vengono tolti dall'elenco;
- gli switch ancora `unavailable` restano in elenco;
- i ritardi contano dall'ora di sgancio originale; il timer di "margine
  stabile" e la finestra anti-flapping ripartono;
- un debounce in corso al riavvio si perde: il consumo viene rivalutato un
  secondo dopo l'avvio.

## Servizi
- Nuovo `restore_loads`: riaccende subito tutti i carichi sganciati, o solo
  quelli indicati.
- `reset_history`: svuota l'elenco senza riaccendere nulla (come prima).

## Sensore di stato — nuovi attributi
- `shed_loads`: carichi sganciati con dettagli.
- `restore`: prossimo ripristino (carico e orario previsto, o margine richiesto).
- `entry_id`.

## Configurazione
- Config flow: nuovo step "Ripristino automatico".
- Options flow trasformato in menu: Generale / Ripristino / Riordina.
- Le impostazioni di ripristino si applicano a caldo, senza reload.

## Test
20 nuovi test (`tests/test_restore.py`, `tests/test_config_flow.py`), 28 in
totale, tutti passati sul branch unito a `main`.

## File da caricare sul server

1. `custom_components/avoidblackout/power_manager.py` — riscritto: ripristino automatico, timer HA, stato `shedding`, persistenza, riconoscimento azioni esterne.
2. `custom_components/avoidblackout/__init__.py` — ordine di avvio coordinator→manager, store su disco, servizio `restore_loads`, rimozione store su `async_remove_entry`, versione card `?v=1.3.0`.
3. `custom_components/avoidblackout/const.py` — costanti e default del ripristino, chiavi di storage, servizio `restore_loads`.
4. `custom_components/avoidblackout/config_flow.py` — step "Ripristino automatico", options flow a menu.
5. `custom_components/avoidblackout/sensor.py` — attributi `shed_loads`, `restore`, `entry_id`.
6. `custom_components/avoidblackout/services.yaml` — servizio `restore_loads`, descrizione aggiornata di `reset_history`.
7. `custom_components/avoidblackout/strings.json` — testi dei nuovi step e del menu opzioni.
8. `custom_components/avoidblackout/translations/en.json` — traduzioni EN.
9. `custom_components/avoidblackout/translations/it.json` — traduzioni IT.
10. `custom_components/avoidblackout/manifest.json` — versione 1.3.0.

### Note di deploy
- Caricare **insieme** 1–6: `power_manager.py`, `__init__.py`, `config_flow.py`
  e `sensor.py` dipendono dalle nuove costanti di `const.py`; il servizio in
  `services.yaml` è registrato da `__init__.py`.
- Caricare insieme 4 e 7–9: i nuovi step del config flow richiedono i testi.
- `manifest.json` e `__init__.py` vanno rilasciati insieme (versione allineata
  per il cache-busting della card).
- Nessuna migrazione della config entry: per le installazioni esistenti il
  ripristino resta `off` finché non viene attivato dalle opzioni.
- Il file `.storage/avoidblackout.<entry_id>` viene creato da HA: non va
  caricato né sovrascritto.
- `tests/` non va caricato sul server.
- Riavviare Home Assistant dopo il caricamento, poi hard refresh del browser.
- Nessuno script SQL.
