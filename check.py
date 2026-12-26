"""python3 check.py phone|pc search.json shorts.json watch.json  -> OK / UNKNOWN / CHANGED
규칙은 phone.txt / pc.txt에서 직접 읽는다. JSON은 최상위에 rawHtml 키가 있어야 한다."""
import json, os, re, sys
from bs4 import BeautifulSoup
kind = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
css = [l.strip().split('##', 1)[1] for l in open(os.path.join(here, kind + '.txt'), encoding='utf8')
       if '##' in l and not l.startswith('!')]
search, shorts, watch = [BeautifulSoup(json.load(open(f))['rawHtml'], 'lxml') for f in sys.argv[2:5]]
def hidden(s):
    return {id(x) for c in css for x in s.select(c)}
def visible(s, els):
    h = hidden(s)
    return [e for e in els if id(e) not in h and not any(id(p) in h for p in e.parents)]
def path(e):
    return ' > '.join(f"{p.name}#{p.get('id') or ''}" for p in list(e.parents)[:14])
SHORT = re.compile(r'/shorts/[\w-]{11}')
cards = search.find_all('a', href=SHORT)
if kind == 'pc':
    player = [v for v in shorts.select('video') if not v.find_parent('ytd-watch-flexy')]
    normal = watch.select('ytd-watch-flexy video')
    tabs = search.select('ytd-guide-entry-renderer a[title="Shorts"]')
else:
    player, normal = shorts.select('video'), watch.select('video')
    tabs = [t for t in search.select('ytm-pivot-bar-item-renderer [role=tab]') if 'Shorts' in t.parent.get_text()]
links = watch.select('a[href*="/watch?"]')
if not (cards and player and normal and links):
    print('UNKNOWN', len(cards), len(player), len(normal), len(links)); sys.exit()
out = []
# 한글이 들어간 phone.txt를 등록했을 때 삼성 인터넷에서 'AdGuard Mini 작동 안 함' 오류가 났다. 규칙 파일은 영문(ASCII)만 쓴다.
if not open(os.path.join(here, kind + '.txt'), encoding='utf8').read().isascii(): out.append('rule file has non-ASCII text')
for name, page, els in (('cards', search, cards), ('player', shorts, player), ('tab', search, tabs)):
    v = visible(page, els)
    if v: out.append(f'{name} {len(v)}/{len(els)} visible: {path(v[0])}')
for name, els in (('normal player', normal), ('normal links', [a for a in links if not SHORT.search(a['href'])])):
    n = len(els) - len(visible(watch, els))
    if n: out.append(f'{name} {n}/{len(els)} hidden')
print('CHANGED\n' + '\n'.join(out) if out else f'OK cards={len(cards)} player={len(player)} tabs={len(tabs)} normal_links={len(links)}')
