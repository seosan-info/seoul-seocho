#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수록 데이터 자체 감사 — 누락·금지 문구·날짜 기준."""
import json, re, sys
ROOT = '/workspace/work/seoul-seocho'
html = open(f'{ROOT}/index.html', encoding='utf-8').read()
i = html.index('const DATA = '); j = html.index('\n', i)
DATA = json.loads(html[i + 13:j].rstrip(' ;'))
CL = json.loads(open(f'{ROOT}/data-clinic.js', encoding='utf-8').read().split('window.SEOCHO_CLINIC = ', 1)[1].rstrip(';\n'))
places = DATA['places'] + CL
kids = DATA['kids']; events = DATA['events']; deals = DATA['deals']['brands']
bad = []

def need(cond, msg):
    if not cond:
        bad.append(msg)

# 1) 병의원·약국
for p in places:
    need(p.get('n') and p.get('addr'), f'place 필수값 누락 {p.get("n")}')
    need(isinstance(p.get('lat'), (int, float)) and isinstance(p.get('lng'), (int, float)) and p['lat'] and p['lng'],
         f'좌표 누락 {p.get("n")}')
    need(not re.search(r'(?<!\d)010-\d{4}-\d{4}', p.get('tel') or ''), f'개인 휴대전화 {p.get("n")}')
    need('@' not in json.dumps(p, ensure_ascii=False), f'이메일 {p.get("n")}')
    need('undefined' not in json.dumps(p, ensure_ascii=False), f'undefined {p.get("n")}')
    need(str(p.get('kakao','')).startswith('http') and str(p.get('naver','')).startswith('http'), f'지도 링크 누락 {p.get("n")}')

# 2) 나들이
for k in kids:
    for f in ('age', 'fee', 'hours'):
        need(k.get(f) and str(k[f]).strip(), f'나들이 {f} 누락 {k.get("n")}')
        need('undefined' not in str(k.get(f)), f'나들이 {f} undefined {k.get("n")}')
    need('무료주차' not in (k.get('fee') or '') and '무료주차' not in (k.get('desc') or ''), f'무료주차 문구 {k.get("n")}')
    need(k.get('band') in ('1h', '2h', '3h'), f'밴드 오류 {k.get("n")}')
    need(0 < k.get('min', 0) <= 180, f'거리 오류 {k.get("n")}')

# 3) 축제·공연 — 2027-03-01 이후 종료 제외
for e in events:
    need(e.get('name') and e.get('venue') and e.get('period'), f'행사 필수값 {e.get("name")}')
    need('undefined' not in json.dumps(e, ensure_ascii=False), f'행사 undefined {e.get("name")}')
    end = re.findall(r'(202\d)-(\d{2})-(\d{2})', e['period'])
    if end:
        y, m, d = map(int, end[-1])
        need((y, m, d) <= (2027, 2, 28), f'3개월 창 밖 일정 {e["name"]} {e["period"]}')

# 4) 할인
for b in deals:
    need(b.get('stores'), f'지점 없는 브랜드 {b["name"]}')
    need(b.get('events'), f'이벤트 없는 브랜드 {b["name"]}')
    for s in b['stores']:
        for f in ('n', 'addr', 'hours', 'lat', 'lng'):
            need(s.get(f) not in (None, ''), f'지점 {f} 누락 {b["name"]} {s.get("n")}')
        need('undefined' not in json.dumps(s, ensure_ascii=False), f'지점 undefined {s.get("n")}')

# 5) 템플릿 잔재 (머리말·푸터)
head = html[:html.index('const DATA = ')]
for w in ('과천', '충남', '서산', 'gwacheon', '경기 통합'):
    need(w not in head, f'머리말 잔재 {w}')

print('places', len(places), 'clinics', len(CL), 'shops', len(DATA['places']), 'kids', len(kids),
      'events', len(events), 'brands', len(deals), 'stores', sum(len(b['stores']) for b in deals))
print('bad', len(bad))
for m in bad[:40]:
    print(' -', m)
sys.exit(1 if bad else 0)
