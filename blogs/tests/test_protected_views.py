"""19-5: only registered users write, and only the owner may edit."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from blogs.models import BlogPost

User = get_user_model()
PASSWORD = 'TestPass2026!'


class ProtectedViewTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password=PASSWORD)
        self.bob = User.objects.create_user(username='bob', password=PASSWORD)
        self.post = BlogPost.objects.create(title='Alice post', text='original',
                                            owner=self.alice,
                                            date_added=timezone.now() - timezone.timedelta(days=1))
        self.new_url = reverse('blogs:new_post')
        self.edit_url = reverse('blogs:edit_post', args=[self.post.pk])

    # ---- anonymous users are redirected to login (GET and POST) ----
    def test_anonymous_new_get_redirects(self):
        response = self.client.get(self.new_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response['Location'])
        self.assertIn('next=', response['Location'])

    def test_anonymous_new_post_redirects_and_does_not_create(self):
        response = self.client.post(self.new_url, {'title': 'sneaky', 'text': 'sneaky'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_anonymous_edit_get_and_post_redirect(self):
        self.assertEqual(self.client.get(self.edit_url).status_code, 302)
        response = self.client.post(self.edit_url, {'title': 'hacked', 'text': 'hacked'})
        self.assertEqual(response.status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Alice post')

    # ---- registered users can add ----
    def test_logged_in_new_get(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get(self.new_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '写新文章')

    def test_logged_in_new_post_creates_post_with_session_owner(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.post(self.new_url, {'title': 'My second post', 'text': 'Hello'})
        self.assertEqual(response.status_code, 302)
        created = BlogPost.objects.get(title='My second post')
        self.assertEqual(created.owner, self.alice)
        self.assertEqual(response['Location'], reverse('blogs:post_detail', args=[created.pk]))

    def test_invalid_new_post_rerenders_form(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.post(self.new_url, {'title': '  ', 'text': 'body'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(BlogPost.objects.count(), 1)

    # ---- ownership check before processing the edit form ----
    def test_owner_edit_get_shows_prefilled_form(self):
        self.client.login(username='alice', password=PASSWORD)
        response = self.client.get(self.edit_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].initial['title'], 'Alice post')

    def test_owner_edit_post_updates_without_touching_owner_or_date(self):
        self.client.login(username='alice', password=PASSWORD)
        when = self.post.date_added
        response = self.client.post(self.edit_url, {'title': 'Updated', 'text': 'new body'})
        self.assertEqual(response.status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text), ('Updated', 'new body'))
        self.assertEqual(self.post.owner, self.alice)
        self.assertEqual(self.post.date_added, when)

    def test_non_owner_edit_get_returns_404(self):
        self.client.login(username='bob', password=PASSWORD)
        self.assertEqual(self.client.get(self.edit_url).status_code, 404)

    def test_non_owner_edit_post_returns_404_and_leaves_data_unchanged(self):
        self.client.login(username='bob', password=PASSWORD)
        response = self.client.post(self.edit_url, {'title': 'hacked', 'text': 'hacked'})
        self.assertEqual(response.status_code, 404)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.text, self.post.owner),
                         ('Alice post', 'original', self.alice))

    # ---- registration / login / admin ----
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(reverse('blogs:register'), {
            'username': 'charlie', 'password1': 'FreshPass2026!xyz', 'password2': 'FreshPass2026!xyz',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='charlie').exists())
        self.assertEqual(self.client.get(reverse('blogs:new_post')).status_code, 200)

    def test_logout_disables_writing(self):
        self.client.login(username='alice', password=PASSWORD)
        self.assertEqual(self.client.post(reverse('blogs:logout')).status_code, 302)
        self.assertEqual(self.client.get(self.new_url).status_code, 302)

    def test_admin_site_lists_blogpost_and_can_add(self):
        User.objects.create_superuser(username='root', password='RootPass2026!', email='root@example.com')
        self.client.login(username='root', password='RootPass2026!')
        self.assertEqual(self.client.get(reverse('admin:blogs_blogpost_changelist')).status_code, 200)
        response = self.client.post(reverse('admin:blogs_blogpost_add'), {
            'title': 'Written in admin', 'text': 'A short post made on the admin site',
            'owner': self.alice.pk, '_save': 'Save',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(BlogPost.objects.filter(title='Written in admin', owner=self.alice).exists())
