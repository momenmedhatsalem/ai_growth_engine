app_name = "growth_engine"
app_title = "Growth Engine"
app_publisher = "Justyol Group"
app_description = "Automated Ad Analytics, Campaign Optimization & Scaling Intelligence"
app_email = "admin@justyol.com"
app_license = "MIT"
app_icon = "octicon octicon-rocket"
app_color = "#1a73e8"

app_include_css = ["/assets/growth_engine/css/growth.css"]
app_include_js = ["/assets/growth_engine/js/growth.js"]

website_route_rules = [
    {"from_route": "/growth", "to_route": "growth-dashboard"},
]

# Scheduled Jobs
scheduler_events = {
    "cron": {
        # Daily data sync - 6 AM Morocco time
        "0 6 * * *": [
            "growth_engine.jobs.daily_sync.run"
        ],
        # Stock alerts - 8 AM
        "0 8 * * *": [
            "growth_engine.jobs.stock_alerts.run"
        ],
        # Scaling brief generator - 10 AM
        "0 10 * * *": [
            "growth_engine.jobs.scaling_briefs.run"
        ],
        # Campaign sync - every 6 hours
        "0 */6 * * *": [
            "growth_engine.jobs.campaign_sync.run"
        ],
        # Creative fatigue check - Sunday 9 AM
        "0 9 * * 0": [
            "growth_engine.jobs.creative_fatigue.run"
        ],
    }
}

# DocType JS overrides
doctype_js = {}

# Permissions
has_permission = {}

fixtures = []
