"""19-5: all posts are publicly accessible, in chronological order."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from blogs.models import BlogPost


class PublicViewTests(TestCase):
    def setUp(self):
        self.alice = get_user_model().objects.create_user(username='alice', password='TestPass2026!')
        self.bob = get_user_model().objects.create_user(username='bob', password='TestPass2026!')
        now = timezone.now()
        self.p1 = BlogPost.objects.create(title='Alpha', text='first', owner=self.alice,
                                          date_added=now - timedelta(days=2))
        self.p2 = BlogPost.objects.create(title='Beta', text='second', owner=self.bob,
                                          date_added=now - timedelta(days=1))
        self.p3 = BlogPost.objects.create(title='Gamma', text='third', owner=self.alice, date_added=now)

    def test_home_page_is_public(self):
        response = self.client.get(reverse('blogs:index'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['posts']), 3)
        self.assertContains(response, 'Alpha')
        self.assertContains(response, 'alice')

    def test_home_page_chronological(self):
        response = self.client.get(reverse('blogs:index'))
        self.assertEqual([p.pk for p in response.context['posts']],
                         [self.p1.pk, self.p2.pk, self.p3.pk])
        body = response.content.decode()
        self.assertLess(body.index('Alpha'), body.index('Beta'))
        self.assertLess(body.index('Beta'), body.index('Gamma'))

    def test_detail_public_and_shows_author(self):
        response = self.client.get(reverse('blogs:post_detail', args=[self.p2.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Beta')
        self.assertContains(response, 'bob')

    def test_missing_post_returns_404(self):
        self.assertEqual(self.client.get(reverse('blogs:post_detail', args=[99999])).status_code, 404)

    def test_edit_link_hidden_from_anonymous_and_other_users(self):
        url = reverse('blogs:post_detail', args=[self.p1.pk])
        self.assertNotContains(self.client.get(url), '编辑这篇文章')
        self.client.login(username='bob', password='TestPass2026!')
        self.assertNotContains(self.client.get(url), '编辑这篇文章')
