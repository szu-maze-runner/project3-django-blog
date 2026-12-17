"""URL patterns owned by the `blogs` app."""
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

app_name = 'blogs'

urlpatterns = [
    path('', views.index, name='index'),
    path('posts/<int:post_id>/', views.post_detail, name='post_detail'),
    path('posts/new/', views.new_post, name='new_post'),
    path('posts/<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('accounts/login/', LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('accounts/register/', views.register, name='register'),
]
