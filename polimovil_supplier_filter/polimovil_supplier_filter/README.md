# POLIMOVIL - Filtro de proveedores (Odoo 19)

## Alcance

- Solicitudes de cotización y órdenes de compra.
- Facturas, notas de crédito y recibos de proveedor.
- Pagos manuales a proveedores.
- Tarifas y fichas de proveedores de productos.
- Otros selectores de contactos que declaran el modo nativo de búsqueda de proveedor (`res_partner_search_mode = supplier`).

El criterio es `supplier_rank > 0`; los contactos que son simultáneamente
clientes y proveedores siguen disponibles. No se cambia el filtro de los
clientes ni se crean nuevas reglas de seguridad. Se preservan los dominios
recibidos, los controles por compañía y los documentos existentes. No se
establece una restricción de importación/API ni se modifica el rango de
ningún contacto existente.

No se restringe el contacto genérico de los traslados de Inventario: también
puede ser un cliente en una devolución. No se cambian filtros de informes,
contabilidad general ni conciliación. Si una vista personalizada no indica
modo proveedor ni utiliza uno de los modelos cubiertos, requiere revisión.

## Instalación

1. Copiar la carpeta `polimovil_supplier_filter` al directorio de módulos
   propios del repositorio (al mismo nivel que los demás addons).
2. Subir el cambio a la rama test de Odoo.sh y esperar el build.
3. Entrar en TEST, activar el modo desarrollador, Aplicaciones > Actualizar
   lista de aplicaciones. Quitar el filtro predeterminado de aplicaciones
   si fuera necesario. Buscar POLIMOVIL - Filtro de proveedores e instalar.
4. Hacer las comprobaciones indicadas abajo antes de promover a producción.

## Verificación manual en TEST

Elegir un proveedor conocido, un cliente que no sea proveedor, y si existe,
un contacto con ambos roles. En cada pantalla escribir parte del nombre
y probar también Buscar más.

- Compras > Solicitudes de cotización > Nuevo.
- Contabilidad > Proveedores > Facturas > Nuevo.
- Contabilidad > Proveedores > Notas de crédito > Nuevo.
- Contabilidad > Proveedores > Pagos > Nuevo.
- Compras > Productos > Tarifas de proveedores > Nuevo.
- Ficha de producto > Compra > añadir proveedor.
- Como control, crear una cotización de venta, factura de cliente y pago
  de cliente: deben mantener su comportamiento previo.
- Comprobar que el filtro por compañía y los documentos existentes siguen
  funcionando y que las variantes personalizadas de pagos funcionen.

Para incorporar un proveedor que todavía no está registrado, crearlo desde
el menú Proveedores de Odoo o regularizar su clasificación por el proceso
habitual. El módulo no cambia las clasificaciones.

Se incluyen pruebas de integración para ejecutar en Odoo. La sintaxis del
paquete fue validada fuera de Odoo; instalación y pruebas de integración
pendientes de ejecutar en TEST. No contiene registros del relevamiento.
