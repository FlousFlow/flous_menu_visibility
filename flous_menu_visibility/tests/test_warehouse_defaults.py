# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.tests.common import TransactionCase


class TestWarehouseDefaults(TransactionCase):
    def test_operator_warehouse_defaults_and_manual_override(self):
        warehouse = self.env['stock.warehouse'].create({
            'name': 'Operator warehouse', 'code': 'OPW',
        })
        other = self.env['stock.warehouse'].create({
            'name': 'Other warehouse', 'code': 'OTW',
        })
        user = self.env['res.users'].create({
            'name': 'Warehouse operator',
            'login': 'warehouse_operator_defaults',
            'group_ids': [(6, 0, [
                self.env.ref('base.group_user').id,
                self.env.ref('stock.group_stock_user').id,
                self.env.ref('purchase.group_purchase_user').id,
                self.env.ref('sales_team.group_sale_salesman').id,
            ])],
            'property_warehouse_id': warehouse.id,
        })
        purchase = self.env['purchase.order'].with_user(user)
        sale = self.env['sale.order'].with_user(user)
        self.assertEqual(purchase.default_get(['picking_type_id'])['picking_type_id'],
                         warehouse.in_type_id.id)
        self.assertEqual(sale.new({'user_id': user.id, 'company_id': self.env.company.id}).warehouse_id,
                         warehouse)
        explicit = purchase.with_context(default_picking_type_id=other.in_type_id.id)
        self.assertEqual(explicit.default_get(['picking_type_id'])['picking_type_id'],
                         other.in_type_id.id)

    def test_purchase_falls_back_without_operator_warehouse(self):
        user = self.env['res.users'].create({
            'name': 'Unassigned warehouse operator',
            'login': 'warehouse_defaults_unassigned',
            'property_warehouse_id': False,
        })
        purchase = self.env['purchase.order'].with_user(user)
        self.assertEqual(purchase._default_picking_type(),
                         purchase._get_picking_type(self.env.company.id))
