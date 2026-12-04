# Piloto: persistencia de restos y penetracion CAR-T

## Pregunta y alcance

Comparar retirada inmediata (espera 0, contraccion 0 min) frente a lenta (espera 2, contraccion 4 min), manteniendo geometria inicial, motilidad, numero de CAR-T y tasa de ataque constantes. La pregunta central sigue siendo cuando la apertura del tejido limita el beneficio de aumentar la velocidad de ataque. Este piloto comprueba el efecto de la retirada a una sola tasa; todavia no responde la interaccion con velocidad de ataque.

## Resultados calculados

256 casos: 32 semillas emparejadas, dos regimenes, cuatro pasos temporales (0.1, 0.05, 0.025 y 0.0125 min). Horizonte: 30 min. Tumor inicial: 389 celulas; 24 CAR-T.

Con el paso mas fino:

| Medida a 30 min | Retirada inmediata | Retirada lenta |
|---|---:|---:|
| Celulas vivas, media | 336.6562 | 368.4062 |
| Profundidad media de centros CAR-T, um | 2.5929 | 0.7022 |
| Profundidad maxima de centros por caso, promediada, um | 23.6394 | 8.3549 |

Efecto emparejado lenta menos inmediata: +31.75 celulas vivas (IC bootstrap exploratorio 95%: 26.81 a 36.81); -15.28 um de profundidad maxima media (IC: -18.30 a -12.16).

## Control numerico

El paso 0.05 no satisfizo el criterio exploratorio de diferencia media inferior a una celula viva para el regimen inmediato: el IC de la diferencia 0.05 menos 0.025 fue [0.50, 1.25]. Por ello se ejecutaron 64 casos adicionales a 0.0125, sin cambiar el ejecutable.

Al comparar 0.025 frente a 0.0125, todos los IC de diferencias medias quedan dentro de las tolerancias declaradas para cada regimen y para el efecto emparejado. En celulas vivas: diferencia del efecto -0.1875, IC [-0.4688, 0.0938]. En profundidad maxima: diferencia del efecto -0.1749 um, IC [-0.4860, 0.0474].

Recomendacion: usar dt=0.025 min provisionalmente para comparar estos dos regimenes en este escenario. La recomendacion previa de 0.05 solo cubria el escenario lento. El valor por defecto del ejecutable sigue siendo 0.1; especificar --dt 0.025. No se ha demostrado convergencia asintotica ni equivalencia de trayectorias completas.

## Verificacion y reproducibilidad

59 tests GoogleTest pasan y 7 tests Python pasan. Se comprueba que cambiar la ley de retirada no cambia la primera muerte bajo contacto identico, que el volumen muerto bloquea y que la contraccion desplaza la superficie de exclusion. Todas las ejecuciones verifican recuentos, irreversibilidad y metadatos; el brazo inmediato conserva cero volumen muerto. Manifiestos guardan hashes del codigo y ejecutable, semillas, parametros y resultados por caso.

Datos completos: results/clearance_001/ y results/clearance_refinement_001/. Scripts: python/clearance_study.py, python/refine_clearance.py y python/plot_clearance.py.

## Interpretacion y siguiente paso

El efecto es robusto al refinamiento comprobado bajo las hipotesis actuales. No equivale a validacion biologica: geometria cubica sintetica, celulas rigidas, sin reorganizacion del tejido, sin agotamiento ni especificidad CLDN18.2. La profundidad se mide respecto a la esfera inicial, incluyendo cero para CAR-T fuera; no mide conectividad de caminos ni erradicacion del nucleo. El volumen muerto diferente es una consecuencia de la intervencion, no evidencia independiente de eficacia.

Siguiente experimento: diseno factorial retirada por tasa de ataque, con contrastes de interaccion y controles temporales, para comprobar si aumentar la citotoxicidad ofrece beneficios decrecientes especificamente cuando persisten los restos. El modelo puede apoyar o refutar esa hipotesis.
