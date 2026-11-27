"""Capture real UI using an isolated database and Chromium DevTools."""
import asyncio
import base64
import io
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import time
import zipfile

import httpx
import websockets
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
OUT = ROOT / 'assets/screenshots'
BASE = 'http://127.0.0.1:18763'


def text_image(text, name, title):
    font = ImageFont.truetype('/Users/admin/Library/Fonts/LiberationMono-Regular.ttf', 22)
    head = ImageFont.truetype('/Users/admin/Library/Fonts/LiberationSans-Regular.ttf', 28)
    lines = text.splitlines()
    image = Image.new('RGB', (1800, max(580, 130 + 33 * len(lines))), 'white')
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1800, 68), fill='#edf0f3')
    draw.text((30, 20), title, font=head, fill='#222222')
    for i, line in enumerate(lines):
        draw.text((30, 95 + i * 33), line, font=font, fill='#222222')
    image.save(OUT / name)


async def capture(admin, reader):
    with httpx.Client() as client:
        for _ in range(60):
            try:
                targets = client.get('http://127.0.0.1:18764/json').json()
                target = next(x for x in targets if x['type'] == 'page')
                break
            except (httpx.HTTPError, StopIteration):
                await asyncio.sleep(.3)
        else:
            raise RuntimeError('DevTools unavailable')
    async with websockets.connect(target['webSocketDebuggerUrl'], max_size=30_000_000) as ws:
        request_id = 0

        async def cmd(method, params=None):
            nonlocal request_id
            request_id += 1
            await ws.send(json.dumps({'id': request_id, 'method': method, 'params': params or {}}))
            while True:
                data = json.loads(await ws.recv())
                if data.get('id') == request_id:
                    if 'error' in data:
                        raise RuntimeError(data['error'])
                    return data.get('result', {})

        async def shot(path, name):
            await cmd('Page.navigate', {'url': BASE + path})
            await asyncio.sleep(3)
            data = await cmd('Page.captureScreenshot', {'format': 'png'})
            (OUT / name).write_bytes(base64.b64decode(data['data']))

        await cmd('Page.enable')
        await cmd('Network.enable')
        await cmd('Emulation.setDeviceMetricsOverride', {
            'width': 1600, 'height': 1000, 'deviceScaleFactor': 1, 'mobile': False})
        await shot('/login', '11-login.png')
        for cookie in admin.cookies.jar:
            await cmd('Network.setCookie', {'name': cookie.name, 'value': cookie.value, 'url': BASE})
        for path, name in [('/', '12-tree-tags.png'), ('/pages/docs/nlp/edit', '13-editor-preview.png'),
                           ('/search?q=Markdown', '14-search.png'), ('/api/docs', '17-api-docs.png')]:
            await shot(path, name)
        await cmd('Network.clearBrowserCookies')
        for cookie in reader.cookies.jar:
            await cmd('Network.setCookie', {'name': cookie.name, 'value': cookie.value, 'url': BASE})
        await shot('/pages/docs/nlp', '15-reader-view.png')



def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='miniwiki-evidence-') as tmp:
        password = secrets.token_urlsafe(24)
        env = {**os.environ, 'ADMIN_USERNAME': 'admin', 'ADMIN_PASSWORD': password,
               'SECRET_KEY': secrets.token_urlsafe(40), 'DATABASE_PATH': tmp + '/wiki.db'}
        log = open(tmp + '/server.log', 'w')
        server = subprocess.Popen([str(PROJECT / '.venv/bin/python'), '-m', 'uvicorn', 'app.main:app', '--port', '18763'], cwd=PROJECT, env=env, stdout=log, stderr=log)
        browser = None
        try:
            for _ in range(60):
                try:
                    if httpx.get(BASE + '/health').status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.2)

            def login(username):
                c = httpx.Client(base_url=BASE)
                token = c.get('/api/auth/csrf').json()['csrf_token']
                c.post('/api/auth/login', data={'username': username, 'password': password}, headers={'X-CSRF-Token': token}).raise_for_status()
                return c

            admin = login('admin')
            headers = {'X-CSRF-Token': admin.get('/api/auth/csrf').json()['csrf_token']}
            body = '# Обработка естественного языка\n\nУчебные материалы в формате **Markdown**.\n\n## Возможности\n\n- Поиск и теги\n- Предпросмотр Markdown\n- Иерархия страниц'
            for path, title, tags in [('home', 'База знаний MiniWiki', 'public,wiki'), ('docs/nlp', 'Обработка естественного языка', 'public,docs,nlp'), ('docs/install', 'Установка MiniWiki', 'public,docs'), ('notes/security', 'Внутренняя проверка', 'security')]:
                admin.post('/api/pages', data={'path': path, 'title': title, 'body_md': body, 'tags': tags}, headers=headers).raise_for_status()
            admin.post('/api/users', json={'username': 'reader', 'password': password, 'role': 'reader'}, headers=headers).raise_for_status()
            reader = login('reader')
            assert reader.get('/api/pages/notes/security').status_code == 404
            assert reader.get('/api/export').status_code == 403
            archive = admin.get('/api/export')
            archive.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(archive.content)) as z:
                names = z.namelist()
            assert len(names) == 4
            text_image('GET /api/export -> 200 application/zip\n\nminiwiki-export.zip\n' + '\n'.join('  ' + n for n in names), '16-export-zip.png', 'MiniWiki: фактический состав ZIP-экспорта')
            browser = subprocess.Popen(['/Applications/Helium.app/Contents/MacOS/Helium', '--headless', '--disable-gpu', '--no-first-run', '--remote-debugging-port=18764', '--user-data-dir=' + tmp + '/browser', 'about:blank'], stdout=log, stderr=log)
            asyncio.run(capture(admin, reader))
            (ROOT / 'evidence/local-runtime-2026-11-27.txt').write_text('Isolated SQLite + local uvicorn.\nHealth 200. Admin created 4 pages and reader.\nReader private page 404; export 403.\nAdmin ZIP export 200; four Markdown entries.\nSix real browser viewport screenshots captured via DevTools.\nNo Docker or GigaIDE execution claimed.\n')
            text_image((ROOT / 'evidence/pytest-2026-11-27.txt').read_text(), '08-pytest.png', 'pytest -q · 27.11.2026 · фактический журнал команды')
            print('Captured:', OUT)
        finally:
            if browser:
                browser.terminate()
                browser.wait(timeout=15)
            server.terminate()
            server.wait(timeout=15)
            log.close()


if __name__ == '__main__':
    main()
