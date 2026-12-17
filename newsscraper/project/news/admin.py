from django.contrib import admin
from .models import Category, Combination, Keyword, News, NewsArchive, Source

admin.site.register(Source)
admin.site.register(Category)
admin.site.register(NewsArchive)
admin.site.register(Keyword)


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "source", "published_date"]
    list_filter = ["category", "source"]
    search_fields = ["title"]

@admin.register(Combination)
class CombinationAdmin(admin.ModelAdmin):
    list_display = ["keyword", "news_id", "news", "created_at"]
    list_filter = ["keyword"]