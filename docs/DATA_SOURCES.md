# Descarga del PNOA-LiDAR

El PNOA-LiDAR del IGN es gratuito y es la fuente de este proyecto.

## Portal

**Centro de Descargas del CNIG**:
https://centrodedescargas.cnig.es/CentroDescargas/buscadorCatalogo.do?codFamilia=LIDA

Requiere registro gratuito. Licencia CC-BY 4.0.

## Coberturas disponibles para Andalucía

| Cobertura | Año       | Densidad    | Uso |
|-----------|-----------|-------------|-----|
| 1ª        | 2014-15   | 0.5 pts/m²  | Fallback |
| 2ª        | 2022-23   | 2 pts/m²    | **Preferida** |
| HD        | 2023+     | 5+ pts/m²   | Si está disponible |

## Flujo de descarga

1. Login en el portal.
2. Buscador → producto "PNOA LiDAR 2ª Cobertura".
3. Búsqueda por área: dibuja el rectángulo o sube el GeoJSON de la tesela.
4. Añade teselas al carrito, descarga.

Alternativa automatizada si te sirven URLs directas:

```bash
aria2c -i urls.txt -d /datos/raw/ \
       --max-concurrent-downloads=3 \
       --max-connection-per-server=2
```

Respeta el throttling del servidor.

## Verificación

```bash
pdal info tesela.laz --summary
pdal info tesela.laz --filters.range.limits="Classification[2:2]" --stats
```

Densidad de puntos suelo deseable: **>0.5 pts/m²** para MDT a 0.5 m.

## Alternativa rápida: MDT05 preprocesado

Si no quieres partir del LAZ, descarga directamente **MDT05** del mismo portal
(MDT a 0.5 m ya calculado por el IGN).

## Datos complementarios

Mientras estés en el CNIG, descarga para la misma zona:

- **Ortofoto PNOA actual**
- **Vuelo Americano series A (1945) y B (1956)** — clave para detectar
  estructuras hoy destruidas por agricultura intensiva
- **MTN25** como referencia

## Carta Arqueológica de Andalucía

- **IDEAndalucía**: https://www.ideandalucia.es/
- **SIPHA / Guía Digital del Patrimonio Cultural de Andalucía (IAPH)**:
  buscador público de bienes culturales — https://guiadigital.iaph.es/
- **CAS / IAPH**: Centro de Arqueología Subacuática (para la línea de costa)

Importante: la localización exacta de yacimientos no excavados puede estar
restringida por la **Ley 14/2007** de Patrimonio Histórico de Andalucía.
Solicita acceso académico si lo necesitas.
