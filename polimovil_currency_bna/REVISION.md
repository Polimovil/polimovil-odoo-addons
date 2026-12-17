# POLIMOVIL - Cotizacion BNA

Autor: POLIMOVIL RUEDAS
Nombre tecnico conservado: polimovil_currency_bna
Version de presentacion: 19.0.1.0.1

## Cambios de esta entrega

- Nombre visible: POLIMOVIL - Cotizacion BNA.
- Autor: POLIMOVIL RUEDAS.
- Icono cuadrado de 256 x 256 en static/description/icon.png.
- Aumento de version para identificar esta entrega.
- Se conserva el nombre tecnico y todo el codigo funcional recibido. No se corrigen automaticamente los hallazgos de la revision.

## Evaluacion del modulo recibido

La base es pequena y ordenada. Separa la lectura HTML de la integracion Odoo, selecciona expresamente la tabla de billetes, toma el precio de venta, convierte la cotizacion del real por 100 unidades y establece un timeout. Agrega BNA como servicio sin reemplazar la implementacion de ARCA.

### Hallazgo 1: la fecha de origen no se conserva

Archivo: models/res_company.py, metodo _parse_bna_data.
La pagina devuelve fecha, pero el resultado usa (1.0 / venta, hoy), tambien para ARS. Puede aceptar una publicacion de hasta cinco dias de antiguedad y guardarla como cotizacion de hoy. Esto puede ser una politica de arrastre deliberada; no significa que la cotizacion haya sido publicada hoy y esa distincion no queda disponible en pantalla.

Reproduccion con el metodo original y entorno simulado: pagina del 2026-12-17, fecha de consulta 2026-12-18, valor USD 1645; el metodo devolvio fecha 2026-12-18. Ademas admite una fecha de origen de manana y tambien la guarda como hoy.

Recomendacion: acordar la politica de fecha. Conservar la fecha de publicacion, o registrar fecha de publicacion y fecha de aplicacion por separado si se decide arrastrar el ultimo valor a cada dia. Rechazar fechas futuras.

### Hallazgo 2: el control del 25% puede bloquear la primera carga

El metodo compara BNA con la ultima tasa existente, sin identificar si provenia de BNA o de otro servicio. Si se cambia desde una tasa anterior incorrecta, la nueva puede quedar bloqueada pese a ser la publicada por el banco.

Reproduccion con el metodo original y entorno simulado: tasa previa 1000, BNA 1645, umbral por defecto 25%; devolvio False y no actualizo USD.

Recomendacion: manejar explicitamente la primera sincronizacion desde BNA y mostrar el motivo del rechazo al operador. Mantener una proteccion para las actualizaciones posteriores.

### Hallazgo 3: los fallos se comunican solamente en los logs

Los errores de descarga, parseo, antiguedad y variacion se registran por logging y suelen devolver False. El modulo no agrega una pantalla de estado, campo de ultima sincronizacion correcta ni aviso propio para el usuario. La experiencia exacta al actualizar depende del modulo currency_rate_live instalado.

Recomendacion: mostrar ultima consulta correcta, fecha del banco y ultimo error.

## Validacion realizada

- Las tres pruebas originales del parser pasaron.
- Descarga directa de https://www.bna.com.ar/Personas: HTTP 200.
- El parser original leyo la pagina descargada: fecha 2026-12-17; USD compra 1595, venta 1645; EUR compra 1700, venta 1810; BRL compra 265, venta 295 por unidad.
- Reproduccion aislada de la funcion original para los escenarios de fecha y umbral indicados. Esto no es una prueba de integracion Odoo.
- Revision sintactica de los archivos Python y XML y verificacion del icono y del ZIP.
- No hay un servidor Odoo en este entorno. No se probo instalar, actualizar ni desinstalar el modulo ni ejecutar el cron en una base real.
- La compatibilidad con currency_rate_live y l10n_ar_currency_update debe comprobarse contra las versiones instaladas en la rama test. Sus fuentes no forman parte del ZIP recibido.

## Uso de esta entrega

Actualizar el mismo modulo tecnico en la rama test. No crear otro nombre de carpeta para reemplazar una instalacion existente. Verificar la instalacion y los puntos funcionales anteriores antes de usarlo en produccion.

El complemento no crea una aplicacion o menu independiente: conserva application=False. El icono identifica su ficha en Aplicaciones.
