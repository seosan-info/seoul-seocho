#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서초구 아이 나들이 — 기존 지역 사이트 수집 풀(수도권)을 모아 서초구청 기준으로 다시 계산.

1) 부천·과천·안양·수원·인천 사이트의 kids 풀을 읽어 이름·좌표로 중복 제거
2) 서초구청(37.4835872, 127.0326987) 출발 OSRM 실제 도로 소요시간
3) 1h(≤60분)·2h(≤120분)·3h(≤180분) 밴드, 3시간 초과 제외
"""
import json, math, os, re, time, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOLS = ['work/bucheon/index.html', 'work/gwacheon/index.html', 'work/anyang/index.html',
         'work/suwon/index.html', 'work/incheon/index.html']
ORIGIN = (37.4835872, 127.0326987)   # 서초구청

def load(f):
    s = open(os.path.join('/workspace', f), encoding='utf-8', errors='ignore').read()
    i = s.index('const DATA = ')
    j = s.index('\n', i)
    return json.loads(s[i + 13:j].rstrip(' ;'))

def norm(s):
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))

BAD_RE = re.compile(r'(과천|부천|안양|수원|인천)[^.]{0,12}(에서|기준)?\s*(차로|에서)|(과천|부천|안양|수원|인천)시청에서')

def clean_desc(x, band, mins, km):
    d = (x.get('desc') or '').strip()
    if d and not BAD_RE.search(d) and len(d) < 200:
        return d
    kind = x.get('kind') or '나들이'
    return f"{x.get('region') or ''}에 있는 {kind} 명소입니다. 서초구청에서 차로 약 {mins}분({km}km) 거리입니다."

def main():
    seen, items = {}, []
    for f in POOLS:
        d = load(f)
        for x in d.get('kids') or []:
            try:
                lat, lng = float(x['lat']), float(x['lng'])
            except Exception:
                continue
            if not (33 < lat < 39 and 124 < lng < 132):
                continue
            n = (x.get('n') or '').strip()
            if not n:
                continue
            k = norm(n)
            if k in seen:
                # 더 정보가 많은 쪽 유지
                old = seen[k]
                if (bool(x.get('fee')) + bool(x.get('hours')) + bool(x.get('age'))) > \
                   (bool(old.get('fee')) + bool(old.get('hours')) + bool(old.get('age'))):
                    items[items.index(old)] = x
                    seen[k] = x
                continue
            seen[k] = x
            items.append(x)
    print('unique', len(items))

    # 1차 거리 필터(직선 160km) — OSRM 호출 절감
    cand = [x for x in items if hav(ORIGIN, (float(x['lat']), float(x['lng']))) <= 160]
    print('within 160km', len(cand))

    # OSRM table (배치 90)
    coords = [ORIGIN] + [(float(x['lat']), float(x['lng'])) for x in cand]
    dur = [None] * len(cand)
    B = 90
    for s in range(0, len(coords), B):
        chunk = coords[s:s + B]
        path = ';'.join(f'{lo:.6f},{la:.6f}' for la, lo in chunk)
        url = f'https://router.project-osrm.org/table/v1/driving/{path}?sources=0&annotations=duration,distance'
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'seocho-build/1.0'}), timeout=40) as r:
                    js = json.loads(r.read().decode())
                durs = js['durations'][0][1:]
                dist = js['distances'][0][1:]
                for i, (du, di) in enumerate(zip(durs, dist)):
                    if s == 0:
                        dur[i] = (du, di)
                    elif s + i - 1 < len(dur):
                        dur[s + i - 1] = (du, di)
                break
            except Exception as e:
                print('osrm retry', s, e, flush=True)
                time.sleep(2 + attempt)
        time.sleep(0.3)
    ok = [(x, d) for x, d in zip(cand, dur) if d and d[0] is not None]
    print('routed', len(ok))

    out = []
    for x, (sec, m) in ok:
        mins = max(1, round(sec / 60 * 1.03))
        km = round(m / 1000, 1)
        band = '1h' if mins <= 60 else ('2h' if mins <= 120 else ('3h' if mins <= 180 else None))
        if not band:
            continue
        fee = (x.get('fee') or '').strip()
        hours = (x.get('hours') or '').strip()
        age = (x.get('age') or '').strip()
        item = {
            'n': x['n'].strip(), 'region': x.get('region') or '', 'min': mins, 'km': km, 'band': band,
            'g': band,
            'age': age if age and age != '확인 안내' else '전체',
            'fee': fee if fee and '확인' not in fee else '요금 확인 필요',
            'hours': hours if hours and '확인' not in hours else '운영시간 확인 필요',
            'addr': x.get('addr') or '', 'lat': float(x['lat']), 'lng': float(x['lng']),
            'indoor': bool(x.get('indoor')), 'kind': x.get('kind') or '나들이',
            'kt': x.get('kt') or 'etc',
            'cat': 'kids',
            'desc': clean_desc(x, band, mins, km),
            'drive_from': '서초구청',
            'note': f"거리·시간: 서초구청 출발 OSRM 도로경로 ×1.03 보정 = {mins}분 · {km}km (2026-12-13 기준)",
            'naver': x.get('naver') or '',
            'kakao': x.get('kakao') or '',
            'src': '카카오맵·구글 지도 확인',
        }
        if not item['naver']:
            item['naver'] = 'https://map.naver.com/p/search/' + urllib.parse.quote(item['n'])
        out.append(item)
    order = {'1h': 0, '2h': 1, '3h': 2}
    out.sort(key=lambda z: (order[z['band']], z['min'], z['n']))
    # 2MB 분할(2026-12-16) — kids_raw.json + kids_raw-2.json … 로 나눠 쓴다.
    import glob as _glob
    for _old in _glob.glob(os.path.join(BASE, 'data', 'kids_raw-*.json')):
        os.remove(_old)
    _LIMIT = 1300000
    _parts, _cur, _size = [], [], 2
    for _it in out:
        _b = len(json.dumps(_it, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) + 1
        if _cur and _size + _b > _LIMIT:
            _parts.append(_cur); _cur, _size = [], 2
        _cur.append(_it); _size += _b
    if _cur:
        _parts.append(_cur)
    for _i, _chunk in enumerate(_parts, 1):
        _name = 'kids_raw.json' if _i == 1 else 'kids_raw-%d.json' % _i
        with open(os.path.join(BASE, 'data', _name), 'w', encoding='utf-8') as _fh:
            json.dump(_chunk, _fh, ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('kept', len(out), Counter(z['band'] for z in out))
    print('seocho-local', sum(1 for z in out if '서초구' in (z['region'] or '')))

if __name__ == '__main__':
    import urllib.parse
    main()
