import frappe
from frappe.model.document import Document


class DailyPerformanceSnapshot(Document):
    def before_save(self):
        rate = self.get_try_to_mad_rate()
        self.convert_currencies(rate)
        self.calculate_totals()
        self.calculate_kpis()
        self.calculate_cpas()

    def get_try_to_mad_rate(self):
        try:
            return frappe.db.get_single_value("Growth Settings", "try_to_mad_rate") or 4.6
        except Exception:
            return 4.6

    def convert_currencies(self, rate):
        if rate and rate > 0:
            if self.meta_spend_try:
                self.meta_spend_mad = self.meta_spend_try / rate
            if self.tiktok_spend_try:
                self.tiktok_spend_mad = self.tiktok_spend_try / rate

    def calculate_totals(self):
        self.total_spend_mad = (
            (self.meta_spend_mad or 0)
            + (self.tiktok_spend_mad or 0)
            + (self.google_spend_mad or 0)
        )

        if self.shopify_orders and self.shopify_orders > 0 and self.shopify_revenue:
            self.aov = self.shopify_revenue / self.shopify_orders

    def calculate_kpis(self):
        if self.total_spend_mad and self.total_spend_mad > 0 and self.shopify_revenue:
            self.blended_roas = self.shopify_revenue / self.total_spend_mad

        total_orders = (
            (self.erpnext_confirmed or 0)
            + (self.erpnext_shipped or 0)
            + (self.erpnext_delivered or 0)
            + (self.erpnext_cancelled or 0)
            + (self.erpnext_failed or 0)
        )

        if total_orders > 0:
            self.delivery_rate = (self.erpnext_delivered or 0) / total_orders * 100
            self.cancellation_rate = (self.erpnext_cancelled or 0) / total_orders * 100

        if self.shopify_orders and self.shopify_orders > 0:
            self.confirmation_rate = (self.erpnext_confirmed or 0) / self.shopify_orders * 100

    def calculate_cpas(self):
        if self.meta_spend_mad and self.meta_purchases and self.meta_purchases > 0:
            self.meta_cpa_mad = self.meta_spend_mad / self.meta_purchases

        if self.tiktok_spend_mad and self.tiktok_purchases and self.tiktok_purchases > 0:
            self.tiktok_cpa_mad = self.tiktok_spend_mad / self.tiktok_purchases
