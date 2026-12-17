from odoo import _, fields, models
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    bna_last_sync = fields.Datetime(related="company_id.bna_last_sync")
    bna_last_publication = fields.Date(related="company_id.bna_last_publication")
    bna_last_error = fields.Char(related="company_id.bna_last_error")

    def bna_update_now(self):
        """Botón 'Actualizar dólar del Banco Nación ahora': corre la misma actualización que el proceso automático
        y muestra el resultado (o el motivo del error) en pantalla."""
        self.ensure_one()
        company = self.company_id
        if company.currency_provider != "bna":
            raise UserError(_("Primero elegí el servicio 'Banco de la Nación Argentina' y guardá."))
        # l10n_ar_currency_update ignora las compañías que no estén en intervalo 'Diario' salvo que venga este contexto.
        company.with_context(l10n_ar_force_create_rate=True).update_currency_rates()
        company.invalidate_recordset()
        if company.bna_last_error:
            titulo, mensaje, tipo = _("No se actualizó"), company.bna_last_error, "danger"
        else:
            usd = self.env.ref("base.USD", raise_if_not_found=False)
            tasa = usd and self.env["res.currency.rate"].search(
                [("currency_id", "=", usd.id), ("company_id", "in", [company.id, False])], order="name desc", limit=1
            )
            valor = tasa and tasa.inverse_company_rate
            titulo = _("Cotización actualizada")
            mensaje = _("Dólar (billetes, venta): %(valor).2f pesos. Publicada por el banco el %(fecha)s.",
                        valor=valor or 0.0, fecha=company.bna_last_publication)
            tipo = "success"
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": titulo, "message": mensaje, "type": tipo, "sticky": tipo == "danger",
                       "next": {"type": "ir.actions.client", "tag": "reload"}},
        }
