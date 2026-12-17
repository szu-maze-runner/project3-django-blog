"""End-to-end verification on an isolated test database.

Usage:  python scripts/verify.py

Django's real ORM / forms / views / auth / admin stack is exercised through
django.test.Client on a throw-away database loaded from data/demo_posts.json,
so running it never modifies the demo db.sqlite3.

Outputs: results/check_report.txt, results/check_report.json,
         results/http_matrix.csv
"""
import csv
import json
import os
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Blog.settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.runner import DiscoverRunner  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402
from django.urls import reverse  # noqa: E402

from blogs.models import BlogPost  # noqa: E402

User = get_user_model()
checks, http_rows = [], []


def check(name, ok, detail=''):
    checks.append({'name': name, 'passed': bool(ok), 'detail': str(detail)})
    print(f'[{"PASS" if ok else "FAIL"}] {name}' + (f': {detail}' if detail else ''))


def request(client, method, url, who='anonymous', data=None, note=''):
    resp = client.get(url) if method == 'GET' else client.post(url, data or {})
    http_rows.append({
        'method': method, 'url': url, 'identity': who, 'status': resp.status_code,
        'location': resp.get('Location', ''), 'note': note,
    })
    return resp


def main():
    setup_test_environment()
    runner = DiscoverRunner(verbosity=0, interactive=False)
    old_config = runner.setup_databases()
    try:
        call_command('loaddata', str(BASE / 'data' / 'demo_posts.json'), verbosity=0)
        c = Client()

        # --- static / structural checks ---
        buf = StringIO()
        with redirect_stdout(buf):
            call_command('check')
        check('Django system check', 'no issues' in buf.getvalue(), buf.getvalue().strip())
        fields = {f.name for f in BlogPost._meta.get_fields()}
        check('BlogPost fields title/text/date_added/owner',
              {'title', 'text', 'date_added', 'owner'} <= fields, sorted(fields))
        check('Meta.ordering is chronological', BlogPost._meta.ordering == ['date_added', 'id'],
              str(BlogPost._meta.ordering))
        check('fixture: 3 users, 1 superuser', User.objects.count() == 3
              and User.objects.filter(is_superuser=True).count() == 1,
              f'users={User.objects.count()}')
        posts = list(BlogPost.objects.select_related('owner').order_by('date_added', 'id'))
        check('fixture: 4 posts in ascending date_added',
              len(posts) == 4 and [p.date_added for p in posts] == sorted(p.date_added for p in posts),
              ' > '.join(f'{p.date_added:%m-%d %H:%M}' for p in posts))
        check('every post has an owner', all(p.owner_id for p in posts))

        # --- public reading (19-5: publicly accessible) ---
        r = request(c, 'GET', '/', note='public home page')
        body = r.content.decode()
        check('anonymous GET / = 200', r.status_code == 200)
        check('home lists all 4 posts', all(p.title in body for p in posts))
        positions = [body.index(p.title) for p in posts]
        check('home order is chronological', positions == sorted(positions), str(positions))
        check('home shows authors', all(p.owner.username in body for p in posts))
        detail_ok = True
        for p in posts:
            rr = request(c, 'GET', f'/posts/{p.pk}/', note='public detail')
            detail_ok &= rr.status_code == 200 and p.text[:10] in rr.content.decode()
        check('anonymous GET all 4 detail pages = 200 with content', detail_ok)
        rr = request(c, 'GET', '/posts/99999/', note='missing post')
        check('missing post = 404', rr.status_code == 404)

        # --- login_required (19-5: only registered users write) ---
        r = request(c, 'GET', '/posts/new/', note='anonymous new-post form')
        check('anonymous GET /posts/new/ redirects to login',
              r.status_code == 302 and '/accounts/login/' in r.get('Location', '')
              and 'next=' in r.get('Location', ''), r.get('Location', ''))
        count0 = BlogPost.objects.count()
        r = request(c, 'POST', '/posts/new/', data={'title': 'sneaky', 'text': 'sneaky'},
                    note='anonymous attempt to create')
        check('anonymous POST /posts/new/ blocked, no row created',
              r.status_code == 302 and BlogPost.objects.count() == count0)
        target = posts[0]
        edit_url = f'/posts/{target.pk}/edit/'
        r = request(c, 'GET', edit_url, note='anonymous edit form')
        check('anonymous GET edit redirects', r.status_code == 302)
        r = request(c, 'POST', edit_url, data={'title': 'hacked', 'text': 'hacked'},
                    note='anonymous attempt to edit')
        target.refresh_from_db()
        check('anonymous POST edit blocked and data unchanged',
              r.status_code == 302 and target.title == 'Django 项目起步')

        r = request(c, 'GET', '/accounts/login/', note='login page')
        check('GET login page = 200', r.status_code == 200)
        r = request(c, 'GET', '/accounts/register/', note='register page')
        check('GET register page = 200', r.status_code == 200)

        # --- registration makes a 'registered user' ---
        r = request(c, 'POST', '/accounts/register/', who='new: charlie',
                    data={'username': 'charlie', 'password1': 'FreshPass2026!xyz',
                          'password2': 'FreshPass2026!xyz'}, note='register then auto login')
        check('register creates user and logs in',
              r.status_code == 302 and User.objects.filter(username='charlie').exists()
              and c.get('/posts/new/').status_code == 200)
        c.post('/accounts/logout/')  # LogoutView accepts POST only in Django 5

        # --- new-post form really works (19-1) ---
        check('alice can log in', c.login(username='alice', password='BlogAlice2026!'))
        r = request(c, 'GET', '/posts/new/', who='alice', note='BlogPostForm')
        check('GET new-post form = 200', r.status_code == 200 and '保存文章' in r.content.decode())
        r = request(c, 'POST', '/posts/new/', who='alice',
                    data={'title': '表单提交验证', 'text': '这条记录由新建表单真实提交产生。'},
                    note='valid form submission')
        created = BlogPost.objects.filter(title='表单提交验证').first()
        check('POST valid new-post form creates row owned by alice',
              r.status_code == 302 and created is not None and created.owner.username == 'alice')
        n = BlogPost.objects.count()
        r = request(c, 'POST', '/posts/new/', who='alice',
                    data={'title': '   ', 'text': 'x'}, note='whitespace-only title')
        check('invalid form is re-rendered with errors, no row created',
              r.status_code == 200 and BlogPost.objects.count() == n)

        # --- edit form and the ownership guard (19-5) ---
        own = created
        own_edit = f'/posts/{own.pk}/edit/'
        r = request(c, 'GET', own_edit, who='alice', note='BlogPostEditForm bound to instance')
        check('owner GET edit form = 200, prefilled',
              r.status_code == 200 and '表单提交验证' in r.content.decode())
        when = own.date_added
        r = request(c, 'POST', own_edit, who='alice',
                    data={'title': '表单提交验证（已编辑）', 'text': '编辑表单确实写入了数据库。'},
                    note='valid edit submission')
        own.refresh_from_db()
        check('owner POST edit updates title/text',
              r.status_code == 302 and own.title == '表单提交验证（已编辑）'
              and own.text == '编辑表单确实写入了数据库。')
        check('edit preserves owner and date_added',
              own.owner.username == 'alice' and own.date_added == when)

        c.logout()
        check('bob can log in', c.login(username='bob', password='BlogBob2026!'))
        r = request(c, 'GET', own_edit, who='bob', note='edit someone else\'s post (GET)')
        check('non-owner GET edit = 404', r.status_code == 404)
        r = request(c, 'POST', own_edit, who='bob',
                    data={'title': 'hacked', 'text': 'hacked'},
                    note='edit someone else\'s post (POST)')
        own.refresh_from_db()
        check('non-owner POST edit = 404 and data unchanged',
              r.status_code == 404 and own.title == '表单提交验证（已编辑）')
        r = request(c, 'GET', f'/posts/{own.pk}/', who='bob', note='read is still public')
        check('non-owner can still READ the post', r.status_code == 200)
        c.logout()

        # --- superuser / admin site (19-1) ---
        check('admin can log in', c.login(username='admin', password='BlogAdmin2026!'))
        r = request(c, 'GET', '/admin/blogs/blogpost/', who='admin',
                    note='admin changelist')
        check('admin changelist = 200', r.status_code == 200)
        n = BlogPost.objects.count()
        r = request(c, 'POST', '/admin/blogs/blogpost/add/', who='admin',
                    data={'title': '后台新增验证', 'text': '通过 admin 站点表单新增。',
                          'owner': User.objects.get(username='bob').pk, '_save': 'Save'},
                    note='admin add form')
        check('admin site add form creates a post',
              r.status_code == 302 and BlogPost.objects.count() == n + 1
              and BlogPost.objects.filter(title='后台新增验证').exists())
        c.post('/accounts/logout/')
        r = request(c, 'GET', '/posts/new/', note='after logout')
        check('logout disables writing again', r.status_code == 302)

        # --- artefacts ---
        check('URL reversing works for named routes',
              reverse('blogs:index') == '/' and reverse('blogs:new_post') == '/posts/new/')
    finally:
        runner.teardown_databases(old_config)

    out = BASE / 'results'
    out.mkdir(exist_ok=True)
    passed = sum(1 for x in checks if x['passed'])
    report = {
        'total': len(checks), 'passed': passed, 'failed': len(checks) - passed,
        'all_passed': passed == len(checks), 'checks': checks,
        'http_requests': len(http_rows),
    }
    (out / 'check_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = [f'[{"PASS" if x["passed"] else "FAIL"}] {x["name"]}'
             + (f': {x["detail"]}' if x['detail'] else '') for x in checks]
    lines.append('')
    lines.append(f'SUMMARY: {passed}/{len(checks)} checks passed; '
                 f'{len(http_rows)} real HTTP requests recorded.')
    (out / 'check_report.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    with (out / 'http_matrix.csv').open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['method', 'url', 'identity', 'status', 'location', 'note'])
        w.writeheader()
        w.writerows(http_rows)
    print(f'\nSUMMARY: {passed}/{len(checks)} checks passed, {len(http_rows)} HTTP requests')
    return 0 if passed == len(checks) else 1


if __name__ == '__main__':
    sys.exit(main())
