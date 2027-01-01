"""2026-12-25 4차 운영 QA(docs/QA_REPORT-2026-12-25.ko.md 3장)의 중간 항목 회귀 테스트.

QA-26: 고른 출발지(서울 성수)와 글에 쓴 시·도(부산)가 다르면 region 만 부산으로 바뀌어 서버가 422 로 막았다 → 출발지를 골랐으면 region 을
       바꾸지 않고 '…지금은 서울 성수에서 찾아요 · 부산에서 찾기'를 보인다. 그 단추는 옛 출발지를 비우고 부산에서 동네를 고르게 한다.
       출발지를 안 골랐으면 '지역: 부산'을 반영하고 '어디서'에서 부산의 동네를 고르라고 알린다. 서버의 다시 해석(request_intent.normalize)도
       region 을 바꾸지 않는다.
QA-27: 글로 조건을 채워도(칩을 빼고 다시 넣을 때 포함) 단계 요약·예산 안내가 옛 값이었다 → 해석이 끝나면 바로 갱신.
QA-28: 토스트가 코스 만들기 화면의 고정 추천 줄(.plan-submit-bar)을 덮었다 → 고정 줄 위로 올린다(320~1920px).
QA-29: 추천이 끝난 뒤 새로고침하면 첫 화면으로 돌아갔다 → 같은 탭에서는 방금 결과(서버에 저장된 최신 내용)를 다시 보인다.
       조건 화면으로 돌아갔거나·새 검색을 했거나·내 데이터를 삭제했으면 되살리지 않고, 서버에 없으면(404) 조용히 첫 화면.
QA-30: 지역 칩·검색 결과로 '어디서'가 접히면 포커스가 BODY 로 갔다 → 다음 단계 머리로(preventScroll, 고정 줄 뒤에 숨지 않게).
QA-31: Tab 으로 옮긴 칸이 고정 줄(휴대폰은 아래 메뉴까지) 뒤에 완전히 가려졌다 → 가려지지 않는다(320·390·768·1366px).
외부 API 는 부르지 않는다(화면 밖 요청은 끊고, 주소 검색은 가짜 응답).
"""

import json
import os
import threading
import time
from contextlib import contextmanager

import pytest
import uvicorn

from app.main import app
from app.models import Conditions
from browser_port import browser_socket
from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401 (fixture)

DESKTOP = {"width": 1366, "height": 768}
PHONE = {"width": 390, "height": 844}
STEPS_KEY = "datemate:form-steps"
RESULTS_KEY = "datemate-shown-plans"
BUSAN_STATION = {"name": "부산 부산진구 서면역", "road_address": "부산광역시 부산진구 중앙대로 지하 730",
                 "jibun_address": "부산광역시 부산진구 부전동", "place_name": "", "lat": 35.1578, "lon": 129.0592}


@pytest.fixture(scope="module")
def server():
    sock = browser_socket()
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    srv = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=srv.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not srv.started and time.monotonic() < deadline:
        time.sleep(0.05)
    assert srv.started
    try:
        yield base
    finally:
        srv.should_exit = True
        thread.join(10)
        sock.close()


@contextmanager
def browser_page(base, viewport, *, steps="default", touch=False):
    """steps='default': conftest 의 '모두 펼침'을 처음 한 번만 지워 첫 방문 단계 화면(어디서만 펼침)을 본다."""
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("DATEMATE_BROWSER_CHANNEL", "msedge"), headless=True)
        try:
            # Playwright wait_for_function evaluates text with eval, which CSP blocks.
            ctx = browser.new_context(viewport=viewport, timezone_id="Asia/Seoul", bypass_csp=True,
                                      has_touch=touch, is_mobile=touch)
            if steps == "default":
                ctx.add_init_script(f"""try{{if(!sessionStorage.getItem('qa4-test')){{sessionStorage.setItem('qa4-test','1');
                  sessionStorage.setItem('datemate-test-folds','default');localStorage.removeItem('{STEPS_KEY}');}}}}catch(e){{}}""")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
            yield page, errors
            assert not errors, errors
        finally:
            browser.close()


def open_home(page, base, path="/"):
    page.goto(base + path, wait_until="networkidle")
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&!!document.querySelector('#conditions .plan-step')")


def head(step):
    return f'.plan-step[data-step="{step}"] .plan-step-head'


def step_value(page, step):
    return page.locator(f'.plan-step[data-step="{step}"] .plan-step-value').inner_text()


def fill_request(page, text):
    page.evaluate("document.querySelector('#conditions details.simple-dream').open=true")
    page.locator("textarea[name=request]").fill(text)


def parse(page):
    """'이 마음으로 조건 채우기'를 누르고 해석 응답·적용이 끝날 때까지 기다린다(그 뒤로는 화면을 누르지 않는다)."""
    with page.expect_response(lambda r: r.url.endswith("/api/conditions/parse")):
        page.locator("#parse").click()
    page.wait_for_function("!pendingRequest")
    page.wait_for_timeout(150)


def capture_jobs(page):
    """추천 요청(POST /api/plan-jobs)의 본문을 모으고 서버에는 보내지 않는다(외부 API 없음)."""
    bodies = []

    def handle(route):
        if route.request.method != "POST":
            return route.continue_()
        bodies.append(json.loads(route.request.post_data))
        return route.fulfill(status=503, json={"detail": "테스트: 보내지 않음"})

    page.route("**/api/plan-jobs", handle)
    return bodies


# ── QA-26 ─────────────────────────────────────────────────────────────────────────────


def test_request_region_does_not_override_a_chosen_origin(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        bodies = capture_jobs(page)
        page.locator('.area-group .quick-chip[data-area="서울 성수"]').click()
        page.wait_for_function("!!locationState.origin")
        fill_request(page, "부산 해운대에서 전시 보고 산책")
        parse(page)
        # 글의 다른 조건(활동)은 반영하고, 시·도는 고른 출발지를 따른다.
        assert page.evaluate("[form.elements.region.value, locationState.origin.name.startsWith('서울')]") == ["서울", True]
        assert page.evaluate("[...document.querySelectorAll('[name=themes]:checked')].map(c=>c.value).sort()") == ["문화·예술", "산책·풍경"]
        note = page.locator(".request-region-note")
        assert note.is_visible()
        assert "글에 쓴 지역(부산)" in note.inner_text() and "서울 성수에서 찾아요" in note.inner_text(), note.inner_text()
        change = note.get_by_role("button", name="부산에서 찾기", exact=True)
        assert change.is_visible()
        # 제출하면 고른 출발지와 같은 시·도로 나간다(서버 검사를 그대로 통과).
        page.locator("#submit-plan").click()
        page.wait_for_function("!document.querySelector('#submit-plan').disabled")
        assert len(bodies) == 1
        assert bodies[0]["region"] == "서울" and bodies[0]["origin"]["name"].startswith("서울"), bodies[0]
        Conditions.model_validate(bodies[0])
        # '부산에서 찾기': 옛 출발지를 비우고 부산의 중심가로 찾아 결과에서 고르게 한다.
        searched = []
        page.route("**/api/locations/search", lambda route: (searched.append(route.request.post_data_json),
                                                            route.fulfill(json={"status": "ok", "results": [BUSAN_STATION], "message": ""}))[1])
        page.evaluate("showPlannerPage(false)")
        change = page.locator(".request-region-note").get_by_role("button", name="부산에서 찾기", exact=True)
        change.click()
        page.wait_for_function("document.querySelector('.origin-search-results')&&!document.querySelector('.origin-search-results').hidden")
        assert page.evaluate("[form.elements.region.value, locationState.origin]") == ["부산", None]
        assert searched and searched[0]["query"].startswith("부산"), searched
        assert page.locator(head("where")).get_attribute("aria-expanded") == "true"
        assert page.evaluate("document.activeElement?.name") == "origin_name"
        # 무엇으로 찾았는지 칸에 남는다(시·도 직접 선택과 같다). 검색 뒤 화면을 갱신하면 옛 출발지를 비우면서 지워졌다.
        assert page.evaluate("document.querySelector('[name=origin_name]').value") == searched[0]["query"]
        note = page.locator(".request-region-note")
        assert "부산의 동네를 골라 주세요" in note.inner_text(), note.inner_text()
        # 결과에서 고르면 안내는 사라지고 부산 출발지로 나간다.
        page.get_by_role("listbox", name="지역 검색 결과").get_by_role("option").first.click()
        page.wait_for_function("!!locationState.origin")
        assert not page.locator(".request-region-note").is_visible()
        page.locator("#submit-plan").click()
        page.wait_for_function("!document.querySelector('#submit-plan').disabled")
        assert len(bodies) == 2 and bodies[1]["region"] == "부산" and bodies[1]["origin"]["name"].startswith("부산"), bodies
        Conditions.model_validate(bodies[1])


def test_request_region_without_origin_guides_to_its_neighborhoods(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        fill_request(page, "부산에서 전시 보고 산책")
        parse(page)
        assert page.evaluate("[form.elements.region.value, locationState.origin]") == ["부산", None]
        assert page.locator('[data-request-item="region:부산"]').count() == 1
        assert "부산" in step_value(page, "where"), step_value(page, "where")
        assert "동네" in step_value(page, "where"), step_value(page, "where")
        assert "부산" in page.locator(".plan-submit-summary").inner_text()
        note = page.locator(".request-region-note")
        assert note.is_visible() and "부산의 동네를 골라 주세요" in note.inner_text(), note.inner_text()
        # 칩으로 '지역: 부산'을 빼면 예전처럼 넣기 전 값(서울)으로 되돌린다(출발지를 고르지 않았을 때).
        page.locator('[data-request-item="region:부산"]').click()
        page.wait_for_function("form.elements.region.value==='서울'")
        assert not page.locator(".request-region-note").is_visible()
        page.locator('[data-request-item="region:부산"]').click()
        page.wait_for_function("form.elements.region.value==='부산'")
        # 부산의 동네를 고르면 안내가 사라지고, 그 뒤 '지역: 부산'을 빼도 고른 출발지와 어긋나게 되돌리지 않는다.
        page.locator(head("where")).click() if page.locator(head("where")).get_attribute("aria-expanded") != "true" else None
        page.locator('.area-group .quick-chip[data-area="부산 해운대"]').click()
        page.wait_for_function("!!locationState.origin")
        assert not page.locator(".request-region-note").is_visible()
        page.locator('[data-request-item="region:부산"]').click()
        page.wait_for_function("document.querySelector('[data-request-item=\"region:부산\"]').getAttribute('aria-pressed')==='false'")
        page.wait_for_function("!pendingRequest")
        assert page.evaluate("[form.elements.region.value, locationState.origin.name.startsWith('부산')]") == ["부산", True]
        # 서울 동네로 바꾼 뒤 '지역: 부산'을 다시 넣어도 region 은 서울(고른 출발지) 그대로, 바꾸는 안내가 나온다.
        page.locator(head("where")).click()
        page.locator('.area-group .quick-chip[data-area="서울 성수"]').click()
        page.wait_for_function("locationState.origin?.name.startsWith('서울')")
        page.locator('[data-request-item="region:부산"]').click()
        page.wait_for_function("document.querySelector('[data-request-item=\"region:부산\"]').getAttribute('aria-pressed')==='true'")
        page.wait_for_function("!pendingRequest")
        page.wait_for_timeout(150)
        assert page.evaluate("form.elements.region.value") == "서울"
        assert "서울 성수에서 찾아요" in page.locator(".request-region-note").inner_text()


def test_server_reparse_keeps_the_chosen_region():
    from app import request_intent

    c = Conditions.model_validate(dict(region="서울", origin=dict(name="서울 성수 성수역 지역 중심", lat=37.5446, lon=127.0557),
                                       visit_date="2026-10-24", start="11:00", end="19:00",
                                       request="부산 해운대에서 전시 보고 산책"))
    assert "region" in request_intent.intent(c)["patch"]
    normalized = request_intent.normalize(c)
    assert normalized.region == "서울" and normalized.origin.name.startswith("서울")


# ── QA-27 ─────────────────────────────────────────────────────────────────────────────


def test_step_summary_and_budget_note_follow_the_request_at_once(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        before = step_value(page, "how")
        fill_request(page, "3명이서 9만 원, 전시, 산책")
        parse(page)
        assert page.evaluate("[form.elements.people.value, form.elements.budget.value]") == ["3", "90000"]
        how = step_value(page, "how")
        assert how != before and "9만 원" in how and "활동 2개" in how, (before, how)
        assert "3명 합계 9만 원" in page.locator(".budget-note").inner_text()
        assert "3명" in page.locator(".detail-badge").inner_text()
        # 칩으로 빼고 다시 넣어도 바로 맞춘다(화면을 다시 누르지 않는다).
        page.locator('[data-request-item="activity:walk"]').click()
        page.wait_for_function("document.querySelector('[data-request-item=\"activity:walk\"]').getAttribute('aria-pressed')==='false'")
        page.wait_for_function("!pendingRequest")
        page.wait_for_timeout(150)
        assert "활동 1개" in step_value(page, "how"), step_value(page, "how")
        page.locator('[data-request-item="activity:walk"]').click()
        page.wait_for_function("document.querySelector('[data-request-item=\"activity:walk\"]').getAttribute('aria-pressed')==='true'")
        page.wait_for_function("!pendingRequest")
        page.wait_for_timeout(150)
        assert "활동 2개" in step_value(page, "how"), step_value(page, "how")
        # 글을 지우고 칸을 벗어나면(change) 넣기 전 값으로 돌아가고 요약도 따라간다.
        page.locator("textarea[name=request]").fill("")
        page.locator("textarea[name=request]").evaluate("e=>e.dispatchEvent(new Event('change',{bubbles:true}))")
        page.wait_for_timeout(300)
        assert step_value(page, "how") == before


# ── QA-28 ─────────────────────────────────────────────────────────────────────────────

OVERLAP = """()=>{const t=document.querySelector('#toast'),r=t.getBoundingClientRect();
  const boxes=[...document.querySelectorAll('#conditions .plan-submit-bar, body > header nav')].filter(e=>e.getClientRects().length)
    .map(e=>e.getBoundingClientRect()).filter(b=>b.bottom>0&&b.top<innerHeight);
  const hit=b=>Math.max(0,Math.min(r.right,b.right)-Math.max(r.left,b.left))*Math.max(0,Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top));
  return {shown:getComputedStyle(t).display!=='none',overlap:Math.round(Math.max(0,...boxes.map(hit))),top:Math.round(r.top),bottom:Math.round(r.bottom),
          inView:r.top>=0&&r.bottom<=innerHeight,host:t.parentElement.tagName};}"""


@pytest.mark.parametrize("width,height", [(320, 700), (390, 844), (768, 1024), (1366, 768), (1920, 1080)])
def test_toast_stays_clear_of_the_sticky_submit_bar(server, width, height):
    with browser_page(server, {"width": width, "height": height}) as (page, _):
        open_home(page, server)
        # 지역을 고르지 않고 추천 단추 → 안내 토스트.
        page.locator("#submit-plan").click()
        page.wait_for_function("getComputedStyle(document.querySelector('#toast')).display!=='none'")
        box = page.evaluate(OVERLAP)
        assert box["shown"] and box["inView"] and box["overlap"] == 0, (width, box)
        # 되돌리기 단추가 있는 토스트도.
        page.evaluate("toast('테스트 안내예요.',{action:{label:'되돌리기',run(){}}})")
        box = page.evaluate(OVERLAP)
        assert box["shown"] and box["inView"] and box["overlap"] == 0, (width, box)
        # 단추 가운데를 누르면 토스트가 아니라 추천 단추가 눌린다.
        hit = page.evaluate("""(()=>{const b=document.querySelector('#submit-plan').getBoundingClientRect();
          const e=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);return e===document.querySelector('#submit-plan')||document.querySelector('#submit-plan').contains(e);})()""")
        assert hit


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390", "1366"])
def test_toast_elsewhere_keeps_its_place(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        page.evaluate("toast('처음 위치')")
        home = page.evaluate(OVERLAP)
        # 대화상자 안 토스트: 화면 안에 보인다.
        page.locator("footer .footer-privacy").click()
        page.wait_for_function("document.querySelector('.privacy-dialog')?.open")
        page.evaluate("toast('대화상자 안내')")
        inside = page.evaluate(OVERLAP)
        assert inside["host"] == "DIALOG" and inside["shown"] and inside["inView"], inside
        page.keyboard.press("Escape")
        # 둘러보기 화면: 고정 줄이 없으니 원래 자리(고정 줄 없을 때의 위치)에 둔다.
        page.evaluate("setTab(true)")
        page.wait_for_timeout(100)
        page.evaluate("toast('둘러보기 안내')")
        explore = page.evaluate(OVERLAP)
        assert explore["shown"] and explore["inView"] and explore["overlap"] == 0, explore
        assert home["shown"] and home["inView"], home


# ── QA-29 ─────────────────────────────────────────────────────────────────────────────


def count_requests(page):
    seen = {"jobs": 0, "plans": []}

    def on(request):
        if request.method == "POST" and request.url.endswith("/api/plan-jobs"):
            seen["jobs"] += 1
        if request.method == "GET" and "/api/plans/" in request.url and request.url.split("/api/plans/")[1].count("/") == 0:
            seen["plans"].append(request.url.rsplit("/", 1)[1])

    page.on("request", on)
    return seen


def reload_results(page):
    page.reload(wait_until="networkidle")
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&DatemateLater.loaded")


# 화면 밀림(layout-shift) 합계. 새로고침 뒤 첫 화면이 보였다가 결과로 바뀌면 크게 잡혔다(고치기 전 구현 시험에서 390px 0.40).
SHIFTS = """window.__shifts=[];new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)__shifts.push(e.value)})
  .observe({type:'layout-shift',buffered:true})"""


def test_reload_after_results_shows_the_same_results(audit_page):
    page, base, _ = audit_page
    generate(page)
    page.locator(".plan-option-tabs button").nth(1).click()
    page.wait_for_function('document.querySelector(".plan-option-tabs button:nth-child(2)").getAttribute("aria-pressed")==="true"')
    wait_for_selected_detail(page)
    ids = page.evaluate("plans.map(p=>p.id)")
    chosen = page.evaluate("selected.id")
    seen = count_requests(page)
    page.add_init_script(SHIFTS)
    reload_results(page)
    page.wait_for_function("plans.length>0&&document.body.classList.contains('show-date-plan')", timeout=15000)
    wait_for_selected_detail(page)
    page.wait_for_timeout(500)
    assert page.evaluate("__shifts.reduce((a,b)=>a+b,0)") < 0.1
    assert not page.evaluate("document.documentElement.classList.contains('plan-restoring')")
    assert page.evaluate("plans.map(p=>p.id)") == ids
    assert page.evaluate("selected.id") == chosen
    assert page.locator(".results-area").is_visible() and page.locator(".conditions.panel").is_hidden()
    assert seen["jobs"] == 0, "복원 때문에 추천을 다시 만들지 않는다"
    assert sorted(set(seen["plans"])) == sorted(ids)
    # 결과를 고친 뒤(장소 고정)에는 서버에 저장된 최신 내용이 나온다.
    page.locator("#plan-detail .stop").first.get_by_role("button", name="○ 장소 고정", exact=True).click()
    page.wait_for_function("Object.keys(selected.conditions.locked).length===1")
    reload_results(page)
    page.wait_for_function("plans.length>0&&selected", timeout=15000)
    assert page.evaluate("[selected.id, Object.keys(selected.conditions.locked).length]") == [chosen, 1]
    # 장소를 바꾸면 새 코스 id 로 바뀐다 → 새로고침하면 바꾼 코스.
    wait_for_selected_detail(page)
    page.locator("#plan-detail .stop").nth(1).get_by_role("button", name="↻ 다른 장소로 바꾸기", exact=True).click()
    dialog = page.locator("#dialog")
    dialog.locator("[name=replacement_reason]").select_option("taste")
    dialog.get_by_role("button", name="이 장소로 교체", exact=True).first.click()
    page.wait_for_function("(id)=>selected.id!==id", arg=chosen)
    replaced = page.evaluate("selected.id")
    reload_results(page)
    page.wait_for_function("plans.length>0&&selected", timeout=15000)
    assert page.evaluate("selected.id") == replaced
    assert replaced in page.evaluate("plans.map(p=>p.id)")
    assert seen["jobs"] == 0


def test_reload_does_not_revive_results_after_leaving_them(audit_page):
    page, base, _ = audit_page
    generate(page)
    # 조건 화면으로 돌아간 뒤 새로고침: 첫 화면.
    page.locator("#edit-conditions").click()
    page.wait_for_function("!document.body.classList.contains('show-date-plan')")
    seen = count_requests(page)
    reload_results(page)
    page.wait_for_timeout(500)
    assert page.evaluate("plans.length") == 0 and seen["plans"] == []
    assert page.locator(".conditions.panel").is_visible()
    # 새 검색을 시작한 뒤에는 옛 결과가 아니라 새 결과(또는 이어보기)만.
    generate(page)
    first = page.evaluate("plans.map(p=>p.id)")
    page.evaluate("showPlannerPage(false)")
    generate(page)
    second = page.evaluate("plans.map(p=>p.id)")
    assert second != first
    reload_results(page)
    page.wait_for_function("plans.length>0", timeout=15000)
    assert page.evaluate("plans.map(p=>p.id)") == second
    # 내 데이터 삭제 뒤: 결과가 되살아나지 않는다.
    page.locator("footer .footer-privacy").click()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(lambda r: r.request.method == "DELETE" and r.url.endswith("/me/data")):
        page.get_by_role("button", name="이 브라우저의 저장 데이터 삭제", exact=True).click()
    page.wait_for_url(base + "/")
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData")
    assert page.evaluate(f"sessionStorage.getItem('{RESULTS_KEY}')") is None
    page.evaluate("location.hash='date-plan'")
    reload_results(page)
    page.wait_for_timeout(500)
    assert page.evaluate("plans.length") == 0


def test_reload_with_a_missing_plan_shows_the_first_screen_quietly(audit_page):
    page, base, errors = audit_page
    generate(page)
    page.route("**/api/plans/*", lambda route: route.fulfill(status=404, json={"detail": "일정을 찾을 수 없습니다."})
               if route.request.method == "GET" else route.continue_())
    reload_results(page)
    page.wait_for_timeout(800)
    assert page.evaluate("plans.length") == 0
    assert page.locator(".conditions.panel").is_visible()
    assert page.locator(".results-area").is_hidden()
    assert page.locator("#status").is_hidden()
    assert not page.evaluate("document.documentElement.classList.contains('plan-restoring')")
    assert page.evaluate("getComputedStyle(document.querySelector('main')).visibility") == "visible"
    assert page.evaluate("getComputedStyle(document.querySelector('#toast')).display") == "none"
    assert page.evaluate(f"sessionStorage.getItem('{RESULTS_KEY}')") is None
    assert not errors


# ── QA-30 ─────────────────────────────────────────────────────────────────────────────

# html 의 scroll-behavior:smooth 라 포커스 이동 스크롤이 끝날 때까지(scrollY 가 여러 그림 동안 그대로) 기다린 뒤 잰다.
SETTLE = """()=>new Promise(r=>{let last=scrollY,n=0;const f=()=>{if(scrollY===last){if(++n>6)return r();}else{n=0;last=scrollY;}
  requestAnimationFrame(f);};requestAnimationFrame(f);})"""
# 포커스된 칸이 고정·붙는 막대(고정 추천 줄·휴대폰 아래 메뉴·붙는 머리글)에 가리지 않고 보이는 높이(px). 막대가 제자리(붙지 않음)에 있으면
# 그 막대가 차지한 줄만 가린 것으로 센다. visible 0 = 완전히 가려짐(WCAG 2.4.11), visible = height = 다 보임.
FOCUS = """()=>{const a=document.activeElement,b=a.getBoundingClientRect();
  const pinned=x=>x.getClientRects().length&&!x.contains(a)&&['fixed','sticky'].includes(getComputedStyle(x).position);
  const bars=[...document.querySelectorAll('#conditions .plan-submit-bar, body > header nav, body > header')].filter(pinned)
    .map(x=>x.getBoundingClientRect()).filter(r=>r.right>b.left&&r.left<b.right&&r.bottom>0&&r.top<innerHeight);
  let parts=[[Math.max(b.top,0),Math.min(b.bottom,innerHeight)]];
  for(const r of bars)parts=parts.flatMap(([lo,hi])=>[[lo,Math.min(hi,r.top)],[Math.max(lo,r.bottom),hi]]).filter(([lo,hi])=>hi-lo>0.5);
  const visible=parts.reduce((n,[lo,hi])=>n+hi-lo,0);
  return {tag:a.tagName,cls:a.className,step:a.closest('.plan-step')?.dataset.step||'',text:(a.innerText||a.name||'').slice(0,30),
          top:Math.round(b.top),bottom:Math.round(b.bottom),height:Math.round(b.height),visible:Math.round(visible),y:Math.round(scrollY)};}"""


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390", "1366"])
def test_choosing_an_area_moves_focus_to_the_next_step_head(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        chip = page.locator('.area-group .quick-chip[data-area="서울 성수"]')
        chip.focus()
        y = page.evaluate("scrollY")
        page.keyboard.press("Enter")
        page.wait_for_function(f"document.querySelector('{head('where')}').getAttribute('aria-expanded')==='false'")
        page.wait_for_timeout(100)
        page.evaluate(SETTLE)
        box = page.evaluate(FOCUS)
        assert box["tag"] == "BUTTON" and "plan-step-head" in box["cls"] and box["step"] == "when", box
        assert box["visible"] >= box["height"] - 1, box
        assert abs(box["y"] - y) <= 400, (y, box)
        # 다음 Tab 은 '언제' 단계 안으로 이어진다.
        page.keyboard.press("Tab")
        assert page.evaluate(FOCUS)["step"] == "when"


def test_choosing_a_search_result_moves_focus_to_the_next_step_head(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.route("**/api/locations/search", lambda route: route.fulfill(json={"status": "ok", "results": [BUSAN_STATION], "message": ""}))
        field = page.locator("[name=origin_name]")
        field.click()
        field.fill("서면역")
        field.press("Enter")
        page.get_by_role("listbox", name="지역 검색 결과").wait_for()
        field.press("ArrowDown")
        field.press("Enter")
        page.wait_for_function("!!locationState.origin")
        page.wait_for_timeout(100)
        page.evaluate(SETTLE)
        box = page.evaluate(FOCUS)
        assert "plan-step-head" in box["cls"] and box["step"] == "when", box
        assert box["visible"] >= box["height"] - 1, box


def test_show_all_keeps_steps_open_and_focus_on_the_chip(server):
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        chip = page.locator('.area-group .quick-chip[data-area="서울 성수"]')
        chip.focus()
        page.keyboard.press("Enter")
        page.wait_for_function("!!locationState.origin")
        page.wait_for_timeout(200)
        assert page.evaluate("document.activeElement.dataset.area") == "서울 성수"
        assert page.locator(head("where")).get_attribute("aria-expanded") == "true"


# ── QA-31 ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("width,height", [(320, 700), (390, 844), (768, 1024), (1366, 768)])
@pytest.mark.parametrize("steps", ["default", "all"])
def test_tab_focus_is_never_fully_hidden_behind_the_bars(server, width, height, steps):
    with browser_page(server, {"width": width, "height": height}, steps=steps) as (page, _):
        open_home(page, server)
        if steps == "default":
            # 단계별 화면에서도 단계를 모두 지나가게 '언제'·'어떻게'를 연다(머리를 눌러 펼친 상태).
            for key in ("when", "how"):
                page.locator(head(key)).click()
        page.evaluate("window.scrollTo(0,0);document.activeElement?.blur()")
        page.locator("#planner-section").evaluate("e=>{const h=e.querySelector('h2');h.tabIndex=-1;h.focus({preventScroll:true});}")
        hidden, seen = [], 0
        for _ in range(80):
            page.keyboard.press("Tab")
            page.evaluate(SETTLE)
            box = page.evaluate(FOCUS)
            inside = page.evaluate("!!document.activeElement.closest('#planner-section')")
            if not inside:
                if seen:
                    break
                continue
            seen += 1
            if page.evaluate("!!document.activeElement.closest('.plan-submit-bar')"):
                continue
            # 완전히 가려지면 WCAG 2.4.11 위반. 고친 뒤에는 일부도 가리지 않는다(포커스 테두리 2px 여유).
            # 여러 줄 칸(textarea)은 브라우저가 칸 전체가 아니라 글자 커서 줄까지만 스크롤해 아래쪽이 줄에 걸칠 수 있다 → 커서 줄(40px)이 보이면 된다.
            need = 40 if box["tag"] == "TEXTAREA" else box["height"] - 2
            if box["visible"] < need:
                hidden.append(box)
        assert seen >= 15, seen
        assert hidden == [], (width, hidden)


# ── 2027-01-01 점검 QA-49: 탭을 닫았다 열면 방금 본 코스로 돌아갈 길이 없었다 ─────────────────────────────────────
# 12-25 결정(PlanRestore, sessionStorage · 결과 화면을 떠나면 지움)은 그대로 두고, 따로 localStorage 에 코스 번호(id)·고른 id·저장 시각만
# 24시간 둔다. 첫 화면은 그대로이고 '추천 결과'를 눌렀을 때만 GET /api/plans/{id} 로 다시 보인다.
MEMORY_KEY = "datemate-last-plans"
TOAST = "document.querySelector('#toast').textContent"


def fresh_tab(page, base):
    """새 탭처럼: 같은 브라우저(쿠키·localStorage)로 sessionStorage 없이 첫 화면을 연다."""
    page.evaluate("sessionStorage.clear()")
    page.goto(base + "/", wait_until="networkidle")
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&DatemateLater.loaded")


def memory(page):
    raw = page.evaluate(f"localStorage.getItem('{MEMORY_KEY}')")
    return None if raw is None else (raw, json.loads(raw))


def test_results_menu_reopens_the_last_plans_only_when_pressed(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size(DESKTOP)
    generate(page)
    page.locator(".plan-option-tabs button").nth(1).click()
    page.wait_for_function('document.querySelector(".plan-option-tabs button:nth-child(2)").getAttribute("aria-pressed")==="true"')
    wait_for_selected_detail(page)
    ids, chosen = page.evaluate("plans.map(p=>p.id)"), page.evaluate("selected.id")
    raw, saved = memory(page)
    assert set(saved) == {"ids", "selected", "at"} and saved["ids"] == ids and saved["selected"] == chosen
    # 장소 이름·주소·네이버 내용은 남기지 않는다.
    for place in page.evaluate("plans.flatMap(p=>p.places.map(x=>[x.name,x.address||'']))"):
        assert place[0] not in raw and (not place[1] or place[1] not in raw)
    # 결과 화면을 떠나면 12-25 대로 sessionStorage 는 지우지만, 기억한 코스 번호는 남는다.
    page.locator("#edit-conditions").click()
    page.wait_for_function("!document.body.classList.contains('show-date-plan')")
    assert page.evaluate(f"sessionStorage.getItem('{RESULTS_KEY}')") is None and memory(page)
    # 새 탭: 첫 화면이 저절로 결과로 바뀌지 않고, 코스도 받지 않는다. 넓은 화면에도 '추천 결과' 메뉴가 보인다.
    seen = count_requests(page)
    fresh_tab(page, base)
    page.wait_for_timeout(500)
    assert page.evaluate("plans.length") == 0 and seen["plans"] == []
    assert page.locator(".conditions.panel").is_visible() and page.locator(".results-area").is_hidden()
    menu = page.locator("#nav-results")
    assert menu.is_visible()
    menu.click()
    page.wait_for_function("plans.length>0&&document.body.classList.contains('show-date-plan')", timeout=15000)
    wait_for_selected_detail(page)
    assert page.evaluate("plans.map(p=>p.id)") == ids and page.evaluate("selected.id") == chosen
    assert sorted(set(seen["plans"])) == sorted(ids) and seen["jobs"] == 0
    # 내 데이터 삭제로 함께 지운다.
    page.locator("footer .footer-privacy").click()
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_response(lambda r: r.request.method == "DELETE" and r.url.endswith("/me/data")):
        page.get_by_role("button", name="이 브라우저의 저장 데이터 삭제", exact=True).click()
    page.wait_for_url(base + "/")
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData")
    assert memory(page) is None
    assert "기억한 코스 번호" in page.locator(".privacy-controls > p").first.text_content()
    assert not errors


def failing(answer):
    return lambda route: answer(route) if route.request.method == "GET" else route.continue_()


def test_remembered_plans_that_fail_to_load_are_kept_but_missing_ones_are_dropped(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size(DESKTOP)
    generate(page)
    kept = memory(page)[1]
    fresh_tab(page, base)
    menu = page.locator("#nav-results")
    # 통신 실패(5xx·연결 끊김): '없음'으로 다루지 않고 기록을 남긴 채 따로 안내한다.
    for failure in (lambda route: route.fulfill(status=503, json={"detail": "점검"}), lambda route: route.abort("connectionreset")):
        page.route("**/api/plans/*", failing(failure))
        menu.click()
        page.wait_for_function(f"{TOAST}.includes('지난 코스를 불러오지 못했어요')", timeout=15000)
        assert "아직 만든 코스가 없어요" not in page.evaluate(TOAST)
        assert memory(page)[1] == kept and page.evaluate("plans.length") == 0
        page.unroute("**/api/plans/*")
        page.evaluate("document.querySelector('#toast').textContent=''")
    # 서버에 없음(404): 기록을 지우고 지금 문구.
    page.route("**/api/plans/*", lambda route: route.fulfill(status=404, json={"detail": "일정을 찾을 수 없습니다."})
               if route.request.method == "GET" else route.continue_())
    menu.click()
    page.wait_for_function(f"{TOAST}.includes('아직 만든 코스가 없어요')", timeout=15000)
    assert memory(page) is None and page.evaluate("plans.length") == 0
    page.wait_for_function("!document.querySelector('#nav-results').classList.contains('has-plans')")
    assert menu.is_hidden()
    assert not errors


def test_remembered_plans_expire_after_a_day_and_links_are_not_remembered(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size(DESKTOP)
    generate(page)
    ids = page.evaluate("plans.map(p=>p.id)")
    # 24시간이 지난 기록은 읽을 때 지우고 메뉴도 내놓지 않는다.
    page.evaluate(f"(()=>{{const v=JSON.parse(localStorage.getItem('{MEMORY_KEY}'));v.at-=24*60*60*1000+1000;"
                  f"localStorage.setItem('{MEMORY_KEY}',JSON.stringify(v));}})()")
    fresh_tab(page, base)
    page.wait_for_timeout(300)
    assert page.locator("#nav-results").is_hidden() and memory(page) is None
    # 망가진 기록(이상한 id)은 쓰지 않는다.
    page.evaluate(f"localStorage.setItem('{MEMORY_KEY}',JSON.stringify({{ids:['../me/data'],selected:null,at:Date.now()}}))")
    fresh_tab(page, base)
    assert page.locator("#nav-results").is_hidden() and memory(page) is None
    # ?plan= 링크로 연 코스는 기억하지 않는다.
    page.goto(f"{base}/?plan={ids[0]}", wait_until="networkidle")
    page.wait_for_function("plans.length===1&&document.body.classList.contains('show-date-plan')", timeout=15000)
    page.wait_for_timeout(300)
    assert memory(page) is None
    assert not errors


# ── 2027-01-01 점검 QA-54: 시·도를 고른 뒤 안내와 화면 위치 ───────────────────────────────────────────────────────
ULSAN = [{"name": "울산 남구 삼산동", "road_address": "울산광역시 남구 삼산로 1", "jibun_address": "울산광역시 남구 삼산동 1",
          "place_name": "", "lat": 35.5384 + i / 1000, "lon": 129.3390} for i in range(5)]
AREA_STATUS = "document.querySelector('#conditions .area-status')?.textContent||''"
WHEN_BOX = """()=>{const s=document.querySelector('.plan-step[data-step="when"]'),h=s.querySelector('.plan-step-head').getBoundingClientRect(),
  d=s.querySelector('[name=visit_date]')?.closest('label,.when-date,.field')?.getBoundingClientRect()||h,hd=document.querySelector('body > header').getBoundingClientRect();
  return {head:h.top,headBottom:h.bottom,date:d.top,header:getComputedStyle(document.querySelector('body > header')).position==='fixed'||
    getComputedStyle(document.querySelector('body > header')).position==='sticky'?hd.bottom:0,y:scrollY,inner:innerHeight};}"""


@pytest.mark.parametrize("pick", ["click", "keyboard"])
def test_region_pick_says_choose_after_results_and_keeps_the_next_step_in_view(server, pick):
    with browser_page(server, {"width": 500, "height": 900}) as (page, _):
        open_home(page, server)
        page.route("**/api/locations/search", lambda route: route.fulfill(json={"status": "ok", "results": ULSAN, "message": ""}))
        page.locator("#conditions .region-pick select").select_option("울산")
        page.get_by_role("listbox", name="지역 검색 결과").wait_for()
        page.wait_for_timeout(100)
        status = page.evaluate(AREA_STATUS)
        # 결과가 나온 뒤에는 '찾고 있어요'가 아니라 '골라 주세요'.
        assert "찾고 있어요" not in status and "울산에서 시작할 곳을 골라 주세요" in status, status
        # 결과가 보이는 만큼 내려 본 상태에서 하나를 고른다(점검: 결과를 누르면 '언제' 제목과 날짜가 화면 위로 밀려남).
        page.locator(".origin-search-option").nth(2).scroll_into_view_if_needed()
        page.evaluate(SETTLE)
        if pick == "click":
            page.locator(".origin-search-option").nth(2).click()
        else:
            field = page.locator("[name=origin_name]")
            field.focus()
            for _ in range(3):
                field.press("ArrowDown")
            field.press("Enter")
        page.wait_for_function("!!locationState.origin")
        page.wait_for_timeout(150)
        page.evaluate(SETTLE)
        box = page.evaluate(WHEN_BOX)
        assert box["head"] >= box["header"] - 1 and box["headBottom"] <= box["inner"], box
        assert box["date"] >= box["header"] - 1 and box["date"] < box["inner"], box
        assert "울산" in page.evaluate(AREA_STATUS)
