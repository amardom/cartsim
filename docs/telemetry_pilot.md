# Diagnosticos pasivos: bloqueo por restos y residencia

## Que se ha hecho

Instrumentacion por CAR-T del tiempo de movimiento, contacto con celulas vivas, bloqueo por obstaculos vivos o muertos e inactividad. Tambien residencia dentro de la esfera inicial, integral de profundidad por tiempo y entradas/salidas. Las cinco categorias temporales son excluyentes y suman la duracion; las medidas espaciales se solapan con ellas y no se suman a ese presupuesto.

77 tests GoogleTest y 16 tests Python pasan. Incluyen trayectorias y flujos aleatorios no perturbados al observar, duracion real de bloqueo tras un choque, distincion vivo/muerto, cruces completos en un paso, convencion en fronteras, integrales analiticas contra cuadratura independiente y presupuestos temporales.

## Campana y control numerico

256 casos: 32 semillas emparejadas, dos regimenes de retirada, tasas 1 y 4/min y pasos 0.025 y 0.0125 min. Horizonte 30 min y 24 CAR-T (720 persona-minutos por caso). Se verifican recuentos vivos/muertos/retirados exactos y metricas originales con tolerancia 1e-8 en todos los instantes contra la campana anterior. Ningun cambio de dinamica detectado. Los presupuestos individuales coinciden con los agregados.

Todos los IC exploratorios de diferencias medias entre pasos quedan dentro de los objetivos declarados para estos diagnosticos: 2 persona-minutos, 10 um*min para profundidad acumulada y 1 cruce. No equivale a convergencia asintotica ni a una banda simultanea para series completas.

## Resultados a paso 0.0125

Valores por CAR-T, promediados sobre 32 semillas; minutos acumulados a lo largo de 30 min.

| Retirada | Tasa /min | Contacto con vivas, min | Bloqueo por restos, min | Residencia, min | Profundidad por tiempo, um*min |
|---|---:|---:|---:|---:|---:|
| Inmediata | 1 | 2.227 | 0 | 5.428 | 54.235 |
| Inmediata | 4 | 0.725 | 0 | 4.898 | 51.511 |
| Lenta | 1 | 0.858 | 2.030 | 3.881 | 15.395 |
| Lenta | 4 | 0.235 | 2.192 | 3.636 | 14.909 |

A tasa 4/min, el exceso de tiempo bloqueado por restos en el grupo lento es 52.615 persona-minutos (IC bootstrap exploratorio 95%: 46.253 a 59.099). La diferencia lenta menos inmediata de residencia es -30.270 persona-minutos (IC -37.492 a -23.228); la de profundidad acumulada es -878.435 um*min (IC -1057.156 a -704.444). Son intervalos puntuales y exploratorios.

## Lo que aprendemos y lo que no

El deterioro de eficacia coincide con bloqueo por restos medido directamente y menor exposicion espacial acumulada. No es solo una diferencia de la foto final. Sin embargo, aumentar la tasa tambien reduce la residencia en el brazo inmediato; los cambios de permanencia siguen importando. Un contacto mas corto a mayor tasa es esperable por la ley de ataque: no debe interpretarse por si solo como menor numero de encuentros o menor eficacia.

Estos diagnosticos no identifican la fraccion causal de la perdida atribuible a bloqueo o residencia. El centro dentro de radio 50 um define residencia; no es la superficie del tumor vivo. Una CAR-T puede contactar con una celula superficial con su centro fuera de esa esfera. Las entradas/salidas cuentan cruces de ese centro. El tiempo bloqueado se atribuye al primer obstaculo del choque; empates usan el orden estable y no duplican el tiempo. Contacto vivo incluye todo el paso de ataque, segun la discretizacion original.

Modelo generico con geometria cubica rigida y parametros ilustrativos. No hay validacion CLDN18.2.

## Siguiente control causal

Conservar el mismo programa de muerte, contraccion y retirada, pero desactivar solo la exclusion mecanica de los restos en un brazo control. Ese contrafactual permitiria separar el volumen muerto registrado de su papel como obstaculo. No es una terapia propuesta ni un estado biologico afirmado: es una ablacion del modelo. Despues, comprobar robustez a reglas de contacto y arquitecturas alternativas.

## Reproducibilidad

Resultados y manifiestos: results/telemetry_001/. CSV poblacional por tiempo y CSV final por CAR-T, logs, hashes y controles incluidos. El manifiesto de referencia tambien esta identificado por hash.

```sh
python3 python/telemetry_study.py results/attack_clearance_001 results/nuevo_diagnostico --executable build-release/cartffront --workers 4
```
