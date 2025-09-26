from payment.models import MerchantRequestLog

class PaymentLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        if request.path.startswith('/api/payments/click/') and request.method == 'POST':
            try:
                body = request.body.decode('utf-8')
            except Exception:
                body = str(request.body)[:4000]
            MerchantRequestLog.objects.create(
                provider='click',
                path=request.path,
                body=body[:4000],
            )
        return self.get_response(request)
