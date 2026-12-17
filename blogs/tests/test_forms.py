"""19-1: both ModelForms validate input and keep ownership/date immutable."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from blogs.forms import BlogPostEditForm, BlogPostForm
from blogs.models import BlogPost


class FormTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='alice', password='TestPass2026!')

    def test_new_post_form_valid(self):
        form = BlogPostForm(data={'title': '  A title  ', 'text': '  body  '})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['title'], 'A title')
        post = form.save(commit=False)
        post.owner = self.user
        post.save()
        self.assertEqual(post.owner, self.user)

    def test_blank_and_whitespace_rejected(self):
        self.assertFalse(BlogPostForm(data={'title': '', 'text': 'body'}).is_valid())
        self.assertFalse(BlogPostForm(data={'title': '   ', 'text': 'body'}).is_valid())
        self.assertFalse(BlogPostForm(data={'title': 'title', 'text': '  '}).is_valid())

    def test_edit_form_never_changes_owner_or_date_added(self):
        when = timezone.now() - timezone.timedelta(days=3)
        post = BlogPost.objects.create(title='old', text='old text', owner=self.user, date_added=when)
        form = BlogPostEditForm(instance=post, data={'title': 'new', 'text': 'new text'})
        self.assertTrue(form.is_valid(), form.errors)
        saved = form.save()
        saved.refresh_from_db()
        self.assertEqual((saved.title, saved.text), ('new', 'new text'))
        self.assertEqual(saved.owner, self.user)
        self.assertEqual(saved.date_added, when)

    def test_edit_form_initial_values(self):
        post = BlogPost.objects.create(title='old', text='old text', owner=self.user)
        form = BlogPostEditForm(instance=post)
        self.assertEqual(form.initial['title'], 'old')
        self.assertEqual(form.initial['text'], 'old text')
