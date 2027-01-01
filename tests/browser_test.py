#!/usr/bin/env python3
"""Playwright(Chromium)으로 모바일 390×844 · 데스크톱 1280×720에서
콘솔 에러 0, 가로 넘침 0, 계산 결과·탭·프리셋·레이아웃을 검증한다.

실행: python3 mini-apps/salary-calc-2027/tests/browser_test.py
"""
import functools
import http.server
import os
import pathlib
import socketserver
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.cache/ms-playwright")
_LIB = "/workspace/tmp/libs/root/usr/lib/x86_64-linux-gnu"
if pathlib.Path(_LIB).exists() and _LIB not in os.environ.get("LD_LIBRARY_PATH", ""):
    os.environ["LD_LIBRARY_PATH"] = _LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright  # noqa: E402

PASS = 0
FAIL = 0


def ok(cond, msg):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  ok  ", msg)
    else:
        FAIL += 1
        print("  FAIL:", msg)


def eq(actual, expected, msg):
    ok(actual == expected, f"{msg} — expected {expected!r}, got {actual!r}")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def txt(page, sel):
    return page.locator(sel).inner_text().strip()


def overflow_js():
    return """() => {
      const de = document.documentElement;
      const vw = window.innerWidth;
      const bad = [];
      if (de.scrollWidth > vw + 0) bad.push('document.scrollWidth=' + de.scrollWidth);
      document.querySelectorAll('.card, .result-card, .tab, .chip, .tool, .foot, .tabs').forEach(el => {
        const cs = getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden') return;
        const r = el.getBoundingClientRect();
        if (r.width > 0 && (r.right > vw + 1 || r.left < -1)) {
          if (el.closest('.chips')) return; // 가로 스크롤 칩은 의도적으로 넘침
          bad.push((el.id || el.className) + ' left=' + Math.round(r.left) + ' right=' + Math.round(r.right));
        }
      });
      return bad;
    }"""


def new_page(browser, width, height, scheme="light"):
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              locale="ko-KR", timezone_id="Asia/Seoul",
                              color_scheme=scheme, device_scale_factor=1)
    page = ctx.new_page()
    errors = []
    requests = []
    page.on("console", lambda m: errors.append("console:" + m.type + ":" + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror:" + str(e)))
    page.on("request", lambda r: requests.append(r.url))
    return ctx, page, errors, requests


def run_view(browser, port, width, height, label, save_prefix=None):
    print(f"\n[{label}] {width}x{height}")
    ctx, page, errors, requests = new_page(browser, width, height)
    page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
    page.wait_for_timeout(250)

    eq(page.title(), "2027 연봉·월급 실수령액·퇴직금·실업급여 계산기", f"{label} title")
    eq(errors, [], f"{label} 로드 콘솔 에러 0")
    ok(all(u.startswith(f"http://127.0.0.1:{port}/") for u in requests), f"{label} 외부 요청 0 ({len(requests)}건)")
    eq(page.evaluate(overflow_js()), [], f"{label} 가로 넘침 0 (연봉 탭)")

    # 초기 연봉 5,000만
    ok("3,556,577" in txt(page, "#salNet"), f"{label} 초기 월 실수령액 3,556,577원")
    ok("42,686,124" in txt(page, "#salNetSub") or "42,678,924" in txt(page, "#salNetSub"), f"{label} 연 실수령액 표시: {txt(page, '#salNetSub')}")
    eq(txt(page, "#salNps"), "198,330원", f"{label} 국민연금")
    eq(txt(page, "#salHealth"), "142,600원", f"{label} 건강보험")
    eq(txt(page, "#salLtc"), "19,820원", f"{label} 장기요양")
    eq(txt(page, "#salEi"), "39,660원", f"{label} 고용보험")
    eq(txt(page, "#salTax"), "190,620원", f"{label} 소득세")
    eq(txt(page, "#salLocal"), "19,060원", f"{label} 지방소득세")
    eq(txt(page, "#salDed"), "610,090원", f"{label} 월 총 공제")
    eq(txt(page, "#cmpNps"), "+9,920원", f"{label} 2026 대비 국민연금")
    eq(txt(page, "#cmpLtc"), "+1,090원", f"{label} 2026 대비 장기요양")
    eq(txt(page, "#cmpEi"), "+3,960원", f"{label} 2026 대비 고용보험")
    eq(txt(page, "#cmpNet"), "-14,970원", f"{label} 2026 대비 실수령액")

    if save_prefix:
        page.screenshot(path=str(ROOT / f"{save_prefix}mobile_salary.png"), full_page=True)

    # 월급 토글 + 최저임금
    page.click('#salMode button[data-mode="monthly"]')
    page.fill("#salAmount", "2236300")
    page.wait_for_timeout(80)
    eq(page.input_value("#salAmount").replace(",", ""), "2236300", f"{label} 월급 입력 콤마 포맷")
    ok("2,008,230" in txt(page, "#salNet"), f"{label} 최저임금 월 실수령액 2,008,230원")
    eq(txt(page, "#salAmountUnit"), "원 / 월", f"{label} 월급 단위 라벨")

    # 프리셋 3,500만
    page.click('#panel-salary .chip[data-preset="3500"]')
    page.wait_for_timeout(80)
    eq(page.input_value("#salAmount").replace(",", ""), "35000000", f"{label} 프리셋 3,500만 입력")
    ok("2,588,437" in txt(page, "#salNet"), f"{label} 연봉 3,500만 월 실수령액 2,588,437원")

    # 프리셋 5,000만 + 가족 4·자녀 2
    page.click('#panel-salary .chip[data-preset="5000"]')
    page.select_option("#salFamily", "4")
    page.select_option("#salChildren", "2")
    page.wait_for_timeout(80)
    ok("3,719,597" in txt(page, "#salNet"), f"{label} 가족 4·자녀 2 월 실수령액 3,719,597원")
    eq(txt(page, "#salTax"), "42,420원", f"{label} 가족 4·자녀 2 소득세")
    page.select_option("#salFamily", "1")
    page.select_option("#salChildren", "0")
    page.wait_for_timeout(60)
    ok("3,556,577" in txt(page, "#salNet"), f"{label} 가족 1 복원")

    # 원천징수 80% / 120%
    page.click('#salRate button[data-rate="0.8"]')
    page.wait_for_timeout(60)
    ok("3,598,527" in txt(page, "#salNet"), f"{label} 원천징수 80% 실수령액")
    page.click('#salRate button[data-rate="1.2"]')
    page.wait_for_timeout(60)
    ok("3,514,647" in txt(page, "#salNet"), f"{label} 원천징수 120% 실수령액")
    page.click('#salRate button[data-rate="1"]')
    page.wait_for_timeout(60)

    # 식대 30만 → 20만 초과 안내
    page.fill("#salMeal", "300000")
    page.wait_for_timeout(60)
    ok("초과분 100,000" in txt(page, "#salMealHint"), f"{label} 식대 초과 안내")
    page.fill("#salMeal", "200000")
    page.wait_for_timeout(60)

    # 퇴직금 탭
    page.click("#tab-severance")
    page.wait_for_timeout(250)
    ok(page.locator("#panel-severance").is_visible() and not page.locator("#panel-salary").is_visible(), f"{label} 퇴직금 탭 전환")
    eq(page.evaluate(overflow_js()), [], f"{label} 가로 넘침 0 (퇴직금 탭)")
    eq(txt(page, "#sevJoinText"), "2024.01.01", f"{label} 입사일 표시 형식")
    eq(txt(page, "#sevLeaveText"), "2026.12.31", f"{label} 퇴사일 표시 형식")
    ok("10,281,119" in txt(page, "#sevPay"), f"{label} 기본 퇴직금 10,281,119원")
    eq(txt(page, "#sevService"), "1,096일 (약 3.0년)", f"{label} 재직일수")
    eq(txt(page, "#sevAvg"), "114,130원", f"{label} 1일 평균임금")
    if save_prefix:
        page.screenshot(path=str(ROOT / f"{save_prefix}mobile_severance.png"), full_page=True)

    page.click('#panel-severance .chip[data-preset="1y"]')
    page.wait_for_timeout(80)
    eq(page.input_value("#sevJoin"), "2026-01-01", f"{label} 1년 프리셋 입사일")
    eq(txt(page, "#sevJoinText"), "2026.01.01", f"{label} 1년 프리셋 입사일 표시")
    ok("3,423,913" in txt(page, "#sevPay"), f"{label} 1년 근무 퇴직금 3,423,913원")
    eq(txt(page, "#sevService"), "365일 (약 1.0년)", f"{label} 1년 재직일수")

    page.fill("#sevLeave", "2023-01-01")
    page.dispatch_event("#sevLeave", "change")
    page.wait_for_timeout(80)
    ok("퇴사일이 입사일보다 빨라요" in txt(page, "#sevSub"), f"{label} 날짜 역전 오류 안내")
    page.fill("#sevLeave", "2026-12-31")
    page.dispatch_event("#sevLeave", "change")
    page.wait_for_timeout(60)
    page.click('#panel-severance .chip[data-preset="3y"]')
    page.wait_for_timeout(80)
    eq(page.input_value("#sevJoin"), "2024-01-01", f"{label} 3년 프리셋 복원")

    page.fill("#sevBonus", "3500000")
    page.wait_for_timeout(80)
    eq(txt(page, "#sevBonusRef"), "875,000원", f"{label} 상여금 3/12 반영")
    ok("11,137,879" in txt(page, "#sevPay"), f"{label} 상여금 포함 퇴직금")
    page.fill("#sevBonus", "0")
    page.wait_for_timeout(60)

    # 실업급여 탭
    page.click("#tab-unemployment")
    page.wait_for_timeout(250)
    ok(page.locator("#panel-unemployment").is_visible(), f"{label} 실업급여 탭 전환")
    eq(page.evaluate(overflow_js()), [], f"{label} 가로 넘침 0 (실업급여 탭)")
    # 계산 조건·소정급여일수 표 펼치기 (표 강조 셀 확인을 위해)
    page.locator("#panel-unemployment details.notes").first.locator("summary").click()
    page.wait_for_timeout(80)
    ok(page.locator("#unempDays3").is_visible(), f"{label} 계산 조건 펼침")
    eq(page.evaluate(overflow_js()), [], f"{label} 가로 넘침 0 (상세 펼침)")
    ok("12,678,120" in txt(page, "#unempTotal"), f"{label} 기본 실업급여 12,678,120원")
    eq(txt(page, "#unempBound"), "계산식 적용", f"{label} 기본 구간 배지")
    eq(txt(page, "#unempDaily"), "70,434원", f"{label} 기본 1일 구직급여")
    eq(txt(page, "#daysTable .cell.on"), "180", f"{label} 소정급여일수 표 강조 180")
    if save_prefix:
        page.screenshot(path=str(ROOT / "tests" / "mobile_unemployment.png"))

    page.fill("#unempWage", "1000000")
    page.wait_for_timeout(80)
    ok("12,326,400" in txt(page, "#unempTotal"), f"{label} 하한 실업급여 12,326,400원")
    eq(txt(page, "#unempBound"), "하한 적용", f"{label} 하한 배지")

    page.select_option("#unempPeriod", "4")
    page.fill("#unempAge", "55")
    page.wait_for_timeout(80)
    ok("18,489,600" in txt(page, "#unempTotal"), f"{label} 55세 10년 이상 하한 총액")
    eq(txt(page, "#unempDays"), "270일", f"{label} 소정급여일수 270일")
    eq(txt(page, "#daysTable .cell.on"), "270", f"{label} 소정급여일수 표 강조 270")

    page.fill("#unempAge", "35")
    page.select_option("#unempPeriod", "2")
    page.fill("#unempWage", "5000000")
    page.wait_for_timeout(80)
    ok("12,702,240" in txt(page, "#unempTotal"), f"{label} 상한 실업급여 12,702,240원")
    eq(txt(page, "#unempBound"), "상한 적용", f"{label} 상한 배지")

    # 장애인 체크 → 50세 이상 기준
    page.check("#unempDisabled")
    page.wait_for_timeout(80)
    eq(txt(page, "#unempDays"), "210일", f"{label} 장애인 3~5년 → 210일")
    page.uncheck("#unempDisabled")

    # 링크 확인
    links = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
    for need in [
        "https://1minlab.github.io/yearend-tax-calc/",
        "https://1minlab.github.io/benefit-filter-2027/",
        "https://1minlab.github.io/1minlab-hub/",
        "https://github.com/1minlab",
        "https://www.instagram.com/oneul1mineng/",
        "https://kmong.com/self-marketing/961568/j9PqBYVgxt",
        "https://kmong.com/self-marketing/1006689/qEWNgo1c9G",
    ]:
        ok(need in links, f"{label} 링크 존재 {need}")

    # 상세 접기
    page.locator("#panel-unemployment details.notes").first.locator("summary").click()
    page.wait_for_timeout(60)
    ok(not page.locator("#unempDays3").is_visible(), f"{label} 계산 조건 접힘")
    page.locator("#panel-unemployment details.notes").last.locator("summary").click()
    page.wait_for_timeout(60)
    ok(page.locator("#panel-unemployment details.notes").last.get_attribute("open") is not None, f"{label} 출처 펼침")
    eq(page.evaluate(overflow_js()), [], f"{label} 가로 넘침 0 (출처 펼침)")

    eq(errors, [], f"{label} 전체 상호작용 콘솔 에러 0")
    ctx.close()
    return


def run_extra(browser, port):
    print("\n[추가] 다크모드 · 데스크톱 · 오프라인 file://")
    # 다크모드 모바일
    ctx, page, errors, requests = new_page(browser, 390, 844, scheme="dark")
    page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
    page.wait_for_timeout(200)
    eq(errors, [], "다크모드 콘솔 에러 0")
    eq(page.evaluate(overflow_js()), [], "다크모드 가로 넘침 0")
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    eq(bg, "rgb(16, 17, 20)", "다크모드 배경색")
    page.screenshot(path=str(ROOT / "tests" / "dark_mobile_salary.png"))
    ctx.close()

    # 데스크톱 1280×720
    ctx, page, errors, requests = new_page(browser, 1280, 720)
    page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
    page.wait_for_timeout(250)
    eq(errors, [], "데스크톱 콘솔 에러 0")
    eq(page.evaluate(overflow_js()), [], "데스크톱 가로 넘침 0")
    cols = page.evaluate("getComputedStyle(document.getElementById('panel-salary')).gridTemplateColumns")
    ok(len(cols.split()) == 2, f"데스크톱 2단 그리드: {cols}")
    # 1280에서 두 카드가 한 화면(720px)에 대부분 들어오는지
    card_top = page.evaluate("document.querySelector('#panel-salary .card').getBoundingClientRect().top")
    ok(card_top < 220, f"데스크톱 첫 카드 위치 {card_top:.0f}px")
    page.screenshot(path=str(ROOT / "tests" / "desktop_salary.png"))
    page.click("#tab-severance")
    page.wait_for_timeout(250)
    eq(page.evaluate(overflow_js()), [], "데스크톱 퇴직금 탭 가로 넘침 0")
    page.screenshot(path=str(ROOT / "tests" / "desktop_severance.png"))
    page.click("#tab-unemployment")
    page.wait_for_timeout(250)
    eq(page.evaluate(overflow_js()), [], "데스크톱 실업급여 탭 가로 넘침 0")
    page.screenshot(path=str(ROOT / "tests" / "desktop_unemployment.png"))
    ctx.close()

    # 오프라인 file:// 로드 (외부 리소스 없이 단독 동작)
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", color_scheme="light")
    page = ctx.new_page()
    errors, reqs = [], []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(ROOT.joinpath("index.html").as_uri(), wait_until="load")
    page.wait_for_timeout(200)
    eq(errors, [], "file:// 오프라인 콘솔 에러 0")
    ok(all(u.startswith("file://") for u in reqs), f"file:// 외부 요청 없음 ({reqs})")
    ok("3,556,577" in txt(page, "#salNet"), "file:// 오프라인 계산 동작")
    ctx.close()


def main():
    httpd, port = serve()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--lang=ko-KR"])
        run_view(browser, port, 390, 844, "모바일", save_prefix="preview_")
        run_view(browser, port, 1280, 720, "데스크톱")
        run_extra(browser, port)
        browser.close()
    httpd.shutdown()
    # 미리보기 이름 정리: preview_mobile_salary.png → preview_salary.png
    (ROOT / "preview_mobile_salary.png").replace(ROOT / "preview_salary.png")
    (ROOT / "preview_mobile_severance.png").replace(ROOT / "preview_severance.png")
    print("\n========================================")
    print(f"PASS {PASS} / FAIL {FAIL}")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
