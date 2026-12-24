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


class StockMove(models.Model):
    _inherit = 'stock.move'

    def _push_apply(self):
        # Route lookup needs the destination warehouse even when it is hidden
        # from the user. Keep normal permissions on moves and stock operations.
        if not any(self.mapped('picking_id.flous_interwarehouse_transfer')):
            return super()._push_apply()
        return super(StockMove, self.with_context(flous_transfer_route_lookup=True))._push_apply()


class ProcurementGroup(models.Model):
    _inherit = 'procurement.group'

    def _search_rule(self, route_ids, packaging_id, product_id, warehouse_id, domain):
        if self.env.context.get('flous_transfer_route_lookup') and warehouse_id:
            warehouse_id = warehouse_id.sudo()
        return super()._search_rule(route_ids, packaging_id, product_id, warehouse_id, domain)
