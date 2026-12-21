# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # The standard field stores the original default callable directly.
    picking_type_id = fields.Many2one(default=lambda self: self._default_picking_type())

    @api.model
    def _default_picking_type(self):
        """Use the operator's company-specific warehouse for new RFQs."""
        company_id = self.env.context.get('company_id') or self.env.company.id
        if company_id in self.env.companies.ids:
            warehouse = self.env.user.with_company(company_id).property_warehouse_id
            if warehouse and warehouse.company_id.id == company_id and warehouse.in_type_id:
                return warehouse.in_type_id
        return super()._default_picking_type()
