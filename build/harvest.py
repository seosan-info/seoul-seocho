#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카카오맵 공개 검색으로 서초구 상가(마트·운동·놀이터·키즈) 수집."""
import json, os, re, sys, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'

QUERIES = {
    'mart_big': ['서초구 대형마트', '서초구 이마트', '서초구 롯데마트', '서초구 코스트코',
                 '서초구 홈플러스', '서초구 하나로마트', '서초구 농협 하나로마트', '서초구 메가마트'],
    'mart_small': ['서초구 슈퍼마켓', '서초구 식자재마트', '서초구 청과', '서초구 정육점',
                   '서초구 반찬가게'],
    'mart_cvs': ['서초구 편의점', '서초구 GS25', '서초구 CU편의점', '서초구 세븐일레븐', '서초구 이마트24'],
    'mart_life': ['서초구 다이소', '서초구 생활용품'],
    'mart_market': ['서초구 전통시장', '서초구 재래시장'],
    'fit_public': ['서초구 수영장', '서초구 체육센터', '서초구 국민체육센터', '서초구 구민체육센터',
                   '서초구 테니스장', '서초구 축구장', '서초구 배드민턴'],
    'fit_gym': ['서초구 헬스장', '서초구 피트니스', '서초구 PT'],
    'fit_yoga': ['서초구 요가', '서초구 필라테스'],
    'fit_golf': ['서초구 골프연습장', '서초구 스크린골프', '서초구 실내골프'],
    'fit_martial': ['서초구 태권도', '서초구 합기도', '서초구 주짓수', '서초구 복싱'],
    'park_play': ['서초구 어린이공원', '서초구 근린공원', '서초구 놀이터', '서초구 공원'],
    'park_kids': ['서초구 키즈카페', '서초구 실내놀이터', '서초구 어린이놀이터'],
}

def search(q, page=1):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q) + f'&page={page}'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode('utf-8', 'replace')).get('place') or []
        except Exception:
            time.sleep(1 + attempt)
    return []

def norm(s):
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()

def main():
    groups = sys.argv[1].split(',') if len(sys.argv) > 1 else list(QUERIES)
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 230
    cache_path = os.path.join(RAW, 'kakao_places.json')
    cache = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}
    done_path = os.path.join(RAW, 'harvest_done.json')
    done = json.load(open(done_path, encoding='utf-8')) if os.path.exists(done_path) else []
    t0 = time.time()
    for g in groups:
        for q in QUERIES[g]:
            key = g + '|' + q
            if key in done:
                continue
            if time.time() - t0 > budget:
                print('budget', g, q, flush=True)
                json.dump(cache, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
                json.dump(done, open(done_path, 'w', encoding='utf-8'), ensure_ascii=False)
                return
            got = 0
            for page in range(1, 8):
                places = search(q, page)
                if not places:
                    break
                stop = True
                for p in places:
                    addr = (p.get('address') or '') + ' ' + (p.get('new_address') or '')
                    if '서초구' not in addr:
                        continue
                    stop = False
                    pid = p.get('confirmid')
                    if pid and (pid not in cache or not cache[pid].get('lon')):
                        cache[pid] = {k: p.get(k) for k in
                                      ('confirmid', 'name', 'address', 'new_address', 'tel', 'lat', 'lon',
                                       'cate_name_depth1', 'cate_name_depth2', 'cate_name_depth3',
                                       'last_cate_name', 'brandName', 'homepage', 'addinfo_parking',
                                       'addinfo_nursery', 'meta_keywords_disp')}
                        cache[pid]['g'] = g
                        got += 1
                if stop:
                    break
                time.sleep(0.15)
            done.append(key)
            print(g, q, got, flush=True)
            json.dump(cache, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
            json.dump(done, open(done_path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('total cached', len(cache))

if __name__ == '__main__':
    main()
