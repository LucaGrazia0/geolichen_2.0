# SPEC: Estrazione candidati per frasi descrittive senza separatori

## 1. Stato attuale verificato sul codice
- **`core/locality_names.py` (`search_variants`)**: estrae segmenti alternativi solo tramite parentesi `(...)` e separatori `/ , ;`. Se la stringa è prosa continua senza separatori, produce soltanto la frase intera e le varianti `compact` / `core` / `, Italia`.
- **`services/geocoding_service.py` (`_search_reference`, `geocode_prefer_municipality`)**: esegue le query generate da `search_variants` fino al tetto `max_queries` (`3` per i riferimenti estratti, `8` per il fallback su `locality_text`), interrompendosi al primo risultato valido senza `warning`.

## 2. Requisiti funzionali
- Aggiungere un helper mirato (es. `_extract_unseparated_candidates(text)`) in `core/locality_names.py`, attivato in `search_variants` **solo quando**:
  - il testo non contiene separatori (`/ , ; ()`), e
  - la frase ha almeno 5 parole (`len(text.split()) >= 5`).
- Dopo `strip_locality_noise(text)`, estrarre candidati di 1–2 parole tramite:
  1. un piccolo set di **suffissi geografici stabili** (es. `see`, `berg`, `joch`, `tal`, `alm`, `spitze`, `kogel`, `bach`, `pass`, `lago`, `monte`, `val`, `passo`);
  2. un piccolo set chiuso di **preposizioni spaziali** (es. `zum`, `zur`, `ober`, `unter`, `bei`, `am`, `sopra`, `sotto`, `presso`, `near`);
  3. **fallback**: se non emerge nulla dai punti 1–2, gli **ultimi 2 token maiuscoli** con lunghezza `>= 4`.
- Limitare l'output a **massimo 3 candidati extra** unici, ordinati per priorità:
  `suffisso geografico > posizione a fine frase > maiuscola`.

## 3. Vincoli e non-goals
- **Zero liste lunghe** di eccezioni o stopword specifiche per singola lingua.
- **Nessuna modifica strutturale** a `services/geocoding_service.py`.
- **Rispetto del tetto `max_queries=8`** nel fallback su `locality_text` (nessuna esplosione di chiamate a Photon).
- **Nessuna regressione** sui casi con separatori (`/ , ; ()`) e sul flusso di `Pera di Fassa`.

## 4. Criteri di accettazione e test offline
- **Caso target**: `"Südtirol: Steril an alten Tannen und Fichten im Walde am Wege zum Forellensee ober Predazzo"` deve produrre query mirate per `Forellensee` e/o `Predazzo` dentro `search_variants`.
- **Test di regressione offline**: `tests/regression_locality_search.py` (incluso il caso `Pera di Fassa`).
- **Check richiesti**:
  - `python -B tools/check_source.py`
  - `python -m ruff check .`
