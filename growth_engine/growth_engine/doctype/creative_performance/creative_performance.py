import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, today


class CreativePerformance(Document):
    def before_save(self):
        if self.impressions and self.clicks:
            self.ctr = (self.clicks / self.impressions) * 100

        if self.purchases and self.spend_mad:
            self.cpa_mad = self.spend_mad / self.purchases

        if self.spend_mad and self.spend_mad > 0:
            # ROAS needs revenue - estimate from purchases * AOV
            # This will be updated by the sync job with real data
            pass

        if self.first_seen and self.last_active:
            self.days_active = date_diff(self.last_active, self.first_seen)

        # Auto-detect fatigue
        if self.frequency and self.frequency > 3.0:
            self.fatigue_score = min(100, (self.frequency - 1.5) * 20)
            if self.fatigue_score > 60:
                self.creative_status = "Fatigued"
        elif self.ctr and self.ctr < 1.0 and self.impressions and self.impressions > 10000:
            self.fatigue_score = 70
            self.creative_status = "Fatigued"

        # Winner detection
        if self.roas and self.roas >= 8 and self.creative_status != "Fatigued":
            self.creative_status = "Winner"
