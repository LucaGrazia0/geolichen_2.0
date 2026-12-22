# Report SDD: Risultati in Austria con area di ricerca "Trentino-Alto Adige"

## 1. Contesto e sintomo osservato
Durante il test su QGIS con l'area di ricerca impostata su **Trentino-Alto Adige** per la località `Südtirol: am Wege zum Forellensee ober Predazzo`, la finestra *Seleziona località* mostra ancora candidati in Austria:
1. `Forellenteich, Wallhorn, Prägraten am Großvenediger, Bezirk Lienz, Tyrol, Austria` (~47.02° N, 12.38° E)
2. `Forellenstüberl, Weißwald, St. Leonhard im Pitztal, Bezirk Imst, Tyrol, Austria` (~47.02° N, 10.85° E)
3. `Forellenheim, Matzelsdorf, Millstatt am See, Bezirk Spittal an der Drau, Carinthia, Austria` (~46.80° N, 13.57° E)

## 2. Analisi delle cause radice (verificata sul codice)

### Causa 1: Le aree predefinite usano solo `bbox` rettangolare (`search_polygon = None`)
In `controllers/plugin_controller.py` (`_configure_locality_search`, righe 473–495):
- `service.search_polygon` viene valorizzato **solo** quando è selezionato `SearchAreaService.POLYGON_AREA_NAME` (layer poligonale caricato dall'utente).
- Quando si seleziona un'area predefinita come **Trentino-Alto Adige**, viene impostato esclusivamente `service.set_bbox(bbox)` e `service.search_polygon` rimane `None`.
- Il rettangolo `bbox` del Trentino-Alto Adige (~10.38°–12.48° E, 45.67°–47.09° N) include inevitabilmente ampie porzioni di **Tirolo austriaco** (es. Pitztal e Prägraten am Großvenediger) e **Svizzera**. Di conseguenza, il filtro `_within_search_polygon` aggiunto in `_call` non si attiva per le aree predefinite.

### Causa 2: Presenza di candidati oltre il `bbox` (Carinzia)
- Il terzo risultato (`Millstatt am See`, Carinzia, ~13.57° E) è fuori anche dal `bbox` del Trentino-Alto Adige.
- Questo indica che, al momento della ricerca, `self.bbox` non era attivo su quel percorso (ad esempio perché in QGIS era in uso una copia non aggiornata del plugin, oppure la casella di limite area non era attiva).

## 3. Piano d'azione proposto (SDD)
1. **Poligoni reali per le aree predefinite**: associare una geometria poligonale semplificata (es. GeoJSON/WKT locale in `assets/` o `services/search_area_service.py`) alle aree predefinite non rettangolari (es. `Italia`, `Trentino-Alto Adige`, `Alpi`), valorizzando `service.search_polygon` anche nel ramo `elif self.dock.chkLimitSearchArea.isChecked()` di `_configure_locality_search`.
2. **Allineamento plugin QGIS**: verificare che la cartella plugin di QGIS punti alla working copy locale (`geolichen_2.0`) o aggiornare il pacchetto installato prima di ripetere il test.
3. **Test di regressione dedicato**: aggiungere un test offline che verifichi che, con `Trentino-Alto Adige` selezionato, candidati in Tirolo (`12.38° E, 47.02° N` e `10.85° E, 47.02° N`) dentro il `bbox` ma fuori dal poligono regionale vengano scartati.
