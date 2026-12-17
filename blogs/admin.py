"""19-1: register BlogPost so a superuser can write posts on the admin site."""
from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'date_added')
    list_filter = ('owner', 'date_added')
    search_fields = ('title', 'text')
    ordering = ('date_added', 'id')
    # date_added has a default and must not be edited by hand.
    readonly_fields = ('date_added',)
