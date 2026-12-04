# Experimento mínimo de validación espacial

**Propuesta de diseño**, no protocolo biológico ya validado. Objetivo: medir la
demora entre muerte de una célula tumoral y recuperación de acceso local para una
célula T de tamaño observado. La primera fase debe demostrar que esa demora se
puede observar; no pretende probar eficacia clínica ni validar todo el simulador.

## Sistema y condiciones

Preferencia: agregado gástrico CLDN18.2 positivo con CAR-T anti-CLDN18.2 definido.
Documentar línea/organoide, construcción CAR, donante, lote, matriz, tamaño y
compactación inicial, antígeno medido y número/estado funcional de efectores.
Para comparar con nuestro motor, reconstruir la geometría real; no dar por
realistas sus actuales radios, velocidades o tiempos sintéticos.

Primera comparación observable:

1. Agregado positivo con CAR-T pertinente.
2. Control sin reconocimiento (UTD/mock o diana negativa adecuada), con geometría
   y exposición emparejadas en lo posible. Un knockout puede alterar otras
   propiedades: medirlas, no asumir identidad física perfecta.
3. Control de imagen/viabilidad sin efectores para cuantificar muerte basal,
   movimiento/crecimiento del agregado y perturbación por adquisición.

El piloto debe establecer factibilidad y variabilidad entre agregados. El número
de donantes, lotes y agregados confirmatorios se decidirá con esa variabilidad y
una precisión objetivo declarada. Células/eventos de un mismo agregado no son
réplicas biológicas independientes. Reservar donantes o lotes nuevos para la
validación; no seguir llamando validación a los mismos datos usados para diseñar
el modelo.

## Canales mínimos y metadatos

| Señal/registro | Necesidad |
|---|---|
| CAR-T identificables y contorno celular | Trayectorias 3D, tamaño y contacto; resolver diferencias de población si importan |
| Estructura/bordes de las dianas y material retenido tras morir | Segmentar ocupación y fragmentos; la señal debe seguir siendo interpretable después de la muerte |
| Marcador de muerte independiente de la pérdida de GFP | Acotar inicio del evento y distinguir fotoblanqueo de muerte |
| Registro de antígeno por célula o región | Comparar mapas de reconocimiento; indicar si es estático, relativo o calibrado |
| Tiempo absoluto por volumen/canal y tamaño de voxel x/y/z | Transformar trayectorias y demoras a unidades físicas |

La señal de antígeno puede requerir adquisición aparte/corregistro si añadirla al
vídeo perturba el sistema. Una medida fija no demuestra accesibilidad dinámica.
Debe comprobarse que el marcaje no cambia reconocimiento, muerte o migración.
No presuponer que un color nuclear determina la superficie de volumen excluido.

Cubrir el agregado y su entorno en z, con referencias para corregir deriva y
orientación. Documentar saturación, PSF/resolución efectiva, mezcla espectral y
fototoxicidad. Escoger cadencia y duración después de un piloto: el intervalo
entre stacks debe ser claramente menor que la demora que se quiere resolver,
sin invalidar el ensayo por iluminación. Como **criterio de diseño**, intentar
varios puntos por intervalo relevante; no se afirma que la demora real sea los
2+4 minutos ilustrativos del simulador. Muestreo no uniforme requiere timestamps
reales y estimación de eventos por intervalos.

## Endpoints operacionales

Para cada diana con seguimiento fiable:

- `death_low_min`, `death_high_min`: último volumen negativo y primero positivo
  del criterio de muerte predefinido. Si apoptosis y permeabilización se miden
  por separado, conservar ambos; no intercambiar sus tiempos.
- `retained_material(t)`: máscara/volumen estructural estimado, incluido material
  desprendido relevante, con incertidumbre. No borrar restos por tamaño antes de
  evaluar el endpoint. Mantener una copia de las imágenes originales.
- `opening_geometry_low/high_min`: intervalo donde aparece una conexión local
  persistente para un radio de prueba medido en las CAR-T. Construir espacio
  accesible dilatando máscaras de obstáculos por ese radio y su incertidumbre;
  usar una ruta que atraviese la región de la diana fallecida hacia un destino
  interno fijado antes del análisis. Verificar sensibilidad a umbral y registro.
- `first_observed_passage_min`: primer paso real rastreado por esa región, con
  su trayectoria y condiciones de contacto. Es un endpoint diferente de la
  conectividad geométrica estimada. Deformación, adhesión y fuerzas pueden
  hacer fallar el criterio rígido de esfera.

La demora de interés inicial es `T_open_geometry - T_death_marker`, con límites
de observación, no un tiempo exacto. El paso observado informa acceso funcional,
pero incorpora disponibilidad, dirección y actividad del efector. Ausencia de
paso no demuestra cierre. Si no hay apertura antes de terminar, registrar censura;
si el objeto sale del campo o se pierde, registrar esa causa, no una desaparición
física. Si falta parte del volumen, no declarar conectividad global.

En el agregado: medir profundidad respecto a una superficie inicial registrada,
entradas/salidas, tiempos de residencia y supervivencia de dianas inicialmente
positivas. Mantener ID y posición inicial de las células ya desaparecidas. No
inferir huecos solo de la pérdida de fluorescencia o de objetos eliminados por
el segmentador.

## Separar restricción del modelo y prueba causal

Un piloto observacional puede restringir geometría, contactos y demoras, y puede
falsar una apertura inmediata asumida. Una correlación muerte-paso no demuestra
que la persistencia sea la causa limitante frente a otras barreras.

Para contrastar el beneficio de matar más rápido a distintas aperturas, una fase
confirmatoria podría cruzar dos condiciones de actividad citotóxica con dos de
persistencia/apertura. **No se propone aquí un reactivo ni una manipulación ya
demostrada como selectiva.** El equipo experimental debe establecer su viabilidad
y verificar efectos sobre reconocimiento, movilidad, viabilidad y estructura de
vecinas. Si no puede variarse la apertura independientemente, tratar el contraste
como observacional/modelo-comparativo y restringir el lenguaje causal.

Fijar el horizonte, la cohorte central inicial y los contrastes antes de validar.
Estimar parámetros con un subconjunto y predecir en nuevas geometrías/donantes;
comparar apertura inmediata frente a demorada bajo la misma función de observación.
Declarar una diferencia que importe científicamente y su precisión objetivo antes
de dimensionar la fase confirmatoria. El volumen de cómputo no sustituye eventos
observados ni independencia experimental.

## Entregable que solicitaríamos en una colaboración

Un ROI volumétrico piloto con los canales anteriores, metadatos y anotación manual
de algunos contactos/muertes/cambios estructurales, antes de pedir una campaña de
experimentos. El equipo computacional ofrecería importación reproducible, control
de calidad, cuantificación con censura e incertidumbre y simulaciones emparejadas.
La primera decisión conjunta sería **si puede observarse acceso posmuerte**, no
qué valor ajustar para que una curva global coincida.

Esta es una propuesta lista para revisar con un PI. No se ha enviado ni iniciado
un experimento, ni se ha contactado a autores.
