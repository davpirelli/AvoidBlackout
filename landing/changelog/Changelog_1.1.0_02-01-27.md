# Landing AvoidBlackout 1.1.0 - 02/01/27

Aggiornamento dei contenuti alla versione 1.7.0 dell'integrazione.

## Novità
- **Marketplace**: badge, pulsanti e istruzioni portano alla pagina di AvoidBlackout nel Marketplace di Home Assistant (link My Home Assistant). HACS resta indicato per le versioni precedenti alla 2026.11.
- **Pannello**: nuova sezione con gli screenshot di Registro, Statistiche, Priorità e Soglie. Un clic apre l'immagine intera.
- **Contributor**: nuova sezione con @davpirelli, @MazzMat e l'invito a partecipare.
- **Funzioni**: aggiunti ripristino automatico, notifiche, smart speaker e automazioni.
- Favicon e metadati per la condivisione.

## Correzioni
- Testi tutti in italiano, con gli accenti corretti (`lang="it"`).
- `reset_history` era descritto come ripristino dei dispositivi: sostituito da `restore_loads`, che li riaccende davvero.
- La demo dei consumi spegneva un terzo dispositivo anche se il consumo era già sotto la soglia.
- Gli intervalli di soglia e attesa nell'hero mostravano solo il primo numero.
- Contenuti visibili senza JavaScript e animazioni ridotte se richiesto dal sistema.

## Scelte tecniche
- Riusate le classi `features__*` e `feature-card`. Nuove solo `features__grid--wide`, `feature-card__media` e `text-primary`.
- Il colore del tipo di entità dipende da `entity-card--sensor` e `entity-card--service`, non più dalla posizione della card.
- Gli screenshot stanno in `public/img` perché Vite non riscrive i link `<a>` verso i file in `src`.

## File da caricare sul server
La pubblicazione è automatica: un push su `main` che modifica `landing/` avvia `.github/workflows/landing.yml`, che compila e pubblica su GitHub Pages. Per un altro server, eseguire `npm run build` e pubblicare **tutto il contenuto di `dist/`**:
1. `index.html`: nuovi contenuti e riferimenti a CSS e JS.
2. `assets/`: CSS e JS compilati, con un hash nel nome.
3. `img/`: i quattro screenshot del pannello.
4. `favicon.svg`: nuova icona.

### Note di deploy
- `index.html` e `assets/` vanno caricati insieme: i nomi con hash cambiano a ogni build.
- Nessun file di configurazione da preservare, nessun riavvio e nessuno script SQL.
- Non pubblicare `node_modules/` e `blog-article.md`.
- I percorsi sono relativi: il sito funziona anche in una sottocartella, come su GitHub Pages.
