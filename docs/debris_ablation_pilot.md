# Control de exclusion mecanica de restos

## Intervencion

Nueva opcion experimental --pass-through-debris. Conserva los estados de muerte, la espera de 2 min y la contraccion durante 4 min, el volumen registrado y la exportacion. Solo retira las celulas muertas de la lista de obstaculos para el movimiento CAR-T. Las vivas mantienen exclusion y reglas de ataque. Por defecto el modelo sigue usando restos bloqueantes.

Este contrafactual audita el software; no representa una terapia ni afirma que un tejido real pueda comportarse asi. Los tiempos de muerte se recalculan a partir de encuentros: conservamos las reglas de retirada, no una lista impuesta de muertes del brazo bloqueante.

## Prediccion previa y resultado

La unica influencia de los restos sobre las CAR-T en el modelo actual es su exclusion mecanica. Se predijo antes de ejecutar que hacerlos atravesables recuperaria la misma dinamica viva y de movimiento que retirarlos inmediatamente. Esa identidad se cumple en los 128 casos: 32 semillas emparejadas, tasas 1 y 4/min, y pasos 0.025 y 0.0125 min.

Se compararon todos los instantes de salida y las metricas individuales de cada CAR-T contra la referencia inmediata, con tolerancia 1e-8. El volumen muerto sigue siendo positivo. Ocho ejecuciones adicionales del comportamiento por defecto reproducen las curvas previas.

## Medias a 30 min, paso 0.0125 min

| Regimen | Tasa /min | Celulas vivas | Volumen muerto retenido, um3 | Bloqueo por restos, persona-min |
|---|---:|---:|---:|---:|
| Retirada inmediata | 1 | 336.6562 | 0 | 0 |
| Retirada lenta, bloqueante | 1 | 368.4062 | 1354.5562 | 48.7100 |
| Retirada lenta, atravesable | 1 | 336.6562 | 3943.7112 | 0 |
| Retirada inmediata | 4 | 322.4375 | 0 | 0 |
| Retirada lenta, bloqueante | 4 | 366.6875 | 1378.3840 | 52.6151 |
| Retirada lenta, atravesable | 4 | 322.4375 | 4470.8381 | 0 |

El brazo atravesable tiene mas volumen muerto retenido que el lento bloqueante porque mata mas celulas; la ley de retirada es la misma. No se debe interpretar volumen muerto agregado como una medida suficiente de obstruccion o eficacia.

## Verificacion

84 tests GoogleTest y 19 tests Python pasan. Los nuevos tests verifican que la ablacion no cambia la ley de volumen ni la primera muerte en contacto identico, permite atravesar solo restos, mantiene obstaculos vivos y conserva el comportamiento original por defecto. Tambien comprueban la identidad entre retirada inmediata y lenta atravesable.

128 ejecuciones de ablacion y ocho controles de regresion completados. Se reutilizan las 256 referencias instrumentadas sin modificarlas. Ningun control numerico exploratorio del efecto entre 0.025 y 0.0125 queda fuera de los objetivos previos.

## Interpretacion

La dependencia geometrica implementada esta aislada y verificada. La recuperacion completa era una consecuencia estructural esperada; no es evidencia biologica independiente, una novedad certificada ni una fraccion de mediacion medida en tumores. Los cambios de residencia pueden ser consecuencias de la intervencion mecanica: este control no los mantiene fijos ni descompone una mediacion aditiva.

Para una afirmacion cientifica fuerte queda comprobar que el efecto no depende de la regla de contacto ni de una arquitectura cubica concreta, y contrastar una prediccion con datos relevantes. El modelo aun no contiene reconocimiento especifico ni calibracion CLDN18.2.

## Reproducibilidad

Resultados, logs, metadatos, manifiestos, hashes, resumentes y controles: results/debris_ablation_001/.

```sh
python3 python/debris_ablation_study.py results/telemetry_001 results/nueva_ablacion --executable build-release/cartffront --workers 4
```
