# Contrato mínimo de datos de imagen y anotación

Especificación propuesta para importadores futuros. No describe tablas ya
extraídas ni añade un lector de imágenes al simulador.

| Tabla | Campos mínimos | Unidad/regla |
|---|---|---|
| `acquisition` | dataset_id, donor_id, batch_id, aggregate_id, acquisition_id, construct, target_system, matrix, voxel_x/y/z_um, channels, registration, full_volume_coverage | Conservar fuente de cada metadato; desconocido explícito |
| `frames` | acquisition_id, frame_id, channel, timestamp_min, z_low/high_um, missing, reason | Tiempo real, no frame_id multiplicado por una cadencia supuesta |
| `objects` | acquisition_id, frame_id, object_id, lineage_id, type, x/y/z_um, volume_um3, segmentation_path, antigen_measurement_id, confidence | Mantener ID y trazabilidad de fragmentación/fusión; no crear muerte por pérdida de track |
| `contacts` | acquisition_id, effector_id, target_id, start_low/high_min, end_low/high_min, surface_distance_um, uncertainty_um, annotation_method | Proximidad geométrica diferenciada de sinapsis validada |
| `death_events` | acquisition_id, target_id, marker, onset_low/high_min, confidence, censored, censor_reason | Inicio del marcador, no instante molecular supuesto |
| `opening_events` | acquisition_id, target_id, roi_definition, probe_radius_um, criterion, onset_low/high_min, first_passage_track_id, censored, censor_reason | Criterio geométrico y paso real como registros distintos |
| `antigen` | measurement_id, object_or_region_id, assay, time_min, intensity, units, calibration, registration, isoform_specificity | Intensidad relativa no se convierte automáticamente a densidad accesible |

Cada archivo importado conserva URL/acceso, versión, tamaño y checksum; cada
resultado deriva de parámetros/versiones de segmentación, tracking y anotación.
Los timestamps y coordenadas requieren convenciones documentadas. Las máscaras
no deben compartir etiquetas entre canales sin indicar su significado.

Antes de ajustar parámetros: validar orden temporal, IDs, unidades, campo visible,
estado de censura, integridad del fichero y transformaciones espaciales. Anotar
un subconjunto a ciegas respecto a la predicción del simulador para estimar errores
de contacto, muerte y apertura. No tratar frames, células del mismo agregado o
recortes de un mismo vídeo como nuevos donantes.
