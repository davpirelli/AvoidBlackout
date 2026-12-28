# Changelog 1.4.1 — 28/12/2026

Correzioni richieste nella review per l'inclusione nel Marketplace di Home
Assistant (PR `hacs/default#16425`).

## Blueprint
Il Marketplace installa solo `custom_components/avoidblackout/`, quindi il
blueprint in `custom_components/blueprints/` non arrivava mai agli utenti.
Ora sta in `blueprints/automation/avoidblackout/` nella root del repository e
si importa dal link nel README.

Modifiche al contenuto:
- testi (campi e notifiche) tradotti in inglese, come README e Marketplace;
- `min_version: 2024.10.0`: la sintassi `triggers:` / `actions:` non esiste
  nelle versioni precedenti;
- in modalità test il titolo riporta "(TEST)", perché nessun carico viene
  spento davvero;
- la descrizione precisa che servono azioni `notify.*`, non entità notify.

## Card
La card accetta qualsiasi entità, quindi un attributo testuale poteva essere
interpretato come HTML:
- `threshold` è convertito con `Number()` (serve anche per la percentuale), con
  valore di riserva 1 se non è numerico;
- `load.attempts` e `restore.needed_power` passano da `escapeHtml()`.

## File da caricare sul server

1. `custom_components/avoidblackout/www/avoidblackout-card.js` — escape degli attributi.
2. `custom_components/avoidblackout/__init__.py` — versione card `?v=1.4.1`.
3. `custom_components/avoidblackout/manifest.json` — versione 1.4.1.

### Note di deploy
- I tre file vanno caricati insieme: `?v=1.4.1` forza il browser a scaricare la
  card nuova.
- Il blueprint (`blueprints/automation/avoidblackout/load_shedding_notification.yaml`)
  si aggiorna reimportandolo dal link nel README, oppure copiandolo in
  `/config/blueprints/automation/avoidblackout/`. Gli input non cambiano nome,
  quindi le automazioni esistenti restano valide, ma i messaggi diventano in
  inglese (anche il titolo, se non era stato personalizzato).
- `README.md`, `CHANGELOG.md` e `dev/docker-compose.yml` non vanno caricati.
- Nessun file di configurazione da sovrascrivere, nessuno script SQL. Riavviare
  Home Assistant e fare hard refresh del browser.
