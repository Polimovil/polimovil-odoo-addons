# POLIMOVIL - Búsqueda de productos por secuencia (Odoo 19)

- product.template: orden `sequence, name, id` (antes `is_favorite desc, name`).
- product.product: orden `sequence, default_code, name, id` (antes `default_code, name, id`).
- Buscador de líneas (cotizaciones, compras, etc.): si lo escrito coincide exacto con una
  Referencia interna (sin distinguir mayúsculas), ese producto va primero; Enter lo toma.
  El resto de los resultados sale por secuencia, así que los juegos ML (>= 1.000.000) quedan al final.

Nota: un producto nuevo nace con secuencia 1 (default de Odoo): asignale su secuencia al crearlo.

## 19.0.1.1.0 — Conteos físicos en Código de barras

- Dependencia nueva: `stock_barcode` (Enterprise). No requiere pip ni requirements.txt.
- Se añade `sequence` a los campos enviados al caché de productos de Código de barras.
- Se extiende solamente `BarcodeQuantModel.groupedLines`: se conserva el agrupamiento nativo y se ordena la lista devuelta por ubicación, secuencia ascendente y SKU natural. Odoo conserva su propio orden de los encabezados de ubicación.
- Las líneas contadas y nuevas ya no se desplazan arriba/abajo por su estado; quedan en su posición por secuencia. Los lotes del mismo producto conservan el orden relativo nativo. Los productos sin secuencia disponible quedan al final de su ubicación.
- No se modifican cantidades, reservas, registros de inventario, secuencias, ni el código de picking. Se mantiene la búsqueda original.

### Instalación / actualización

1. En la rama `test`, integrar el contenido de esta carpeta sobre la carpeta existente del mismo nombre. No borrar archivos adicionales del repositorio (por ejemplo, un icono propio).
2. Confirmar cambios y comprobar compilación de Odoo.sh. El incremento de versión permite actualizar el módulo durante el despliegue; comprobar que figure la versión instalada 19.0.1.1.0. Si es necesario, ejecutar `odoo-update polimovil_product_sequence_search` desde Shell de test.
3. Recargar Código de barras con Ctrl+F5; cerrar y abrir un conteo nuevo para obtener el campo sequence en el caché.
4. Verificar un conteo de Neumática en Fila 7, escaneo, edición manual, conteo a cero, lotes agrupados, reapertura y revisión/validación en test. Verificar también una recolección y el buscador por SKU.
5. Pasar a main solamente tras aprobar las pruebas en test.

### Alcance de pruebas

La lógica JS se prueba localmente con un modelo simulado; la integración real con los assets Enterprise y el comportamiento OWL debe verificarse en Odoo.sh. La agrupación de ubicaciones y el orden de las sublíneas de lotes permanecen nativos.
