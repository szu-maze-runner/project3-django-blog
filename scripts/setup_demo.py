"""Rebuild the demo database deterministically (19-1 / 19-5).

Usage:  python scripts/setup_demo.py

Steps:
  1. drop db.sqlite3 and re-run all migrations;
  2. load data/demo_posts.json (3 users incl. one superuser, 4 dated posts);
  3. log in as the superuser and create *two short posts on the admin site*
     (assignment 19-1: "use the admin site to make a couple of short posts");
  4. print/record the final chronological post list.

The demo passwords are public course-demo values, see README.md.
"""
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Blog.settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402

from blogs.models import BlogPost  # noqa: E402

LOG = BASE / 'results' / 'setup_demo_log.txt'


def main():
    lines = []

    def note(text):
        print(text)
        lines.append(text)

    db = BASE / 'db.sqlite3'
    if db.exists():
        db.unlink()
        note(f'[1/4] removed old {db.name}')
    else:
        note('[1/4] no existing database')
    call_command('migrate', verbosity=0)
    note('[2/4] migrate: all tables created (auth, admin, sessions, blogs)')

    call_command('loaddata', str(BASE / 'data' / 'demo_posts.json'), verbosity=0)
    User = get_user_model()
    note(f'[3/4] loaddata: {User.objects.count()} users, {BlogPost.objects.count()} posts; '
         f'superuser={User.objects.filter(is_superuser=True).first().username}')

    client = Client()
    assert client.login(username='admin', password='BlogAdmin2026!'), 'superuser login failed'
    alice = User.objects.get(username='alice')
    bob = User.objects.get(username='bob')
    admin_add_url = '/admin/blogs/blogpost/add/'
    for title, text, owner in [
        ('管理站点短文一', '这篇短文是在 /admin/ 后台点击“增加 博客文章”后填写表单保存的。', alice),
        ('管理站点短文二', '第二篇后台短文，用来确认超级用户可以在管理站点连续发布内容。', bob),
    ]:
        resp = client.post(admin_add_url, {
            'title': title, 'text': text, 'owner': owner.pk, '_save': 'Save',
        })
        ok = resp.status_code == 302 and BlogPost.objects.filter(title=title).exists()
        note(f'      admin site POST {admin_add_url} -> {resp.status_code} '
             f'{"OK" if ok else "FAILED"}: {title}')
        if not ok:
            raise RuntimeError('admin site post creation failed')

    note(f'[4/4] final state: {User.objects.count()} users, {BlogPost.objects.count()} posts')
    for i, post in enumerate(BlogPost.objects.select_related('owner').order_by('date_added', 'id'), 1):
        note(f'      {i}. {post.date_added:%Y-%m-%d %H:%M}  {post.owner.username:<6}  {post.title}')
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'log -> {LOG.relative_to(BASE)}')


if __name__ == '__main__':
    main()
