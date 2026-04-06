"""Meta Ads API integration for Growth Engine.

These are Frappe whitelisted methods that the scheduled jobs call.
They use the Meta Marketing API to pull campaign and account-level data.
"""

import frappe
import requests


META_GRAPH_URL = "https://graph.facebook.com/v21.0"


def _get_access_token():
    """Get Meta access token from Growth Settings."""
    settings = frappe.get_single("Growth Settings")
    return settings.meta_access_token


@frappe.whitelist()
def get_account_insights(account_id, date):
    """Get account-level spend and purchases for a single date."""
    token = _get_access_token()
    if not token:
        return {}

    url = f"{META_GRAPH_URL}/{account_id}/insights"
    params = {
        "access_token": token,
        "fields": "spend,actions",
        "time_range": f'{{"since":"{date}","until":"{date}"}}',
        "level": "account",
    }

    try:
        resp = requests.get(url, params=params, timeout=30)
        data = resp.json()

        if "data" not in data or not data["data"]:
            return {"spend": 0, "purchases": 0}

        row = data["data"][0]
        spend = float(row.get("spend", 0))

        purchases = 0
        for action in row.get("actions", []):
            if action["action_type"] == "purchase":
                purchases = int(action["value"])
                break

        return {"spend": spend, "purchases": purchases}
    except Exception as e:
        frappe.logger().error(f"Meta API error: {e}")
        return {"spend": 0, "purchases": 0}


@frappe.whitelist()
def get_campaigns_performance(account_id, start_date, end_date):
    """Get campaign-level performance data."""
    token = _get_access_token()
    if not token:
        return []

    url = f"{META_GRAPH_URL}/{account_id}/insights"
    params = {
        "access_token": token,
        "fields": "campaign_id,campaign_name,objective,spend,impressions,clicks,actions",
        "time_range": f'{{"since":"{start_date}","until":"{end_date}"}}',
        "level": "campaign",
        "limit": 500,
    }

    try:
        resp = requests.get(url, params=params, timeout=60)
        data = resp.json()

        if "data" not in data:
            return []

        campaigns = []
        for row in data["data"]:
            purchases = 0
            for action in row.get("actions", []):
                if action["action_type"] == "purchase":
                    purchases = int(action["value"])
                    break

            campaigns.append({
                "campaign_id": row.get("campaign_id"),
                "campaign_name": row.get("campaign_name"),
                "objective": row.get("objective"),
                "spend": float(row.get("spend", 0)),
                "impressions": int(row.get("impressions", 0)),
                "clicks": int(row.get("clicks", 0)),
                "purchases": purchases,
            })

        return campaigns
    except Exception as e:
        frappe.logger().error(f"Meta campaigns API error: {e}")
        return []
