from django.test import TestCase

from unittest.mock import patch


from .models import Category, Combination, Keyword, News, OutboxEvent, Source
from .services import save_news_item
from .tasks import MAX_ATTEMPTS, dispatch_outbox


class OutboxTests(TestCase):
    def setUp(self):
        self.source = Source.objects.create(name="Lent", url="https://lent.az")
        self.category = Category.objects.create(name="Siyasət")
        self.keyword = Keyword.objects.create(word="Bakı")

    def news_data(self, url="https://lent.az/1"):
        from django.utils import timezone
        return {
            "url": url,
            "title": "Bakıda qar yağdı",
            "content": "Mətn",
            "published_date": timezone.now(),
            "source": self.source,
            "category": self.category,
        }

    # 1. Yazma: xəbər, birləşmə və outbox birlikdə yaranır
    def test_save_creates_news_combination_and_pending_event(self):
        save_news_item(self.news_data(), [self.keyword])

        self.assertEqual(News.objects.count(), 1)
        self.assertEqual(Combination.objects.count(), 1)
        event = OutboxEvent.objects.get()
        self.assertEqual(event.status, "pending")
        self.assertEqual(event.event_type, "news_matched")

    # 2. Tranzaksiya: birləşmə xəta versə, xəbər də yazılmamalıdır
    def test_failure_rolls_back_everything(self):
        with patch.object(Combination.objects, "create", side_effect=RuntimeError("xəta")):
            with self.assertRaises(RuntimeError):
                save_news_item(self.news_data(), [self.keyword])

        self.assertEqual(News.objects.count(), 0)
        self.assertEqual(OutboxEvent.objects.count(), 0)

    # 3. Göndərmə: bildiriş gedir, hadisə "sent" olur
    @patch("news.tasks.send_email_notification")
    def test_dispatch_sends_and_marks_sent(self, mock_send):
        save_news_item(self.news_data(), [self.keyword])

        dispatch_outbox()

        self.assertEqual(mock_send.call_count, 1)
        event = OutboxEvent.objects.get()
        self.assertEqual(event.status, "sent")
        self.assertIsNotNone(event.sent_at)
        self.assertTrue(Combination.objects.get().notified)

    # 4. Təkrar göndərmə: ikinci dəfə heç nə göndərilməməlidir
    @patch("news.tasks.send_email_notification")
    def test_dispatch_twice_does_not_duplicate(self, mock_send):
        save_news_item(self.news_data(), [self.keyword])

        dispatch_outbox()
        dispatch_outbox()

        self.assertEqual(mock_send.call_count, 1)

    # 5. Xəta: attempts artır, limitə çatanda "failed" olur
    @patch("news.tasks.handle_news_matched", side_effect=Exception("e-poçt xətası"))
    def test_error_increments_attempts_then_fails(self, _mock):
        save_news_item(self.news_data(), [self.keyword])

        for _ in range(MAX_ATTEMPTS):
            dispatch_outbox()

        event = OutboxEvent.objects.get()
        self.assertEqual(event.attempts, MAX_ATTEMPTS)
        self.assertEqual(event.status, "failed")
        self.assertIn("e-poçt xətası", event.last_error)
