"""19-1 / 19-5: model fields, chronological ordering and user ownership."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from blogs.models import BlogPost


class BlogPostModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='alice', password='TestPass2026!')
        self.other = get_user_model().objects.create_user(username='bob', password='TestPass2026!')

    def test_required_fields_and_str(self):
        post = BlogPost.objects.create(title='First post', text='Hello Django', owner=self.user)
        self.assertEqual(str(post), 'First post')
        self.assertEqual(post.text, 'Hello Django')
        self.assertIsNotNone(post.date_added)
        self.assertEqual(post.owner, self.user)

    def test_default_ordering_is_chronological(self):
        now = timezone.now()
        BlogPost.objects.create(title='newer', text='b', owner=self.user,
                                date_added=now + timedelta(days=1))
        BlogPost.objects.create(title='older', text='a', owner=self.user,
                                date_added=now - timedelta(days=1))
        BlogPost.objects.create(title='middle', text='c', owner=self.other, date_added=now)
        self.assertEqual(list(BlogPost.objects.values_list('title', flat=True)),
                         ['older', 'middle', 'newer'])

    def test_owner_is_required(self):
        with self.assertRaises(Exception):
            BlogPost.objects.create(title='orphan', text='no owner')

    def test_deleting_user_deletes_their_posts_only(self):
        BlogPost.objects.create(title='mine', text='a', owner=self.user)
        BlogPost.objects.create(title='theirs', text='b', owner=self.other)
        self.user.delete()
        self.assertEqual(list(BlogPost.objects.values_list('title', flat=True)), ['theirs'])

    def test_related_name(self):
        BlogPost.objects.create(title='mine', text='a', owner=self.user)
        self.assertEqual(self.user.blog_posts.count(), 1)
