# Robustez frente a desprendimiento CAR-T

## Pregunta

Comprobar si la persistencia de restos sigue atenuando el beneficio de aumentar la tasa de ataque cuando una CAR-T puede abandonar un objetivo vivo, en vez de permanecer atacando hasta la muerte.

## Alternativa de contacto

Desprendimiento Poisson independiente de tasa 1/min durante contacto vivo. Compite con muerte, con tasas de ataque 1 o 4/min. Al soltarse, la CAR-T se reorienta isotropicamente y pasa 0.5 min sin atacar, pudiendo moverse y colisionar normalmente. El desprendimiento no teletransporta ni garantiza separacion geometrica. La muerte sigue confirmandose al final del paso; el desprendimiento y el movimiento refractario se integran dentro del paso. La deteccion de llegada permanece discretizada.

Esta es una regla alternativa coherente que combina liberacion, reorientacion y periodo refractario, no una estimacion aislada de la bioquimica del desprendimiento. Los valores son ilustrativos, sin calibrar.

## Verificacion

94 tests GoogleTest y 24 tests Python pasan. Incluyen riesgos competidores frente a probabilidades analiticas, tiempo del primer evento independiente de la particion, flujos aleatorios separados, imposibilidad de reenganche durante recuperacion, presupuestos de tiempo, no perturbacion por instrumentacion y conservacion exacta del modelo anterior con desprendimiento cero.

Se ejecutaron 256 casos nuevos (32 semillas emparejadas, dos retiradas, dos tasas de ataque y dos pasos .025/.0125 min), mas ocho regresiones del comportamiento original. Se añadieron 128 casos a .00625 min despues de que seis controles numericos iniciales no cumplieran los objetivos. El ejecutable no cambio entre ambas campanas.

La validacion inicial rechazaba incorrectamente cada caso sin desprendimientos. Cero eventos es una realizacion valida. Se corrigio para exigir que la alternativa se ejercite en el conjunto de cada condicion, con tests nuevos; se conservaron todos los datos y el manifiesto del intento fallido, y se revalidaron sin repetir las simulaciones.

## Resultado principal

Beneficio de multiplicar la tasa de ataque de 1 a 4/min, medido como celulas adicionales eliminadas a los 30 min.

| Regla de contacto | Retirada inmediata | Retirada lenta | Interaccion inmediata menos lenta |
|---|---:|---:|---:|
| Original, sin desprendimiento; dt .0125 | 14.2188 | 1.7188 | 12.5000 |
| Con desprendimiento; dt .0125 (paso comun) | 27.2500 | 5.9688 | 21.2812 |
| Con desprendimiento; dt .00625 (refinamiento) | 27.1562 | 5.8750 | 21.2812 |

Al paso alternativo mas fino, el IC bootstrap exploratorio 95% de la interaccion es [17.3125, 25.6562] celulas. Los IC del beneficio son [22.5312, 32.2500] para retirada inmediata y [4.8750, 6.9375] para lenta.

El signo del efecto persiste con una segunda regla de contacto y su magnitud cambia. Es robustez cualitativa frente a una alternativa concreta, no invariancia cuantitativa ni universalidad.

## Control temporal

Al refinar .0125 a .00625, el cambio medio de la interaccion es 0, con IC [-0.3438, 0.3750], dentro del objetivo previo de una celula. Ningun control numerico exploratorio queda fuera de los objetivos en el refinamiento final, incluidas las condiciones, las metricas espaciales y los diagnosticos. Esto respalda usar provisionalmente dt=.0125 para esta comparacion de contacto. El valor por defecto sigue siendo .1: especificar el paso en la CLI.

La regla original se verifico a .025/.0125; no se ejecuto una campana comun de ambas reglas a .00625. El contraste entre reglas a paso comun se informa a .0125. No hay prueba de convergencia asintotica ni bandas simultaneas de series completas.

## Limites y siguiente paso

Seguimos en geometria cubica sintetica y rigida, con reconocimiento uniforme y sin agotamiento ni proliferacion. La alternativa tambien modifica la residencia a traves de liberacion y reorientacion. No es una prediccion biologica validada sobre CLDN18.2 ni una certificacion de novedad.

Siguiente control necesario: cambiar la arquitectura inicial con cantidades globales comparables, para determinar si el efecto depende de los caminos de una reticula cubica. Despues, restricciones de parametros y un sistema experimental concreto antes de afirmar especificidad CLDN18.2.

## Reproducibilidad

Campana inicial: results/contact_robustness_001/. Refinamiento: results/contact_robustness_refinement_001/. Incluyen casos, logs, manifiestos con hashes, controles, resumenes y contrastes emparejados. La figura compara ambas reglas en el paso comun .0125.

```sh
python3 python/contact_robustness_study.py results/telemetry_001 results/nuevo_contacto --executable build-release/cartffront --workers 4
python3 python/refine_contact_robustness.py results/nuevo_contacto results/nuevo_refinamiento --executable build-release/cartffront --workers 4
```
