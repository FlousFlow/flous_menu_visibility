# Flous Flow — Odoo 20 Visibility Control

This branch targets Odoo 20.0.

Menu, Field, Button, Warehouse & Journal Visibility Control — hide menus,
fields and view buttons, restrict warehouse operations and hide accounting
journals per user.

New purchase RFQs use the current user's company-specific default warehouse
for the incoming operation type. Sales orders retain Odoo's salesperson
warehouse default. Explicit warehouse selections remain available. When no
default warehouse is set, purchasing uses the standard Odoo fallback.

The module lives in the `flous_menu_visibility/` folder.

```bash
./odoo-bin -c odoo.conf -d DB_NAME -i flous_menu_visibility --stop-after-init
```

**License:** LGPL-3 — © 2026 Flous Flow.
