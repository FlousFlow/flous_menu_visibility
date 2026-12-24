# -*- coding: utf-8 -*-
# Copyright 2026 Flous Flow
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html).

from odoo.tests.common import TransactionCase


class TestWarehouseVisibility(TransactionCase):
    """Verify that users in the Warehouse Visibility group only see the
    operations of their assigned warehouses."""

    def setUp(self):
        super().setUp()
        self.internal_group = self.env.ref('base.group_user')
        self.stock_user_group = self.env.ref('stock.group_stock_user')
        self.wh_group = self.env.ref(
            'flous_menu_visibility.group_warehouse_visibility')

        self.wh_a = self.env['stock.warehouse'].create({
            'name': 'Flous WH A', 'code': 'FWA',
        })
        self.wh_b = self.env['stock.warehouse'].create({
            'name': 'Flous WH B', 'code': 'FWB',
        })

        # One operation per warehouse (as in a two-step inter-warehouse
        # transfer: step 1 is a picking of warehouse A, step 2 of warehouse B).
        self.picking_a = self.env['stock.picking'].create({
            'picking_type_id': self.wh_a.int_type_id.id,
            'location_id': self.wh_a.lot_stock_id.id,
            'location_dest_id': self.wh_a.lot_stock_id.id,
        })
        self.picking_b = self.env['stock.picking'].create({
            'picking_type_id': self.wh_b.int_type_id.id,
            'location_id': self.wh_b.lot_stock_id.id,
            'location_dest_id': self.wh_b.lot_stock_id.id,
        })

        self.product = self.env['product.product'].create({
            'name': 'Flous Warehouse Visibility Product',
            'is_storable': True,
        })
        self.env['stock.quant'].create([
            {
                'product_id': self.product.id,
                'location_id': self.wh_a.lot_stock_id.id,
                'quantity': 7.0,
            },
            {
                'product_id': self.product.id,
                'location_id': self.wh_b.lot_stock_id.id,
                'quantity': 13.0,
            },
        ])

        self.user_a = self._new_user(
            'flous_wh_user_a', restricted=True, warehouse_ids=[self.wh_a.id])
        self.user_b = self._new_user(
            'flous_wh_user_b', restricted=True, warehouse_ids=[self.wh_b.id])

    def _new_user(self, login, restricted=False, warehouse_ids=None):
        groups = [self.internal_group.id, self.stock_user_group.id]
        if restricted:
            groups.append(self.wh_group.id)
        vals = {
            'name': 'Flous ' + login,
            'login': login,
            'groups_id': [(6, 0, groups)],
        }
        if warehouse_ids:
            vals['visible_warehouse_ids'] = [(6, 0, warehouse_ids)]
        return self.env['res.users'].create(vals)

    def _visible_pickings(self, user):
        return self.env['stock.picking'].with_user(user).search(
            [('id', 'in', (self.picking_a | self.picking_b).ids)])

    def test_group_member_sees_only_assigned_warehouse(self):
        """A group member only sees operations of their own warehouse."""
        found = self._visible_pickings(self.user_a)
        self.assertIn(self.picking_a, found)
        self.assertNotIn(self.picking_b, found)

    def test_two_step_transfer_isolation(self):
        """Each warehouse operator sees only their own step of the transfer."""
        found_a = self._visible_pickings(self.user_a)
        found_b = self._visible_pickings(self.user_b)
        self.assertIn(self.picking_a, found_a)
        self.assertNotIn(self.picking_b, found_a)
        self.assertIn(self.picking_b, found_b)
        self.assertNotIn(self.picking_a, found_b)

    def test_non_member_sees_all(self):
        """Users outside the group are not restricted."""
        outsider = self._new_user('flous_wh_outsider')
        found = self._visible_pickings(outsider)
        self.assertIn(self.picking_a, found)
        self.assertIn(self.picking_b, found)

    def test_admin_sees_all(self):
        """System administrators see everything."""
        admin = self.env.ref('base.user_admin')
        found = self._visible_pickings(admin)
        self.assertIn(self.picking_a, found)
        self.assertIn(self.picking_b, found)

    def test_empty_list_sees_nothing(self):
        """A group member with no assigned warehouse sees no operations."""
        locked = self._new_user('flous_wh_locked', restricted=True)
        found = self._visible_pickings(locked)
        self.assertFalse(found)
        self.assertFalse(self.env['stock.warehouse'].with_user(locked).search(
            [('id', 'in', (self.wh_a | self.wh_b).ids)]))
        self.assertFalse(self.env['stock.quant'].with_user(locked).search(
            [('product_id', '=', self.product.id)]))

    def test_warehouse_choices_and_quant_totals_are_scoped(self):
        """Warehouse filters and aggregate stock quantities must honor access."""
        warehouses = self.env['stock.warehouse'].with_user(self.user_a).search(
            [('id', 'in', (self.wh_a | self.wh_b).ids)])
        self.assertEqual(warehouses, self.wh_a)

        quants = self.env['stock.quant'].with_user(self.user_a).search(
            [('product_id', '=', self.product.id)])
        self.assertEqual(set(quants.location_id.warehouse_id.ids), {self.wh_a.id})
        totals = self.env['stock.quant'].with_user(self.user_a)._read_group(
            [('product_id', '=', self.product.id)], [], ['quantity:sum'])
        self.assertEqual(totals[0][0], 7.0)

    def test_stock_quantity_report_excludes_unassigned_warehouse(self):
        """The stock report SQL view must not expose another warehouse's rows."""
        report = self.env['report.stock.quantity'].with_user(self.user_a)
        found = report.search([
            ('product_id', '=', self.product.id),
            ('warehouse_id', '=', self.wh_b.id),
        ])
        self.assertFalse(found)

    def test_product_on_hand_total_uses_only_assigned_warehouse(self):
        """Computed quantities used by the Stock list/footer are user-scoped."""
        visible_product = self.product.with_user(self.user_a)
        self.assertEqual(visible_product.qty_available, 7.0)

    def test_hide_rule_restricts_search_panel_and_stock_aggregate(self):
        """Hiding a warehouse filters its selector and removes its stock from totals."""
        user = self._new_user('flous_wh_direct_hide')
        self.wh_b.write({
            'visibility_mode': 'hide',
            'restricted_user_ids': [(6, 0, [user.id])],
        })

        warehouses = self.env['stock.warehouse'].with_user(user).search(
            [('id', 'in', (self.wh_a | self.wh_b).ids)])
        self.assertEqual(warehouses, self.wh_a)
        self.assertEqual(
            self.env['stock.quant'].with_user(user)._read_group(
                [('product_id', '=', self.product.id)], [], ['quantity:sum'])[0][0],
            7.0,
        )
        self.assertEqual(self.product.with_user(user).qty_available, 7.0)
        current_warehouse_ids = {
            row['id'] for row in
            self.env['stock.warehouse'].with_user(user).get_current_warehouses()
        }
        self.assertIn(self.wh_a.id, current_warehouse_ids)
        self.assertNotIn(self.wh_b.id, current_warehouse_ids)

    def test_stock_report_total_value_excludes_hidden_warehouse(self):
        """The sudo-computed Total Value column and footer honor warehouse access."""
        user = self._new_user('flous_wh_value_user')
        self.wh_b.write({
            'visibility_mode': 'hide',
            'restricted_user_ids': [(6, 0, [user.id])],
        })
        self._create_valuation_layer(self.wh_a, quantity=7.0, value=70.0)
        self._create_valuation_layer(self.wh_b, quantity=13.0, value=260.0)

        self.assertEqual(self.product.with_user(user).total_value, 70.0)
        all_warehouse_value = self.product.with_user(
            self.env.ref('base.user_admin')).total_value
        self.assertGreater(all_warehouse_value, 70.0)
        warehouse_value = self.product.with_user(
            self.env.ref('base.user_admin')).with_context(
                warehouse_id=self.wh_a.id,
            ).total_value
        self.assertEqual(warehouse_value, 70.0)
        hidden_warehouse_value = self.product.with_user(user).with_context(
            warehouse_id=self.wh_b.id,
        ).total_value
        self.assertEqual(hidden_warehouse_value, 0.0)

    def _create_valuation_layer(self, warehouse, quantity, value):
        move = self.env['stock.move'].create({
            'name': 'Flous warehouse valuation test',
            'product_id': self.product.id,
            'product_uom_qty': quantity,
            'product_uom': self.product.uom_id.id,
            'location_id': self.env.ref('stock.stock_location_suppliers').id,
            'location_dest_id': warehouse.lot_stock_id.id,
            'state': 'done',
            'company_id': warehouse.company_id.id,
        })
        return self.env['stock.valuation.layer'].create({
            'company_id': warehouse.company_id.id,
            'product_id': self.product.id,
            'stock_move_id': move.id,
            'quantity': quantity,
            'value': value,
            'remaining_qty': quantity,
            'remaining_value': value,
            'description': 'Flous warehouse valuation test',
        })

    def test_show_rule_is_allow_list_for_warehouse(self):
        """Show-only mode exposes that warehouse to selected users alone."""
        user = self._new_user('flous_wh_direct_show')
        self.wh_a.write({
            'visibility_mode': 'show',
            'restricted_user_ids': [(6, 0, [self.user_a.id])],
        })

        visible_to_selected = self.env['stock.warehouse'].with_user(self.user_a).search(
            [('id', '=', self.wh_a.id)])
        hidden_from_other = self.env['stock.warehouse'].with_user(user).search(
            [('id', '=', self.wh_a.id)])
        self.assertEqual(visible_to_selected, self.wh_a)
        self.assertFalse(hidden_from_other)

    def test_move_lines_hidden(self):
        """Move lines of another warehouse's picking are not readable."""
        found_lines = self.env['stock.move.line'].with_user(self.user_a).search(
            [('picking_id', '=', self.picking_b.id)])
        self.assertFalse(found_lines)

    def test_sync_from_warehouse_side(self):
        """Adding a user on the warehouse form reflects on the user record."""
        outsider = self._new_user('flous_wh_sync_user')
        self.wh_a.visible_user_ids = [(4, outsider.id)]
        self.assertIn(self.wh_a, outsider.visible_warehouse_ids)

    def test_internal_transfer_between_visible_and_hidden_warehouses(self):
        self.wh_b.write({'visibility_mode': 'hide', 'restricted_user_ids': [(6, 0, self.user_a.ids)]})
        for source, destination in ((self.wh_a, self.wh_b), (self.wh_b, self.wh_a)):
            picking = self.env['stock.picking'].create({
                'picking_type_id': source.int_type_id.id,
                'location_id': source.lot_stock_id.id,
                'location_dest_id': destination.lot_stock_id.id,
            })
            move = self.env['stock.move'].create({
                'name': 'Interwarehouse transfer',
                'product_id': self.product.id, 'product_uom_qty': 1,
                'product_uom': self.product.uom_id.id, 'picking_id': picking.id,
                'location_id': source.lot_stock_id.id,
                'location_dest_id': destination.lot_stock_id.id,
            })
            self.assertTrue(picking.flous_interwarehouse_transfer)
            self.assertTrue(picking.with_user(self.user_a).read(['name']))
            self.assertTrue(move.with_user(self.user_a).read(['name']))
            line = self.env['stock.move.line'].create({
                'move_id': move.id, 'picking_id': picking.id, 'product_id': self.product.id,
                'product_uom_id': self.product.uom_id.id,
                'location_id': source.lot_stock_id.id,
                'location_dest_id': destination.lot_stock_id.id,
            })
            self.assertTrue(line.with_user(self.user_a).read(['product_id']))
            self.assertTrue(source.lot_stock_id.with_user(self.user_a).read(['complete_name']))
            self.assertTrue(destination.lot_stock_id.with_user(self.user_a).read(['complete_name']))
        self.assertNotIn(self.wh_b, self.env['stock.warehouse'].with_user(self.user_a).search([]))
        self.assertNotIn(self.picking_b, self._visible_pickings(self.user_a))

    def test_validate_interwarehouse_transfers_as_restricted_user(self):
        self.wh_b.write({'visibility_mode': 'hide', 'restricted_user_ids': [(6, 0, self.user_a.ids)]})
        for source, destination in ((self.wh_a, self.wh_b), (self.wh_b, self.wh_a)):
            picking = self.env['stock.picking'].with_user(self.user_a).create({
                'picking_type_id': source.int_type_id.id,
                'location_id': source.lot_stock_id.id,
                'location_dest_id': destination.lot_stock_id.id,
            })
            self.env['stock.move'].with_user(self.user_a).create({
                'name': 'Transfer test', 'product_id': self.product.id,
                'product_uom_qty': 1, 'product_uom': self.product.uom_id.id,
                'picking_id': picking.id, 'location_id': source.lot_stock_id.id,
                'location_dest_id': destination.lot_stock_id.id,
            })
            picking.action_confirm()
            picking.action_assign()
            self.assertEqual(picking.state, 'assigned')
            picking.move_ids.quantity = 1
            picking.button_validate()
            self.assertEqual(picking.state, 'done')
        self.assertNotIn(self.wh_b, self.env['stock.warehouse'].with_user(self.user_a).search([]))
        self.assertEqual(self.env['stock.quant']._get_available_quantity(self.product, self.wh_a.lot_stock_id), 7)
        self.assertEqual(self.env['stock.quant']._get_available_quantity(self.product, self.wh_b.lot_stock_id), 13)
