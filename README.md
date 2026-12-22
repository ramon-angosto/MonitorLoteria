<img src="custom_components/loteria_monitor/brand/icon.png" width="88" alt="Décimo dorado con un trébol">

# Lotería Monitor

> **Integración no oficial.** Proyecto independiente, sin afiliación con SELAE (Loterías y Apuestas del Estado), RTVE ni Europa Press. Los importes son orientativos. Solo la lista oficial de premios acredita el resultado.

Un sensor de Home Assistant por cada número de Navidad o El Niño. Muestra en euros el premio bruto proporcional a lo que has jugado. Si compartes un décimo de 20 € y juegas 5 €, verás la cuarta parte del premio.

## Instalación

1. En [Marketplace de Home Assistant](https://www.home-assistant.io/integrations/marketplace/), elige **Añadir desde enlace** y pega `https://github.com/ramon-angosto/MonitorLoteria`. Si utilizas HACS, añade la misma URL en **Repositorios personalizados** con categoría **Integración**.
2. Instala **Lotería Monitor** y reinicia Home Assistant.
3. En **Ajustes → Dispositivos y servicios → Añadir integración**, busca **Lotería Monitor**. Elige el sorteo e introduce los cinco dígitos, incluidos los ceros iniciales, y el importe jugado.

También puedes copiar la carpeta `custom_components/loteria_monitor` en `/config/custom_components/` y reiniciar. Si actualizas desde la versión 1.0, conserva la entrada existente. Para modificar un importe, vuelve a añadir el número en las opciones de la entrada.

## Cómo interpretar el sensor

| Atributo `draw_status` | Significado |
| --- | --- |
| `pendiente` | Aún no ha llegado el día del sorteo de este año en Madrid. El importe es desconocido. |
| `en_curso` | La lista está incompleta. El importe puede aumentar, incluso si marca 0 €. |
| `completo` | Se han recibido todas las extracciones previstas. |

El atributo `draw_year` identifica el año. Si falla la descarga o los datos corresponden a otra fecha, el sensor queda no disponible. El 1 de enero cambia el año que se consulta.

Puedes añadir los números antes del día del sorteo. Hasta esa fecha el sensor aparece como **Desconocido** con `draw_status: pendiente`. No hace consultas ni genera avisos durante la espera. El día del sorteo, si la fuente todavía publica datos del año anterior, el sensor puede aparecer como **No disponible**. Home Assistant reintenta la carga automáticamente. No hace falta borrar la integración.

El evento `loteria_monitor_prize` se emite al detectar un premio positivo inicial o al pasar de cero a un premio. Incluye `entity_id`, `game`, `number`, `amount_played`, `prize_total`, `prize_per_decimo`, `prize_per_euro` y `source_url`. Si Home Assistant conserva el estado anterior del mismo año, se evita repetir el aviso tras reiniciar. Para avisar de aumentos posteriores, usa un disparador de cambio de estado del sensor.

## Premios mayores de Navidad

Cada entrada de Navidad incluye cinco sensores binarios. El primero, el segundo y el tercero se activan al publicarse su número. Los cuartos se activan al publicarse los dos y los quintos, al publicarse los ocho. Antes del sorteo están apagados. Todos usan la misma descarga que los décimos.

Los atributos `drawn` y `total` indican el progreso de cada categoría. `winning_numbers` conserva los cinco dígitos de cada número. `direct_match` indica si algún número de la entrada coincide exactamente y `monitored_count` indica cuántos se han comprobado.

Para avisar cuando se agote una categoría, crea una automatización de estado de `off` a `on` sobre esos sensores. Usa esta condición de plantilla y elige tu acción de notificación. Si quieres recibir varios avisos en la misma actualización, selecciona el modo en cola.

```jinja
{{ trigger.to_state.attributes.monitored_count > 0
   and trigger.to_state.attributes.direct_match == false }}
```

Que se agote una categoría sin acierto directo es compatible con cobrar otros premios, incluidas aproximaciones, terminaciones y pedreas.

### Consultar los números ganadores

En Home Assistant, abre **Herramientas para desarrolladores → Estados**, busca el sensor binario de la categoría y consulta `winning_numbers`. Es una lista de texto que conserva los ceros iniciales. Está vacía antes de la primera extracción y se actualiza aunque queden cuartos o quintos pendientes.

Para mostrar los ganadores en una tarjeta Markdown, sustituye el identificador de ejemplo por el de tu sensor.

```jinja
{% set sensor = 'binary_sensor.loteria_de_navidad_navidad_quintos_premios_completos' %}
{% if has_value(sensor) %}
  {{ (state_attr(sensor, 'winning_numbers') or []) | join(', ') or 'Pendiente' }}
{% else %}
  Sin datos
{% endif %}
```

## Cuánto se cobra en la Lotería de Navidad

La tabla muestra lo que cobra una persona física por un **décimo de 20 €** en España. El sensor de Home Assistant muestra el bruto. El neto es la cantidad que se recibe al cobrar, una vez descontada la retención. Para calcular la ganancia hay que restar también el importe jugado.

| Premio | Cómo se gana | Bruto | Retención | Neto a cobrar |
|---|---|---:|---:|---:|
| Primero (El Gordo) | Las cinco cifras del primer premio | 400.000 € | 72.000 € | **328.000 €** |
| Segundo | Las cinco cifras del segundo premio | 125.000 € | 17.000 € | **108.000 €** |
| Tercero | Las cinco cifras del tercer premio | 50.000 € | 2.000 € | **48.000 €** |
| Cuarto | Uno de los dos números | 20.000 € | 0 € | **20.000 €** |
| Quinto | Uno de los ocho números | 6.000 € | 0 € | **6.000 €** |
| Aproximación al primero | El número anterior o posterior al primero | 2.000 € | 0 € | **2.000 €** |
| Aproximación al segundo | El número anterior o posterior al segundo | 1.250 € | 0 € | **1.250 €** |
| Aproximación al tercero | El número anterior o posterior al tercero | 960 € | 0 € | **960 €** |
| Pedrea | Uno de los 1.794 números extraídos para la pedrea | 100 € | 0 € | **100 €** |
| Centena | Las tres primeras cifras del primero, segundo, tercero o uno de los dos cuartos | 100 € | 0 € | **100 €** |
| Terminación | Las dos últimas cifras del primero, segundo o tercero | 100 € | 0 € | **100 €** |
| Reintegro | La última cifra del primero | 20 € | 0 € | **20 €** |

Los importes corresponden a cada concepto por separado. El [programa de premios de SELAE para Navidad de 2026](https://www.loteriasyapuestas.es/f/loterias/documentos/Loter%C3%ADa%20Nacional/programas%20de%20premios/PROGRAMAS_PREMIOS_CUARTO_TRIMESTRE_2026_SABADOS.pdf#page=12) expresa las cuantías por billete. Cada billete se divide en diez décimos. El sorteo de El Niño tiene reglas distintas.

### Cuándo se suman los premios

Una coincidencia parcial excluye al número ganador que la origina. Las coincidencias compatibles se acumulan. Si el Gordo fuera el **12345**, estos serían algunos ejemplos ficticios, suponiendo que no hubiera otros premios.

| Décimo | Conceptos | Bruto | Neto a cobrar |
|---|---|---:|---:|
| 67895 | Reintegro por acabar en 5 | 20 € | 20 € |
| 12380 | Centena por empezar por 123 | 100 € | 100 € |
| 67845 | Terminación en 45 y reintegro | 120 € | 120 € |
| 12344 | Aproximación al primero y centena | 2.100 € | 2.100 € |

La pedrea depende de que salga el número completo en una extracción de pedrea. Puede sumarse a una terminación o a un reintegro. Acertar solo la última cifra del segundo o del tercero no da derecho a reintegro.

### Impuestos y participaciones compartidas

Según la [Agencia Tributaria](https://sede.agenciatributaria.gob.es/Sede/todas-noticias/2026/diciembre/11/premios-sorteo-loteria-navidad.html), los primeros **40.000 € de cada décimo** están exentos. Al cobrar se retiene el **20 % del exceso**. Primero se suman los premios compatibles de ese décimo y se calcula la retención. Cada décimo se calcula por separado.

Si el décimo es compartido, tanto el premio como la exención se reparten en proporción a lo jugado. Por ejemplo, quien juega 5 € de un décimo de 20 € tiene el 25 %. Si gana el Gordo, le corresponden **100.000 € brutos**, con 10.000 € exentos y 18.000 € de retención. Recibe **82.000 € netos**. Si ese mismo porcentaje corresponde a un premio de 120 €, recibe 30 € íntegros. Para calcular la participación se excluyen los donativos o recargos que no se juegan.

## Datos y privacidad

Cada entrada consulta cada cinco minutos las listas de Europa Press que usan los buscadores de RTVE de [Navidad](https://www.rtve.es/loterias/loteria-navidad/buscador/) y [El Niño](https://www.rtve.es/loterias/loteria-nino/buscador/). Los cálculos se realizan localmente. Los números y las cantidades jugadas se guardan en Home Assistant y no se envían al proveedor.

Integración independiente y orientativa. Puede haber retrasos, rectificaciones o cambios en los programas de premios. Verifica siempre el resultado en [Loterías y Apuestas del Estado](https://www.loteriasyapuestas.es/) y conserva el décimo.

## Desarrollo

Ejecuta `python -m unittest discover -s tests` para probar el cálculo y la validación sin conectarte a Internet.
