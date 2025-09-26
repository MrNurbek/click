from decimal import Decimal, ROUND_HALF_UP
from django.utils.translation import gettext_lazy as _
from payment.models import Transaction

class ClickProvider:
    def __init__(self, data):
        self.data = data
        self.click_trans_id = data.get("click_trans_id")
        self.service_id = data.get("service_id")
        self.click_paydoc_id = data.get("click_paydoc_id")
        self.order_id = data.get("merchant_trans_id")
        self.amount = data.get("amount")
        self.action = data.get("action")
        self.error = data.get("error")
        self.error_note = data.get("error_note")
        self.sign_time = data.get("sign_time")
        self.sign_string = data.get("sign_string")
        self.merchant_prepare_id = data.get("merchant_prepare_id") if int(self.action) == 1 else ""

        self.success_response = {"error": "0", "error_note": "Success"}
        self.transaction = None

    def _get_tx(self):
        return Transaction.objects.get(id=self.order_id, payment_type=Transaction.PaymentType.CLICK)

    def _amount_equal(self, left, right):
        L = Decimal(str(left)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        R = Decimal(str(right)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return L == R

    def prepare(self):
        if int(self.action) != 0:
            return {"error": "-3", "error_note": _("Action not found")}
        # buyurtma oldindan yaratilgan bo'lishi kerak
        try:
            tx = self._get_tx()
        except Transaction.DoesNotExist:
            return {"error": "-5", "error_note": _("Order does not exist")}

        if tx.status == Transaction.StatusType.ACCEPTED:
            return {"error": "-4", "error_note": _("Already paid")}
        if tx.status in [Transaction.StatusType.CANCELED, Transaction.StatusType.REJECTED]:
            return {"error": "-9", "error_note": _("Transaction cancelled or failed")}

        if not self._amount_equal(self.amount, tx.amount):
            return {"error": "-2", "error_note": _("Incorrect parameter amount")}

        tx.remote_id = str(self.click_trans_id)
        tx.save(update_fields=['remote_id'])
        self.transaction = tx
        return self.success_response

    def complete(self):
        if int(self.action) != 1:
            return {"error": "-3", "error_note": _("Action not found")}
        try:
            tx = self._get_tx()
        except Transaction.DoesNotExist:
            return {"error": "-5", "error_note": _("Order does not exist")}

        if str(tx.remote_id) != str(self.click_trans_id):
            return {"error": "-8", "error_note": _("Transaction ID not match")}

        if tx.status == Transaction.StatusType.ACCEPTED:
            return {"error": "-4", "error_note": _("Already paid")}
        if tx.status in [Transaction.StatusType.CANCELED, Transaction.StatusType.REJECTED]:
            return {"error": "-9", "error_note": _("Transaction cancelled or failed")}

        if not self._amount_equal(self.amount, tx.amount):
            return {"error": "-2", "error_note": _("Incorrect parameter amount")}

        self.transaction = tx
        return self.success_response
