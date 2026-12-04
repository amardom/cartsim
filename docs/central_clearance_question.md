# Pregunta central: persistencia física frente a velocidad de ataque

Este incremento vuelve a la pregunta espacial, sin ajustar más curvas de señal:

> ¿En qué condiciones del modelo la persistencia del volumen tumoral muerto
> reduce el beneficio de aumentar la velocidad de muerte por contacto CAR-T?

## Diseño fijado antes de ejecutar

El endpoint primario es el número de células tumorales muertas antes de 30 min,
incluidas las ya retiradas. Para cada ley de eliminación se mide el beneficio
finito `G(s)=K(rate=4,s)-K(rate=1,s)` y su pérdida frente a la referencia inmediata
`I(s)=G(0)-G(s)`. Un I positivo indica atenuación de ese beneficio en el modelo.
No se presupone el signo en el análisis ni se ajusta una curva para forzarlo.

Factores:

- Persistencia: `hold=2*s min`, contracción lineal de volumen durante `4*s min`,
  con s=0,.25,.5,1,2. Los tiempos prescritos hasta retirada completa son
  0,1.5,3,6,12 min. Se cambia la escala temporal conjunta, no se identifica por
  separado el efecto de hold y el de shrink.
- Ataque: 1 y 4 min^-1 **durante contacto atacable**. No es una tasa de muerte
  global por célula ni la k por hora de los ajustes GSU.
- Integración: dt=.0125 y .00625 min para todos los brazos y realizaciones.
- Horizonte: 30 min, fijo para todos los casos; los resultados son de tiempo finito.
- Dieciséis bloques independientes de geometría/dinámica, semillas 1000–1015.
  La geometría irregular usa `100000 + seed`. Dentro del bloque, se conserva
  exactamente la geometría y el mapa de reconocimiento entre todos los factores.
- Todas las 389 células tienen reconocimiento q=1. Las barreras de células
  negativas no se varían aquí: aislar la persistencia de material muerto es la
  decisión principal de diseño, no una afirmación sobre heterogeneidad gástrica.
- Se mantienen radios, velocidad, persistencia de movimiento, 24 efectores,
  liberación 1/min y refractario .5 min de la demostración establecida.

Diseño inicial: 320 casos con cuatro procesos de simulación independientes. El tamaño del
muestreo y la rejilla se fijan antes del resultado; no se amplía n para alcanzar
significación. No es la campaña de doce horas ni una predicción clínica.

## Qué significa «apertura» en esta figura

El eje horizontal muestra **tiempo prescrito hasta retirada completa de una
célula muerta**, no un tiempo de apertura de poros observado. La contracción puede
permitir paso antes de la retirada; retirar una célula no garantiza una conexión
global. Nuestra ley sigue siendo una hipótesis geométrica de esferas rígidas.

La figura central relaciona la escala de esa ley con G e I. Puede demostrar un
régimen de beneficio reducido en la rejilla estudiada; dos tasas no establecen
una meseta asintótica, una eficacia exactamente nula ni un umbral biológico.
La fracción de beneficio perdido se exporta como cociente de medias, descriptivo
y sin intervalo de confianza; es indefinida si G(0) no es positivo.

## Incertidumbre y controles numéricos

Los intervalos puntuales exploratorios al 95% usan 4000 remuestreos de bloques
emparejados. No se remuestrean células ni pasos temporales como si fueran réplicas.
La geometría y dinámica varían conjuntamente por bloque; no se descomponen sus
contribuciones a la varianza. Los intervalos no incluyen incertidumbre biológica
de los parámetros sintéticos ni corrección por comparaciones múltiples.

Antes de ejecutar se fija un objetivo numérico: el intervalo completo de la
diferencia emparejada coarse-fine debe estar dentro de +/-1 célula para cada brazo,
cada beneficio G y cada pérdida I. Se comprueban 20 contrastes. Un control fallido
se marca en el informe y en la figura; completar casos no equivale a superar este
objetivo ni a probar convergencia asintótica.

Se comprueban conservación de células, irreversibilidad, presupuesto de tiempo
CAR-T, configuración efectiva, estados finales incluidos los retirados, controles
de retirada inmediata e identidad de geometría/reconocimiento dentro del bloque.
La supervivencia positiva central inicial y tiempos bloqueados se exportan como
diagnósticos, sin nuevas afirmaciones cuantitativas sobre penetración.

## Código, trazabilidad y reproducción

```sh
cmake --build build-release -j 2
python3 python/clearance_frontier_study.py results/new_central_question --executable build-release/cartffront --workers 4 --seeds 16
python3 python/clearance_frontier_study.py results/new_central_question --executable build-release/cartffront --workers 4 --seeds 16 --resume
```

`python/clearance_frontier_study.py` conserva checkpoints por caso validado,
checksums de seis archivos esenciales, intentos incompletos y hashes de código y
ejecutable. La reanudación rechaza cambios de diseño/código/binario y verifica
contenido y reglas científicas antes de reutilizar un caso. Un lock excluye otro
coordinador. Es un lanzador de diseño finito; no añade un límite temporal al
coordinador presupuesto de la campaña anterior ni despacho Slurm multinodo.

Outputs: `cases.csv`, `paired_effects.csv`, `contrasts.csv`,
`numerical_controls.csv`, `central_question.png`, `report.md` y `manifest.json`.
Cuatro tests Python nuevos cubren el signo del contraste, denominadores indefinidos,
rechazo de campañas incompletas/no emparejadas y fallos numéricos por brazo que
podrían ocultarse por cancelación en una interacción. No cambia el motor C++.

## Alcance de la respuesta

La respuesta es condicional a geometría, ley de volumen, movimiento, contacto,
reconocimiento y horizonte elegidos. La simulación no incorpora deformación,
reordenamiento tumoral, proliferación, agotamiento ni un experimento gástrico
reconstruido. Ningún parámetro del ajuste de fluorescencia GSU se utiliza aquí.

El resultado central y sus límites se guardarán en el informe de esta campaña.
El puente a tumores reales sigue siendo medir estructura y acceso posmuerte, como
define el [experimento propuesto](spatial_validation_experiment.md); ese requisito
no impide responder primero a la pregunta mecanística dentro del modelo.

## Refinamiento adicional motivado por el control numérico

La primera ejecución completó los 320 casos, pero 6/20 intervalos numéricos no
quedaron dentro de +/-1 célula. Se conserva ese resultado sin relajar el objetivo.
Se decidió una única reducción adicional a dt=.003125 min: 160 nuevos casos,
con las mismas leyes, tasas y 16 bloques. Los 160 casos de dt=.00625 se revalidan
mediante checkpoints/checksums y reglas científicas para utilizarlos de referencia.
No se añaden semillas en respuesta al resultado ni se cambian parámetros físicos.

`python/clearance_frontier_refinement.py` registra los hashes del manifiesto de
referencia, código de análisis y ejecutable. Verifica identidad del binario y de
las fuentes de simulación; el análisis permite ahora indicar explícitamente el
par de pasos. Esto es un nuevo refinamiento con procedencia declarada, no una
reanudación que pretenda ignorar cambios de fuente. La referencia no se modifica.

```sh
python3 python/clearance_frontier_refinement.py results/central_clearance_frontier_20261028 results/new_central_refinement --executable build-release/cartffront --workers 4
```

El resultado de esta comparación .00625/.003125 determina si se satisface el
objetivo declarado en este incremento. Cualquier fallo restante se informará sin
relajar tolerancias ni afirmar una precisión no alcanzada. Un test adicional
verifica el par configurable y rechaza pasos no ordenados/finitos. La suite actual
contiene 71 tests Python; los 130 GoogleTest del motor también pasan.

## Respuesta obtenida dentro del modelo

Con dt=.003125 min, el beneficio medio de pasar de 1 a 4/min durante contacto es:

| Tiempo prescrito hasta retirada completa | Muertes adicionales medias | Intervalo puntual emparejado 95% |
|---|---:|---:|
| 0 min | 26.938 | [20.312, 33.688] |
| 1.5 min | 18.000 | [13.875, 22.688] |
| 3 min | 10.688 | [8.000, 13.625] |
| 6 min | 6.938 | [5.438, 8.625] |
| 12 min | 5.312 | [3.938, 6.812] |

En la ley de 6 min se pierden 20 muertes adicionales de beneficio frente a la
referencia inmediata, con intervalo [14.750,25.375]. La pérdida de beneficio
descriptiva es aproximadamente 74% como cociente de medias; no se le asigna un
intervalo biológico ni se afirma una eficacia clínica equivalente. En 12 min
la pérdida es 21.625 células [15.812,27.562]. El beneficio sigue siendo positivo:
el resultado demuestra atenuación en esta rejilla, no que matar más rápido deje
de servir exactamente ni que exista una meseta universal.

Los controles de **todos los beneficios y todas sus atenuaciones** cumplen el
objetivo temporal. En conjunto cumplen 19/20 controles; queda fuera el número
absoluto de muertes del brazo s=.25, ataque 4/min: diferencia .00625 menos .003125
de -.4375 células, con intervalo [-1.125,0], frente al objetivo estricto +/-1.
Se mantiene como limitación; no se declara convergencia global de todos los
brazos. El círculo rojo de la figura marca esa condición, aunque el contraste
primario asociado sí cumple. No se ha cambiado la tolerancia ni aumentado n.

La campaña suma **480 simulaciones nuevas** en total (320 iniciales y 160 más
finas), en 16 bloques y cuatro procesos. Los 160 casos revalidados se reutilizan,
no se contabilizan como simulaciones nuevas. La figura presenta los dos pasos
más finos y sus intervalos; una corrección de leyenda se registra por separado
en el manifiesto de postproceso sin alterar los resultados numéricos.

Se conservan [los resultados iniciales](central_clearance_initial_results.md) y
[los resultados refinados](central_clearance_results.md). La respuesta es concreta
y condicional: en este modelo y horizonte, mayor persistencia del volumen muerto
reduce marcadamente el rendimiento adicional de acelerar el ataque. La medición
experimental del acceso posmuerte sigue siendo necesaria para trasladarla a
microtumores gástricos reales. No se ha seguido ajustando fluorescencia.

## Subsequent closure of the remaining numerical exception

The historical 19/20 outcome above motivated a separately documented full-design halving to dt=.0015625 min with the same 16 blocks. All 20 comparisons with dt=.003125 now meet the original strict +/-1-cell interval target. The original failing arm is -0.0625 [-0.1875,0] cells. No tolerance or cohort size changed. See [fixed-stage design and interpretation](central_clearance_closure.md) and [complete results](central_clearance_closure_results.md). Earlier reports remain preserved.
