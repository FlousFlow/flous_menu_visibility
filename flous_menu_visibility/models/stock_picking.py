# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    flous_interwarehouse_transfer = fields.Boolean(
        compute='_compute_flous_interwarehouse_transfer', store=True,
        help='Internal transfer between two different warehouses.',
    )

    @api.depends('picking_type_code', 'location_id.warehouse_id', 'location_dest_id.warehouse_id')
    def _compute_flous_interwarehouse_transfer(self):
        for picking in self:
            source = picking.location_id.warehouse_id
            destination = picking.location_dest_id.warehouse_id
            picking.flous_interwarehouse_transfer = bool(
                picking.picking_type_code == 'internal' and source and destination and source != destination
            )
