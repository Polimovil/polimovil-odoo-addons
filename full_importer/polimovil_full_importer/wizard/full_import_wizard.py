import base64
import binascii
import hashlib
from collections import defaultdict

from psycopg2 import errors
from odoo import fields, models, Command
from odoo.exceptions import AccessError, UserError
from ..services.pdf_reader import MAX_BYTES, PDFError, parse_pdf

SOURCE = 'WRN/Stock'
DESTINATION = 'FULL/Existencias'
WAREHOUSE_CODE = 'WRN'


class FullImportWizard(models.TransientModel):
    _name = 'polimovil.full.import.wizard'
    _description = 'Importar envío Full'

    pdf_file = fields.Binary(string='PDF de preparación', attachment=False)
    pdf_filename = fields.Char(string='Archivo')
    state = fields.Selection([('upload', 'Cargar PDF'), ('review', 'Revisar')], default='upload', required=True, readonly=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True, readonly=True)
    source_label = fields.Char(default=SOURCE, readonly=True, string='Origen')
    destination_label = fields.Char(default=DESTINATION, readonly=True, string='Destino')
    shipment_number = fields.Char(string='Envío Full', readonly=True)
    product_count = fields.Integer(string='Productos', readonly=True)
    unit_count = fields.Integer(string='Unidades', readonly=True)
    page_count = fields.Integer(string='Páginas', readonly=True)
    error_count = fields.Integer(string='SKU con problemas', readonly=True)
    configuration_error = fields.Char(string='Configuración', readonly=True)
    duplicate_error = fields.Char(string='Envío existente', readonly=True)
    can_create = fields.Boolean(readonly=True)
    preview_digest = fields.Char(readonly=True)
    line_ids = fields.One2many('polimovil.full.import.line', 'wizard_id', string='Productos', readonly=True)

    def _guard(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('stock.group_stock_user'):
            raise AccessError('Se requieren permisos de Inventario.')
        if self.company_id != self.env.company:
            raise UserError('La compañía activa cambió. Cerrá el asistente y volvé a abrirlo.')

    def _raw_pdf(self):
        value = self.with_context(bin_size=False).pdf_file
        if not value or len(value) > ((MAX_BYTES + 2) // 3) * 4:
            raise UserError('Seleccioná un PDF de hasta 15 MB.')
        try:
            return base64.b64decode(value, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise UserError('El archivo no es válido.') from exc

    def _parse(self):
        raw = self._raw_pdf()
        try:
            return raw, parse_pdf(raw)
        except PDFError as exc:
            raise UserError(str(exc)) from exc

    def _configuration(self):
        company = self.env.company
        locations = self.env['stock.location']
        def locate(path):
            found = locations.search([
                ('complete_name', '=', path), ('usage', '=', 'internal'),
                ('company_id', 'in', [False, company.id]), ('active', '=', True),
            ])
            if len(found) != 1:
                raise UserError(f'La ubicación interna {path} debe existir una sola vez y estar activa en esta compañía.')
            return found
        source, dest = locate(SOURCE), locate(DESTINATION)
        warehouse = self.env['stock.warehouse'].search([
            ('code', '=', WAREHOUSE_CODE), ('company_id', '=', company.id), ('lot_stock_id', '=', source.id),
        ])
        if len(warehouse) != 1:
            raise UserError('No se encontró un almacén WRN único cuya ubicación principal sea WRN/Stock.')
        operation = warehouse.int_type_id
        if not operation or not operation.active or operation.code != 'internal' or operation.company_id != company:
            raise UserError('El tipo de traslado interno del almacén WRN no está disponible.')
        return source, dest, operation

    def _duplicate(self, number):
        # Also recognizes the origin used by the existing Excel converter.
        existing = self.env['stock.picking'].search([
            ('company_id', '=', self.env.company.id), '|',
            ('polimovil_full_number', '=', number), ('origin', 'in', [f'FULL #{number}', f'FULL#{number}', f'FULL {number}']),
        ], limit=1)
        if existing:
            return f'Ya existe {existing.name} para el envío #{number} (incluso si está cancelado).'
        return False

    def _resolve(self, shipment):
        codes = [item.sku for item in shipment.items]
        products = self.env['product.product'].with_context(active_test=False).search([
            ('default_code', 'in', codes), ('company_id', 'in', [False, self.env.company.id]),
        ])
        by_code = defaultdict(list)
        for product in products:
            by_code[product.default_code].append(product)
        result = []
        for item in shipment.items:
            candidates = by_code[item.sku]
            active = [p for p in candidates if p.active and p.product_tmpl_id.active]
            product = active[0] if len(active) == 1 else None
            if len(active) > 1:
                status, detail = 'ambiguous', 'Más de un producto activo con esta referencia.'
            elif not active:
                status, detail = ('inactive', 'Producto archivado.') if candidates else ('missing', 'No existe la referencia interna en esta compañía.')
            elif product.type != 'consu' or not product.uom_id:
                status, detail = 'invalid', 'El producto no admite movimientos de inventario o no tiene unidad.'
            else:
                status, detail = 'ok', False
            result.append((item, product, status, detail))
        return result

    @staticmethod
    def _digest(raw, resolved, configuration):
        # Detect any changed PDF, configuration or SKU mapping between review and creation.
        data = [(item.sku, item.quantity, product.id if product else 0, product.uom_id.id if product else 0, status)
                for item, product, status, detail in resolved]
        return hashlib.sha256(raw + repr((data, tuple(r.id for r in configuration))).encode()).hexdigest()

    def _reopen(self):
        return {'type': 'ir.actions.act_window', 'name': 'Importar envío Full', 'res_model': self._name,
                'view_mode': 'form', 'views': [(self.env.ref('polimovil_full_importer.view_full_import_wizard').id, 'form')],
                'res_id': self.id, 'target': 'new'}

    def action_analyze(self):
        self._guard()
        raw, shipment = self._parse()
        resolved = self._resolve(shipment)
        configuration_error = False
        try:
            config = self._configuration()
        except UserError as exc:
            config, configuration_error = (), str(exc)
        duplicate = self._duplicate(shipment.number)
        errors_count = sum(status != 'ok' for _, _, status, _ in resolved)
        can_create = not (errors_count or duplicate or configuration_error)
        self.write({
            'state': 'review', 'shipment_number': shipment.number, 'product_count': len(shipment.items),
            'unit_count': shipment.units, 'page_count': shipment.page_count, 'error_count': errors_count,
            'duplicate_error': duplicate, 'configuration_error': configuration_error, 'can_create': can_create,
            'preview_digest': self._digest(raw, resolved, config) if can_create else False,
            'line_ids': [Command.clear()] + [Command.create({
                'sku': item.sku, 'ml_code': item.ml_code, 'quantity': item.quantity, 'page': item.page,
                'product_id': product.id if product else False, 'status': status, 'detail': detail,
            }) for item, product, status, detail in resolved],
        })
        return self._reopen()

    def action_reset(self):
        self._guard()
        self.write({'state': 'upload', 'pdf_file': False, 'pdf_filename': False, 'preview_digest': False,
                    'can_create': False, 'line_ids': [Command.clear()], 'shipment_number': False,
                    'error_count': 0, 'product_count': 0, 'unit_count': 0, 'page_count': 0,
                    'duplicate_error': False, 'configuration_error': False})
        return self._reopen()

    def action_create_transfer(self):
        self._guard()
        if self.state != 'review' or not self.preview_digest:
            raise UserError('Primero analizá el PDF y resolvé los avisos.')
        # Never trust the editable RPC representation of preview lines or counts.
        raw, shipment = self._parse()
        source, dest, operation = config = self._configuration()
        duplicate = self._duplicate(shipment.number)
        if duplicate:
            raise UserError(duplicate)
        resolved = self._resolve(shipment)
        if any(status != 'ok' for _, _, status, _ in resolved):
            raise UserError('Cambió la disponibilidad de los SKU. Volvé a analizar el PDF.')
        if self.preview_digest != self._digest(raw, resolved, config):
            raise UserError('Cambió el PDF o su configuración. Volvé a analizarlo.')
        company = self.env.company
        origin = f'FULL #{shipment.number}'
        try:
            with self.env.cr.savepoint():
                picking = self.env['stock.picking'].create({
                    'company_id': company.id, 'picking_type_id': operation.id,
                    'location_id': source.id, 'location_dest_id': dest.id,
                    'origin': origin, 'polimovil_full_number': shipment.number,
                    'move_ids': [Command.create({
                        'product_id': product.id, 'product_uom_qty': item.quantity,
                        'product_uom': product.uom_id.id, 'company_id': company.id,
                        'location_id': source.id, 'location_dest_id': dest.id,
                        'picking_type_id': operation.id, 'state': 'draft', 'additional': False,
                    }) for item, product, _, _ in resolved],
                })
                if picking.state != 'draft' or any(m.state != 'draft' for m in picking.move_ids):
                    raise UserError('Una automatización externa cambió el estado del traslado. Se canceló la creación para proteger las existencias.')
                expected = sorted((product.id, float(item.quantity)) for item, product, _, _ in resolved)
                actual = sorted((move.product_id.id, move.product_uom_qty) for move in picking.move_ids)
                if (actual != expected or picking.location_id != source or picking.location_dest_id != dest
                        or picking.picking_type_id != operation or any(m.location_id != source or m.location_dest_id != dest
                            or m.quantity or m.move_line_ids for m in picking.move_ids)):
                    raise UserError('El traslado creado no coincide con el PDF o contiene operaciones detalladas inesperadas. No se guardó.')
                # No action_confirm, action_assign or button_validate anywhere in this module.
                filename = f'Inbound-{shipment.number}-preparation-instructions.pdf'
                picking.message_post(
                    body=f'Importado desde Mercado Libre Full #{shipment.number}: {len(shipment.items)} productos, {shipment.units} unidades de publicación. Traslado en borrador.',
                    attachments=[(filename, raw)], subtype_xmlid='mail.mt_note',
                )
        except errors.UniqueViolation as exc:
            if exc.diag.constraint_name and 'polimovil_full_number_unique' in exc.diag.constraint_name:
                raise UserError(f'El envío Full #{shipment.number} ya fue importado.') from exc
            raise
        return {'type': 'ir.actions.act_window', 'name': 'Traslado Full', 'res_model': 'stock.picking',
                'view_mode': 'form', 'views': [(self.env.ref('stock.view_picking_form').id, 'form')],
                'res_id': picking.id, 'target': 'current'}


class FullImportLine(models.TransientModel):
    _name = 'polimovil.full.import.line'
    _description = 'Vista previa de producto Full'
    _order = 'id'

    wizard_id = fields.Many2one('polimovil.full.import.wizard', required=True, ondelete='cascade')
    sku = fields.Char(string='SKU', readonly=True)
    ml_code = fields.Char(string='Código ML', readonly=True)
    product_id = fields.Many2one('product.product', string='Producto en Odoo', readonly=True)
    quantity = fields.Integer(string='Demanda', readonly=True)
    page = fields.Integer(string='Página PDF', readonly=True)
    status = fields.Selection([('ok', 'Correcto'), ('missing', 'No encontrado'), ('ambiguous', 'Duplicado'),
                               ('inactive', 'Archivado'), ('invalid', 'No válido')], string='Estado', readonly=True)
    detail = fields.Char(string='Observación', readonly=True)
