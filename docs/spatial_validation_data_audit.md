# Datos para contrastar el mecanismo espacial

Pregunta: ¿cuándo limita la demora entre
muerte tumoral y recuperación de espacio transitable el beneficio de matar más
rápido con CAR-T anti-CLDN18.2 en microtumores gástricos?

**Decisión:** mantener esa pregunta; cerrar los ajustes de fluorescencia como
análisis exploratorio. Empezar la preparación de extracción con BEHAV3D y reservar
la calibración específica de apertura de espacio para imágenes estructurales
adecuadas. Ningún candidato revisado está confirmado como conjunto completo de
validación para nuestra pregunta. Esto no demuestra que tal conjunto no exista.

## Qué necesitamos medir

| Observación | Variable operacional | Parámetro o predicción que restringe | Lo que no permite concluir sola |
|---|---|---|---|
| Trayectorias CAR-T y bordes de células tumorales, sincronizados | Distancia entre superficies; episodios y duración acumulada de contacto, min | Frecuencia de encuentros, liberación, exposición antes de muerte | Cercanía nuclear o contacto en proyección 2D no prueba sinapsis ni ataque eficaz |
| Inicio de un marcador de muerte con identidad tumoral | Intervalo entre último negativo y primer positivo, min | Distribución condicional de muerte dada la historia de contacto | El tiempo del marcador no es necesariamente el instante de daño irreversible |
| Contorno/material tumoral retenido después de muerte | Volumen/forma estimados y su incertidumbre frente al tiempo desde el marcador | Ley efectiva de persistencia y contracción; límites sobre hold/shrink | Intensidad GFP o un núcleo muerto no equivalen a volumen excluido |
| Espacio 3D y pasos reales de CAR-T cerca de la célula muerta | Apertura geométrica estimada para un radio medido; primer paso observado | Predicción central: demora de recuperación de acceso | No observar un paso no significa que el canal esté cerrado |
| Posición de CAR-T dentro de un agregado completo | Profundidad respecto a superficie inicial registrada, entradas/salidas y residencia | Penetración y bloqueo, con la misma definición en simulación e imagen | Una película de pares aislados no valida infiltración de un agregado |
| Antígeno y su distribución espacial | Intensidad superficial o clase validada por célula, posición 3D, método y calibración | Mapas positivos/negativos y heterogeneidad | IHQ estática o MFI relativa no mide accesibilidad dinámica ni copias absolutas |

La apertura geométrica y el paso observado se registrarán como endpoints distintos.
El [experimento mínimo](spatial_validation_experiment.md) define sus límites y los
controles. La magnitud que falta no es otra curva de fluorescencia global: es la
historia conjunta de contacto, muerte, estructura local y acceso.

## Candidatos y decisión de uso

### 1. BEHAV3D: primer banco de pruebas de extracción, no calibración gástrica

[Depósito Dryad](https://doi.org/10.5061/dryad.3n5tb2rp6),
[espejo Zenodo verificado](https://zenodo.org/records/8328441): dos ejemplos `.ims`,
uno de CD19 CAR-T/ALL (24,283,034,599 bytes) y otro de TEGs con organoides de mama
(15,124,774,705 bytes). El README distingue células T, señal viva y señal muerta.
La API del espejo declara CC0. Se descargaron únicamente README y metadatos.

El [trabajo asociado](https://doi.org/10.1038/s41587-022-01397-w) enlaza el archivo
de imagen [S-BIAD448](https://www.ebi.ac.uk/biostudies/bioimages/studies/S-BIAD448).
Su metadato público confirma series confocales de organoides/TEGs. **El depósito
crudo no debe etiquetarse como el ejemplo CD19**: la entrada inspeccionada describe
el mapa conductual TEG/organoide. Aún no hemos abierto los volúmenes.

Evaluación nuestra: buen candidato para desarrollar seguimiento 3D y asociación
de señal de muerte con contactos. El ejemplo de organoides aporta geometría
agregada; el de ALL aporta otro contexto CAR-T. Ninguno valida CLDN18.2. El análisis
publicado elimina debris y utiliza señal nuclear/viabilidad: hacen falta imágenes
estructurales y reanálisis para inferir volumen retenido. Comprobar primero un ROI
y los tiempos reales; no asumir que todos los datos comparten la misma cadencia.

**Discrepancias pendientes:** el metadato S-BIAD448 da E:T 1:3, mientras el artículo
describe 1:30 para parte de su ensayo. No transferir esa razón sin documentación
de cada adquisición. Tampoco asignar al ejemplo ALL parámetros del ensayo TEG.

### 2. CAR-T CD19/Nalm6 con light-sheet: contactos y morfología, no agregado

[Descriptor Wang et al. 2026](https://doi.org/10.1038/s41597-026-06829-9),
[ScienceDB](https://doi.org/10.57760/sciencedb.19235). Describe datos volumétricos
de interacciones celulares, canales estructurales y muerte, y segmentaciones.
La adquisición alterna ráfagas rápidas y pausas de unos diez minutos: no se debe
interpretar toda la serie como muestreo continuo de segundos.

La página del depósito se descargó; su JSON-LD declara acceso público, CC BY 4.0
y 21,499,776,368,379 bytes (~21.5 TB decimales). No presenta una lista de archivos
en ese JSON-LD y no verificamos descargas de volúmenes individuales. El artículo
enlaza [código de análisis](https://github.com/feilab-hust/CAR-T-analysis).

Evaluación nuestra: candidato complementario para contacto/muerte y persistencia
morfológica de una diana, sujeto a comprobar un volumen y sus marcas temporales.
Los pares en microcámaras no prueban apertura de rutas en un microtumor compacto.
No descargar todo el depósito; localizar primero un ROI reconstruido pequeño.

### 3. Ronteix et al.: fragmentación y contactos en esferoides, transferencia limitada

[Artículo de 2022](https://doi.org/10.1038/s41467-022-30575-2). El sistema es
CTL OT-I/B16-OVA, no CAR-T/CLDN18.2. Se describen contactos, señal de caspasa y
fragmentación, con datos fuente de figuras y [código de seguimiento](https://github.com/BaroudLab/CTL_tracking_in_droplets).
Los datos adicionales se ofrecen bajo petición. No se confirmó un depósito crudo
completo de volúmenes 3D.

Evaluación nuestra: referencia para distinguir muerte de fragmentación y para
validar análisis de eventos. Detección en plano focal y películas suplementarias
no permiten reconstruir por sí solas poros 3D ni asignar una ley de apertura a GSU.

### 4. Organoides gástricos/CLDN18.2: mayor pertinencia biológica, acceso no demostrado

[Fang et al. 2025](https://doi.org/10.3877/cma.j.issn.1674-0793.2025.02.003)
describe organoides gástricos y evaluación anti-CLDN18.2, incluyendo imágenes.
En la página inspeccionada no se localizó un depósito identificable de stacks
temporales 3D con seguimiento y estructura posmuerte. Eso se registra como
**no verificado**, no como datos inexistentes ni acceso denegado.

Evaluación nuestra: candidato para una futura colaboración específica, no un
dataset ya listo para importar. No se contactó a autores.

### 5. Han et al.: estructura 3D pertinente, datos bajo petición

[Han et al. 2025](https://doi.org/10.7150/thno.118722) estudia esferoides
BT474/HER2 con CAR-T y tomografía OCT, incluyendo imágenes a 0,6,12 h. Su
declaración de datos remite al autor bajo petición, no a un depósito público
crudo confirmado. No se solicitaron archivos.

Evaluación nuestra: referencia complementaria para medir cambios estructurales;
las imágenes agregadas y su separación temporal no bastan para resolver el
intervalo muerte-apertura local de cada célula ni el paso de un CAR-T.

### 6. GSU/Birocchi: conservar el papel correcto

El [ensayo ya auditado](https://doi.org/10.1038/s41467-025-61858-z) aporta curvas
de señal y controles genéticos. No es el conjunto de imágenes 3D estructurales
necesario para medir paso libre tras muerte. Permanece como comparación exploratoria
de observación; sus tasas efectivas no se transfieren al motor espacial.

## Matriz de cobertura

`Potencial` significa compatible con lo descrito, pendiente de inspección de imagen;
no significa variable ya extraída ni validada.

| Candidato | Contacto/muerte | Movimiento en 3D | Estructura posmuerte | Antígeno espacial calibrado | Apertura de ruta |
|---|---|---|---|---|---|
| BEHAV3D organoide/TEG | Potencial | Potencial en agregado | No demostrada con los canales/documentación inspeccionados | No confirmado | No confirmada; debris excluido en análisis publicado |
| BEHAV3D CD19/ALL | Potencial | Potencial; contexto distinto | No demostrada | No confirmado | No confirmada en agregado compacto |
| ScienceDB CD19/Nalm6 | Potencial, con intervalos de muestreo variables | Pares volumétricos, no agregado | Potencial morfológico | No confirmado | No valida rutas de un agregado |
| CTL/B16-OVA | Eventos publicados | Detección focal; volumen completo no confirmado | Fragmentación observada | Contexto OVA | No medida directa de paso libre |
| Gástrico/CLDN18.2 | Ensayo biológico pertinente | Stacks crudos no verificados | No verificada | Expresión descrita; accesibilidad no establecida | No verificada |
| HER2/BT474 OCT | Imágenes estructurales/publicación | No trayectorias completas verificadas | Cambios agregados descritos | Contexto HER2 | No tiempo local de apertura verificado; crudos bajo petición |

## Búsqueda, acceso y próximos pasos

Se buscaron combinaciones de CAR-T, spheroid/organoid, 3D, live/time-lapse imaging,
CLDN18.2, gastric, dataset, Zenodo y BioImage Archive; se siguieron los enlaces de
datos/código de las fuentes primarias. También aparecieron vídeos planos, posters
y otros efectores: no se elevaron a validación espacial por pertinencia aparente.
No es una revisión sistemática exhaustiva ni una prueba de novedad.

Se verificaron las respuestas de Zenodo API, BioStudies API y página ScienceDB.
El manifiesto local conserva URL, fecha, tamaños y SHA256 de lo realmente descargado.
El navegador de investigación no abrió algunas páginas dinámicas, pero la descarga
de metadatos sí funcionó; no confundir limitación de herramienta con acceso privado.
No se descargaron los ~39 GB de ejemplos ni los ~21.5 TB del otro depósito.

Paso práctico priorizado: **inspección de un ROI de BEHAV3D**, con tiempos, z y
canales, para decidir si pueden extraerse contactos y trayectorias con incertidumbre.
Antes de descargar archivos grandes, verificar tamaño y formato, capacidad de
lectura de un subvolumen y disponibilidad de adquisición sin exclusión de restos.
No convertir este banco técnico en una calibración gástrica.

En paralelo, llevar a una conversación con un PI el experimento de imagen propuesto
y su endpoint primario. Esta revisión no envía mensajes ni solicita servidores.
