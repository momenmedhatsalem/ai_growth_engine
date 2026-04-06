"""Scaling Brief Auto-Generator.

Finds campaigns with ROAS > threshold and auto-generates
scaling briefs with recommended budgets and creative info.

Runs daily at 10 AM.
"""

import frappe
from frappe.utils import today


def run():
    """Generate scaling briefs for high-performing campaigns."""
    frappe.logger().info("Growth Engine: Running scaling brief generator")

    settings = frappe.get_single("Growth Settings")
    roas_threshold = settings.roas_scale_threshold or 5.0
    min_daily_spend = 100  # TRY minimum to consider for scaling

    # Find campaigns eligible for scaling
    campaigns = frappe.get_all(
        "Campaign Performance",
        filters={
            "scaling_status": "Scale",
            "spend_try": [">", min_daily_spend],
        },
        fields=[
            "name", "campaign_name", "platform", "spend_try", "spend_mad",
            "real_roas", "pixel_roas", "real_cpa_mad", "pixel_purchases",
            "real_deliveries", "best_creative_url", "best_headline", "best_body_copy",
        ],
        order_by="real_roas desc",
    )

    briefs_created = 0

    for campaign in campaigns:
        # Skip if brief already exists for this campaign (not done)
        existing = frappe.db.exists("Scaling Brief", {
            "campaign": campaign.name,
            "brief_status": ["in", ["Draft", "In Review", "Approved", "Executing"]],
        })

        if existing:
            continue

        roas = campaign.real_roas or campaign.pixel_roas or 0
        if roas < roas_threshold:
            continue

        # Calculate recommended budget (1.5x current, max 2x)
        current_spend = campaign.spend_try or 0
        recommended = min(current_spend * 1.5, current_spend * 2)

        # Estimate expected results
        expected_purchases = int(
            (recommended / current_spend) * (campaign.pixel_purchases or 0)
        ) if current_spend > 0 else 0

        # Generate action items
        actions = []

        if campaign.best_creative_url:
            actions.append({
                "action_description": f"Duplicate winning creative and create 2-3 variations",
                "status": "Pending",
            })

        actions.extend([
            {
                "action_description": f"Increase daily budget from {current_spend:.0f} TRY to {recommended:.0f} TRY",
                "status": "Pending",
            },
            {
                "action_description": "Monitor CPA for 48h after budget increase — pause if CPA rises >30%",
                "status": "Pending",
            },
            {
                "action_description": "Test new audience segments (lookalike from delivered customers)",
                "status": "Pending",
            },
        ])

        # Create brief
        doc = frappe.get_doc({
            "doctype": "Scaling Brief",
            "campaign": campaign.name,
            "brief_date": today(),
            "current_spend_try": current_spend,
            "current_spend_mad": campaign.spend_mad,
            "current_roas": roas,
            "current_cpa_mad": campaign.real_cpa_mad,
            "current_purchases": campaign.pixel_purchases,
            "recommended_spend_try": recommended,
            "expected_roas": roas * 0.9,  # Conservative estimate (slight drop on scale)
            "expected_purchases": expected_purchases,
            "best_creative_url": campaign.best_creative_url,
            "best_headline": campaign.best_headline,
            "best_body_copy": campaign.best_body_copy,
            "brief_status": "Draft",
            "actions": actions,
        })

        doc.insert(ignore_permissions=True)
        briefs_created += 1

    frappe.db.commit()
    frappe.logger().info(f"Growth Engine: Created {briefs_created} scaling briefs")


    if briefs_created > 0:
        frappe.sendmail(
            recipients=["admin@justyol.com"],
            subject=f"Growth Engine: {briefs_created} new scaling briefs ready for review",
            message=f"""
            <h3>{briefs_created} campaigns are ready for scaling!</h3>
            <p>Review the briefs at: <a href="/app/scaling-brief?brief_status=Draft">Scaling Briefs</a></p>
            """,
        )
