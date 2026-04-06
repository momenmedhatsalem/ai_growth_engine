import frappe
from frappe.model.document import Document


class StockAlert(Document):
    def before_save(self):
        self.calculate_days_remaining()
        self.calculate_revenue_at_risk()
        self.auto_set_priority()

    def calculate_days_remaining(self):
        if self.daily_sales_rate and self.daily_sales_rate > 0:
            self.days_remaining = self.current_stock / self.daily_sales_rate
        else:
            self.days_remaining = 0

    def calculate_revenue_at_risk(self):
        if self.weekly_revenue and self.days_remaining is not None:
            # Revenue at risk = weekly revenue projected for remaining days
            # If stock runs out, this is the daily revenue * days until restock (assume 14 days)
            daily_revenue = self.weekly_revenue / 7
            restock_lead_days = 14
            if self.days_remaining < restock_lead_days:
                oos_days = restock_lead_days - self.days_remaining
                self.revenue_at_risk = daily_revenue * oos_days

    def auto_set_priority(self):
        try:
            alert_days = frappe.db.get_single_value("Growth Settings", "stock_alert_days") or 7
        except Exception:
            alert_days = 7

        if self.days_remaining is not None:
            if self.days_remaining <= 3 or (self.has_active_ads and self.days_remaining <= 5):
                self.priority = "Critical"
            elif self.days_remaining <= alert_days:
                self.priority = "Warning"
            else:
                self.priority = "Watch"
