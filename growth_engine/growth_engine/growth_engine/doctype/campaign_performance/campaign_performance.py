import frappe
from frappe.model.document import Document


class CampaignPerformance(Document):
    def before_save(self):
        rate = self.get_try_to_mad_rate()
        self.convert_currencies(rate)
        self.calculate_metrics()
        self.auto_set_scaling_status()

    def get_try_to_mad_rate(self):
        try:
            return frappe.db.get_single_value("Growth Settings", "try_to_mad_rate") or 4.6
        except Exception:
            return 4.6

    def convert_currencies(self, rate):
        if rate and rate > 0:
            if self.spend_try:
                self.spend_mad = self.spend_try / rate

    def calculate_metrics(self):
        # CTR
        if self.impressions and self.impressions > 0 and self.clicks:
            self.ctr = (self.clicks / self.impressions) * 100

        # CPC
        if self.spend_mad and self.clicks and self.clicks > 0:
            self.cpc_mad = self.spend_mad / self.clicks

        # CPA
        if self.pixel_purchases and self.pixel_purchases > 0:
            if self.spend_try:
                self.pixel_cpa_try = self.spend_try / self.pixel_purchases
            if self.spend_mad:
                self.pixel_cpa_mad = self.spend_mad / self.pixel_purchases

        # Real ROAS
        if self.spend_mad and self.spend_mad > 0 and self.real_revenue:
            self.real_roas = self.real_revenue / self.spend_mad

    def auto_set_scaling_status(self):
        """Auto-set status: Scale (>5x) / Maintain (3-5x) / Watch (2-3x) / Pause (<2x)"""
        try:
            scale_threshold = frappe.db.get_single_value("Growth Settings", "roas_scale_threshold") or 5.0
            pause_threshold = frappe.db.get_single_value("Growth Settings", "roas_pause_threshold") or 2.0
        except Exception:
            scale_threshold = 5.0
            pause_threshold = 2.0

        roas = self.real_roas or self.pixel_roas or 0

        if roas >= scale_threshold:
            self.scaling_status = "Scale"
        elif roas >= 3.0:
            self.scaling_status = "Maintain"
        elif roas >= pause_threshold:
            self.scaling_status = "Watch"
        elif roas > 0:
            self.scaling_status = "Pause"
