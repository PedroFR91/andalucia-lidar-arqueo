# Instalación

## Entorno conda (recomendado)

```bash
conda create -n lidar-arqueo python=3.11 -y
conda activate lidar-arqueo

conda install -c conda-forge \
    python-pdal pdal gdal rasterio \
    geopandas shapely fiona pyproj \
    numpy pandas matplotlib jupyter -y

pip install whitebox
```

## Verificación

```bash
pdal --version
python -c "import whitebox; w=whitebox.WhiteboxTools(); print(w.version())"
python -c "import rasterio, geopandas; print('OK')"
```

## Software adicional

- **QGIS 3.34+** — visualización, etiquetado, validación.
- **RVT (Relief Visualization Toolbox)** — derivados arqueológicos de referencia: `pip install rvt-py`.
- **SAGA GIS** — opcional, para SVF "verdadero".

## Para ML (más adelante)

```bash
pip install torch torchvision
pip install ultralytics                  # YOLOv8/v9
pip install segmentation-models-pytorch  # U-Net, DeepLab
pip install albumentations
```
