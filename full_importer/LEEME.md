# Polimóvil | Importador Full

**Odoo 19 · v19.0.1.0.0 · Instalación inicial en rama `test`**

## Qué contiene este paquete

- `polimovil_full_importer/`: módulo Odoo completo. Copiar esta carpeta entera al repositorio.
- `requirements.txt`: línea de dependencia que hay que incorporar al archivo de la raíz del repositorio, sin borrar las dependencias existentes.
- `qa/test_reader.py`: pruebas independientes del lector PDF (no requiere Odoo).

No contiene credenciales ni acceso a Mercado Libre. No conecta con la API, no crea productos, no ejecuta confirmaciones, no reserva ni valida traslados. No sustituye el proceso de confirmación y validación de inventario.

## Instalación en Odoo.sh

1. En GitHub, seleccioná la rama `test` (nunca `main` para esta primera prueba). Si usás Git local, comprobá la rama con `git branch --show-current`.
2. Copiá **la carpeta `polimovil_full_importer` completa** junto a tus otros módulos personalizados (por ejemplo, en la raíz del repositorio si allí están los módulos). No subas el ZIP como un único archivo. Conservá los nombres y subcarpetas.
3. En la raíz del repositorio, agregá `pdfplumber==0.11.9` a `requirements.txt`. Si ya existe, incorporá solo la dependencia y conservá todo el contenido anterior. Si ya existe otra versión de pdfplumber, revisá posibles conflictos antes de modificarla.
4. Hacé commit y push **solo a test**. Esperá que Odoo.sh termine el build y verificá que la dependencia se instaló correctamente. En caso de error, revisar el log antes de seguir.
5. Entrá a la base de la rama `test`. Activá modo desarrollador. En Aplicaciones → Actualizar lista de aplicaciones, buscá `Polimóvil - Importador Full` o `polimovil_full_importer`. Quitá el filtro «Aplicaciones» si no aparece (es un módulo técnico, no una aplicación separada).
6. Instalá el módulo. Requiere Inventario (`stock`) y Fabricación (`mrp`, ya utilizado por los kits). Los permisos se basan en el grupo estándar de usuarios de Inventario. No se elevan permisos para crear traslados.
7. Abrí Inventario → Operaciones → Traslados → **Importar envío Full**. En el mismo menú existe **Historial de envíos Full**.

Documentación Odoo.sh: https://www.odoo.com/documentation/19.0/es/administration/odoo_sh/create_module.html

## Uso diario

1. Subí el PDF original de instrucciones de preparación (Inbound-...-preparation-instructions.pdf).
2. Presioná «Analizar PDF». Verificá número de envío, totales y la tabla de SKU, productos encontrados y demanda. Si algún SKU está ausente, duplicado, archivado o no admite movimientos, corregí la referencia en Odoo y presioná «Volver a analizar».
3. Presioná «Crear traslado en borrador». Se abrirá el traslado creado, con el PDF adjunto al chatter y el número de envío Full. No se confirma ni valida automáticamente.
4. Confirmá y validá el traslado cuando corresponda a la operación física, siguiendo tu procedimiento normal, incluyendo los lotes si aplican.

## Configuración fija (decisiones de esta versión)

- Compañía: compañía activa del usuario. Se exige que las ubicaciones sean de esa compañía o compartidas, y que el almacén WRN sea de esa compañía.
- Origen exacto: `WRN/Stock`.
- Destino exacto: `FULL/Existencias`.
- Tipo de operación: el traslado interno estándar del almacén con código `WRN` (`stock.warehouse.int_type_id`). Se resuelve por registros, no por traducciones de nombres ni por IDs numéricos fijos.
- Producto: `product.product.default_code`, coincidencia exacta, variante activa y de tipo almacenable/consumible (tipo técnico `consu`). Los kits mantienen el SKU y las unidades de publicación; su desglose se delega a Odoo al confirmar.
- Demanda: `stock.move.product_uom_qty`, en la unidad de medida del producto.
- Documento origen: `FULL #<número>`.
- Número de envío Full: campo adicional `polimovil_full_number`, buscable, con unicidad SQL por compañía. Se mantiene en el traslado original, no se copia a devoluciones ni entregas parciales.

## Controles

- PDF de texto, 15 MB máximo, 200 páginas, 5000 líneas. No hay OCR.
- Exige tabla reconocible en todas las páginas y cabecera única con número y totales. Conserva el orden original.
- Recompone SKU partidos después de guion, barra o subrayado. Admite el conjunto de caracteres del conversor anterior (letras ASCII, números, guion, punto, subrayado y barra). Formatos diferentes o SKU partidos sin separador requieren revisión; los totales no prueban por sí solos la exactitud de cada código.
- Bloquea cantidad no positiva, código ML repetido, SKU repetido, inconsistencia de totales, ubicación ambigua, producto inexistente/archivado o referencias activas ambiguas.
- Vuelve a leer el PDF y resolver productos al crear el traslado; comprueba la huella de la revisión y que la operación creada siga en borrador, sin cantidades procesadas ni líneas detalladas.
- Detecta envíos creados por este módulo, incluso cancelados, y traslados anteriores con documento origen exacto `FULL #<número>`, `FULL#<número>` o `FULL <número>` en la compañía activa. Los traslados antiguos sin número ni origen normalizado no son identificables automáticamente. Si se borra un traslado, se pierde su registro de unicidad; no borrar traslados ya realizados para volver a importarlos. La restricción SQL protege contra dos creaciones concurrentes desde este módulo; el importador estándar de Excel no participa de esa restricción si no llena el nuevo campo.
- No realiza comprobación de disponibilidad/reserva previa: Odoo la gestiona al confirmar. El módulo no modifica reglas de picking, lotes, listas de materiales, reposición ni flujos de inventario.

## Prueba de aceptación (solo en test)

El PDF original `Inbound-83133402-preparation-instructions.pdf` debe arrojar 32 líneas, 320 unidades, 3 páginas. Si ese traslado ya existe con el origen estándar, es correcto que se bloquee. Usá un PDF nuevo no importado o una copia de prueba de la base que no contenga ese envío. No borres un traslado real validado.

- [ ] Se instala sin errores y aparecen los dos menús.
- [ ] Los SKU y cantidades del PDF coinciden con la vista previa, especialmente KIT-D10K, KIT-R43 y los códigos con 3/8.
- [ ] El botón crea un único traslado en borrador con origen WRN/Stock, destino FULL/Existencias, tipo interno de Warnes y total de demanda correcto.
- [ ] El PDF aparece adjunto al chatter y el número Full es buscable.
- [ ] Al volver a subir ese PDF se bloquea la creación de otro traslado.
- [ ] Un usuario de Inventario puede analizar y crear; un usuario sin ese grupo no puede acceder.
- [ ] Confirmar un traslado de prueba con kits y verificar el desglose, sin validar en producción.
- [ ] Validar un traslado de prueba en la base test y comprobar las existencias de ambos depósitos y el comportamiento de los lotes.
- [ ] Revisar que el resto de módulos personalizados continúe funcionando.

Si todas las pruebas pasan, recién entonces incorporar el módulo a `main` e instalarlo en producción. La prueba local del parser no sustituye estas comprobaciones.

## Verificación técnica independiente

Con Python y pdfplumber instalado, desde el directorio del paquete:

```bash
python qa/test_reader.py
python qa/test_reader.py ruta/al/Inbound-83133402-preparation-instructions.pdf
```

El primer comando prueba casos simulados; el segundo lee el PDF real sin Odoo. En el desarrollo se verificó el PDF original de 3 páginas y sus 32 SKU/320 unidades contra el Excel del conversor ya utilizado. No se dispone de una instancia Odoo ejecutándose en este entorno de desarrollo: la instalación, permisos, vistas y creación ORM requieren validación en `test`.
