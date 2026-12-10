# Cómo contribuir

¡Gracias por querer ayudar! Este proyecto solo funciona con una comunidad activa.

## Antes de empezar

1. Lee el [README](README.md) y el [Código de Conducta](CODE_OF_CONDUCT.md).
2. Instala el entorno siguiendo [docs/INSTALL.md](docs/INSTALL.md).
3. Lee el [protocolo de etiquetado](docs/LABELING_PROTOCOL.md).
4. Mira el [mapa](https://pedrofr91.github.io/andalucia-lidar-arqueo/) para
   elegir tesela.

## Flujo estándar

### 1. Adoptar una tesela

Una tesela es un cuadrado de 2×2 km del sistema del IGN. Cada una tiene
un identificador tipo `352-4098` (coordenadas UTM30N de su esquina SW en km).

- Abre un **Issue** usando la plantilla "Adoptar tesela".
- Indica el ID de la tesela (visible al hacer click en el mapa).
- Un maintainer la asignará y pasará a `in_review` en el mapa.
- Tienes **4 semanas** para completarla; si no, se libera.

### 2. Descargar los datos

Sigue [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md). Necesitas:

- El LAZ del PNOA-LiDAR 2ª cobertura para esa tesela.
- La ortofoto PNOA actual.
- La ortofoto histórica del vuelo del 56 (muy útil).

### 3. Procesar

```bash
# MDT
python scripts/02_process_lidar.py \
  --input  /ruta/a/laz/ \
  --output /ruta/a/mdt/

# Derivados (LRM, hillshade, TPI, etc.)
python scripts/03_derivatives.py \
  --input  /ruta/a/mdt/ \
  --output /ruta/a/derivados/
```

### 4. Revisar en QGIS

Usa la configuración recomendada en [qgis/README.md](qgis/README.md).
Busca siguiendo el protocolo. Marca cada celda de 1×1 km de tu
tesela como revisada en tu propia capa de registro.

### 5. Reportar

**Si encuentras algo**: abre un issue con la plantilla "Reportar hallazgo":
- Capturas del LRM, hillshade e TPI centradas en la anomalía.
- Celda de 1×1 km (UTM30N) en la que cae. Los issues son públicos: no
  pongas coordenadas exactas; guárdalas para cuando un maintainer te las
  pida por un canal privado.
- Clasificación tentativa.
- Argumentación: por qué crees que es arqueológico y no natural/moderno.

**Si la tesela está limpia** (sin anomalías claras):
- Abre un Pull Request editando `data/tiles_status.geojson`:
  cambia el `status` de esa tesela a `clean` y añade tu usuario en `reviewer`.

**Si tienes dudas sobre una zona**:
- Abre un issue con la plantilla "Zona dudosa" y adjunta las capturas.
  Otros colaboradores podrán dar una segunda opinión.

## Validación

Todo hallazgo pasa por tres fases:

1. `candidate` — detectado por un colaborador.
2. `cross_validated` — al menos dos colaboradores lo revisan y confirman.
3. `verified` — contrastado con bibliografía, Carta Arqueológica o visita
   oficial.

El mapa muestra las tres fases con símbolos distintos.

## Comunicación institucional

Cuando una tesela acumula hallazgos `cross_validated`, el maintainer
coordinador prepara un informe para la **Delegación Territorial de Cultura
de Málaga** (o la provincia correspondiente). No se publican coordenadas
exactas hasta esa comunicación.

## Qué NO hacer

- ❌ Visitar una posible estructura sin permisos. Vulneras la Ley de
  Patrimonio y pones en riesgo el yacimiento (expolio, erosión).
- ❌ Publicar coordenadas exactas de hallazgos no validados en redes.
- ❌ Usar los datos del CNIG con fines comerciales sin respetar su licencia.
- ❌ Pisar yacimientos protegidos aunque sean conocidos.

## Soporte

- **Issues**: dudas técnicas, bugs, reportes.
- **Discussions**: conversación más abierta, ideas, bibliografía.
- **Discord/Telegram**: (pendiente de crear si la comunidad crece)
