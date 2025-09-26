from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import transaction as db_transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from payment.serializers import ClickPrepareSerializer, ClickCompleteSerializer
from payment.click_auth import click_authenticate
from payment.click_provider import ClickProvider
from payment.models import Transaction

@method_decorator(csrf_exempt, name='dispatch')  # Click serverdan keladi, CSRF emas
class ClickPrepareAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        if not click_authenticate(request):
            return Response({"error": "-1", "error_note": "SIGN CHECK FAILED!"})
        ser = ClickPrepareSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        with db_transaction.atomic():
            provider = ClickProvider(ser.validated_data)
            resp = provider.prepare()

        # javobni to'ldirish
        result = dict(resp)
        result["click_trans_id"] = ser.validated_data.get("click_trans_id")
        result["merchant_trans_id"] = ser.validated_data.get("merchant_trans_id")
        if result.get("error") == "0" and provider.transaction:
            result["merchant_prepare_id"] = provider.transaction.id
        else:
            # muvaffaqiyatsiz bo'lsa pending -> rejected qilamiz (ixtiyoriy)
            try:
                tx = Transaction.objects.get(
                    id=ser.validated_data["merchant_trans_id"],
                    payment_type=Transaction.PaymentType.CLICK,
                    status=Transaction.StatusType.PENDING
                )
                tx.status = Transaction.StatusType.REJECTED
                tx.save(update_fields=['status'])
            except Transaction.DoesNotExist:
                pass

        return Response(result)


@method_decorator(csrf_exempt, name='dispatch')
class ClickCompleteAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        if not click_authenticate(request):
            return Response({"error": "-1", "error_note": "SIGN CHECK FAILED!"})
        ser = ClickCompleteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        with db_transaction.atomic():
            provider = ClickProvider(ser.validated_data)
            resp = provider.complete()

        result = dict(resp)
        result["fiscal_items"] = []            # agar soliq/fiskal kerak bo'lsa to'ldirasiz
        result["click_trans_id"] = ser.validated_data.get("click_trans_id")
        result["merchant_trans_id"] = ser.validated_data.get("merchant_trans_id")
        result["merchant_prepare_id"] = ser.validated_data.get("merchant_prepare_id")
        result["merchant_confirm_id"] = ser.validated_data.get("merchant_prepare_id")

        if result.get("error") == "0":
            tx = provider.transaction
            tx.success_process()
            return Response(result)

        # xato bo'lsa pending->rejected (ixtiyoriy)
        try:
            tx = Transaction.objects.get(
                id=ser.validated_data["merchant_trans_id"],
                payment_type=Transaction.PaymentType.CLICK,
                status=Transaction.StatusType.PENDING
            )
            tx.status = Transaction.StatusType.REJECTED
            tx.save(update_fields=['status'])
        except Transaction.DoesNotExist:
            pass

        return Response(result)
