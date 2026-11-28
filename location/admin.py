from django.contrib import admin

from .models import PlaceImage, Places


class PlaceImageInline(admin.TabularInline):
    model = PlaceImage
    extra = 1


@admin.register(Places)
class PlacesAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "featured", "latitude", "longitude")
    list_editable = ("featured",)
    search_fields = ("name", "country")
    inlines = [PlaceImageInline]


admin.site.register(PlaceImage)
