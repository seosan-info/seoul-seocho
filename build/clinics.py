#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서초구 병의원·약국 — 건강보험심사평가원 공개자료(2026.9.) 기반.

- 병원정보서비스 · 약국정보서비스 · 세부정보(진료시간) · 진료과목정보
- 개인 휴대전화(010-)·개인메일은 넣지는다.
- 확인되지 않은 값은 '확인 필요'로 남긴다.
"""
import csv, json, re, os
from collections import defaultdict

RAW = os.path.join(os.path.dirname(__file__), '..', 'raw', 'hira')
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'places.json')

def rows(fn):
    with open(os.path.join(RAW, fn), encoding='cp949', newline='') as fh:
        yield from csv.DictReader(fh)

def hm(v):
    """'900'/'1830' → '09:00'/'18:30' (HHMM)."""
    v = (v or '').strip()
    if not v or not v.isdigit():
        return ''
    v = v.zfill(4)
    return f"{v[:2]}:{v[2:]}"

DAYS = ['월', '화', '수', '목', '금', '토', '일']
KEY = ['월요일', '화요일', '수요일', '목요일', '금요일', '토요일', '일요일']

def hours_of(d):
    """세부정보 → (사람이 읽는 hours, hx, night, holiday)."""
    segs = []          # [(dow_list, open, close)]
    for i, k in enumerate(KEY):
        o = hm(d.get('진료시작시간_' + k))
        c = hm(d.get('진료종료시간_' + k))
        if o and c and o != '00:00' and c != '00:00':
            segs.append((i + 1, o, c))
    if not segs:
        return '', '', False, False
    # 연속 요일 중 같은 시간 묶기
    groups = []
    for dow, o, c in segs:
        if groups and groups[-1][2] == o and groups[-1][3] == c and groups[-1][1] == dow - 1:
            groups[-1][1] = dow
        else:
            groups.append([dow, dow, o, c])
    parts = []
    for a, b, o, c in groups:
        ds = DAYS[a - 1] if a == b else (DAYS[a - 1] + '~' + DAYS[b - 1])
        parts.append(f"{ds} {o}~{c}")
    # 휴진 안내
    closed = []
    if any(x[0] == 7 for x in segs):
        pass
    else:
        closed.append('일')
    # 일요일·공휴일 진료 여부
    sunday = any(x[0] == 7 for x in segs)
    holiday_note = (d.get('휴진안내_공휴일') or '').strip()
    holiday = sunday or (holiday_note and '휴진' not in holiday_note)
    if closed:
        parts.append('일 휴무')
    if holiday_note and '휴진' not in holiday_note:
        parts.append(f"공휴일 {holiday_note}")
    # 야간: 평일 20시 이후 종료
    night = False
    for dow, o, c in segs:
        if dow <= 5 and c >= '20:00':
            night = True
    hx = '; '.join(
        (f"{a}" if a == b else f"{a}-{b}") + f" {o}-{c}" for a, b, o, c in groups)
    return ' · '.join(parts), hx, night, holiday

SUB_BY_SPEC = [
    ('소아청소년과', '소아청소년과'),
    ('이비인후과', '이비인후과'),
    ('산부인과', '산부인과'),
    ('내과', '내과·가정의학과'), ('가정의학과', '내과·가정의학과'),
    ('정형외과', '정형외과·외과'), ('외과', '정형외과·외과'), ('신경외과', '정형외과·외과'),
    ('마취통증의학과', '정형외과·외과'), ('재활의학과', '정형외과·외과'),
    ('피부과', '피부과·비뇨기과·신경과'), ('성형외과', '피부과·비뇨기과·신경과'),
    ('비뇨의학과', '피부과·비뇨기과·신경과'), ('비뇨기과', '피부과·비뇨기과·신경과'),
    ('신경과', '피부과·비뇨기과·신경과'), ('정신건강의학과', '피부과·비뇨기과·신경과'),
    ('안과', '안과·기타'), ('영상의학과', '안과·기타'), ('방사선종양학과', '안과·기타'),
    ('병리과', '안과·기타'), ('진단검사의학과', '안과·기타'), ('핵의학과', '안과·기타'),
    ('결핵과', '안과·기타'), ('예방의학과', '안과·기타'), ('응급의학과', '안과·기타'),
    ('흉부외과', '안과·기타'), ('심장혈관흉부외과', '안과·기타'), ('신경과', '안과·기타'),
    ('일반의', '일반의원'),
]
KIND_SUB = {
    '보건소': '보건기관', '보건지소': '보건기관', '보건진료소': '보건기관',
    '종합병원': '종합병원·응급', '상급종합': '종합병원·응급',
    '병원': '병원·요양병원', '요양병원': '병원·요양병원',
    '치과병원': '병원·요양병원', '한방병원': '병원·요양병원',
}

def pick_sub(kind, specs):
    if kind in KIND_SUB:
        return KIND_SUB[kind]
    if kind == '치과의원':
        return '치과'
    if kind == '한의원':
        return '한의원·한방'
    for code, label in SUB_BY_SPEC:
        if any(code in s for s in specs):
            return label
    return '일반의원'

def clean_tel(t):
    t = (t or '').strip()
    if not t:
        return ''
    if t.startswith('010') or re.match(r'^01[016789]', t.replace('-', '')):
        return ''   # 개인 휴대전화는 넣지 않는다
    return t

def dong_of(addr, emd):
    m = re.search(r'서초구\s+\S+\s+(\d+(?:-\d+)?)\s*\(([^)]+)\)', addr or '')
    if m and m.group(2).endswith('동'):
        return m.group(2)
    if emd and emd.endswith('동'):
        return emd
    m = re.search(r'\(([^)]+동)\)', addr or '')
    return m.group(1) if m else (emd or '')

def main():
    hosp = [r for r in rows('1.병원정보서비스(2026.9.).csv') if r['시군구코드명'] == '서초구']
    pharm = [r for r in rows('2.약국정보서비스(2026.9.).csv') if r['시군구코드명'] == '서초구']
    detail = {r['암호화요양기호']: r for r in rows('4.의료기관별상세정보서비스_02_세부정보(2026.9.).csv')}
    specs = defaultdict(list)
    for r in rows('5.의료기관별상세정보서비스_03_진료과목정보(2026.9.).csv'):
        specs[r['암호화요양기호']].append(r['진료과목코드명'])

    out = []
    for r, is_pharm in [(x, False) for x in hosp] + [(x, True) for x in pharm]:
        key = r['암호화요양기호']
        name = r['요양기관명'].strip()
        kind = r.get('종별코드명', '').strip()
        addr = (r.get('주소') or '').replace('서울특별시', '서울').strip()
        dong = dong_of(addr, r.get('읍면동', ''))
        tel = clean_tel(r.get('전화번호'))
        try:
            lat = float(r.get('좌표(Y)') or 0)
            lng = float(r.get('좌표(X)') or 0)
        except ValueError:
            lat = lng = 0
        sp = specs.get(key, [])
        hours, hx, night, holiday = ('', '', False, False)
        if key in detail:
            hours, hx, night, holiday = hours_of(detail[key])
        if is_pharm:
            g, sub = 'pharm', '약국'
            desc = "처방 조제와 일반의약품을 파는 약국입니다."
            tags = f"{name} 약국 {dong} 서초"
        else:
            g, sub = 'clinic', pick_sub(kind, sp)
            if kind in ('병원', '종합병원', '상급종합', '요양병원', '한방병원', '치과병원'):
                desc = f"{kind}급 의료기관으로 여러 진료과를 함께 봅니다."
            elif sub == '치과':
                desc = "충치·잇몸 치료와 정기 검진을 보는 치과 의원입니다."
            elif sub == '한의원·한방':
                desc = "침·한약으로 진료하는 한의원입니다."
            elif sub == '보건기관':
                desc = "서초구에서 운영하는 보건기관입니다."
            elif sub == '소아청소년과':
                desc = "영유아와 어린이 진료를 보는 소아청소년과입니다."
            elif sub == '산부인과':
                desc = "여성 건강과 임신·출산 진료를 보는 산부인과입니다."
            elif sub == '이비인후과':
                desc = "귀·코·목 증상과 감기 진료를 보는 이비인후과입니다."
            elif sub == '정형외과·외과':
                desc = "관절·척추 통증과 가벼운 외상을 보는 의원입니다."
            elif sub == '피부과·비뇨기과·신경과':
                desc = "피부·비뇨·신경 분야 전문 진료를 보는 의원입니다."
            elif sub == '안과·기타':
                desc = "전문 분야 진료를 보는 의원입니다."
            elif sub == '내과·가정의학과':
                desc = "감기·만성질환 등 전반을 진료하는 의원입니다."
            else:
                desc = "동네에서 전반적인 진료를 보는 의원입니다."
            tags = f"{name} {' '.join(dict.fromkeys(sp))} {sub} {dong} 서초 병의원"
        item = {
            "n": name, "g": g, "sub": sub, "addr": addr, "jibun": dong,
            "tel": tel, "desc": desc, "tags": tags.strip(),
            "naver": "https://map.naver.com/p/search/" + __import__('urllib.parse', fromlist=['quote']).quote(f"{name} {dong} 서초"),
            "lat": round(lat, 6), "lng": round(lng, 6), "cat": "clinic",
            "gu": dong, "town": dong, "specs": sp[:3],
        }
        if hours:
            item['hours'] = hours
        if hx:
            item['hx'] = hx
        if night:
            item['night'] = True
        if holiday:
            item['holiday'] = True
        out.append(item)

    out.sort(key=lambda x: (0 if x['g'] == 'clinic' else 1, x['jibun'], x['n']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('total', len(out), Counter(x['g'] for x in out))
    print('hours', sum(1 for x in out if x.get('hours')), 'night', sum(1 for x in out if x.get('night')),
          'holiday', sum(1 for x in out if x.get('holiday')))
    print(Counter(x['sub'] for x in out).most_common())
    print(Counter(x['jibun'] for x in out).most_common())

if __name__ == '__main__':
    main()
