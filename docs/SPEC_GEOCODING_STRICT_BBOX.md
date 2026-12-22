# SPEC: Rispetto rigoroso di `self.bbox` nella ricerca Photon

## 1. Stato attuale verificato sul codice
- **`services/geocoding_service.py` (`GeocodingService._call`, righe 174–181)**: esegue `self.client.search(query_text, self.bbox, proximity, limit)`. Se `features` è vuoto e `self.bbox` e `self.auto_expand` sono attivi, ripete la query **senza `bbox`** (`self.client.search(query_text, None, proximity, limit)`) marcando le feature con `_geolichen_area_expanded = True`.
- **`services/geocoding_service.py` (`geocode_ranked`, righe 424–448)**: filtra le feature con `self._within_search_polygon(f)` (che controlla il poligono di ricerca se presente, ma non re-impone un taglio su `self.bbox` quando `_call` ha espanso l'area).
- **`services/geocoding_service.py` (`_search_reference`, righe 637–663)**: itera sulle query generate da `search_variants` fino a `max_queries` e si ferma al primo `result.ok` senza `warning`. Se `_call` restituisce un omonimo esterno tramite `auto_expand`, `_search_reference` può accettarlo e interrompersi prima di provare i toponimi successivi della stessa frase.

## 2. Requisiti funzionali (invariante generale)
- Se `self.bbox` è definito, **nessun** risultato fuori dall'area di studio deve mai essere accettato o restituito da `_call` / `_search_reference` (disabilitare il fallback `auto_expand` senza `bbox` quando `self.bbox` è impostato, e scartare eventuali feature fuori `self.bbox`).
- Se un candidato/toponimo non produce match validi dentro `self.bbox`, il flusso deve proseguire regolarmente verso i candidati successivi estratti dalla stessa località (es. `search_variants` o altri riferimenti), invece di uscire dal `bbox`.

## 3. Vincoli e non-goals
- **Nessuna eccezione** legata a singoli toponimi o lingue.
- **Comportamento invariato** quando `self.bbox` **non** è impostato.
- **Diff minimo**, confinato a `services/geocoding_service.py`.

## 4. Criteri di accettazione e test offline
- **Scenario generico (senza rete) con `self.bbox` attivo**: primo toponimo assente dentro `bbox` ma presente fuori `bbox` (omonimo), secondo toponimo presente dentro `bbox` → l'omonimo esterno viene scartato e vince il secondo toponimo dentro `bbox`.
- **Nessuna regressione** su `Pera di Fassa` (`tests/regression_locality_search.py`).
- **Check richiesti**:
  - `python -B tools/check_source.py`
  - `python -m ruff check .`
