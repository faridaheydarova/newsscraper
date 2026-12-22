from django.contrib import admin

from .models import (
    Category,
    Combination,
    Keyword,
    KeywordAlias,
    News,
    NewsArchive,
    OutboxEvent,
    Source,
)


admin.site.register(Source)
admin.site.register(Category)
admin.site.register(NewsArchive)


class KeywordAliasInline(admin.TabularInline):
    model = KeywordAlias
    extra = 3


@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display = ["word"]
    inlines = [KeywordAliasInline]


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "source", "published_date"]
    list_filter = ["category", "source"]
    search_fields = ["title"]


@admin.register(Combination)
class CombinationAdmin(admin.ModelAdmin):
    list_display = ["keyword", "news_id", "news", "created_at"]
    list_filter = ["keyword"]


@admin.register(OutboxEvent)
class OutboxEventAdmin(admin.ModelAdmin):
    list_display = ["id", "event_type", "status", "attempts", "created_at", "sent_at"]
    list_filter = ["status", "event_type"]
    readonly_fields = ["payload", "last_error", "created_at", "sent_at"]