# Descarga del PNOA-LiDAR

El PNOA-LiDAR del IGN es gratuito y es la fuente de este proyecto.

## Descarga automática (recomendada)

```bash
python scripts/04_review_tile.py --tile 370-4104 --data C:/lidar-arqueo-datos
```

Si la tesela no tiene datos en `<data>/<tesela>/`, el script baja la nube
de puntos del **repositorio público de la REDIAM** (Junta de Andalucía),
producto «PNOA LiDAR Andalucía 2020-21», en ficheros LAZ de 2×2 km:
https://portalrediam.cica.es/descargas

Para bajar solo el LAZ: `python scripts/01_download_lidar.py --tile ... --data ...`

Ojo con los nombres: el proyecto identifica cada tesela por su esquina
**suroeste**, y los ficheros PNOA llevan en el nombre la esquina **noroeste**.
La tesela `370-4104` es el fichero `..._370-4106_...`. Los scripts ya lo
tienen en cuenta.

El Centro de Descargas del CNIG **bloquea las descargas automáticas**: no
intentes saltarte esa protección. Lo que hay allí se baja a mano.

## Descarga manual del CNIG

**Centro de Descargas del CNIG**:
https://centrodedescargas.cnig.es/CentroDescargas/buscadorCatalogo.do?codFamilia=LIDA

Requiere registro gratuito. Licencia CC-BY 4.0.

## Coberturas disponibles para Andalucía

Nombres tal como aparecen en el catálogo del CNIG:

| Cobertura | Años      | Uso |
|-----------|-----------|-----|
| 1ª        | 2008-2015 | Solo si no hay otra |
| 2ª        | 2015-2021 | La que descarga el script (vuelo andaluz de 2020-21) |
| 3ª        | 2022-2025 | **Preferida** donde esté publicada |

## Flujo de descarga

1. Login en el portal.
2. Buscador → producto «LiDAR - 3ª Cobertura» o, si no hay, «LiDAR - 2ª Cobertura».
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

## Alternativa: MDT de 0,5 m ya calculado

Si no quieres partir del LAZ, descarga a mano del mismo portal el producto
**«MDT50 cm - 3ª cobertura»** (MDT a 0,5 m calculado por el IGN) y guarda
el `.tif` en `<data>/<tesela>/mdt/`. `04_review_tile.py` lo usa con
prioridad y solo recurre al LiDAR para lo que ese fichero no cubra (las
hojas del CNIG no coinciden con las teselas de 2×2 km).

No confundir con «MDT05», que es el de 5 m de la 1ª cobertura.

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
