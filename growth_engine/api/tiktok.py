"""TikTok Ads API integration for Growth Engine."""

import frappe
import requests


TIKTOK_API_URL = "https://business-api.tiktok.com/open_api/v1.3"


def _get_headers():
    settings = frappe.get_single("Growth Settings")
    return {"Access-Token": settings.tiktok_access_token}


@frappe.whitelist()
def get_advertiser_insights(advertiser_id, date):
    """Get advertiser-level spend and conversions for a date."""
    headers = _get_headers()
    if not headers.get("Access-Token"):
        return {}

    url = f"{TIKTOK_API_URL}/report/integrated/get/"
    params = {
        "advertiser_id": advertiser_id,
        "report_type": "BASIC",
        "dimensions": '["stat_time_day"]',
        "data_level": "AUCTION_ADVERTISER",
        "start_date": date,
        "end_date": date,
        "metrics": '["spend","conversion"]',
    }

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        data = resp.json()

        if data.get("code") != 0 or not data.get("data", {}).get("list"):
            return {"spend": 0, "purchases": 0}

        row = data["data"]["list"][0]["metrics"]
        return {
            "spend": float(row.get("spend", 0)),
            "purchases": int(row.get("conversion", 0)),
        }
    except Exception as e:
        frappe.logger().error(f"TikTok API error: {e}")
        return {"spend": 0, "purchases": 0}


@frappe.whitelist()
def get_campaigns_performance(advertiser_id, start_date, end_date):
    """Get campaign-level performance."""
    headers = _get_headers()
    if not headers.get("Access-Token"):
        return []

    url = f"{TIKTOK_API_URL}/report/integrated/get/"
    params = {
        "advertiser_id": advertiser_id,
        "report_type": "BASIC",
        "dimensions": '["campaign_id"]',
        "data_level": "AUCTION_CAMPAIGN",
        "start_date": start_date,
        "end_date": end_date,
        "metrics": '["campaign_name","spend","impressions","clicks","conversion","cost_per_conversion"]',
        "page_size": 200,
    }

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=60)
        data = resp.json()

        if data.get("code") != 0:
            return []

        campaigns = []
        for row in data.get("data", {}).get("list", []):
            dims = row.get("dimensions", {})
            metrics = row.get("metrics", {})
            campaigns.append({
                "campaign_id": dims.get("campaign_id"),
                "campaign_name": metrics.get("campaign_name", ""),
                "objective_type": "",
                "spend": float(metrics.get("spend", 0)),
                "impressions": int(metrics.get("impressions", 0)),
                "clicks": int(metrics.get("clicks", 0)),
                "purchases": int(metrics.get("conversion", 0)),
            })

        return campaigns
    except Exception as e:
        frappe.logger().error(f"TikTok campaigns API error: {e}")
        return []
