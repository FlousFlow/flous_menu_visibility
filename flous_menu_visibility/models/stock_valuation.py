# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    avg_cost = fields.Monetary(compute_sudo=False)
    total_value = fields.Monetary(compute_sudo=False)
    company_currency_id = fields.Many2one(compute_sudo=False)

    @api.depends_context('to_date', 'company', 'uid', 'warehouse_id')
    def _compute_value(self):
        return super()._compute_value()

    def _with_valuation_context(self):
        products = super()._with_valuation_context()
        user = self.env.user
        if user.has_group('base.group_system'):
            return products
        warehouses = self.env['stock.warehouse'].search([])
        all_warehouses = self.env['stock.warehouse'].sudo().search([
            ('company_id', 'in', self.env.companies.ids),
        ])
        if user.has_group('flous_menu_visibility.group_warehouse_visibility'):
            warehouses &= user.visible_warehouse_ids | user.with_company(self.env.company).property_warehouse_id
        if not (all_warehouses - warehouses):
            return products
        locations = self.env['stock.location'].browse(products.env.context['location'])
        locations = locations.filtered(lambda loc: not loc.warehouse_id or loc.warehouse_id in warehouses)
        # An empty location context means all locations to the stock quantity
        # engine. Keep an explicit nonmatching id when no locations are visible.
        return products.with_context(location=locations.ids or [0])
