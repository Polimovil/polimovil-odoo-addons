PRIORIDAD POR LOTE Y UBICACIÓN — ODOO 19 / ODOO.SH (v4)

ACTUALIZACIÓN DEL MÓDULO EXISTENTE, NO INSTALAR COMO MÓDULO DIFERENTE.

1. En GitHub: rama tst, carpeta user/addons/stock_location_removal_priority.
   Reemplazar los archivos de la v3 por los de la v4 y AGREGAR los nuevos
   models/stock_lot.py, views/stock_lot_views.xml y tests/.
   No subir el ZIP como archivo del repositorio.
2. Esperar el build de Odoo.sh de la rama tst.
3. Entrar a la base de pruebas y hacer UPGRADE/ACTUALIZAR del módulo instalado
   'Prioridad de extracción por ubicación y lote'. No alcanza con reiniciar.
4. Inventario > Productos > Lotes/Números de serie: abrir cada lote y ajustar
   'Prioridad de extracción del lote' (1..10; por defecto 5).
5. Mantener WRN/Stock con estrategia 'Prioridad por ubicación'. No hace falta
   aplicar la estrategia a las estanterías ni a Entrada/Calidad/Salida.
6. Confirmar una orden de venta NUEVA para revisar las reservas.

LÓGICA CUANDO ESTA ESTRATEGIA ESTÁ ACTIVA:
  - Quants con lote registrado primero, igual que la preferencia estándar.
  - Entre lotes, menor prioridad de lote primero (1 antes que 5 y que 10).
  - Para el mismo nivel de lote, menor prioridad de ubicación primero.
  - FIFO por fecha de entrada y luego ID para desempatar.
  - Si el movimiento está restringido a un lote, se respeta esa restricción.
  - En operaciones estrictas (ubicación/lote exactos), se conserva el orden
    de Odoo para no alterar ajustes internos de stock.

EJEMPLO BG-5076-8:
  CyG Inter prioridad 1 (4 en Estante 1 P5, 12 en Estante 3 P10).
  CyG Manu prioridad 5 (200 en Estante 1 P5).
  Pedido de 12: se espera 4 Inter Estante 1 + 8 Inter Estante 3.

IMPORTANTE: no modifica reservas previas ni cantidad física; nuevas reservas
usan la estrategia. Las prioridades no obligan al sistema a usar ubicaciones
fuera del origen permitido ni stock ya reservado. La categoría de producto
puede imponer una estrategia diferente.

CONTROL ANTES DE PRODUCCIÓN:
  - Primero 12 Inter desde 2 estantes, sin utilizar Manu.
  - Si Inter se agota, continuar con Manu.
  - Probar lote explícito, mezcla con y sin lote, serie, reservas parciales,
    devoluciones y estrategias ajenas (FIFO/FEFO).
  - Revisar logs, rendimiento y compatibilidad con módulos de stock propios.

Se verificó la estructura del ZIP y sintaxis Python/XML, NO se ejecutaron
las pruebas integradas dentro de una base Odoo 19 en este entorno.
