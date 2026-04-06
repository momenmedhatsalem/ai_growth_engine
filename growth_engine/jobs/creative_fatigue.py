"""Creative Fatigue Detection.

Weekly analysis of creative performance to detect fatigue
and recommend refreshing.

Runs weekly on Sunday at 9 AM.
"""

import frappe
from frappe.utils import today


def run():
    """Detect fatigued creatives and flag for refresh."""
    frappe.logger().info("Growth Engine: Running creative fatigue detection")

    fatigued = frappe.get_all(
        "Creative Performance",
        filters={
            "creative_status": ["in", ["Winner", "Active", "Testing"]],
        },
        fields=["name", "headline", "frequency", "ctr", "impressions", "days_active", "fatigue_score"],
    )

    fatigued_count = 0

    for creative in fatigued:
        score = 0

        # High frequency = fatigue
        if creative.frequency and creative.frequency > 3.0:
            score += (creative.frequency - 1.5) * 15

        # Low CTR with high impressions
        if creative.ctr and creative.ctr < 1.5 and creative.impressions and creative.impressions > 50000:
            score += 30

        # Long running (>21 days)
        if creative.days_active and creative.days_active > 21:
            score += min(30, (creative.days_active - 14) * 2)

        score = min(100, score)

        if score > 50:
            frappe.db.set_value("Creative Performance", creative.name, {
                "fatigue_score": score,
                "creative_status": "Fatigued",
            })
            fatigued_count += 1
        else:
            frappe.db.set_value("Creative Performance", creative.name, {
                "fatigue_score": score,
            })

    frappe.db.commit()

    if fatigued_count > 0:
        frappe.sendmail(
            recipients=["admin@justyol.com"],
            subject=f"Growth Engine: {fatigued_count} creatives need refreshing",
            message=f"""
            <h3>{fatigued_count} creatives are showing fatigue</h3>
            <p>High frequency and/or declining CTR detected.</p>
            <p><a href="/app/creative-performance?creative_status=Fatigued">View fatigued creatives</a></p>
            """,
        )

    frappe.logger().info(f"Growth Engine: Flagged {fatigued_count} fatigued creatives")
