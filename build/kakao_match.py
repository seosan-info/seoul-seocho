#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카카오맵 공개 검색으로 병의원·약국 place id(지도 링크) 매칭 — 이름+서초구."""
import json, os, re, sys, time, urllib.parse, urllib.request, concurrent.futures as cf

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(BASE, 'data', 'places.json')
CACHE = os.path.join(BASE, 'raw', 'kakao_match.json')
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'

def norm(s):
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()

def search(q):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode('utf-8', 'replace')).get('place') or []
        except Exception:
            time.sleep(1 + attempt)
    return []

def one(item):
    name = item['n']
    places = search(name + ' 서초구')
    target = norm(name)
    best = None
    for p in places:
        addr = (p.get('address') or '') + ' ' + (p.get('new_address') or '')
        if '서초구' not in addr:
            continue
        pn = norm(p.get('name'))
        if pn == target or target in pn or pn in target:
            best = p
            break
    return name, (best or {}).get('confirmid')

def main():
    items = json.load(open(IN, encoding='utf-8'))
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    todo = [x for x in items if x['n'] not in cache]
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 220
    print('todo', len(todo), 'cached', len(cache), flush=True)
    t0 = time.time()
    for i, item in enumerate(todo, 1):
        if time.time() - t0 > budget:
            print('budget reached', i, flush=True)
            break
        name, pid = one(item)
        cache[name] = pid
        if i % 100 == 0:
            print(i, f'{time.time()-t0:.0f}s', flush=True)
            json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    hit = sum(1 for v in cache.values() if v)
    print('matched', hit, 'of', len(cache))

if __name__ == '__main__':
    main()
