# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo import api, fields, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    value_svl = fields.Float(
        compute='_compute_value_svl', compute_sudo=False,
        depends_context=('to_date', 'company', 'uid', 'warehouse_id'),
    )
    quantity_svl = fields.Float(
        compute='_compute_value_svl', compute_sudo=False,
        depends_context=('to_date', 'company', 'uid', 'warehouse_id'),
    )
    avg_cost = fields.Monetary(
        string='Average Cost', compute='_compute_value_svl', compute_sudo=False,
        currency_field='company_currency_id',
        depends_context=('to_date', 'company', 'uid', 'warehouse_id'),
    )
    total_value = fields.Monetary(
        string='Total Value', compute='_compute_value_svl', compute_sudo=False,
        currency_field='company_currency_id',
        depends_context=('to_date', 'company', 'uid', 'warehouse_id'),
    )
    company_currency_id = fields.Many2one(
        'res.currency', string='Valuation Currency', compute='_compute_value_svl',
        compute_sudo=False,
        depends_context=('to_date', 'company', 'uid', 'warehouse_id'),
    )

    @api.depends('stock_valuation_layer_ids')
    @api.depends_context('to_date', 'company', 'uid', 'warehouse_id')
    def _compute_value_svl(self):
        return super()._compute_value_svl()

    def _get_valuation_layer_groups(self):
        domain = self._get_valuation_layer_group_domain()
        return self.env['stock.valuation.layer'].sudo()._read_group(
            domain,
            groupby=['product_id'],
            aggregates=self._get_valuation_layer_group_fields_aggregate(),
        )

    def _flous_visible_warehouse_ids(self):
        """Return warehouse IDs visible to the original user, or None if unscoped."""
        user = self.env.user
        warehouse_model = self.env['stock.warehouse']
        all_ids = set(warehouse_model.sudo().search([]).ids)
        visible_ids = set(warehouse_model.with_user(user).search([]).ids)
        selected_id = self.env.context.get('warehouse_id')
        if selected_id:
            try:
                selected_id = int(selected_id)
            except (TypeError, ValueError):
                return []
            return [selected_id] if selected_id in visible_ids else []

        if user.has_group('base.group_system'):
            return None

        is_allow_list_user = user.has_group(
            'flous_menu_visibility.group_warehouse_visibility')
        if is_allow_list_user or visible_ids != all_ids:
            return sorted(visible_ids)
        return None

    def _get_valuation_layer_group_domain(self):
        domain = super()._get_valuation_layer_group_domain()
        visible_warehouse_ids = self._flous_visible_warehouse_ids()
        if visible_warehouse_ids is not None:
            domain.append(('warehouse_id', 'in', visible_warehouse_ids or [0]))
        return domain

    def _prepare_valuation_layer_field_values(self, aggregates):
        values = super()._prepare_valuation_layer_field_values(aggregates)
        visible_warehouse_ids = self._flous_visible_warehouse_ids()
        if visible_warehouse_ids is not None:
            user = self.env.user
            quantity = self.with_user(user).with_context(
                allowed_company_ids=self.env.company.ids,
            ).qty_available
            average_cost = values['avg_cost']
            values['total_value'] = average_cost * quantity if average_cost else 0
        return values
