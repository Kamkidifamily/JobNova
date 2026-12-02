import logging
from django.conf import settings
logger = logging.getLogger(__name__)

def send_recovery_sms(phone, code):
    from twilio.rest import Client
    if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_FROM_NUMBER]):
        logger.warning("SMS recovery requested but Twilio is not configured.")
        return False
    Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN).messages.create(
        body=f"Your KaziNova password recovery code is {code}. It expires in 10 minutes.",
        from_=settings.TWILIO_FROM_NUMBER,
        to=phone,
    )
    return True
