# Plan de Rutas

Portal web interactivo de rutas de transporte de Lima con generación de geocercas.

**Demo:** una vez activado GitHub Pages, disponible en `https://<usuario>.github.io/plan-de-rutas/`

## Funciones

- Mapa interactivo (Leaflet + CartoDB) con 470 rutas: trazado de ida, vuelta y circulares.
- Búsqueda por código de ruta u operador.
- Generación de **geocercas** sobre la secuencia de paraderos, con radio (100–1000 m) y simplificación ajustables.
- Exportación de la geocerca en **GeoJSON**, **KML** y **WKT** (portapapeles).
- Datos combinados de Moovit, OSM y Wikiroutes (`rutas.json`, generado con `generar_datos.py`).

## Uso local

```bash
python3 -m http.server 8000
# abrir http://localhost:8000
```

(Se necesita un servidor local porque el portal carga `rutas.json` vía fetch.)
