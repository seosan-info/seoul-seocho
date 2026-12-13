#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카카오맵 수집분 → 서초구 마트·운동·놀이터·키즈 데이터."""
import json, os, re, urllib.parse
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, 'raw', 'kakao_places.json')
OUT = os.path.join(BASE, 'data', 'shops.json')

def dong_of(v):
    disp = v.get('address') or ''
    m = re.search(r'서초구\s+(\S+동)', disp)
    if m:
        return m.group(1)
    m = re.search(r'서초구\s+(\S+동)', v.get('new_address') or '')
    return m.group(1) if m else '서초구'

def classify(v):
    d2 = v.get('cate_name_depth2') or ''
    d3 = v.get('cate_name_depth3') or ''
    name = v.get('name') or ''
    if d2 == '편의점':
        return 'mart_cvs'
    if d2 == '대형마트':
        return 'mart_big'
    if d2 == '슈퍼마켓':
        return 'mart_big' if d3 == '대형슈퍼' else 'mart_small'
    if d2 == '식품판매' and d3 in ('정육점', '과일,채소가게'):
        return 'mart_small'
    if d2 == '시장':
        return 'mart_market'
    if d2 == '생활용품점' and d3 in ('다이소', '무인양품', '모던하우스', '자주', '주방용품', '생활용품점', ''):
        return 'mart_life'
    if d2 == '수영,수상' and d3 == '수영장':
        return 'fit_public'
    if d2 in ('테니스', '축구'):
        return 'fit_public'
    if d2 == '스포츠시설' and ('체육센터' in name or '국민체육' in name or '구민' in name or '문화체육' in name):
        return 'fit_public'
    if d2 == '스포츠시설':
        return 'fit_gym'
    if d2 == '요가,필라테스':
        return 'fit_yoga'
    if d2 in ('무예', '복싱,권투'):
        return 'fit_martial'
    if d2 == '골프':
        return 'fit_golf'
    if d2 == '공원' and ('놀이터' in name or '공원' in name):
        return 'park_play'
    if d2 == '공원시설물' and '놀이터' in name:
        return 'park_play'
    if d2 == '유아' and d3 == '놀이시설':
        return 'park_kids'
    return None

DESC = {
    'mart_big': '대형마트·슈퍼', 'mart_small': '동네마트·식자재', 'mart_cvs': '편의점',
    'mart_market': '전통시장', 'mart_life': '생활용품점',
    'fit_public': '공공체육·수영 시설', 'fit_gym': '헬스·PT 시설', 'fit_yoga': '요가·필라테스',
    'fit_golf': '골프·스크린골프', 'fit_martial': '태권도·무예', 'park_play': '근린공원·놀이터',
    'park_kids': '키즈카페·실내놀이터',
}

def desc_of(g, v, dong):
    n = v.get('name') or ''
    if g == 'mart_big':
        s = f"{dong}에 있는 대형마트입니다. 휴무일과 영업시간은 매장 안내를 확인하세요."
    elif g == 'mart_small':
        s = f"{dong}에 있는 동네 마트·식자재 가게입니다."
    elif g == 'mart_cvs':
        s = f"{dong}에 있는 편의점입니다. 24시간 운영 여부는 매장마다 달라 방문 전에 확인하세요."
    elif g == 'mart_market':
        s = f"{dong} 일대의 전통시장입니다."
    elif g == 'mart_life':
        s = f"{dong}에 있는 생활용품점입니다."
    elif g == 'fit_public':
        s = f"{dong}에 있는 공공체육·수영 시설입니다. 이용 시간과 요금은 시설 안내를 확인하세요."
    elif g == 'fit_gym':
        s = f"{dong}에 있는 헬스·PT 시설입니다."
    elif g == 'fit_yoga':
        s = f"{dong}에 있는 요가·필라테스 수업 공간입니다."
    elif g == 'fit_golf':
        s = f"{dong}에 있는 골프연습장·스크린골프 시설입니다."
    elif g == 'fit_martial':
        s = f"{dong}에 있는 태권도·무예 도장입니다."
    elif g == 'park_play':
        s = f"{dong}에 있는 근린공원·놀이터입니다."
    else:
        s = f"{dong}에 있는 키즈카페·실내놀이터입니다. 이용 요금과 연령 기준은 방문 전에 확인하세요."
    if v.get('addinfo_parking') == 'Y':
        s += ' 주차 가능.'
    return s

def main():
    src = json.load(open(SRC, encoding='utf-8'))
    out, seen = [], set()
    for pid, v in src.items():
        g = classify(v)
        if not g:
            continue
        name = (v.get('name') or '').strip()
        lat, lng = v.get('lat'), v.get('lon')
        if not name or not lat or not lng:
            continue
        key = (g, re.sub(r'\s', '', name), round(float(lat), 5))
        if key in seen:
            continue
        seen.add(key)
        dong = dong_of(v)
        addr = (v.get('new_address') or v.get('address') or '').replace('서울특별시', '서울')
        item = {
            'n': name, 'g': g, 'sub': DESC[g], 'addr': addr, 'jibun': dong,
            'tel': v.get('tel') or '', 'desc': desc_of(g, v, dong),
            'tags': f"{name} {DESC[g]} {dong} 서초 {v.get('brandName') or ''}".strip(),
            'naver': 'https://map.naver.com/p/search/' + urllib.parse.quote(f"{name} {dong} 서초"),
            'kakao': f"https://place.map.kakao.com/{pid}",
            'lat': float(lat), 'lng': float(lng), 'cat': 'mart' if g.startswith('mart') else ('fit' if g.startswith('fit') else 'park'),
            'gu': dong, 'town': dong,
        }
        out.append(item)
    out.sort(key=lambda x: (x['g'], x['jibun'], x['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('total', len(out), Counter(x['g'] for x in out).most_common())
    print(Counter(x['jibun'] for x in out).most_common())

if __name__ == '__main__':
    main()
