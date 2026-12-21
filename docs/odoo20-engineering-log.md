# Odoo 20 Engineering Log

## 2026-11-09 — Per-user view button visibility

- Added contextual selection for `object` and `action` buttons inside form and
  list views, plus persistent per-model visibility rules and an administrator
  management screen.
- Rules match the technical button type and name, plus the XML `id` when
  present. Labels are stored for administrators but are not part of matching,
  so translations do not change behavior. Duplicate technical selectors in
  the same model share a rule when the view does not provide an `id`.
- The view hook sets `invisible="1"` per request, after the shared view cache
  is read. This is UI visibility, not server-side authorization; protected
  actions still need method-level access checks.
- Validation: Odoo 20 test DB `flous_menu_visibility_test_20261031`, full
  module test suite: 35 passed, 0 failed, 0 errors (one existing skip due to
  the test DB lacking a suitable required field). Browser interaction opened
  the picker on a real product stat button and displayed its clean label;
  cancelled without saving a rule. Python compilation and `git diff --check`
  passed.

## 2026-11-09 — Embedded list create controls

- Fixed selection of x2many list controls such as **Add a line**: the picker
  identifies the control by its parent field and Odoo shortcut, then marks only
  that control invisible for selected users.
- This keeps the one-to-many field and existing lines visible and editable.
- Validation: added a regression test exercising the wizard and checking the
  account invoice-line control in the generated view. Interactive verification
  is in progress.

## 2026-11-09 — Contextual accounting journal restrictions

- Added journal-row selection to the Visibility picker so administrators can
  choose a journal from Accounting → Configuration → Journals and assign users
  directly in the existing picker.
- Applied assignments through `account.journal.restricted_user_ids`, preserving
  the existing server-side restrictions on journals, moves, and journal items.
- Added regression coverage for applying/reopening the selection and blocking
  non-administrators. UI and module-upgrade validation pending.

## 2026-12-21 — Purchase warehouse defaults

- Version 20.0.4.0.6 defaults new RFQs to the current user's company-specific
  warehouse incoming type. Explicit selections and existing orders are retained.
- Odoo sales already uses the salesperson's warehouse. Standard purchase
  defaults select an incoming type by company independently of the user.
- Added purchase_stock dependency and two regression tests. Both passed on
  an isolated copy of aghsan_test. Upgraded the test database and verified
  defaults for three users. Live was not upgraded.
