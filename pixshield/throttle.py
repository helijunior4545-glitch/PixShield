from datetime import timedelta
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.db import transaction
from .models import LoginThrottle

LIMIT=8
WINDOW=timedelta(minutes=10)

def reserve(username, address):
    # Account and direct peer pair; never trust arbitrary forwarded headers.
    key=salted_hmac("pixshield.login",username.casefold()+"\0"+address,algorithm="sha256").hexdigest()
    now=timezone.now()
    with transaction.atomic():
        row,_=LoginThrottle.objects.select_for_update().get_or_create(key=key,defaults={"expires_at":now+WINDOW})
        if row.expires_at<=now:
            row.attempts=0
            row.expires_at=now+WINDOW
        if row.attempts>=LIMIT:
            return False
        row.attempts+=1
        row.save(update_fields=["attempts","expires_at"])
        return True
