# 서초구 생활정보 — `seoul-seocho`

서울특별시 서초구(법정동 서초·잠원·반포·방배·양재·우면·내곡·신원·염곡·원지동) 생활정보를 한 장에 모은 정적 사이트입니다.
`seosan-info` 공통 구조(9개 탭 · 2026-12-12 슬림 UI · 쿠팡 `intent://` 미사용 원본 링크)를 따릅니다.

- 주소(개통 후): `https://seosan-info.github.io/seoul-seocho/`
- 상단 허브: `/seoul/?me=1` (서울 통합생활정보)
- 맨 위 띠배너: `https://seosan-info.github.io/hotdeal/` (`data-hotdeal-topbar="1"`)

## 탭과 수록량 (2026-12-13 기준)

| 탭 | 수량 | 출처 |
|---|---|---|
| 🏥 병의원·약국 | 1,939곳 (의원 991·치과 316·한의원 271·병원 30·보건기관 3·약국 327 / 🌙야간진료 112 · 🗓일·공휴일 64) | 건강보험심사평가원 공개자료 2026.9(병원·약국·세부정보·진료과목) |
| 🛒 마트·편의 | 613곳 (편의점 362 · 동네마트·식자재 160 · 대형마트·슈퍼 51 · 생활·편의 35 · 전통시장 5) | 카카오맵 공개 검색 2026-12-13 |
| 💪 운동·체육 | 621곳 (헬스·PT 183 · 요가·필라테스 154 · 골프 126 · 태권도·무예 92 · 공공체육·수영 66) | 카카오맵 |
| 🛝 놀이터·키즈 | 149곳 (근린공원·놀이터 121 · 키즈카페·실내놀이터 28) | 카카오맵 |
| 🚗 아이 나들이 | 1,380곳 (1h 780 · 2h 380 · 3h 220) | 카카오맵·기존 지역 사이트 수집 풀 + 서초구청 출발 OSRM 실제 도로 소요시간 ×1.03 |
| 🎉 축제·공연 | 18건 (축제·행사 4 · 공연 12 · 전시 2) | 예술의전당·국립국악원·서초문화재단·서울시 미래한강본부·문화체육관광부 공연정보 |
| 🎁 내주변할인 | 43개 브랜드 · 441개 지점 | 12월 공용 할인 이벤트(서산 시내권 최신본) + 카카오맵 서초구 지점 |
| 🚌 버스노선표 | 서울 버스 30개 노선 + 지하철역 17곳 + 서울남부터미널 시외버스 15개 노선 | 카카오맵 버스(서초역 반경 1km) · 서울교통공사 역 안내 · 서울남부터미널 시간표(2026-12-13) |
| 🔥 실시간핫딜 | 12카드 | `hotdeal/deals.json` 실시간 연동 |

## 파일

- `index.html` — 빌드 산출물(데이터 내장, 2.7MB)
- `data-clinic.js` — 병의원·약국 분리 데이터(`window.SEOCHO_CLINIC`)
- `guide/` — 탭별·동별 정적 SEO 페이지 15쪽(동 5곳), `sitemap.xml`(16 URL)
- `banner.jpg` · `og.jpg` — 양재천과 예술의전당, 서초 도심을 그린 수채화풍 일러스트(생성 이미지)
- `sw.js` · `manifest.json` · 아이콘 — 홈 화면 추가용
- `tools/gen_guide.py` — `index.html`의 `DATA`를 읽어 `guide/`와 `sitemap.xml`을 다시 만든다
- `build/` — 수집·빌드·검증 스크립트(`clinics.py`·`harvest.py`·`shops.py`·`kids.py`·`events.py`·`deals.py`·`build.py`·`verify.py`·`audit.py`·`syntax_check.py`)

## 빌드

```bash
python3 build/clinics.py            # 심평원 CSV → data/places.json
python3 build/harvest.py all        # 카카오맵 상가 수집
python3 build/shops.py              # → data/shops.json
python3 build/kids.py               # OSRM 밴드 계산 → data/kids_raw.json
python3 build/events.py             # → data/events.json
python3 build/deals.py              # → data/deals.json
python3 build/build.py              # 템플릿 + 데이터 → index.html / data-clinic.js
python3 tools/gen_guide.py          # → guide/ · sitemap.xml
LD_LIBRARY_PATH=/workspace/work/libs/usr/lib/x86_64-linux-gnu:/workspace/work/libs2:/workspace/work/libs/lib/x86_64-linux-gnu \
  python3 build/verify.py           # Playwright 384·390px
python3 build/audit.py && python3 build/syntax_check.py
```

## 원칙

- 개인 휴대전화(010-)·개인 이메일·API 키는 넣지 않는다(빌드 단계에서 제거).
- 나들이 탭에는 `무료주차` 필터·태그·문구를 넣지 않는다. 요금·시간이 확인되지 않은 곳은 `요금 확인 필요`·`운영시간 확인 필요`로 남긴다.
- 축제·공연은 2026-12-13 ~ 2027-02-28에 끝나는 일정만 싣는다(2027-03-01 이후 종료 제외).
- 동별 페이지는 인구 3만 이상이면서 병의원·약국이 5곳 이상인 법정동(서초·방배·반포·잠원·양재)만 만들고, 우면·내곡·신원·염곡·원지동은 `/guide/dong/` 통합 현황에 묶는다(2026-10 주민등록 인구 기준).
- 위치 정렬 안내 줄(`#geobtn`/`#geomsg`)은 12/12 슬림 UI에서 CSS로 숨기되 DOM에 남겨 차단 안내 문구와 위치 팝업이 계속 동작한다.
- 상단 할인정보 링크는 쿠팡 파트너스 활동의 일환으로 수수료를 받을 수 있다.
