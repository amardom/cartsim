# Arquitectura irregular: video y control cientifico

## Entregable visual

Video de una sola arquitectura irregular, semilla geometrica 2026 y dinamica 42, elegidas antes de conocer el resultado. 389 celulas tumorales de radio 5 um, envolvente de radio 50 um, 24 CAR-T, 30 min simulados. Ataque 4/min de contacto, desprendimiento 1/min, recuperacion .5 min, espera de restos 2 min y contraccion 4 min. Paso .00625 min, exportacion cada 16 pasos (.1 min).

301 fotogramas, 20.07 s de video H.264, 1400x800. Validados 4800 pasos y todos los fotogramas: identidades, recuentos, muerte irreversible, posiciones tumorales fijas y ausencia de solapamientos CAR-T/tumor salvo redondeo (~4.4e-15 um). Estado final: 358 vivas, 9 muertas presentes, 22 retiradas, seis desprendimientos. Una realizacion ilustra el modelo, no una respuesta clinica.

La vista central muestra el cubo de +/-80 um; informa en cada instante cuantas CAR-T estan fuera del encuadre. Las 24 siguen incluidas en recuentos y curvas. Marcadores esquematicos; las curvas son calculadas. No se alteraron resultados para hacer el video.

## Nueva arquitectura y sus limites

Empaquetamiento inicial FCC, seleccion aleatoria de 389 posiciones y 200 barridos Monte Carlo de movimientos locales de esferas duras. Las propuestas que solapan o salen de la envolvente se rechazan. El generador mantiene exactamente numero, radio, volumen celular agregado y envolvente; fraccion volumetrica global .389. La semilla de geometria tiene un flujo separado de los de dinamica.

Esto rompe la reticula cubica inicial, pero no demuestra equilibrio, ausencia total de orden residual, realismo histologico ni superioridad biologica. Las arquitecturas pueden diferir en perfil radial, poros y desplazamiento del centroide. Se exporta initial_tumor.vtp para auditar cada caso.

## Comparacion cientifica

256 casos nuevos: 32 geometrías distintas, cada una mantenida fija al variar retirada inmediata/lenta, ataque 1/4 por min y pasos .0125/.00625 min. Ocho regresiones cubicas reproducen las referencias anteriores. Se comprueban hashes de geometria, volumen excluido, contencion y emparejamiento. La familia cubica se toma de las campanas previas verificadas.

Beneficio de multiplicar el ataque de 1 a 4/min, como celulas adicionales eliminadas a 30 min, paso comun .00625:

| Arquitectura | Retirada inmediata | Retirada lenta | Diferencia entre beneficios |
|---|---:|---:|---:|
| Cubica | 27.1562 | 5.8750 | 21.2812 |
| Irregular | 27.5312 | 6.9375 | 20.5938 |

Para la arquitectura irregular, IC bootstrap exploratorio 95% de la interaccion [16.5938, 24.8438]. El cambio irregular menos cubica es -0.6875, IC [-3.0938, 1.8125]. No detectamos una diferencia clara entre las interacciones, pero tampoco se ha establecido equivalencia entre arquitecturas.

El resultado cualitativo resiste una segunda familia sintetica: la persistencia de restos atenua el beneficio de aumentar la citotoxicidad. No es prueba de universalidad, de novedad ni de validez especifica para CLDN18.2.

## Precision y tests

102 tests GoogleTest y 25 tests Python pasan. Cubren la nueva geometria, reproducibilidad, escalado, limites, configuracion y los componentes previos.

El control temporal de la interaccion principal cumple el objetivo previo de una celula. Dos controles secundarios no lo cumplen, ambos en retirada inmediata con ataque 4/min: profundidad maxima (IC de diferencia .0125 menos .00625: [-.0974, 2.3448] um frente a objetivo 1 um) e integral profundidad-tiempo (IC [-5.6320, 20.6482] um*min frente a objetivo 10). No se presenta una conclusion cuantitativa fina sobre esas metricas de penetracion. Todos los demas controles exploratorios del piloto cumplen. Los intervalos son puntuales y condicionados al modelo, sin correccion por multiplicidad.

## Reproducibilidad

Datos y manifiestos: results/architecture_001/. Video calculado a partir de results/irregular_video_001/, con validation.json. Scripts: python/architecture_study.py, python/render_demo.py y python/validate_demo.py.

```sh
./build-release/cartffront results/nuevo_video --geometry irregular --geometry-seed 2026 --seed 42 --dt .00625 --duration 30 --attack-rate 4 --detach-rate 1 --refractory .5 --hold 2 --shrink 4 --frame-stride 16
python3 python/render_demo.py results/nuevo_video nuevo_video.mp4 --view-radius 80
python3 python/validate_demo.py results/nuevo_video --video nuevo_video.mp4
```

Permanece pendiente conectar el modelo a una distribucion y accesibilidad de CLDN18.2 respaldadas por datos. La arquitectura irregular no suple esa validacion biologica.
