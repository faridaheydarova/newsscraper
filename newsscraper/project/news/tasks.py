import smtplib

import requests
from celery import shared_task

from .notifications import send_email_notification
from .services import save_news
from .telegram import TelegramError, send_notifications

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from .models import Combination, OutboxEvent


@shared_task(
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    max_retries=3,
)
def scrape_site(site_name):
    # Bildirişləri dispatch_outbox göndərir, burada birbaşa çağırmırıq
    return save_news(site_name)


@shared_task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=30,
    retry_jitter=False,
    max_retries=5,
)
def notify_email():
    return send_email_notification()


@shared_task(
    autoretry_for=(TelegramError,),
    retry_backoff=30,
    retry_jitter=False,
    max_retries=5,
)
def notify_telegram():
    return send_notifications()

MAX_ATTEMPTS = 5

@shared_task
def dispatch_outbox(batch_size=50):
    events = list(
        OutboxEvent.objects.filter(status="pending", attempts__lt=MAX_ATTEMPTS)[:batch_size]
    )
    for event in events:
        try:
            with transaction.atomic():
                if event.event_type == "news_matched":
                    handle_news_matched(event.payload["combination_ids"])
                event.status = "sent"
                event.sent_at = timezone.now()
                event.save(update_fields=["status", "sent_at"])
        except Exception as exc:
            event.attempts += 1
            event.last_error = str(exc)[:1000]
            if event.attempts >= MAX_ATTEMPTS:
                event.status = "failed"
            event.save(update_fields=["attempts", "last_error", "status"])


def handle_news_matched(combination_ids):
    # Bu funksiyalar yalnız göndərilməmiş birləşmələri götürür və göndərdikdən sonra
    # notified/telegram_notified bayraqlarını qoyur, ona görə təkrar çağırış ikiqat göndərmir.
    send_email_notification()
    send_notifications()