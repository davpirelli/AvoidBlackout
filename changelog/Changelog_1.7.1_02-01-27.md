# AvoidBlackout 1.7.1 - 02/01/27

Nessuna modifica al funzionamento rispetto alla 1.7.0.

## Novità
- **Logo e icona nuovi**, nero e azzurro: uno scudo con un fulmine. L'icona non contiene testo, perché in piccolo non si leggerebbe. Il sorgente vettoriale è `assets/icon.svg`.
- **README in italiano** (`README.it.md`). Le prossime versioni del Marketplace mostrano il README nella lingua di Home Assistant.
- **Installazione dal Marketplace** nei README. HACS resta indicato per le versioni di Home Assistant precedenti alla 2026.11.

## Perché una release
Il Marketplace distribuisce le release, non il ramo `main`: senza una nuova versione il logo non arriverebbe a chi ha già installato l'integrazione.

## File da caricare sul server
1. `custom_components/avoidblackout/brand/icon.png`, `icon@2x.png`, `logo.png`: immagini nuove.
2. `custom_components/avoidblackout/manifest.json`: versione 1.7.1.
3. `custom_components/avoidblackout/__init__.py`: `FRONTEND_VERSION` 1.7.1, per aggiornare la cache del browser.

### Note di deploy
- `manifest.json` e `__init__.py` vanno caricati insieme: la versione deve coincidere.
- Chi arriva da una versione precedente alla 1.7.0 deve caricare anche i file elencati in `Changelog_1.7.0_02-01-27.md`.
- Nessun file di configurazione da sovrascrivere e nessuno script SQL.
- Riavviare Home Assistant dopo l'aggiornamento.
