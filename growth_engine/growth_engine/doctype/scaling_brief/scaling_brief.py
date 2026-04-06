import frappe
from frappe.model.document import Document


class ScalingBrief(Document):
    def before_save(self):
        rate = self.get_try_to_mad_rate()

        if rate and rate > 0:
            if self.current_spend_try:
                self.current_spend_mad = self.current_spend_try / rate
            if self.recommended_spend_try:
                self.recommended_spend_mad = self.recommended_spend_try / rate

        if self.current_spend_try and self.current_spend_try > 0 and self.recommended_spend_try:
            self.budget_increase_pct = (
                (self.recommended_spend_try - self.current_spend_try)
                / self.current_spend_try
                * 100
            )

    def get_try_to_mad_rate(self):
        try:
            return frappe.db.get_single_value("Growth Settings", "try_to_mad_rate") or 4.6
        except Exception:
            return 4.6
