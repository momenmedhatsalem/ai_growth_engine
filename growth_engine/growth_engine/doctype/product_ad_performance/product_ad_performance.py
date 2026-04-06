import frappe
from frappe.model.document import Document


class ProductAdPerformance(Document):
    def before_save(self):
        self.calculate_delivery_rate()
        self.calculate_product_roas()
        self.calculate_days_of_stock()
        self.auto_set_recommendation()

    def calculate_delivery_rate(self):
        if self.total_orders and self.total_orders > 0 and self.delivered_orders is not None:
            self.delivery_rate = (self.delivered_orders / self.total_orders) * 100

    def calculate_product_roas(self):
        if self.ad_spend_attributed and self.ad_spend_attributed > 0 and self.delivered_revenue:
            self.product_roas = self.delivered_revenue / self.ad_spend_attributed

    def calculate_days_of_stock(self):
        if self.total_orders and self.total_orders > 0 and self.current_stock:
            daily_sales = self.total_orders / 30  # 30-day window
            if daily_sales > 0:
                self.days_of_stock = self.current_stock / daily_sales

    def auto_set_recommendation(self):
        roas = self.product_roas or 0
        stock_days = self.days_of_stock or 0

        if stock_days < 5 and stock_days > 0:
            self.recommendation = "Reduce"
            self.recommendation_reason = f"Low stock ({stock_days:.0f} days remaining). Reduce ad spend until restocked."
        elif roas >= 5:
            self.recommendation = "Push"
            self.recommendation_reason = f"High ROAS ({roas:.1f}x). Increase ad spend."
        elif roas >= 2:
            self.recommendation = "Maintain"
            self.recommendation_reason = f"Acceptable ROAS ({roas:.1f}x). Keep current spend."
        elif roas > 0:
            self.recommendation = "Stop Ads"
            self.recommendation_reason = f"Low ROAS ({roas:.1f}x). Pause advertising and review."
