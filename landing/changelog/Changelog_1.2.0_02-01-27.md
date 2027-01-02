# Landing AvoidBlackout 1.2.0 - 02/01/27

## Novità
- **Sito in inglese**, per il pubblico internazionale del Marketplace.
- **Screenshot del pannello** in tema scuro. Un clic li ingrandisce nella pagina, senza aprire una nuova scheda.
- **Onda dei consumi** nell'hero: simula la potenza di casa, diventa rossa sopra la soglia e scende quando un carico viene spento.
- **Scritta "Blackout"** che si accende come un neon al caricamento.
- **Card** con luce e bordo che seguono il mouse. Gli screenshot si raddrizzano in 3D entrando nella pagina.
- **Logo nuovo** nero e azzurro, scudo con fulmine, nella barra in alto, nel footer e nell'icona della scheda.
- **Buy me a coffee**: pulsante nella sezione finale e icona nel footer.

## Scelte tecniche
- L'onda è in `src/power-wave.js`, su canvas e senza librerie. Si ferma quando l'hero non è visibile.
- Con le animazioni ridotte nel sistema, l'onda è un'immagine ferma e gli altri effetti sono disattivati.
- L'ingrandimento usa l'elemento nativo `<dialog>`: Esc e focus sono gestiti dal browser.
- "Scorri" è nascosto sui telefoni, dove copriva i numeri.

## File da caricare sul server
La pubblicazione è automatica con un push su `main` (vedi 1.1.0). Per un altro server, `npm run build` e poi tutto il contenuto di `dist/`:
1. `index.html`: testi in inglese, canvas dell'hero, ingrandimento e link Buy Me a Coffee.
2. `assets/`: CSS e JS compilati.
3. `img/`: i quattro screenshot, con lo stesso nome di prima.
4. `favicon.svg`: nuovo logo, usato anche nella pagina.

### Note di deploy
- `index.html` e `assets/` vanno caricati insieme.
- Gli screenshot hanno lo stesso nome: chi ha già visitato il sito può vedere i vecchi finché scade la cache.
- Nessun file di configurazione da preservare, nessun riavvio e nessuno script SQL.
