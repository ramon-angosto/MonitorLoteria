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

## Datos y privacidad

Cada entrada consulta cada cinco minutos las listas de Europa Press que usan los buscadores de RTVE de [Navidad](https://www.rtve.es/loterias/loteria-navidad/buscador/) y [El Niño](https://www.rtve.es/loterias/loteria-nino/buscador/). Los cálculos se realizan localmente. Los números y las cantidades jugadas se guardan en Home Assistant y no se envían al proveedor.

Integración independiente y orientativa. Puede haber retrasos, rectificaciones o cambios en los programas de premios. Verifica siempre el resultado en [Loterías y Apuestas del Estado](https://www.loteriasyapuestas.es/) y conserva el décimo.

## Desarrollo

Ejecuta `python -m unittest discover -s tests` para probar el cálculo y la validación sin conectarte a Internet.
