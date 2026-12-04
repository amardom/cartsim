# Comprobación independiente de la campaña central

Se revisaron tanto las cifras comunicadas como su
alcance. El recálculo utiliza un script independiente que **no importa las
funciones de análisis de la campaña**. No se relanzó el simulador.

## Resultados comprobados

- Hay 480 casos únicos: cinco leyes de retirada, dos tasas, 16 bloques y tres
  pasos temporales. Los 160 casos reutilizados en el refinamiento no se cuentan
  como nuevas simulaciones.
- Se verificaron 2.880 hashes de archivos esenciales contra sus checkpoints.
  Coinciden el binario y las fuentes de simulación con la procedencia guardada.
- Se releyeron los estados finales, incluidos los retirados, y mapas de las 389
  dianas por caso. Se comprobaron IDs, reconocimiento uniforme, recuentos,
  configuración, horizonte, presupuesto final de 720 CAR-T-min y emparejamiento
  de geometría/mapa dentro de cada bloque. No es una nueva revisión de todas las
  filas temporales: estas ya fueron validadas durante la ejecución.
- A partir de esos estados se recalcularon los beneficios, sus pérdidas frente
  a retirada inmediata, todos los intervalos bootstrap publicados del par más
  fino y los veinte controles numéricos. Coinciden con los CSV guardados.

| Magnitud | Valor confirmado |
|---|---:|
| Beneficio medio de ataque 1 a 4/min, retirada inmediata | 26.9375 muertes adicionales |
| Mismo beneficio con retirada completa prescrita en 6 min | 6.9375 muertes adicionales |
| Diferencia de beneficios | 20.0000 células |
| Pérdida relativa del beneficio adicional, cociente de medias | 74.2459% |
| Controles numéricos dentro del objetivo | 19/20 |

El fallo restante corresponde a retirada completa prescrita de 1.5 min y ataque
4/min: diferencia de recuentos .00625 menos .003125 de -.4375, intervalo
[-1.125,0], fuera del criterio estricto +/-1. Todos los controles de beneficio y
atenuación cumplen, pero no es correcto afirmar que todos los brazos tienen
precisión certificada o que se ha demostrado convergencia general.

**El 74.2459% es pérdida del beneficio incremental de acelerar el ataque.** No es
una reducción del 74% en las muertes totales, en la eficacia clínica o en la
probabilidad de curación. Los intervalos describen variación de Monte Carlo
condicional al modelo, no incertidumbre biológica de sus parámetros.

## Contraste del alcance físico

La literatura revisada aporta observaciones estructurales relacionadas, pero no
calibra la ley de este modelo para GSU/CLDN18.2:

- [Han et al.](https://doi.org/10.7150/thno.118722) muestra estructura volumétrica
  de esferoides HER2/BT474 con observaciones a 0,6,12 h. Es otro sistema y no una
  medición del intervalo local entre muerte y recuperación de paso de una CAR-T.
- [Ronteix et al.](https://doi.org/10.1038/s41467-022-30575-2) distingue señal de
  apoptosis y fragmentación en CTL/B16-OVA. Tampoco demuestra que una ley de
  retención de 2 min y contracción de volumen de 4 min represente GSU.

No debe equipararse tiempo desde contacto hasta caspasa/fragmentación con tiempo
desde muerte hasta apertura. Que otro ensayo tenga observaciones a horas no
refuta por sí solo una demora local de minutos; tampoco la confirma.

Siguen sin calibrarse las tasas de ataque por contacto, velocidad/persistencia
de movimiento, ley de volumen, radios efectivos y geometría para el sistema
gástrico elegido. Todas las dianas son reconocibles y las esferas son rígidas.
El eje de 6 min es un parámetro prescrito de retirada completa, no un dato medido
de apertura de canal. La revisión dirigida de fuentes no prueba ausencia de
datos adecuados en toda la literatura.

Conclusión verificada: **la cifra computacional es correcta dentro de esas
hipótesis; su transferencia cuantitativa a tumores reales no está demostrada**.
La auditoría tampoco acredita por sí sola calidad mundial, ausencia de bugs o
validación externa del software.

Evidencia detallada: `results/central_clearance_refined_20261028/independent_audit.json`
(ignorando Git). Script de auditoría conservado en el espacio de trabajo del
usuario, `cldn18_data/audit_central_frontier.py`.
