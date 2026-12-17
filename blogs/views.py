"""Views: public reading, protected writing, and ownership checks."""
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostEditForm, BlogPostForm
from .models import BlogPost


def index(request):
    """19-1 / 19-5: public home page, all posts in chronological order."""
    posts = BlogPost.objects.select_related('owner').order_by('date_added', 'id')
    return render(request, 'blogs/index.html', {'posts': posts})


def post_detail(request, post_id):
    """19-5: every post is publicly readable, no login required."""
    post = get_object_or_404(BlogPost.objects.select_related('owner'), pk=post_id)
    return render(request, 'blogs/post_detail.html', {'post': post})


@login_required
def new_post(request):
    """19-1/19-5: only registered (logged-in) users may add a post."""
    if request.method == 'POST':
        form = BlogPostForm(data=request.POST)
        if form.is_valid():
            # owner is taken from the session, never from the submitted form.
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            return redirect('blogs:post_detail', post_id=post.pk)
    else:
        form = BlogPostForm()
    return render(request, 'blogs/new_post.html', {'form': form})


@login_required
def edit_post(request, post_id):
    """19-5: check ownership BEFORE processing the form (both GET and POST)."""
    post = get_object_or_404(BlogPost, pk=post_id)
    if post.owner_id != request.user.pk:
        # 404 rather than 403: do not leak the existence of someone else's post.
        raise Http404('只能编辑自己的文章。')

    if request.method == 'POST':
        form = BlogPostEditForm(instance=post, data=request.POST)
        if form.is_valid():
            form.save()
            return redirect('blogs:post_detail', post_id=post.pk)
    else:
        form = BlogPostEditForm(instance=post)
    return render(request, 'blogs/edit_post.html', {'form': form, 'post': post})


def register(request):
    """Let a new user become a 'registered user' via Django's UserCreationForm."""
    if request.method == 'POST':
        form = UserCreationForm(data=request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blogs:index')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})
