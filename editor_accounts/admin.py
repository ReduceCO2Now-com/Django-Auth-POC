from django.contrib import admin

from .models import EditorProfile, Locale


@admin.register(Locale)
class LocaleAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")
    ordering = ("code",)


@admin.register(EditorProfile)
class EditorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "get_locales", "created_at")
    search_fields = ("user__username", "user__email", "locales__code", "locales__name")
    filter_horizontal = ("locales",)
    ordering = ("user__username",)

    def get_locales(self, obj):
        return ", ".join(locale.code for locale in obj.locales.all())

    get_locales.short_description = "Locales"