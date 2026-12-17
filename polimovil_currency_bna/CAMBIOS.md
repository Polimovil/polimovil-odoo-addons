# 19.0.1.0.3
- Botón propio en Ajustes 'Actualizar dólar del Banco Nación ahora' (muestra el valor cargado o el error). Con intervalo 'Manual', el botón estándar no hace nada porque l10n_ar_currency_update solo procesa compañías en 'Diario'.

# Cambios 19.0.1.0.2
- La protección de variación (25 %) solo rige desde la segunda carga correcta (la primera se acepta).
- Se rechaza una fecha de cotización posterior a hoy.
- Nuevo: en Ajustes > Monedas (servicio BNA) se ven la última actualización correcta, la fecha publicada por el banco y el último error.
- Nuevo: aviso por OdooBot a los administradores de contabilidad si fallan 3 intentos seguidos, o enseguida si el valor del banco es sospechoso; se repite una vez por día mientras siga el problema.
- Sin cambios: la cotización sigue guardándose con la fecha de hoy (se arrastra el último valor).
- Pendiente de verificar en la rama test: el aviso por OdooBot (API de chats de Odoo 19) y los tests de Odoo (no se pudieron ejecutar al escribirlos).
