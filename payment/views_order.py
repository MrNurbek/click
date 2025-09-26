# apps/payment/views_order.py
import hashlib, datetime
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from payment.models import Transaction

def _now_str():
    # Click odatda "YYYY-MM-DD HH:MM:SS" kabi formatni qabul qiladi
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def _build_shop_sign(merchant_id, service_id, secret_key, order_id, amount, sign_time):
    """
    SHOP (front) IMZOSI:
    Eslatma: aynan qaysi tartibda qoʻshish kabinetdagi Shop API hujjatida BERILGAN.
    Koʻp hollarda quyidagi tartib ishlatiladi (namuna):
      token = merchant_id + service_id + secret_key + order_id + amount + sign_time
      SIGN_STRING = md5(token).hexdigest()
    Agar sizning kabinet hujjatingizda qo‘shimcha maydonlar bo‘lsa, shu yerda tartibni moslang.
    """
    raw = f"{merchant_id}{service_id}{secret_key}{order_id}{amount}{sign_time}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()

@csrf_exempt
@require_POST
def create_order(request):
    # 1) Frontdan keladigan maydonlar (masalan, product_id yoki summa):
    #   - Agar summa BEKENDda aniq bo'lsa (masalan, mahsulotdan), frontdan olish shart emas.
    amount = request.POST.get("amount", "99000")  # so'm
    # 2) Unikal order_id generatsiya (o'zingizcha yaxshilab generatsiya qiling)
    order_id = f"ORD-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"

    # 3) Transaction yaratish (PENDING)
    Transaction.objects.create(
        id=order_id,
        amount=amount,
        payment_type=Transaction.PaymentType.CLICK,
        status=Transaction.StatusType.PENDING
    )

    # 4) Shop form parametrlari
    merchant_id  = settings.PAYMENT_CREDENTIALS["click"]["merchant_id"]
    service_id   = settings.PAYMENT_CREDENTIALS["click"]["service_id"]
    secret_key   = settings.PAYMENT_CREDENTIALS["click"]["secret_key"]
    sign_time    = _now_str()
    sign_string  = _build_shop_sign(merchant_id, service_id, secret_key, order_id, amount, sign_time)

    data = {
        "MERCHANT_ID": merchant_id,
        "MERCHANT_SERVICE_ID": service_id,
        "MERCHANT_TRANS_ID": order_id,
        "MERCHANT_TRANS_AMOUNT": str(amount),
        "SIGN_TIME": sign_time,
        "SIGN_STRING": sign_string,

        # ixtiyoriy: qaytish URL’lari (agar kabinet Shop API’da shart bo‘lsa)
        # "RETURN_URL": "https://sizning-frontend.com/payment/success",
        # "CANCEL_URL": "https://sizning-frontend.com/payment/cancel",
    }
    return JsonResponse({"ok": True, "form": data})
