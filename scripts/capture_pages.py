"""Render real Django pages to PNG evidence (Chrome/Edge headless).

Usage:  python scripts/capture_pages.py

Pages are obtained with django.test.Client from the demo database, so they are
the exact HTML produced by our templates/forms/admin (including login state).
CSS links are rewritten to a local copy of the static files and the HTML is
opened from file:// by a headless browser -- no login bypass or mock data.

Outputs: figs/*.png
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Blog.settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from blogs.models import BlogPost  # noqa: E402

import django as django_pkg  # noqa: E402

FIGS = BASE / 'figs'
CAPTURE = BASE / 'results' / '_capture'
STATIC = CAPTURE / 'static'
PROFILE = CAPTURE / 'chrome-profile'
FIGS.mkdir(exist_ok=True)
CAPTURE.mkdir(parents=True, exist_ok=True)

BROWSERS = [
    Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
    Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),
]
BROWSER = next((p for p in BROWSERS if p.exists()), None)
if BROWSER is None:
    raise SystemExit('Chrome/Edge not found; screenshots cannot be produced')

# Local static tree: our CSS + Django admin's own CSS.
shutil.copytree(BASE / 'blogs' / 'static' / 'blogs', STATIC / 'blogs', dirs_exist_ok=True)
shutil.copytree(Path(django_pkg.__file__).parent / 'contrib' / 'admin' / 'static' / 'admin',
                STATIC / 'admin', dirs_exist_ok=True)
STATIC_URI = STATIC.as_uri() + '/'


def shot(name, html, width=1100, height=1500):
    html = html.replace('/static/', STATIC_URI)
    page = CAPTURE / f'{name}.html'
    page.write_text(html, encoding='utf-8')
    out = FIGS / f'{name}.png'
    cmd = [str(BROWSER), '--headless=new', '--disable-gpu', '--no-first-run',
           '--no-default-browser-check', '--hide-scrollbars',
           f'--user-data-dir={PROFILE}', f'--window-size={width},{height}',
           '--virtual-time-budget=2500', f'--screenshot={out}', page.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if not out.exists():
        raise RuntimeError(f'failed to capture {name}: {r.stderr[-600:]}')
    im = Image.open(out).convert('RGB')
    # Remove the empty bottom area caused by the fixed viewport height.
    bg, px = im.getpixel((5, im.height - 5)), im.load()
    last = 0
    for y in range(im.height):
        if any(sum(abs(a - b) for a, b in zip(px[x, y], bg)) > 25
               for x in range(0, im.width, 4)):
            last = y
    im.crop((0, 0, im.width, min(im.height, last + 36))).save(out)
    im = Image.open(out)
    print(f'  {name}.png  {im.size[0]}x{im.size[1]}')
    return out


def terminal_png():
    """Turn the real test/verification console output into a terminal-style PNG."""
    lines = []
    test_out = (BASE / 'results' / 'test_output.txt').read_text(encoding='utf-8', errors='replace')
    keep = ('Found 27 test', 'System check', 'Ran 27 tests', 'OK', '.........')
    lines.append('$ python manage.py test blogs -v 1')
    lines += [l.rstrip() for l in test_out.splitlines() if any(k in l for k in keep)][:5]
    lines.append('')
    lines.append('$ python scripts/verify.py')
    checks = [l.rstrip() for l in (BASE / 'results' / 'check_report.txt')
              .read_text(encoding='utf-8').splitlines() if l.startswith('[PASS]')]
    lines += checks[:4] + ['  ...'] + checks[-4:]
    lines.append('')
    lines += [l.rstrip() for l in (BASE / 'results' / 'check_report.txt')
              .read_text(encoding='utf-8').splitlines() if l.startswith('SUMMARY')]
    lines = [l[:108] for l in lines]

    font_path = 'C:/Windows/Fonts/consola.ttf'
    font = ImageFont.truetype(font_path, 15) if Path(font_path).exists() else ImageFont.load_default()
    pad, lh = 20, 23
    w, h = 1120, pad * 2 + lh * (len(lines) + 2)
    im = Image.new('RGB', (w, h), '#101b26')
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 34), fill='#20374d')
    for i, c in enumerate(['#e06c5a', '#e5bc65', '#66bd86']):
        d.ellipse((14 + i * 20, 11, 26 + i * 20, 23), fill=c)
    d.text((90, 8), 'Blog project - verification console', font=font, fill='#c9d7e3')
    y = 48
    for line in lines:
        color = '#8fd3b6' if line.startswith('$') else (
            '#7ec9ff' if line.startswith('[PASS]') or line.startswith('SUMMARY') else '#d7e2ec')
        d.text((pad, y), line, font=font, fill=color)
        y += lh
    out = FIGS / 'terminal_verification.png'
    im.save(out)
    print(f'  terminal_verification.png  {im.size[0]}x{im.size[1]}')


def main():
    if not (BASE / 'db.sqlite3').exists():
        raise SystemExit('run `python manage.py migrate` / `python scripts/setup_demo.py` first')
    c = Client()
    posts = list(BlogPost.objects.order_by('date_added', 'id'))
    alice_post = next(p for p in posts if p.owner.username == 'alice')
    print('capturing real Django pages with headless', BROWSER.name)
    shot('home_public', c.get('/').content.decode(), height=1750)
    shot('post_detail', c.get(f'/posts/{posts[0].pk}/').content.decode(), height=800)
    shot('login', c.get('/accounts/login/?next=/posts/new/').content.decode(), height=800)
    shot('register', c.get('/accounts/register/').content.decode(), height=900)
    assert c.login(username='alice', password='BlogAlice2026!')
    shot('new_post_form', c.get('/posts/new/').content.decode(), height=1000)
    shot('edit_own_post', c.get(f'/posts/{alice_post.pk}/edit/').content.decode(), height=1000)
    c.logout()
    assert c.login(username='admin', password='BlogAdmin2026!')
    shot('admin_posts', c.get('/admin/blogs/blogpost/').content.decode(), height=950)
    terminal_png()
    print('done ->', FIGS.relative_to(BASE))


if __name__ == '__main__':
    main()
