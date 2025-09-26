import hashlib
from django.conf import settings

def click_authenticate(request):
    """
    Click prepare/complete imzosini tekshirish.
    action=1 bo'lsa merchant_prepare_id ham token tarkibida bo'ladi.
    """
    post = request.data if hasattr(request, 'data') else request.POST
    click_trans_id = post.get("click_trans_id")
    service_id = post.get("service_id")
    order_id = post.get("merchant_trans_id")
    amount = post.get("amount")
    action = post.get("action")
    sign_time = post.get("sign_time")
    sign_string = post.get("sign_string")
    merchant_prepare_id = post.get("merchant_prepare_id") if str(action) == "1" else ""

    # majburiy: service_id mos bo'lsin
    if str(service_id) != str(settings.PAYMENT_CREDENTIALS["click"]["service_id"]):
        return False

    # token
    raw = f"{click_trans_id}{service_id}{settings.PAYMENT_CREDENTIALS['click']['secret_key']}" \
          f"{order_id}{merchant_prepare_id}{amount}{action}{sign_time}"
    token = hashlib.md5(raw.encode("utf-8")).hexdigest()

    return token == sign_string
