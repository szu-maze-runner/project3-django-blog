"""Data model of the blog (assignment 19-1 and 19-5)."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class BlogPost(models.Model):
    """One blog post, always owned by exactly one registered user."""

    title = models.CharField('标题', max_length=200)
    text = models.TextField('正文')
    date_added = models.DateTimeField('添加时间', default=timezone.now)
    # 19-5: every post is connected to a particular user.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts',
        verbose_name='作者',
    )

    class Meta:
        # Chronological order (oldest first) is the default everywhere.
        ordering = ['date_added', 'id']
        verbose_name = '博客文章'
        verbose_name_plural = '博客文章'

    def __str__(self):
        return self.title
