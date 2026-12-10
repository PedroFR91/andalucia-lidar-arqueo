# Proyecto QGIS

## SRC del proyecto

**EPSG:25830** (ETRS89 / UTM 30N) — sistema nativo del PNOA.

## Capas base (WMS/WMTS del IGN)

```
Ortofoto PNOA actual:
  https://www.ign.es/wmts/pnoa-ma?
  Capa: OI.OrthoimageCoverage

Vuelo del 56 (histórico):
  https://www.ign.es/wms/pnoa-historico?
  Capa: SERIE_B

MTN25:
  https://www.ign.es/wms-inspire/mapa-raster?
```

## Capas LiDAR locales

Tras procesar los tiles, agregar como VRT:

```bash
cd /datos/derivados/
gdalbuildvrt hillshade_multi.vrt *_hs_multi.tif
gdalbuildvrt lrm.vrt *_lrm.tif
gdalbuildvrt tpi.vrt *_tpi.tif
```

En QGIS:
- `hillshade_multi.vrt` debajo, sin transparencia.
- `lrm.vrt` encima, opacidad 50%, paleta RdBu invertida, min -0.5, max +0.5.
- `tpi.vrt` en pestaña aparte.

## Capas de anotación

```
Capa → Crear capa → Nueva capa GeoPackage
  Geometría: Polígono
  SRC: EPSG:25830
  Campos: id (int), class (text), confidence (text),
          period (text), notes (text), source (text)
```

Crear: `labels_positive.gpkg`, `labels_uncertain.gpkg`, `labels_confusers.gpkg`.

## Rejilla de revisión

Para no perder zonas, crea una rejilla 1×1 km:

```
Vectorial → Investigación → Crear cuadrícula
  Tipo: Rectángulo (polígono)
  Espaciado: 1000 × 1000 m
  SRC: EPSG:25830
```

Añade campo booleano `reviewed` y pinta de verde las celdas hechas.
