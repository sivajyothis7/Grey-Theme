import frappe
###demo



# Doctypes whose `items` rows are not transaction lines that a user picks from the UOM dropdown.
# Document Capture (doc_capture app) stores what was read from a supplier's or customer's document, so its rows carry
# the UOM as printed (PCS, DRUM, ...). Throwing here makes the capture fail and throws away the paid reading. The
# document it creates (Purchase Invoice, Sales Order, ...) is still checked by this hook, and doc_capture checks the
# UOM conversion itself before creating it.
UOM_CHECK_EXEMPT = {"Document Capture"}


def validate_item_uom(doc, method):
    if doc.doctype in UOM_CHECK_EXEMPT:
        return

    settings = frappe.get_single("Stock Settings")

    if not getattr(settings, "custom_enable_item_uom_validation", 0):
        return

    if not hasattr(doc, "items"):
        return

    for row in doc.items:
        # Skip if item_code missing
        if not getattr(row, "item_code", None):
            continue

        # Skip rows where UOM field doesn't exist (e.g., Landed Cost Voucher)
        if not hasattr(row, "uom"):
            continue

        # Skip if UOM is empty
        if not row.uom:
            continue

        item = frappe.get_doc("Item", row.item_code)

        allowed_uoms = [d.uom for d in item.uoms]

        if item.stock_uom:
            allowed_uoms.append(item.stock_uom)

        if row.uom not in allowed_uoms:
            frappe.throw(
                f"Row {row.idx}: Please select the UOM from the dropdown for Item {row.item_code}"
            )


def create_custom_fields_for_selling_settings():
    field_id = "Stock Settings-custom_enable_item_uom_validation"
    if frappe.db.exists("Custom Field", field_id):
        return
    cf = frappe.get_doc({
        "doctype": "Custom Field",
        "dt": "Stock Settings",
        "fieldname": "custom_enable_item_uom_validation",
        "label": "Enable Item UOM Validation",
        "fieldtype": "Check",
        "insert_after": "allow_uom_with_conversion_rate_defined_in_item",
        "default": "0"
    })
    cf.insert(ignore_permissions=True)
    frappe.clear_cache()
