# 2027 연봉·퇴직금·실업급여 계산기 (salary-calc-2027)

2027년 1월 1일 기준 공식 요율로 ① 연봉·월급 실수령액(2026년 비교 포함) ② 퇴직금 ③ 실업급여를 계산하는 단일 파일 HTML 미니앱.

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | 단일 파일 앱(외부 CDN·폰트·이미지 없음, 오프라인·GitHub Pages 겸용). 근로소득 간이세액표(2026.2.27 개정) 646행×11열 내장 |
| `og.png` | 1200×630 공유 이미지 |
| `preview_salary.png` | 모바일 390px 전체 화면 미리보기(연봉·월급 탭) |
| `preview_severance.png` | 모바일 390px 전체 화면 미리보기(퇴직금 탭) |
| `sources.md` | 2027년 요율·실업급여·간이세액표 출처와 한계 정리 |
| `tests/check.js` | 로직·데이터·HTML 검증 178항목 |
| `tests/run_check_quickjs.py` | node 없는 환경용 quickjs 실행 래퍼 |
| `tests/browser_test.py` | Playwright 390×844·1280×720, 콘솔 에러 0·가로 넘침 0·상호작용 152항목 + 미리보기 캡처 |
| `tests/make_og.py` | `og.png` 생성 스크립트(Pillow) |

## 검증

```bash
python3 mini-apps/salary-calc-2027/tests/run_check_quickjs.py   # PASS 178 / FAIL 0
python3 mini-apps/salary-calc-2027/tests/browser_test.py        # PASS 152 / FAIL 0
python3 mini-apps/salary-calc-2027/tests/make_og.py             # og.png 재생성
```

## 배포 상태

- GitHub 공개 저장소 **`1minlab/salary-calc-2027`**의 `main`·`gh-pages` 브랜치에 배포 완료(2027-01-01 18:19 KST).
- GitHub Pages: 소스 `gh-pages / (root)` · 상태 `built` · 공개 URL **https://1minlab.github.io/salary-calc-2027/** (HTTP 200, 라이브 `index.html`·`og.png` SHA-256 로컬 원본과 일치).
- 1minlab 통합 허브(`https://1minlab.github.io/1minlab-hub/`)에 10번째 툴(LIVE 10/10)로 등재.
- Pickle 미니앱 등록(`mini-app create mini-apps/salary-calc-2027/index.html --icon 🧮`)은 아직 하지 않음.
