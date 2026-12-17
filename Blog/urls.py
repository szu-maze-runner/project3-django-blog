"""
URL configuration for the Blog project.

The admin site is kept at /admin/; everything else is delegated to the
`blogs` app so that each app owns its own routes.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('blogs.urls')),
]
