# SPEC: Filtro geometrico sul poligono reale dell'area di studio

## 1. Stato attuale verificato sul codice
- **`controllers/plugin_controller.py` (`_configure_locality_search`, righe 473–489)**:
  - Quando è selezionato un poligono (`SearchAreaService.POLYGON_AREA_NAME`), trasforma la geometria in `EPSG:4326`, imposta `service.set_bbox(extent)` (il rettangolo di ingombro inviato a Photon) e assegna `service.search_polygon = geometry`.
  - Negli altri casi (aree predefinite o `bbox` personalizzato disegnato su mappa con `chkLimitSearchArea` attivo), imposta solo `service.set_bbox(...)` e lascia `service.search_polygon = None`.
- **`services/geocoding_service.py`**:
  - `self.bbox` viene inviato a Photon in `_call` (righe 174–180) e applicato come filtro rettangolare tramite `_within_bbox` (righe 186–197).
  - `_within_search_polygon` (righe 90–99) controlla `self.search_polygon.intersects(point)` in `geocode_ranked` (riga 447), `_collect_candidates` / `_dedupe_features` (riga 638) e nella ricerca locale (riga 712).
  - **Gap**: il controllo poligonale è applicato dopo `_call`, e solo quando `self.search_polygon` è valorizzato esplicitamente dal controller in modalità layer poligonale; inoltre per aree predefinite non rettangolari o per garantire l'invariante già in `_call`, manca un filtro poligonale unificato/centralizzato che scarti subito i candidati dentro `self.bbox` ma fuori dal poligono reale.

## 2. Requisiti funzionali
- **Doppia modalità preservata**: mantenere sia la selezione di un poligono preciso (layer poligonale o poligono di riferimento) sia il `bbox` personalizzato disegnato su mappa.
- **Invio `bbox` + filtro poligonale locale**: continuare a inviare a Photon il `bbox` del poligono (`self.bbox`), ma applicare localmente il controllo geometrico (`QgsGeometry.contains` / `intersects` sul punto del candidato) rispetto alla geometria esatta del poligono, scartando i punti che cadono nel rettangolo `bbox` ma fuori dal poligono reale.
- **Continuità sui candidati successivi**: se un toponimo non ha match validi dentro il poligono reale, il risultato deve essere scartato così che `_search_reference` prosegua regolarmente verso i candidati successivi della stessa località.

## 3. Vincoli e non-goals
- **Nessun rallentamento percettibile**: il filtro poligonale è eseguito esclusivamente in memoria sui candidati già restituiti da Photon.
- **Comportamento invariato** quando è usato solo un `bbox` personalizzato (rettangolare) o nessuna area di studio (`self.search_polygon is None`).
- **Diff minimi**: riusare gli helper e le convenzioni geometriche già presenti (`QgsGeometry` / `QgsPointXY` in `services/geocoding_service.py`, `core/qgis_compat.py`, `services/_shared_geo_utils.py`).

## 4. Criteri di accettazione e test offline
- **Scenario offline**: poligono reale impostato su `self.search_polygon` con `self.bbox` corrispondente al suo bounding box; primo toponimo presente dentro `self.bbox` ma **fuori** dal poligono reale (es. oltre confine in Svizzera/Austria), secondo toponimo presente **dentro** il poligono reale (es. `Predazzo`) → il primo candidato viene scartato e vince il secondo toponimo dentro il poligono.
- **Check richiesti**:
  - `python -B tools/check_source.py`
  - `python -m ruff check .`
