from django.contrib import admin
from .models import Game, Platform


@admin.register(Platform)
class PlatformAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ("title", "platform", "price", "condition", "quantity")
    list_filter = ("condition", "platform")
    search_fields = ("title",)