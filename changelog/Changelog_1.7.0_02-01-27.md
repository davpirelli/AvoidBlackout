# Changelog 1.7.0 — 02/01/2027

Statistiche e soglie visuali nel pannello, smart speaker e testi delle notifiche
personalizzabili. Comprende tutto il contenuto della 1.5.0
(vedi `Changelog_1.5.0_02-01-27.md`), pubblicata solo come beta.

## Scheda Statistiche
Calcolata nel browser sugli episodi del registro, filtrabile per periodo:
sovraccarichi, tempo oltre la soglia, spegnimenti (riusciti e falliti), possibili
blackout, cause e carichi spenti più frequenti, mappa giorno × ora. Cliccando una
causa si apre il registro già filtrato.
- Gli spegnimenti simulati in modalità test non vengono contati.
- La durata di un possibile blackout non è nota, quindi non entra nel totale.
- Il registro conserva ora 300 episodi. Il grafico, la parte più pesante, resta solo
  per i 100 più recenti.

## Scheda Soglie
Consumo delle ultime 24 ore con la soglia trascinabile (mouse e touch), più cursori e
campi numerici per soglia e attesa. Mostra quante volte AvoidBlackout sarebbe
intervenuto con i valori attuali e con quelli nuovi, e avvisa se il consumo del
momento supera già la nuova soglia. Il salvataggio è a caldo e riservato agli
amministratori.

I dati arrivano dallo storico di Home Assistant (`power_history.py`), ridotti a minimo
e massimo ogni 5 secondi. Il periodo è limitato a 24 ore: con contatori che si
aggiornano ogni secondo, leggere più giorni peserebbe troppo su hardware piccolo.
La stima usa il consumo registrato, che risente già dei carichi spenti.

## Smart speaker
Il testo delle notifiche è troppo lungo da ascoltare. Gli speaker hanno ora una voce
di menu propria (Configura → Smart speaker) e frasi brevi senza numeri. Si scelgono
entità `media_player` o `notify`; il metodo di invio dipende dal tipo:
- `media_player` di Alexa Media Player → `notify.alexa_media`;
- altri `media_player` → `tts.speak` con il motore vocale scelto;
- entità `notify` → `notify.send_message`.

Gli annunci partono per ultimi, così la sintesi vocale non ritarda le altre notifiche.

## Testi personalizzabili
Configura → Testi delle notifiche: un testo per evento, separato per speaker e altri
canali. Vuoto = predefinito. I segnaposto sono controllati al salvataggio: un errore
non può far saltare una notifica durante un sovraccarico.

## Versione minima di Home Assistant
`hacs.json` passa da 2024.1.0 a 2024.12.0, come suggerito nella review di
`hacs/default#16425`: il codice usa già API più recenti (`StaticPathConfig`,
`self.config_entry` nelle opzioni).

## File da caricare sul server

Tutti in `custom_components/avoidblackout/`.

### Partendo dalla beta 1.5.0
1. `power_history.py` — **nuovo**, consumo delle ultime 24 ore.
2. `www/avoidblackout-panel.js` — schede Statistiche e Soglie.
3. `websocket_api.py` — comandi `history` e `limits/set`.
4. `overload_log.py` — 300 episodi, grafico per i 100 più recenti.
5. `const.py` — nuove costanti.
6. `__init__.py` — `?v=1.7.0`.
7. `manifest.json` — versione 1.7.0, `recorder` tra le dipendenze facoltative.
8. `notifier.py` — smart speaker e testi personalizzati.
9. `config_flow.py` — voci di menu Smart speaker e Testi delle notifiche.
10. `power_manager.py` — passa la soglia alle notifiche di ripristino.
11. `strings.json`, `translations/it.json`, `translations/en.json` — testi.

### Partendo dalla 1.4.1
Caricare l'intera cartella: servono anche tutti i file elencati nel changelog 1.5.0.

### Note di deploy
- Caricare i file insieme, riavviare Home Assistant e fare hard refresh del browser.
- Chi ha uno speaker tra i servizi notify deve spostarlo in Configura → Smart speaker,
  altrimenti continua a leggere il testo lungo.
- Da NON sovrascrivere: i file `avoidblackout.*` in `/config/.storage/`.
- Configurazioni e registro esistenti restano validi, nessuno script SQL.
- `hacs.json`, `README.md`, `CHANGELOG.md`, `assets/`, `tests/` e `dev/` non vanno caricati.
