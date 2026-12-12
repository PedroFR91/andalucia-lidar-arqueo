# Andalucía LiDAR Arqueológico

**Prospección arqueológica abierta y colaborativa del territorio andaluz
usando LiDAR aéreo del PNOA.**

Un proyecto de ciencia ciudadana: aficionados, arqueólogos y desarrolladores
revisando teselas de 2×2 km del LiDAR del IGN en busca de estructuras
antiguas aún no catalogadas.

👉 **[Mapa de progreso en vivo](https://pedrofr91.github.io/andalucia-lidar-arqueo/)**

## Qué hacemos

El Centro Nacional de Información Geográfica (IGN/CNIG) publica
gratuitamente nubes de puntos LiDAR aéreo de toda España con precisión
métrica. Procesadas correctamente, estas nubes permiten "retirar"
digitalmente la vegetación y ver la microtopografía del terreno —
revelando túmulos, recintos, calzadas y estructuras enterradas que son
invisibles a simple vista.

Andalucía tiene uno de los patrimonios arqueológicos más densos de Europa
y una parte muy grande sigue sin prospectar sistemáticamente. Este
proyecto quiere cubrirla, celda a celda, en abierto.

## Estado actual

- **Zona activa**: provincia de Málaga
- **Zonas piloto priorizadas**: 7
- **Teselas revisadas**: 0 / 1186 (0%)
- **Candidatos propuestos**: 0
- **Hallazgos verificados**: 0

El mapa interactivo se actualiza con cada cambio que entra en `main`.

## Cómo participar

Lee **[CONTRIBUTING.md](CONTRIBUTING.md)**. Resumen para ir rápido:

1. Mira el mapa y elige una tesela de 2×2 km que esté sin adoptar.
2. Abre un issue con la plantilla **"Adoptar tesela"** para reservarla.
3. Ejecuta `python scripts/04_review_tile.py --tile <ID> --data <carpeta>`:
   descarga el LiDAR, calcula el MDT y los derivados (LRM, hillshade).
4. Abre el `index.html` que genera, con vistas, paneles y puntos destacados.
5. Revisa los derivados en QGIS buscando anomalías arqueológicas.
6. Si ves algo interesante: abre un issue **"Reportar hallazgo"** con capturas.
7. Si la tesela está limpia: PR en `data/tiles_status.geojson` cambiando su
   `status` a `clean` y añadiendo tu usuario en `reviewer`.

No hace falta ser arqueólogo. Hace falta ojo, paciencia y rigor. El
protocolo de etiquetado y validación cruzada está en
[docs/LABELING_PROTOCOL.md](docs/LABELING_PROTOCOL.md).

## Responsabilidad y ética

- **No se publican coordenadas exactas** de hallazgos sin verificar
  hasta que la Consejería de Cultura de la Junta de Andalucía las revise.
  Los hallazgos reportados se muestran con precisión reducida a 1×1 km
  hasta que estén validados oficialmente.
- **No visitamos sitios sin permiso**. Prospección digital, no expolio.
- **Comunicamos los hallazgos verificados** a la
  [Consejería competente en materia de patrimonio histórico](https://www.juntadeandalucia.es/organismos/culturapatrimoniohistoricoydeporte.html)
  de la Junta de Andalucía, que es a quien la Ley 14/2007 (art. 50.1)
  manda notificar los hallazgos (también puede hacerse a través del
  Ayuntamiento correspondiente). Los yacimientos ya documentados se
  consultan en la
  [Guía Digital del Patrimonio Cultural de Andalucía](https://guiadigital.iaph.es/)
  del IAPH.
- Cumplimos la **Ley 14/2007 de Patrimonio Histórico de Andalucía**.

Lee el [Código de Conducta](CODE_OF_CONDUCT.md).

## Estructura del repo

```
andalucia-lidar-arqueo/
├── .github/                Plantillas de issues y despliegue del mapa
├── data/                   GeoJSON con el estado del proyecto
│   ├── pilot_areas/        Zonas priorizadas (un fichero por zona)
│   ├── pilot_areas_all.geojson   Todas las zonas piloto juntas
│   ├── tiles_status.geojson   Estado de cada tesela
│   ├── known_sites.geojson    Yacimientos ya documentados
│   ├── candidates.geojson     Propuestos por colaboradores
│   ├── confirmed_finds.geojson   Validados
│   └── stats.json          Contadores que muestra el mapa
├── scripts/                Descarga → MDT → derivados → informe de tesela
├── docs/                   Manuales de instalación, descarga, etiquetado
├── qgis/                   Guía de montaje del proyecto QGIS
└── web/                    Mapa de progreso (GitHub Pages)
```

## Licencia

- **Código**: MIT ([LICENSE-CODE](LICENSE-CODE))
- **Datos y documentación**: CC-BY-SA 4.0 ([LICENSE-DATA](LICENSE-DATA))

Los datos LiDAR originales son propiedad del IGN (CC-BY 4.0).

## Créditos y agradecimientos

- **Instituto Geográfico Nacional** por el PNOA-LiDAR en abierto.
- **Junta de Andalucía** por la Carta Arqueológica.
- Toda persona que adopte una tesela.

## Contacto

Abre un issue para cualquier duda, o únete a la discusión en Discussions.
