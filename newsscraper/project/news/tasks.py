import smtplib

import requests
from celery import shared_task

from .notifications import send_email_notification
from .services import save_news
from .telegram import TelegramError, send_notifications

@shared_task(
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    max_retries=3,
)
def scrape_site(site_name):
    created_count = save_news(site_name)
    notify_email.delay()
    notify_telegram.delay()
    return created_count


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