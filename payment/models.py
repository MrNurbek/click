from django.db import models
from decimal import Decimal

class Transaction(models.Model):
    class PaymentType(models.TextChoices):
        CLICK = "click", "Click"

    class StatusType(models.TextChoices):
        PENDING  = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        CANCELED = "canceled", "Canceled"

    # Click tomonni merchant_trans_id sifatida siz berasiz (buyurtma ID)
    id = models.CharField(max_length=64, primary_key=True)  # merchant_trans_id
    payment_type = models.CharField(max_length=16, choices=PaymentType.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=16, choices=StatusType.choices, default=StatusType.PENDING)
    remote_id = models.CharField(max_length=64, blank=True, null=True)  # click_trans_id

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.id} ({self.payment_type}) {self.amount} {self.status}"

    def success_process(self):
        """
        To'lov tasdiqlangandan keyin biznes-logika:
        - buyurtmani tasdiqlash
        - balansni to'ldirish
        - email/sms yuborish va h.k.
        """
        if self.status != self.StatusType.ACCEPTED:
            self.status = self.StatusType.ACCEPTED
            self.save(update_fields=['status'])


class MerchantRequestLog(models.Model):
    provider = models.CharField(max_length=32)  # 'click'
    path = models.CharField(max_length=255)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)



