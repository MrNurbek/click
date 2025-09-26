# apps/payment/views_status.py
from django.http import JsonResponse
from payment.models import Transaction

def order_status(request, order_id):
    try:
        tx = Transaction.objects.get(id=order_id)
        return JsonResponse({"ok": True, "status": tx.status})
    except Transaction.DoesNotExist:
        return JsonResponse({"ok": False, "error": "ORDER_NOT_FOUND"}, status=404)
