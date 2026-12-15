#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서초구 생활정보 사이트 빌드 — 템플릿(과천 최신본) + 서초 데이터 → index.html / data-clinic.js."""
import json, os, re, html, shutil, urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = '/workspace/work/gwacheon/index.template.html'
OUT = BASE
DATA = os.path.join(BASE, 'data')
J = lambda p: json.load(open(os.path.join(DATA, p), encoding='utf-8'))


def JR(p):
    """2MB 분할 샤드(kids_raw.json + kids_raw-2.json …)를 순서대로 이어 붙여 읽는다(2026-12-16)."""
    import glob, re as _re
    base = p[:-5]
    files = [p] + sorted(glob.glob(os.path.join(DATA, base + '-[0-9]*.json')),
                         key=lambda x: int(_re.search(r'-(\d+)\.json$', x).group(1)))
    out = []
    for f in files:
        v = json.load(open(f, encoding='utf-8'))
        out = out + v if isinstance(v, list) else v
    return out

KIDS_CAP = {'1h': 780, '2h': 380, '3h': 220}

CURATE = {
    '예술의전당': ('전체', '공연·전시별 상이', '공연·전시 일정에 따름'),
    '국립국악원': ('전체', '공연별 상이', '공연 일정에 따름'),
    '양재시민의숲': ('전체', '무료', '상시 개방'),
    '반포한강공원': ('전체', '무료', '상시 개방(시설별 상이)'),
    '서리풀공원': ('전체', '무료', '상시 개방'),
    '몽마르뜨공원': ('전체', '무료', '상시 개방'),
    '우면산': ('전체', '무료', '상시 개방'),
    '청계산': ('전체', '무료', '상시 개방'),
    '국립중앙도서관': ('전체', '무료', '운영시간 확인 필요'),
    '서울대공원': ('전체', '동물원·테마가든 유료', '운영시간 확인 필요'),
}

ALLOW = ('서울', '인천', '경기', '강원', '충북',
         '수원', '성남', '고양', '용인', '부천', '안산', '안양', '남양주', '화성', '평택', '의정부',
         '시흥', '파주', '광명', '김포', '군포', '광주', '이천', '양주', '오산', '구리', '안성',
         '포천', '의왕', '하남', '여주', '동두천', '과천', '양평', '가평', '연천',
         '남동', '연수', '부평', '계양', '미추홀', '강화', '옹진', '영종', '서해', '제물', '검단',
         '춘천', '원주', '강릉', '속초', '삼척', '동해', '태백', '홍천', '횡성', '영월', '평창',
         '정선', '철원', '화천', '양구', '인제', '양양',
         '청주', '충주', '제천', '음성', '진천', '증평', '괴산', '보은', '옥천', '영동', '단양')

def kids():
    src = [k for k in JR('kids_raw.json') if any(t in (k.get('region') or '') for t in ALLOW)]
    # 서초구 안(같은 지역) 우선, 밴드별 가까운 순
    out = []
    for band in ('1h', '2h', '3h'):
        rows = [k for k in src if k['band'] == band]
        local = [k for k in rows if '서초구' in (k.get('region') or '')]
        rest = [k for k in rows if k not in local]
        keep = local + rest[:max(0, KIDS_CAP[band] - len(local))]
        out += keep
    for k in out:
        c = CURATE.get(k['n'])
        if c:
            k['age'], k['fee'], k['hours'] = c
        elif any(w in (k.get('kind') or '') for w in ('공원', '자연', '산', '숲', '한강')):
            k['age'] = k.get('age') or '전체'
            k['fee'] = '무료(시설별 별도)'
            k['hours'] = '상시 개방'
        elif 'kids' in (k.get('kt') or '') or '플레이' in (k.get('kind') or '') or '키즈' in (k.get('n') or ''):
            k['age'] = '이용 연령 확인 필요'
            k['fee'] = '요금 확인 필요'
            k['hours'] = '운영시간 확인 필요'
        else:
            k['age'] = k.get('age') or '전체'
            k['fee'] = k.get('fee') or '요금 확인 필요'
            k['hours'] = k.get('hours') or '운영시간 확인 필요'
        k['tags'] = ' '.join([k['n'], k.get('region') or '', k.get('kind') or '',
                              k.get('age') or '', k.get('fee') or '', '나들이 아이 키즈 아이 나들이'])
    return out

def bus_consts(b):
    city = b['city']
    return (
        'const TERM_INFO = ' + json.dumps(b['terminal'], ensure_ascii=False, separators=(',', ':')) + ';\n'
        'const TERM_ROUTES = ' + json.dumps(b['inter'], ensure_ascii=False, separators=(',', ':')) + ';\n'
        'const BUS = ' + json.dumps({'city': city}, ensure_ascii=False, separators=(',', ':')) + ';\n'
    )

def subway_html(b):
    rows = ''.join(
        f"<tr><td>{s['line']}</td><td>{s['st']}</td><td>{s.get('note') or '—'}</td></tr>"
        for s in b['subway'])
    return (
        '<div class="termnote"><b>서초구 지하철역</b>'
        '<p>서초구에 있는 지하철역과 환승 노선입니다. 첫차·막차 시각과 출입구 안내는 역별로 다르므로 '
        '서울교통공사·서울시메트로9호선·네오트랜스 안내에서 확인하세요.</p>'
        '<div style="overflow-x:auto;margin-top:8px"><table style="border-collapse:collapse;width:100%;font-size:13px">'
        '<thead><tr><th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">노선</th>'
        '<th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">역</th>'
        '<th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">환승·안내</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div></div>')

def main():
    tpl = open(TPL, encoding='utf-8').read()
    clinics = J('places.json')
    shops = J('shops.json')
    kids_src = kids()
    events = J('events.json')
    deals = J('deals.json')
    _dj = json.dumps(deals, ensure_ascii=False)
    _dj = _dj.replace('서산·당진·예산·보령·홍성 지역 매장은', '일부 지역 매장은')
    _dj = _dj.replace('서산점은 진행 매장 리스트에 포함됩니다.', '진행 매장은 공식 안내의 매장 리스트에서 확인하세요.')
    deals = json.loads(_dj)
    bus = J('bus.json')

    # 개인 휴대전화(010-)는 싣지 않는다 — 상가·할인 지점 포함
    _mob = re.compile(r'01[016789]')
    for _p in shops:
        if _mob.search((_p.get('tel') or '').replace('-', '')):
            _p['tel'] = ''
    for _b in deals['brands']:
        for _s in _b['stores']:
            if _mob.search((_s.get('tel') or '').replace('-', '')):
                _s['tel'] = ''

    # 병의원·약국 지도 버튼 — 카카오맵 place id 가 있으면 장소 링크, 없으면 이름 검색 링크
    _km = json.load(open(os.path.join(BASE, 'raw', 'kakao_match.json'), encoding='utf-8'))
    for _p in clinics:
        _pid = _km.get(_p['n'])
        _p['kakao'] = (f"https://place.map.kakao.com/{_pid}" if _pid else
                       'https://map.kakao.com/?q=' + urllib.parse.quote(f"{_p['n']} {_p.get('jibun') or ''}"))

    places = shops
    months = []
    for e in events:
        for m in e.get('months', []):
            if m not in months:
                months.append(m)
    months.sort()
    meta = {
        'n_all': len(places) + len(clinics) + len(kids_src) + len(events),
        'n_place': len(places) + len(clinics),
        'n_kid': len(kids_src), 'n_park': 0, 'n_event': len(events),
        'n_deal': sum(len(b['stores']) for b in deals['brands']),
        'months': months, 'updated': '2026-12-13', 'events_updated': '2026-12-13',
        'kids_updated': '2026-12-13',
    }
    data = {'places': places, 'kids': kids_src, 'parks': [], 'events': events,
            'deals': deals, 'bus': {'city': bus['city']}, 'meta': meta}

    # ── 문자열 치환 (구체 → 일반 순서)
    def rep(s):
        pairs = [
            ('과천시청', '서초구청'), ('과천시', '서초구'), ('과천공용버스터미널', '서울남부터미널'),
            ('과천터미널', '서울남부터미널'), ('과천역', '양재역'), ('과천', '서초'),
            ('경기 통합생활정보', '서울 통합생활정보'), ('경기버스정보', '서울시 버스정보'),
            ('경기도·경기버스정보', '서울시 버스정보'), ('경기권 공통 구조', '공통 구조'),
            ('경기 과천', '서울 서초'), ('경기', '서울'),
            ('gwacheon', 'seoul-seocho'), ('GWACHEON_CLINIC', 'SEOCHO_CLINIC'),
            ('data-hotdeal-topbar="1"', 'data-hotdeal-topbar="1"'),
        ]
        for a, b in pairs:
            s = s.replace(a, b)
        return s

    tpl = rep(tpl)

    # 상단 허브 → 서울 통합생활정보
    tpl = tpl.replace('href="/gyeonggi/?me=1"', 'href="/seoul/?me=1"')
    tpl = tpl.replace('data-hub-back="https://seosan-info.github.io/gyeonggi/"',
                      'data-hub-back="https://seosan-info.github.io/seoul/"')

    # 제목·설명·키워드
    n_place = meta['n_place']
    title = (f"서초구 생활정보 | 병의원·약국·마트·놀이터 {n_place:,}곳 · 축제·공연 {len(events)}건")
    desc = (f"서울 서초구 생활 정보를 한 장에. 병의원·약국 {n_place:,}곳, 마트·편의 {sum(1 for p in places if p['g'].startswith('mart')):,}, "
            f"운동·체육 {sum(1 for p in places if p['g'].startswith('fit')):,}, 놀이터·키즈카페 {sum(1 for p in places if p['g'].startswith('park')):,}곳, "
            f"서초구청에서 차로 3시간 안 아이 나들이 {len(kids_src):,}곳, 축제·공연·전시 {len(events)}건, "
            f"12월 할인·이벤트 {len(deals['brands'])}개 브랜드({meta['n_deal']}개 지점), 서울 지하철역 17곳과 서울남부터미널 시외버스 노선까지 "
            f"2026년 12월 13일 기준 공개 자료와 지도 교차확인으로 정리했습니다.")
    kw = ("서초구, 서초 생활정보, 서초동, 방배동, 반포동, 잠원동, 양재동, 우면동, 내곡동, 예술의전당, 국립국악원, 양재시민의숲, "
          "반포한강공원, 서리풀공원, 서울남부터미널, 서초 병원, 야간병원, 소아과, 아이랑 갈만한곳, 키즈카페, 마트 휴무일, 축제, 대형마트, 지하철")
    tpl = re.sub(r'<title>[^<]*</title>', '<title>' + html.escape(title) + '</title>', tpl, count=1)
    tpl = re.sub(r'<meta name="description" content="[^"]*">',
                 '<meta name="description" content="' + html.escape(desc, quote=True) + '">', tpl, count=1)
    tpl = re.sub(r'<meta name="keywords" content="[^"]*">',
                 '<meta name="keywords" content="' + html.escape(kw, quote=True) + '">', tpl, count=1)
    tpl = tpl.replace('서초구 — 버스·야간병원·아이랑 갈만한곳·축제·할인 한눈에',
                      '서초구 — 지하철·야간병원·아이랑 갈만한곳·축제·할인 한눈에')
    tpl = tpl.replace('서초구 지하철 시간표·실시간 도착, 야간·휴일 병원·약국·소아과, 서울대공원·서울랜드·과학관 등 아이랑 갈 만한 곳, 축제·공연·전시, 마트 할인까지 한 페이지에.',
                      '서초구 지하철역 안내, 야간·휴일 병원·약국·소아과, 예술의전당·국립국악원·양재시민의숲·반포한강공원 등 아이랑 갈 만한 곳, 축제·공연·전시, 마트 할인까지 한 페이지에.')
    tpl = tpl.replace('서울대공원과 관악산 자락, 국립현대미술관을 그린 수채화풍 일러스트 — 서초구 생활정보',
                      '양재천과 예술의전당, 서초의 도심 풍경을 그린 수채화풍 일러스트 — 서초구 생활정보')

    # 동 선택 버튼
    dongs = ['서초동', '잠원동', '반포동', '방배동', '양재동', '우면동', '내곡동', '신원동']
    town = '\n'.join(f'      <button type="button" data-town="{d}" aria-pressed="false">{d}</button>' for d in dongs)
    tpl = re.sub(r'<div class="townrow" id="townrow" role="group" aria-label="동 선택">.*?</div>',
                 '<div class="townrow" id="townrow" role="group" aria-label="동 선택">\n' + town + '\n    </div>',
                 tpl, flags=re.S)

    # 12/12 슬림 UI 패치가 .georow 를 DOM 에서 지워 #geomsg 까지 없앤다 → 숨김 상태로 남겨
    # 위치 차단 안내(#geomsg)가 계속 동작하게 한다(화면 모양은 CSS display:none 그대로).
    tpl = tpl.replace('if (gr.parentNode) gr.parentNode.removeChild(gr);',
                      '/* .georow 는 CSS 로 숨기고 DOM 에는 남긴다(#geomsg 안내 유지) */')

    # 버스 상수 교체
    tpl = re.sub(r'const TERM_INFO = .*?\nconst TERM_ROUTES = .*?\n(?:const TERM_NOTE = .*?\n)?const BUS = \{.*?\};\nconst B_NOTE_CITY = .*?\nconst B_SRC_CITY = .*?\n',
                 lambda m: bus_consts(bus) +
                 'const TERM_NOTE = ' + json.dumps(subway_html(bus), ensure_ascii=False) + ';\n'
                 'const B_NOTE_CITY = "카카오맵 버스 검색(2026-12-13)에서 서초역 반경 1km에 잡힌 서울 간선·지선·마을·광역·공항 노선 목록입니다. 첫차·막차와 배차 간격은 서울시 버스정보(bus.seoul.go.kr)에서 확인하세요.";\n'
                 'const B_SRC_CITY = "카카오맵 버스(서초역 주변 노선) · 서울시 버스정보 · 2026-12-13";\n',
                 tpl, flags=re.S)

    tpl = tpl.replace("const TERM_NOTE = '';\n", '', 1)

    # 실시간 버스(TAGO) — 서울은 시 단위 코드가 없어 정류장 실시간 목록을 비운다
    tpl = re.sub(r'const NS_DEF = \{ lat: [0-9.]+, lng: [0-9.]+ \};.*?const NS_CITY = "[^"]*";.*?const NS_DEF_LABEL = \'[^\']*\';',
                 "const NS_DEF = { lat: 37.4835872, lng: 127.0326987 };   /* 서초구청 */\nconst NS_CITY = \"11\";\nconst NS_DEF_LABEL = '서초구청';",
                 tpl, flags=re.S)
    tpl = re.sub(r'const NS_STOPS = \[.*?\];', 'const NS_STOPS = [];', tpl, flags=re.S)

    # 긴 병원·업체 이름이 카드 밖으로 넘치지 않게 (384px 가로 넘침 0)
    tpl = tpl.replace('</head>', '<style>/* 긴 이름 줄바꿈 — 가로 넘침 방지 */\n'
                      '.card h3,.card-id .chip{overflow-wrap:anywhere}\n'
                      '</style>\n</head>', 1)

    tpl = tpl.replace('entry.1841348271=%EA%B3%BC%EC%B2%9C%EC%8B%9C', 'entry.1841348271=%EC%84%9C%EC%B4%88%EA%B5%AC')
    tpl = tpl.replace('데이터 출처: 건강보험심사평가원 · 국토교통부(TAGO)',
                      '데이터 출처: 건강보험심사평가원 · 카카오맵 · 서울시 버스정보')

    # 서울은 TAGO 도시코드가 없어 정류장 실시간을 못 붙인다 → 실시간 블록을 숨긴다
    tpl = tpl.replace("el.list.innerHTML = nsShell()\n    + `",
                      "el.list.innerHTML = (NS_HUBS.length ? nsShell() : '')\n    + `")

    # 서울은 TAGO 도시코드가 없어 정류장 실시간 목록을 비운다(블록도 숨김)
    tpl = re.sub(r'const NS_HUBS = \[.*?\n\];', 'const NS_HUBS = [];', tpl, flags=re.S)

    # 데이터 주입
    tpl = tpl.replace('const DATA = __DATA__;',
                      'const DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')

    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(tpl)
    open(os.path.join(OUT, 'data-clinic.js'), 'w', encoding='utf-8').write(
        '/* 서초구 병의원·약국 %d곳 — 건강보험심사평가원 공개자료(2026.9.) 기준. */\n' % len(clinics) +
        'window.SEOCHO_CLINIC = ' + json.dumps(clinics, ensure_ascii=False, separators=(',', ':')) + ';\n')

    print('places(shops)', len(places), 'clinics', len(clinics), 'kids', len(kids_src),
          'events', len(events), 'deals', len(deals['brands']))
    for k, v in [('__DATA__', '__DATA__'), ('과천', '과천'), ('경기', '경기'), ('gwacheon', 'gwacheon'),
                 ('GWACHEON', 'GWACHEON'), ('충남', '충남'), ('서산', '서산'), ('undefined', 'undefined')]:
        print('leftover', k, tpl.count(v))

if __name__ == '__main__':
    main()
