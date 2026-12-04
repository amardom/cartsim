# Velocidad de ataque por persistencia de restos: piloto factorial

384 simulaciones: 32 semillas emparejadas x 2 leyes de retirada x 3 tasas de ataque x 2 pasos temporales. Horizonte 30 min, 389 celulas tumorales iniciales y 24 CAR-T. Tasas 0.25, 1 y 4 por minuto de contacto. Retirada inmediata: espera 0, contraccion 0 min. Retirada lenta: espera 2, contraccion 4 min. Pasos: 0.025 y 0.0125 min.

## Resultado principal

Al multiplicar por cuatro la tasa de ataque (1 a 4/min), se eliminan 14.2188 celulas adicionales con retirada inmediata (IC bootstrap exploratorio 95% 11.6250 a 17.0312), frente a 1.7188 con retirada lenta (IC 1.1562 a 2.3438).

La diferencia emparejada entre beneficios es 12.5 celulas (IC 10.2188 a 14.9062). Esta es la interaccion principal especificada antes de ejecutar la campana. Bajo las hipotesis actuales, persistir los restos atenua el beneficio de aumentar la citotoxicidad. El beneficio no desaparece y tres tasas finitas no demuestran una meseta asintotica.

| Tasa de ataque /min | Vivas, retirada inmediata | Vivas, retirada lenta |
|---|---:|---:|
| 0.25 | 360.9688 | 373.2188 |
| 1 | 336.6562 | 368.4062 |
| 4 | 322.4375 | 366.6875 |

Valores medios al paso mas fino. Todos los intervalos son exploratorios y puntuales, sin correccion por comparaciones multiples.

## Un resultado que no debemos ocultar

La penetracion no aumenta monotonamente con la tasa. Con retirada inmediata, la profundidad maxima media a 30 min pasa de 18.3820 a 23.6394 y despues a 22.2589 um. Con retirada lenta pasa de 7.9440 a 8.3549 y 8.3572 um. La interaccion de profundidad maxima para 1 a 4/min tiene IC [-4.7381, 1.9785] um, compatible con ambos signos.

Por tanto el apoyo principal procede del contraste de eliminacion tumoral, no de una mejora monotona de penetracion al acelerar el ataque. La profundidad media tampoco es monotona. Las metricas son instantaneas y miden centros respecto a la esfera inicial; no son una medida de conectividad, flujo hacia el interior ni erradicacion del nucleo. Las CAR-T pueden abandonar el tumor en este dominio abierto. El contacto con un objetivo vivo pausa el movimiento mientras dura el ataque; esa regla tambien puede afectar al tiempo de residencia. No se ha identificado aqui la contribucion separada de esos efectos.

## Verificacion

63 tests GoogleTest y 12 tests Python pasan. Nuevos tests: tiempo de espera inversamente proporcional a la tasa usando el mismo flujo aleatorio; supervivencia analitica de contacto fijo para las tres tasas; validacion CLI y convenciones de signo de beneficios/interacciones. Control negativo integral con tasa cero: ninguna muerte espontanea en 30 min.

Todos los controles numericos exploratorios, incluidos los de las interacciones, cumplen las tolerancias previas al comparar 0.025 con 0.0125. Esto respalda estabilidad practica de medias finales, no convergencia asintotica ni equivalencia de trayectorias completas. La recomendacion provisional dt=0.025 se mantiene para este piloto.

## Alcance y siguiente pregunta

Modelo generico de citotoxicidad por contacto, geometria cubica rigida, parametros ilustrativos, sin especificidad CLDN18.2, proliferacion o agotamiento. El resultado demuestra una posibilidad mecanistica bajo estas reglas. No certifica novedad ni valida una prediccion biologica.

Antes de ampliar a biologia CLDN18.2, conviene separar el bloqueo geometrico de los cambios en residencia: registrar minutos bloqueados por restos, minutos de contacto vivo, entradas/salidas y profundidad acumulada; despues comprobar robustez frente a la regla de contacto y distintas arquitecturas. La hipotesis debe resistir esas alternativas para justificar una afirmacion fuerte sobre acceso.

## Reproducibilidad

Datos, logs, manifiesto con hashes, resumen, beneficios, interacciones, controles temporales y curvas: results/attack_clearance_001/.

Ejecutar desde la raiz del repositorio:

```sh
python3 python/attack_clearance_study.py results/nueva_campana --executable build-release/cartffront --seeds 32 --workers 4
```

Los directorios existentes se rechazan para preservar resultados previos. El manifiesto guarda parametros, hashes del codigo y ejecutable, semillas y estado de finalizacion.
