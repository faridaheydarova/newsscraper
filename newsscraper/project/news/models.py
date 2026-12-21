from django.db import models

LANGUAGE_CHOICES = [("az", "Azərbaycan"), ("fa", "Fars"), ("ar", "Ərəb")]


class Source(models.Model):
    name = models.CharField(max_length=100)
    url = models.URLField(unique=True)
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES, default="az")

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class News(models.Model):
    url = models.URLField(max_length=500, unique=True)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True, default="")
    content = models.TextField()
    published_date = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name="news")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="news")

    class Meta:
        ordering = ["-published_date"]
        verbose_name_plural = "News"

    def __str__(self):
        return self.title


class NewsArchive(models.Model):
    news = models.OneToOneField(News, on_delete=models.CASCADE, related_name="archive")
    archived_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Arxiv: {self.news.title}"


class Keyword(models.Model):
    word = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.word


class KeywordAlias(models.Model):
    """Açar sözün başqa dildə forması: Bakı → باکو."""
    keyword = models.ForeignKey(Keyword, on_delete=models.CASCADE, related_name="aliases")
    word = models.CharField(max_length=100)
    language = models.CharField(max_length=2, choices=LANGUAGE_CHOICES)

    class Meta:
        verbose_name_plural = "Keyword aliases"
        constraints = [
            models.UniqueConstraint(fields=["keyword", "word"], name="unique_keyword_alias")
        ]

    def __str__(self):
        return f"{self.word} ({self.language})"


class Combination(models.Model):
    keyword = models.ForeignKey(Keyword, on_delete=models.CASCADE, related_name="combinations")
    news = models.ForeignKey(News, on_delete=models.CASCADE, related_name="combinations")
    created_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(default=False)
    telegram_notified = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["keyword", "news"], name="unique_keyword_news")
        ]

    def __str__(self):
        return f"{self.keyword.word} - {self.news_id}"