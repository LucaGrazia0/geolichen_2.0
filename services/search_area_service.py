class SearchAreaService:
    """Gestione ordinata e persistente delle aree di ricerca geocoding."""

    PREDEFINED_AREAS = (
        "Italia",
        # Regioni italiane
        "Abruzzo",
        "Basilicata",
        "Calabria",
        "Campania",
        "Emilia-Romagna",
        "Friuli Venezia Giulia",
        "Lazio",
        "Liguria",
        "Lombardia",
        "Marche",
        "Molise",
        "Piemonte",
        "Puglia",
        "Sardegna",
        "Sicilia",
        "Toscana",
        "Trentino-Alto Adige",
        "Umbria",
        "Valle d'Aosta",
        "Veneto",
        # Macroaree alpine
        "Alpi Occidentali",
        "Alpi Centrali",
        "Alpi Orientali",
        # Catene alpine principali
        "Alpi Liguri",
        "Alpi Marittime",
        "Alpi Cozie",
        "Alpi Graie",
        "Alpi Pennine",
        "Alpi Lepontine",
        "Alpi Retiche",
        "Dolomiti",
        "Alpi Carniche",
        "Alpi Giulie",
        # Appennini
        "Appennino Settentrionale",
        "Appennino Centrale",
        "Appennino Meridionale",
    )

    DEFAULT_AREA = "Lombardia"
    CUSTOM_AREA_NAME = "Personalizzata"
    POLYGON_AREA_NAME = "Da layer poligonale"
    _POLYGONS_CACHE = None

    @classmethod
    def polygon_for(cls, name):
        """Return a WGS84 QgsGeometry copy for predefined areas, or None."""
        if name in (None, "", cls.CUSTOM_AREA_NAME, cls.POLYGON_AREA_NAME):
            return None
        if cls._POLYGONS_CACHE is None:
            cls._load_polygons()
        geom = cls._POLYGONS_CACHE.get(name)
        if geom is None or geom.isEmpty():
            return None
        from qgis.core import QgsGeometry
        return QgsGeometry(geom)

    @classmethod
    def _load_polygons(cls):
        from qgis.core import QgsGeometry
        from ._region_polygons import REGION_POLYGONS_WKT

        cls._POLYGONS_CACHE = {}
        for area_name, wkt in REGION_POLYGONS_WKT.items():
            geom = QgsGeometry.fromWkt(wkt)
            if geom is not None and not geom.isEmpty():
                cls._POLYGONS_CACHE[area_name] = geom

    @classmethod
    def names(cls):
        return list(cls.PREDEFINED_AREAS) + [cls.CUSTOM_AREA_NAME, cls.POLYGON_AREA_NAME]

    @classmethod
    def bbox_for(cls, name, custom_bbox=None):
        if name == cls.CUSTOM_AREA_NAME:
            return cls.parse_bbox(custom_bbox)
        geom = cls.polygon_for(name) or cls.polygon_for(cls.DEFAULT_AREA)
        if geom is None:
            return None
        extent = geom.boundingBox()
        return (extent.xMinimum(), extent.yMinimum(), extent.xMaximum(), extent.yMaximum())

    @classmethod
    def parse_bbox(cls, value):
        if value in [None, "", [], {}]:
            return None
        try:
            vals = [float(v.strip()) for v in str(value).split(",")]
            if len(vals) != 4:
                return None
            xmin, ymin, xmax, ymax = vals
            if not (-180 <= xmin < xmax <= 180 and -90 <= ymin < ymax <= 90):
                return None
            return (xmin, ymin, xmax, ymax)
        except Exception:
            return None

    @classmethod
    def bbox_to_text(cls, bbox):
        if not bbox:
            return ""
        return ",".join(f"{float(v):.5f}".rstrip("0").rstrip(".") for v in bbox)