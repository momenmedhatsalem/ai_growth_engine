"""Daily Performance Sync Job.

Pulls data from Meta Ads, TikTok Ads, Google Ads, Shopify, and ERPNext
to create a Daily Performance Snapshot record.

Runs daily at 6 AM Morocco time via scheduler.
"""

import frappe
from frappe.utils import add_days, today, nowdate, getdate
import json
import requests


def run():
    """Main entry point for the daily sync job."""
    frappe.logger().info("Growth Engine: Starting daily sync")

    settings = frappe.get_single("Growth Settings")
    rate = settings.try_to_mad_rate or 4.6
    sync_date = add_days(today(), -1)  # Yesterday's data

    # Skip if already synced
    if frappe.db.exists("Daily Performance Snapshot", {"date": sync_date}):
        frappe.logger().info(f"Growth Engine: Snapshot for {sync_date} already exists, skipping")
        return

    data = {
        "doctype": "Daily Performance Snapshot",
        "date": sync_date,
    }

    # 1. Meta Ads
    meta_data = sync_meta_ads(settings, sync_date)
    data.update(meta_data)

    # 2. TikTok Ads
    tiktok_data = sync_tiktok_ads(settings, sync_date)
    data.update(tiktok_data)

    # 3. Shopify Orders
    shopify_data = sync_shopify_orders(sync_date)
    data.update(shopify_data)

    # 4. ERPNext Operations
    erpnext_data = sync_erpnext_ops(sync_date)
    data.update(erpnext_data)

    # Create snapshot (before_save will calculate derived fields)
    doc = frappe.get_doc(data)
    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    frappe.logger().info(f"Growth Engine: Daily snapshot created for {sync_date}")

    # Send notification
    notify_daily_summary(doc, settings)


def sync_meta_ads(settings, sync_date):
    """Pull Meta Ads spend and purchases for all accounts."""
    total_spend = 0
    total_purchases = 0

    account_ids = [
        a.strip() for a in (settings.meta_account_ids or "").split(",") if a.strip()
    ]

    for account_id in account_ids:
        try:
            # Use Frappe's API to call Meta
            # This will be replaced with direct API calls in production
            result = frappe.call(
                "growth_engine.api.meta.get_account_insights",
                account_id=account_id,
                date=sync_date,
            )
            if result:
                total_spend += float(result.get("spend", 0))
                total_purchases += int(result.get("purchases", 0))
        except Exception as e:
            frappe.logger().error(f"Growth Engine: Meta sync error for {account_id}: {e}")

    return {
        "meta_spend_try": total_spend,
        "meta_purchases": total_purchases,
    }


def sync_tiktok_ads(settings, sync_date):
    """Pull TikTok Ads spend and purchases."""
    total_spend = 0
    total_purchases = 0

    advertiser_ids = [
        a.strip() for a in (settings.tiktok_advertiser_ids or "").split(",") if a.strip()
    ]

    for adv_id in advertiser_ids:
        try:
            result = frappe.call(
                "growth_engine.api.tiktok.get_advertiser_insights",
                advertiser_id=adv_id,
                date=sync_date,
            )
            if result:
                total_spend += float(result.get("spend", 0))
                total_purchases += int(result.get("purchases", 0))
        except Exception as e:
            frappe.logger().error(f"Growth Engine: TikTok sync error for {adv_id}: {e}")

    return {
        "tiktok_spend_try": total_spend,
        "tiktok_purchases": total_purchases,
    }


def sync_shopify_orders(sync_date):
    """Count Shopify orders and revenue for the date."""
    try:
        orders = frappe.db.sql("""
            SELECT
                COUNT(*) as order_count,
                COALESCE(SUM(grand_total), 0) as total_revenue
            FROM `tabSales Order`
            WHERE transaction_date = %s
            AND docstatus = 1
            AND company = 'Justyol Morocco'
        """, sync_date, as_dict=True)

        if orders:
            return {
                "shopify_orders": orders[0].order_count or 0,
                "shopify_revenue": orders[0].total_revenue or 0,
            }
    except Exception as e:
        frappe.logger().error(f"Growth Engine: Shopify sync error: {e}")

    return {"shopify_orders": 0, "shopify_revenue": 0}


def sync_erpnext_ops(sync_date):
    """Get ERPNext operations data for the date."""
    try:
        statuses = frappe.db.sql("""
            SELECT
                custom_sales_status,
                custom_logistics_status,
                COUNT(*) as cnt
            FROM `tabSales Order`
            WHERE transaction_date = %s
            AND company = 'Justyol Morocco'
            GROUP BY custom_sales_status, custom_logistics_status
        """, sync_date, as_dict=True)

        confirmed = 0
        delivered = 0
        cancelled = 0
        shipped = 0
        failed = 0
        exceptions = 0

        for row in statuses:
            sales = row.custom_sales_status or ""
            logistics = row.custom_logistics_status or ""
            cnt = row.cnt

            if sales == "Confirmed":
                confirmed += cnt
            if sales == "Cancelled":
                cancelled += cnt
            if logistics == "Delivered":
                delivered += cnt
            if logistics in ("Shipped", "In Transit", "Out for Delivery"):
                shipped += cnt
            if logistics == "Failed Attempt":
                failed += cnt
            if logistics == "Exception":
                exceptions += cnt

        return {
            "erpnext_confirmed": confirmed,
            "erpnext_shipped": shipped,
            "erpnext_delivered": delivered,
            "erpnext_cancelled": cancelled,
            "erpnext_failed": failed,
            "erpnext_exceptions": exceptions,
        }
    except Exception as e:
        frappe.logger().error(f"Growth Engine: ERPNext ops sync error: {e}")

    return {}


def notify_daily_summary(doc, settings):
    """Send a notification with the daily summary."""
    try:
        subject = f"Growth Engine Daily: {doc.date} | ROAS {(doc.blended_roas or 0):.1f}x | {doc.shopify_orders or 0} orders"
        message = f"""
        <h3>Daily Performance Summary — {doc.date}</h3>
        <table style="border-collapse:collapse;width:100%">
            <tr><td><strong>Orders:</strong></td><td>{doc.shopify_orders or 0}</td></tr>
            <tr><td><strong>Revenue:</strong></td><td>{(doc.shopify_revenue or 0):,.0f} MAD</td></tr>
            <tr><td><strong>Ad Spend:</strong></td><td>{(doc.total_spend_mad or 0):,.0f} MAD</td></tr>
            <tr><td><strong>ROAS:</strong></td><td>{(doc.blended_roas or 0):.2f}x</td></tr>
            <tr><td><strong>Delivery Rate:</strong></td><td>{(doc.delivery_rate or 0):.1f}%</td></tr>
            <tr><td><strong>Cancellation Rate:</strong></td><td>{(doc.cancellation_rate or 0):.1f}%</td></tr>
        </table>
        """

        frappe.sendmail(
            recipients=["admin@justyol.com"],
            subject=subject,
            message=message,
        )
    except Exception as e:
        frappe.logger().error(f"Growth Engine: Notification error: {e}")
