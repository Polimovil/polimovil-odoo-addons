import logging
from datetime import timedelta

import requests

from odoo import api, fields, models
from odoo.tools import html_escape

from .bna_parser import parse_billetes

_logger = logging.getLogger(__name__)

BNA_URL = "https://www.bna.com.ar/Personas"
TZ_AR = "America/Argentina/Buenos_Aires"
MAX_DIAS_ATRASO = 5      # si la fecha de la página es más vieja que esto, no se usa (página congelada)
MAX_VARIACION = 0.25     # si el valor cambia más que esto contra la última cotización cargada, no se carga (parámetro del sistema: polimovil_currency_bna.max_variacion)
FALLOS_PARA_AVISAR = 3   # intentos seguidos que fallan antes de avisar (un fallo suelto no avisa)
HORAS_ENTRE_AVISOS = 24  # si el problema sigue, se repite el aviso una vez por día


class ResCompany(models.Model):
    _inherit = "res.company"

    currency_provider = fields.Selection(
        selection_add=[("bna", "Banco de la Nación Argentina (billetes, venta)")],
    )
    bna_last_sync = fields.Datetime(string="BNA: última actualización correcta", readonly=True)
    bna_last_publication = fields.Date(string="BNA: fecha de la cotización publicada", readonly=True)
    bna_last_error = fields.Char(string="BNA: último error", readonly=True)
    bna_error_count = fields.Integer(string="BNA: fallos seguidos", readonly=True)
    bna_error_notified = fields.Datetime(string="BNA: último aviso enviado", readonly=True)

    def _bna_hoy(self):
        return fields.Date.context_today(self.with_context(tz=TZ_AR))

    # ------------------------------------------------------------------ avisos
    def _bna_fail(self, motivo, inmediato=False):
        """Registra el error (se ve en Ajustes), lo deja en el log y avisa por OdooBot si corresponde. Siempre devuelve False."""
        _logger.warning("BNA: %s", motivo)
        for company in self:
            company.sudo().write({"bna_last_error": motivo[:250], "bna_error_count": company.bna_error_count + 1})
            company._bna_avisar(inmediato)
        return False

    def _bna_avisar(self, inmediato):
        """Mensaje de OdooBot a los administradores de contabilidad. Nunca rompe la actualización si el mensaje falla."""
        self.ensure_one()
        ahora = fields.Datetime.now()
        if not inmediato and self.bna_error_count < FALLOS_PARA_AVISAR:
            return
        if self.bna_error_notified and (ahora - self.bna_error_notified) < timedelta(hours=HORAS_ENTRE_AVISOS):
            return
        try:
            bot_user = self.env.ref("base.user_root")
            destinatarios = self.env["res.users"].sudo().search([("share", "=", False)]).filtered(
                lambda u: u.has_group("account.group_account_manager") and u.id != bot_user.id
            )
            ultima = self.bna_last_sync and fields.Datetime.to_string(self.bna_last_sync) or "nunca"
            cuerpo = (
                "<p>⚠️ <b>Cotización del dólar (Banco Nación) sin actualizar</b></p>"
                "<p>%s</p><p>Se mantiene la última cotización cargada. Última actualización correcta: %s (UTC).</p>"
            ) % (html_escape(self.bna_last_error or ""), html_escape(ultima))
            canales = self.env["discuss.channel"].with_user(bot_user).sudo()
            for user in destinatarios:
                chat = canales._get_or_create_chat([user.partner_id.id])
                chat.message_post(
                    body=cuerpo, author_id=bot_user.partner_id.id, message_type="comment", subtype_xmlid="mail.mt_comment"
                )
            self.sudo().bna_error_notified = ahora
        except Exception:  # noqa: BLE001 - el aviso es un extra: nunca debe romper la actualización
            _logger.exception("BNA: no pude enviar el aviso por OdooBot")

    # ------------------------------------------------------------ cotización
    def _parse_bna_data(self, available_currencies):
        """Formato que espera Odoo: {codigo: (tasa, fecha)}. La tasa es 'moneda por 1 peso' (igual que el servicio de ARCA)."""
        hoy = self._bna_hoy()
        try:
            resp = requests.get(BNA_URL, timeout=25, headers={"User-Agent": "Mozilla/5.0 (Odoo POLIMOVIL)"})
            resp.raise_for_status()
            fecha, cot = parse_billetes(resp.content)
        except Exception as e:  # noqa: BLE001 - cualquier falla = no cargar nada
            return self._bna_fail("No pude leer la cotización de la página del banco (%s)." % e)
        if fecha > hoy:
            return self._bna_fail("La fecha de la página del banco (%s) es posterior a hoy (%s). No se carga." % (fecha, hoy), True)
        if (hoy - fecha) > timedelta(days=MAX_DIAS_ATRASO):
            return self._bna_fail("La página del banco muestra una cotización vieja (%s). No se carga." % fecha)
        max_var = float(self.env["ir.config_parameter"].sudo().get_param("polimovil_currency_bna.max_variacion", MAX_VARIACION))
        ars = self.env.ref("base.ARS")
        res = {}
        for cur in available_currencies - ars:
            if cur.name not in cot:
                continue
            venta = cot[cur.name][1]
            # La protección solo rige desde la segunda carga correcta: la primera la acepta quien actualiza desde Ajustes y la ve en pantalla.
            if len(self) == 1 and self.bna_last_sync:
                ultima = self.env["res.currency.rate"].search(
                    [("currency_id", "=", cur.id), ("company_id", "in", [self.id, False])], order="name desc", limit=1
                )
                if ultima and ultima.inverse_company_rate and abs(venta / ultima.inverse_company_rate - 1) > max_var:
                    return self._bna_fail(
                        "%s: el banco publica %.2f y la última cotización cargada es %.2f (variación mayor a %d%%). "
                        "No se carga; revisar a mano." % (cur.name, venta, ultima.inverse_company_rate, max_var * 100),
                        True,
                    )
            res[cur.name] = (1.0 / venta, hoy)
        if not res:
            return self._bna_fail("La página del banco no trae ninguna de las monedas activas en Odoo.")
        if ars in available_currencies:
            res[ars.name] = (1.0, hoy)
        self.sudo().write({
            "bna_last_sync": fields.Datetime.now(), "bna_last_publication": fecha,
            "bna_last_error": False, "bna_error_count": 0, "bna_error_notified": False,
        })
        _logger.info("BNA: cotización billetes (venta) %s -> %s", fecha, {k: round(1 / v[0], 2) for k, v in res.items() if k != "ARS"})
        return res

    @api.model
    def bna_refresh_rates(self):
        """Lo llama el proceso 'BNA: refrescar cotización del día' cada hora. Solo actúa en días hábiles, entre las 10 y las 18 hs."""
        ahora = fields.Datetime.context_timestamp(self.with_context(tz=TZ_AR), fields.Datetime.now())
        if ahora.weekday() >= 5 or not (10 <= ahora.hour < 18):
            return True
        companias = self.search([("currency_provider", "=", "bna"), ("currency_interval_unit", "=", "daily")])
        for company in companias:
            try:
                company.update_currency_rates()
            except Exception as e:  # noqa: BLE001
                _logger.exception("BNA: falló la actualización de la compañía %s", company.name)
                company._bna_fail("Error inesperado al actualizar: %s" % e)
        return True
