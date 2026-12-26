"""유튜브 페이지를 받아 check.py로 점검한다. 결과를 status.json에 쓴다."""
import json, re, subprocess, sys
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright
NORMAL = 'jNQXAC9IVRw'
SITES = {'phone': ('https://m.youtube.com', '&persist_app=1&app=m'), 'pc': ('https://www.youtube.com', '')}

def grab(ctx, url, wait):
    p = ctx.new_page()
    try:
        p.goto(url, wait_until='domcontentloaded', timeout=60000)
        try: p.wait_for_selector(wait, state='attached', timeout=25000)
        except Exception: pass
        p.wait_for_timeout(5000)
        print('  ', p.url[:110], '|', p.title()[:50])
        return p.content()
    finally: p.close()

def once(pw, kind, n):
    base, q = SITES[kind]
    b = pw.chromium.launch()
    dev = dict(pw.devices['Pixel 7' if kind == 'phone' else 'Desktop Chrome']); dev.pop('default_browser_type', None)
    ctx = b.new_context(**dev, locale='ko-KR')
    try:
        s = grab(ctx, f'{base}/results?search_query=shorts+cooking{q}', 'a[href*="/shorts/"]')
        ids = list(dict.fromkeys(re.findall(r'/shorts/([\w-]{11})', s)))
        if not ids: return 'UNKNOWN no shorts links'
        pages = [s, grab(ctx, f'{base}/shorts/{ids[n % len(ids)]}?x=1{q}', 'video'),
                 grab(ctx, f'{base}/watch?v={NORMAL}{q}', 'a[href*="/watch?"]')]
    finally: b.close()
    names = []
    for i, h in enumerate(pages):
        names.append(f'/tmp/{kind}{i}.json'); json.dump({'rawHtml': h}, open(names[-1], 'w'))
    r = subprocess.run([sys.executable, 'check.py', kind, *names], capture_output=True, text=True)
    return (r.stdout or 'UNKNOWN ' + r.stderr[-300:]).strip()

def judge(res):
    """한 번이라도 OK면 OK, 두 번 이상 CHANGED면 CHANGED, 나머지는 UNKNOWN"""
    for r in res:
        if r.startswith('OK'): return r
    c = [r for r in res if r.startswith('CHANGED')]
    return c[-1] if len(c) >= 2 else 'UNKNOWN ' + ' / '.join(res)

if __name__ == '__main__':
    now = datetime.now(timezone(timedelta(hours=9)))
    st = {'date': now.strftime('%Y-%m-%d'), 'time': now.strftime('%H:%M')}
    with sync_playwright() as pw:
        for kind in SITES:
            res = []
            for n in range(3):
                try: res.append(once(pw, kind, n))
                except Exception as e: res.append('UNKNOWN ' + str(e)[:200])
                print(kind, n + 1, res[-1])
                if res[-1].startswith('OK') or sum(r.startswith('CHANGED') for r in res) == 2: break
            st[kind] = judge(res)[:900]
    st['ok'] = all(st[k].startswith('OK') for k in SITES)
    json.dump(st, open('status.json', 'w'), ensure_ascii=False)
    print(st)
