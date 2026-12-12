# Protocolo de etiquetado

La calidad del etiquetado es el factor más importante del proyecto.

## Principios

- **Pocos y buenos** mejor que muchos y dudosos.
- **Etiquetado conservador**: si dudas, marca como "incierto".
- **Coherencia entre etiquetadores**: revisar muestras cruzadas al inicio.

## Clases

| Clase | Descripción | Tamaño típico |
|-------|-------------|---------------|
| dolmen | Túmulo megalítico, planta circular/oval | 15-40 m |
| tholos | Túmulo con cámara circular | 30-100 m |
| tumulus | Túmulo simple sin estructura visible | 5-20 m |
| roman_villa | Rectangular, con patio en llano | 30-150 m |
| roman_city | Trama urbana, calles ortogonales | 200-1000 m |
| oppidum | Asentamiento en altura con murallas | 100-500 m |
| road | Calzada: banda lineal elevada o hundida | 4-8 m ancho |
| enclosure | Recinto rectangular/circular delimitado | 20-200 m |
| kiln | Horno cerámico, depresión circular | 3-10 m |
| quarry | Cantera, formas geométricas excavadas | variable |
| uncertain | Anomalía topográfica de origen desconocido | variable |

Antes de asignar una clase, compara con el [atlas de referencia](atlas/README.md):
fichas de yacimientos catalogados (Menga, Viera, El Romeral, Singilia Barba,
Acinipo, Bobastro) tal como se ven en nuestros derivados.

## Confusores (clase negativa dura)

Etiquetar explícitamente para que el modelo no se confunda:

- `modern_building` — cortijos, naves agrícolas
- `era` — eras circulares de trilla
- `lime_kiln` — hornos de cal (muy abundantes en sierras malagueñas)
- `terrace_wall` — bancales, terrazas de olivar
- `civil_war` — búnkeres, trincheras
- `atalaya` — torres vigía medievales
- `geological` — afloramientos rocosos

## Setup QGIS

1. Hillshade multidireccional como capa base.
2. LRM encima, paleta divergente (azul-blanco-rojo), rango ±0.5 m, opacidad 50%.
3. TPI como referencia adicional.
4. Ortofoto PNOA actual + 1956 para comprobación.
5. Carta Arqueológica si tienes acceso.

## Capas de anotación

Dos GeoPackages:

- `labels_positive.gpkg` — estructuras arqueológicas con confianza
- `labels_uncertain.gpkg` — dudosas para revisión posterior

Campos mínimos: `id, class, confidence, period, notes, source, labeler, date`.

## Convenciones de geometría

- Polígonos que envuelvan ajustadamente la estructura (sirven para detección y segmentación).
- Margen de 2-3 m alrededor del contorno visible.
- Una etiqueta por estructura, no agrupar.
- Estructuras cortadas por límite de tile: etiquetar igual.

## Flujo de revisión cruzada por candidato

1. ¿Se ve claro en el LRM? → no: descartar o marcar uncertain.
2. ¿Aparece en hillshade multidireccional? → sí: refuerza.
3. ¿Coincide con yacimiento conocido? → marcar `cross_validated`.
4. ¿Aparece en el vuelo del 56 con forma compatible? → refuerza.
5. ¿Está sobre cortijo/era/construcción moderna en ortofoto actual? → confusor.

## Mínimos para un primer modelo útil

- 50+ positivos por clase principal, o 200+ totales en clase única.
- 3-5x más confusores etiquetados.

## Sesgos a vigilar

- **Visibilidad**: los conocidos están donde se ha mirado.
- **Período**: diversifica épocas en el entrenamiento.
- **Geomorfología**: incluye llano y sierra.
