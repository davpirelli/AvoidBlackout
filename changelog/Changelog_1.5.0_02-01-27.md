# Changelog 1.5.0 — 02/01/2027

Registro dei sovraccarichi e pannello nella barra laterale. La release unisce le
due fasi previste come 1.5 e 1.6.

## Registro dei sovraccarichi (`overload_log.py`)
Ogni superamento della soglia è un "episodio" con: picco, durata, causa probabile,
dispositivi accesi con il loro consumo, quota non identificata, carichi spenti (o
che non si è riusciti a spegnere) e curva del consumo. Si conservano gli ultimi 100.

**Causa probabile.** È l'ultimo aumento di consumo prima del superamento senza il
quale si sarebbe rimasti sotto soglia. Non è l'aumento maggiore: un forno acceso un
minuto prima, con il consumo ancora nei limiti, non è ciò che ha fatto scattare il
sovraccarico. Si guardano i 180 s precedenti.
- I sensori dei dispositivi possono aggiornarsi dopo il contatore: la causa viene
  ricalcolata fino al primo sgancio, per un massimo di 120 s.
- Un dispositivo senza sensore acceso da poco riceve l'aumento non spiegato dagli
  altri, segnato come "stimato".
- Se nessun dispositivo spiega l'aumento, la causa è "dispositivo non monitorato".

**Possibile blackout.** L'episodio viene scritto su disco appena inizia. Se Home
Assistant si spegne di colpo, al riavvio risulta ancora aperto e viene segnalato
come possibile blackout. Un riavvio normale lo chiude invece come "interrotto da un
riavvio". Se il contatore scatta prima che il sensore comunichi il picco, non c'è
nulla da registrare.

**Oscillazioni.** Un nuovo superamento entro 30 s prosegue lo stesso episodio.

## Dispositivi da osservare
Nuovo campo facoltativo (configurazione iniziale e Configura → Generale) per forno,
piano cottura ecc.: mai spenti, ma considerati nella ricerca della causa. Accetta
anche direttamente un sensore di potenza.

## Pannello (`avoidblackout-panel.js`)
- **Registro**: elenco filtrabile per periodo, causa ed esito, con dettaglio e
  grafico. Si aggiorna da solo.
- **Priorità**: trascinamento (mouse e touch) o frecce, consumo live, "solo
  ripristino manuale". Modificabile solo dagli amministratori.

I dati passano da comandi websocket `avoidblackout/*` (`websocket_api.py`). Il
salvataggio viene rifiutato se l'elenco dei dispositivi è cambiato nel frattempo.
Il semplice riordino ora si applica a caldo, senza ricaricare l'integrazione.

## Altre modifiche
- Notifiche di sgancio, evento `load_shed` / `overload_ended` ed event entity
  riportano la causa (`cause`, `cause_entity_id`, `cause_power`).
- Sensore di stato: attributo `last_overload`. La card lo mostra e apre il registro.
- Ricerca e lettura dei sensori di potenza spostate in `power_sensors.py`. I sensori
  dei dispositivi in kW ora sono convertiti: prima 1,8 kW valeva 1,8 W e il carico
  era saltato perché "inattivo".
- Corrette due icone inesistenti (sensore di stato, "ripristino disattivato").
- `dev/Dockerfile.test`: vincolate le versioni di `habluetooth`, che facevano
  fallire tutti i test; esecuzione in parallelo.

## File da caricare sul server

Tutti in `custom_components/avoidblackout/`.

1. `overload_log.py` — **nuovo**, registro e ricerca della causa.
2. `power_sensors.py` — **nuovo**, lettura dei sensori di potenza.
3. `websocket_api.py` — **nuovo**, API del pannello.
4. `www/avoidblackout-panel.js` — **nuovo**, pannello.
5. `www/avoidblackout-card.js` — riga "ultimo sovraccarico", icona.
6. `__init__.py` — avvio del registro, pannello, riordino a caldo, `?v=1.5.0`.
7. `power_manager.py` — passa al registro inizio, fine e sganci.
8. `config_flow.py` — campo "dispositivi da osservare".
9. `const.py` — nuove costanti.
10. `notifier.py` — causa nel messaggio.
11. `event.py` — causa negli attributi.
12. `sensor.py` — attributo `last_overload`, icona.
13. `strings.json`, `translations/it.json`, `translations/en.json` — testi.
14. `manifest.json` — versione 1.5.0, dipendenze `panel_custom` e `websocket_api`.

### Note di deploy
- Caricare tutti i file insieme: dipendono l'uno dall'altro.
- Riavviare Home Assistant (non basta ricaricare l'integrazione) e fare hard refresh
  del browser.
- Da NON sovrascrivere: i file `avoidblackout.*` in `/config/.storage/`. Il registro
  crea da solo `avoidblackout.<entry_id>.overload_log`.
- Le configurazioni esistenti restano valide, nessuno script SQL.
- Dopo l'aggiornamento conviene indicare i dispositivi da osservare.
- `README.md`, `CHANGELOG.md`, `tests/` e `dev/` non vanno caricati.
