# Changelog 1.2.3 — 15/12/2026

Release tecnica per l'inclusione nel Marketplace di Home Assistant
(ex HACS default). Nessuna modifica al comportamento dell'integrazione.

## Validazione automatica (CI)

Nuovo workflow `.github/workflows/validate.yml`, eseguito a ogni push, PR e
ogni notte:
- **HACS action** (`category: integration`): struttura del repo, `hacs.json`,
  brand, release, licenza. È un requisito per l'inclusione.
- **hassfest**: validazione di `manifest.json`, `strings.json` e traduzioni.

L'HACS action valida il contenuto dell'**ultima release**, non del branch:
per questo le correzioni a `hacs.json` richiedono una nuova release.

## Correzioni emerse dalla validazione

- **`hacs.json`**: rimosse le chiavi `domain` e `render_readme`, non più
  ammesse (errore bloccante dell'HACS action).
- **`manifest.json`**: chiavi ordinate come richiesto da hassfest
  (`domain`, `name`, poi alfabetico).
- **`CONFIG_SCHEMA`**: aggiunto `cv.config_entry_only_config_schema(DOMAIN)`
  in `__init__.py`. L'integrazione implementa `async_setup` ma si configura
  solo da UI: hassfest richiede di dichiararlo.
- **Brand**: `brand/icon.png` ridimensionata a 256×256 (richiesto);
  l'originale 512×512 è ora `brand/icon@2x.png` (variante HiDPI).

## Repository

- **`LICENSE`**: aggiunta licenza MIT (il README la dichiarava già, ma il file
  mancava; senza licenza riconosciuta da GitHub la validazione fallisce).
- **README**: nuova sezione "Contributors" con @MazzMat (PR #1).

## File da caricare sul server

1. `custom_components/avoidblackout/__init__.py` — `CONFIG_SCHEMA` e versione card `?v=1.2.3`.
2. `custom_components/avoidblackout/manifest.json` — chiavi ordinate, versione 1.2.3.
3. `custom_components/avoidblackout/brand/icon.png` — icona 256×256.
4. `custom_components/avoidblackout/brand/icon@2x.png` — nuova, icona 512×512.

### Note di deploy
- `__init__.py` e `manifest.json` vanno caricati insieme (versione allineata
  per il cache-busting della card).
- `LICENSE`, `hacs.json`, `README.md` e `.github/` stanno nella root del
  repository: non vanno caricati nell'istanza Home Assistant.
- Nessuna migrazione, nessuno script SQL.
- Riavviare Home Assistant dopo l'aggiornamento, poi hard refresh del browser.
