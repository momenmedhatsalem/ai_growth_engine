"""Stock Alert Generator.

Calculates sales velocity per product and generates alerts
for products at risk of stockout.

Runs daily at 8 AM.
"""

import frappe
from frappe.utils import today, add_days


def run():
    """Generate stock alerts for best-selling products with low inventory."""
    frappe.logger().info("Growth Engine: Running stock alerts")

    settings = frappe.get_single("Growth Settings")
    threshold_days = settings.stock_alert_days or 7

    # Get sales velocity (last 7 days) from ERPNext
    seven_days_ago = add_days(today(), -7)

    sales_velocity = frappe.db.sql("""
        SELECT
            soi.item_code,
            soi.item_name,
            SUM(soi.qty) as total_qty,
            SUM(soi.qty) / 7.0 as daily_rate,
            SUM(soi.amount) as weekly_revenue,
            i.supplier as vendor
        FROM `tabSales Order Item` soi
        JOIN `tabSales Order` so ON so.name = soi.parent
        LEFT JOIN `tabItem` i ON i.name = soi.item_code
        WHERE so.transaction_date >= %s
        AND so.company = 'Justyol Morocco'
        AND so.custom_sales_status = 'Confirmed'
        AND so.docstatus = 1
        GROUP BY soi.item_code
        HAVING daily_rate > 0.5
        ORDER BY daily_rate DESC
    """, seven_days_ago, as_dict=True)

    alerts_created = 0

    for item in sales_velocity:
        # Get current stock
        current_stock = frappe.db.sql("""
            SELECT COALESCE(SUM(actual_qty), 0) as qty
            FROM `tabBin`
            WHERE item_code = %s
        """, item.item_code, as_dict=True)

        stock = current_stock[0].qty if current_stock else 0
        days_remaining = stock / item.daily_rate if item.daily_rate > 0 else 999

        if days_remaining > threshold_days:
            continue

        # Check if open alert already exists
        existing = frappe.db.exists("Stock Alert", {
            "item_code": item.item_code,
            "alert_status": ["in", ["Open", "Acknowledged"]],
        })

        if existing:
            # Update existing alert
            frappe.db.set_value("Stock Alert", existing, {
                "current_stock": int(stock),
                "daily_sales_rate": item.daily_rate,
                "weekly_revenue": item.weekly_revenue,
                "alert_date": today(),
            })
        else:
            # Create new alert
            doc = frappe.get_doc({
                "doctype": "Stock Alert",
                "alert_date": today(),
                "item_code": item.item_code,
                "item_name": item.item_name,
                "vendor": item.vendor or "",
                "current_stock": int(stock),
                "daily_sales_rate": item.daily_rate,
                "weekly_revenue": item.weekly_revenue,
                "is_best_seller": 1 if item.daily_rate >= 3 else 0,
            })
            doc.insert(ignore_permissions=True)
            alerts_created += 1

    frappe.db.commit()
    frappe.logger().info(f"Growth Engine: Created {alerts_created} stock alerts")
