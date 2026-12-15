# Changelog 1.2.4 — 15/12/2026

Release di servizio per la richiesta di inclusione nel Marketplace di Home
Assistant (repository `hacs/default`). Nessuna modifica al comportamento.

## Motivo
Il template della PR su `hacs/default` richiede che la release sia creata
**dopo** un run di validazione (HACS action + hassfest) riuscito. La 1.2.3 è
stata pubblicata prima che la validazione passasse (la cache di GitHub serviva
ancora il vecchio `hacs.json`), quindi serve una nuova release nell'ordine
corretto: commit → validazione verde → tag e release.

## Modifiche
- `.github/workflows/validate.yml`: `actions/checkout` aggiornato da v4 a v5
  (v4 usa Node.js 20, deprecato sui runner GitHub).
- Versione portata a 1.2.4.

## File da caricare sul server

1. `custom_components/avoidblackout/manifest.json` — versione 1.2.4.
2. `custom_components/avoidblackout/__init__.py` — versione card `?v=1.2.4`.

### Note di deploy
- I due file vanno caricati insieme (versione allineata per il cache-busting
  della card).
- `.github/workflows/validate.yml` è solo CI: non va caricato in Home Assistant.
- Nessuna migrazione, nessuno script SQL. Riavviare Home Assistant e fare hard
  refresh del browser.
