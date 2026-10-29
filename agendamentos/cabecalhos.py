"""Cabeçalhos de segurança que o Django não põe sozinho"""

# O sistema não usa câmera, microfone, localização, pagamentos nem sensores. Este cabeçalho avisa o
# navegador para recusar esses recursos, mesmo que algum script de fora tente usá-los.
POLITICA_DE_RECURSOS = ', '.join(f'{recurso}=()' for recurso in (
    'camera', 'microphone', 'geolocation', 'payment', 'usb', 'serial', 'bluetooth', 'midi',
    'accelerometer', 'gyroscope', 'magnetometer', 'display-capture', 'browsing-topics',
))


class CabecalhosDeSegurancaMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta.headers.setdefault('Permissions-Policy', POLITICA_DE_RECURSOS)
        return resposta
