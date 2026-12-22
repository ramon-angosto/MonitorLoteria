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

### Cómo se reparte la Lotería de Navidad de 2026

Importes brutos por décimo de 20 €, según el [programa oficial de SELAE, página 12](https://www.loteriasyapuestas.es/f/loterias/documentos/Loter%C3%ADa%20Nacional/programas%20de%20premios/PROGRAMAS_PREMIOS_CUARTO_TRIMESTRE_2026_SABADOS.pdf#page=12). El programa publica importes por billete de diez décimos.

| Premio | Qué debe coincidir | Por décimo |
|---|---|---:|
| Primero, segundo o tercero | Las cinco cifras del número correspondiente | 400.000 €, 125.000 € o 50.000 € |
| Cuartos | Uno de los dos números | 20.000 € |
| Quintos | Uno de los ocho números | 6.000 € |
| Aproximación | Número inmediatamente anterior o posterior al primero, segundo o tercero | 2.000 €, 1.250 € o 960 € |
| Pedrea | Uno de los 1.794 números extraídos para la pedrea | 100 € |
| Centena | Las tres primeras cifras del primero, segundo, tercero o cualquiera de los dos cuartos | 100 € |
| Terminación | Las dos últimas cifras del primero, segundo o tercero | 100 € |
| Reintegro | La última cifra del primero | 20 € |

Las coincidencias parciales excluyen al propio número del premio que las origina. Los conceptos compatibles se suman. Por ejemplo, si el Gordo fuera el 12345, el 67845 cobraría 120 € por terminación y reintegro, y el 12344 cobraría 2.100 € por aproximación y centena, antes de otros posibles premios.

En una participación se multiplica el premio por décimo por el importe realmente jugado y se divide entre 20. Si juegas 5 € y el décimo cobra 120 €, te corresponden 30 € brutos. El sorteo de El Niño tiene reglas distintas.

## Datos y privacidad

Cada entrada consulta cada cinco minutos las listas de Europa Press que usan los buscadores de RTVE de [Navidad](https://www.rtve.es/loterias/loteria-navidad/buscador/) y [El Niño](https://www.rtve.es/loterias/loteria-nino/buscador/). Los cálculos se realizan localmente. Los números y las cantidades jugadas se guardan en Home Assistant y no se envían al proveedor.

Integración independiente y orientativa. Puede haber retrasos, rectificaciones o cambios en los programas de premios. Verifica siempre el resultado en [Loterías y Apuestas del Estado](https://www.loteriasyapuestas.es/) y conserva el décimo.

## Desarrollo

Ejecuta `python -m unittest discover -s tests` para probar el cálculo y la validación sin conectarte a Internet.
