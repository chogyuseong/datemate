"""살아 움직이는 화면 개편 Task 1: 첫 화면으로 올린 3단계 폼(docs/superpowers/plans/2026-12-25-living-ui.md).

여기서 보는 것
1. 첫 화면(390x844·1440x900)에서 첫 지역 칩과 추천 단추가 하단 메뉴·고정 줄에 가리지 않고 보인다.
2. 구역 순서: .home-stage(.hero → #planner-section) → #curation → .service-details(바닥글 바로 위). 결과 화면은 폼·첫 화면이 숨고 넓게 보인다.
3. 단계(어디서·언제·어떻게): 기본은 '어디서'만 펼침, 지역을 고르면 머리에 적히고 다음 단계로, 머리를 누르면 다시 펼침,
   '모두 펼치기'는 새로고침 뒤에도 남는다(localStorage datemate:form-steps).
4. 접힌 단계의 값이 잘못된 채 제출하면 그 단계를 펼치고 그 칸으로 간다. 추천 요청은 나가지 않는다(Review Focus 1).
5. #planner-section·#curation 직접 접속과 뒤로 가기에서 맞는 구역과 메뉴 표시(aria-current)(Review Focus 2).
6. 바로 시작 칩은 가로로 넘기는 한 줄, 예시 목록에는 특정 동네 이름이 없다, 320px 가로 넘침 0.
7. 첫 방문 첫 화면에서 아래 고정 줄이 지역 칩을 가리지 않는다(320x700 2개·390x844 4개·768x1024 5개 이상 다 보임),
   좁은 화면의 시작·종료 시각 칸이 시·분까지 보이고, 휴대폰 고정 줄 요약은 짧은 글로 잘리지 않는다. 768px 머리글은 두 줄.
외부 API 는 부르지 않는다(화면 밖 요청은 끊는다).
"""

import os
import threading
import time
from contextlib import contextmanager
from io import BytesIO

import pytest
import uvicorn
from PIL import Image

from app.main import app
from browser_port import browser_socket

PHONE = {"width": 390, "height": 844}
DESKTOP = {"width": 1440, "height": 900}
STEPS_KEY = "datemate:form-steps"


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
def browser_page(base, viewport, *, steps="default", reduced=False):
    """steps='default' 는 conftest 의 '모두 펼침'(datemate:form-steps=all)을 처음 한 번만 지워 기본 단계 화면을 본다."""
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("DATEMATE_BROWSER_CHANNEL", "msedge"), headless=True)
        try:
            ctx = browser.new_context(viewport=viewport, timezone_id="Asia/Seoul", bypass_csp=True,
                                      reduced_motion="reduce" if reduced else "no-preference")
            if steps == "default":
                ctx.add_init_script(f"""try{{if(!sessionStorage.getItem('living-test')){{sessionStorage.setItem('living-test','1');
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


def expanded(page):
    return page.evaluate("""Object.fromEntries([...document.querySelectorAll('#conditions .plan-step')].map(s=>
      [s.dataset.step, s.querySelector('.plan-step-head').getAttribute('aria-expanded')==='true' && !s.querySelector('.plan-step-body').hidden]))""")


VISIBLE = """sel=>{const e=document.querySelector(sel);if(!e)return null;const b=e.getBoundingClientRect();
  const bars=[...document.querySelectorAll('body > header nav, .plan-submit-bar')].filter(x=>x.getClientRects().length&&!x.contains(e));
  const fixed=bars.filter(x=>['fixed','sticky'].includes(getComputedStyle(x).position)).map(x=>x.getBoundingClientRect()).filter(r=>r.top>innerHeight/2);
  const cover=Math.min(innerHeight,...fixed.map(r=>r.top));
  const hit=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);
  return {top:Math.round(b.top),bottom:Math.round(b.bottom),left:Math.round(b.left),cover:Math.round(cover),hit:!!hit&&(hit===e||e.contains(hit)),
          header:Math.round(document.querySelector('body > header').getBoundingClientRect().bottom)};}"""


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390", "1440"])
def test_first_area_chip_and_submit_are_on_the_first_screen(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        assert page.evaluate("scrollY") == 0
        chip = page.evaluate(VISIBLE, ".area-group .quick-chip")
        submit = page.evaluate(VISIBLE, "#submit-plan")
        assert chip["hit"] and chip["top"] >= chip["header"] and chip["bottom"] <= chip["cover"], chip
        assert submit["hit"] and submit["top"] >= submit["header"] and submit["bottom"] <= viewport["height"], submit
        nav = page.evaluate("(()=>{const n=document.querySelector('body > header nav');return getComputedStyle(n).position==='fixed'?n.getBoundingClientRect().top:innerHeight})()")
        assert submit["bottom"] <= nav, (submit, nav)


def test_home_order_and_submit_bar(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        order = page.evaluate("""(()=>{const main=document.querySelector('main');
          const stage=document.querySelector('main > .home-stage');
          return {stage:stage?[...stage.children].map(e=>e.id||e.className):null,
                  main:[...main.children].filter(e=>!e.hidden&&getComputedStyle(e).display!=='none').map(e=>e.id||e.className.split(' ')[0])};})()""")
        assert order["stage"] is not None
        assert order["stage"][0].startswith("hero") and order["stage"][1] == "planner-section", order
        visible = order["main"]
        assert visible.index("home-stage") < visible.index("curation") < visible.index("service-details"), visible
        assert visible[-1] == "service-details", visible
        bar = page.locator("#conditions .plan-submit-bar")
        assert bar.count() == 1
        assert bar.locator("#submit-plan").count() == 1 and bar.locator(".plan-submit-summary").count() == 1
        assert page.evaluate("getComputedStyle(document.querySelector('.plan-submit-bar')).position") == "sticky"
        # 한 줄 입력은 맨 위에 접어 두고, 겹치던 예시 칩 줄은 없다.
        assert page.evaluate("(()=>{const d=document.querySelector('#conditions details.simple-dream');return !!d&&!d.open&&!!(d.compareDocumentPosition(document.querySelector('#conditions .plan-step'))&Node.DOCUMENT_POSITION_FOLLOWING)})()")
        assert page.locator(".simple-dream-examples").count() == 0
        steps = page.evaluate("[...document.querySelectorAll('#conditions section.plan-step')].map(s=>s.dataset.step)")
        assert steps == ["where", "when", "how"]
        where = page.locator('.plan-step[data-step="where"] .plan-step-body')
        assert where.locator(".area-group").count() == 1
        when = page.locator('.plan-step[data-step="when"] .plan-step-body')
        for name in ("visit_date", "start", "end"):
            assert when.locator(f"[name={name}]").count() == 1, name
        how = page.locator('.plan-step[data-step="how"] .plan-step-body')
        assert how.locator(".budget-group").count() == 1 and how.locator(".transport-group").count() == 1 and how.locator(".activity-group").count() == 1
        # 상세 조건은 단계 뒤.
        assert page.evaluate("!!(document.querySelector('.plan-step[data-step=how]').compareDocumentPosition(document.querySelector('#conditions .simple-extra-options'))&Node.DOCUMENT_POSITION_FOLLOWING)")


def test_steps_open_one_at_a_time_and_remember_show_all(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        assert expanded(page) == {"where": True, "when": False, "how": False}
        drafts = []
        page.expose_function("__draft", lambda detail: drafts.append(detail))
        page.evaluate("document.addEventListener('datemate:plan-draft',e=>window.__draft(e.detail))")
        page.locator('.area-group .quick-chip[data-area="서울 성수"]').click()
        page.wait_for_function("document.querySelector('.plan-step[data-step=where] .plan-step-head').getAttribute('aria-expanded')==='false'")
        assert "서울 성수" in page.locator('.plan-step[data-step="where"] .plan-step-head').inner_text()
        assert expanded(page) == {"where": False, "when": True, "how": False}
        assert "서울 성수" in page.locator(".plan-submit-summary").inner_text()
        page.wait_for_timeout(100)
        assert drafts and drafts[-1]["region"] == "서울 성수" and set(drafts[-1]) >= {"region", "date", "start", "end", "budget"}, drafts
        # 접힌 머리를 누르면 다시 펼쳐진다.
        page.locator('.plan-step[data-step="where"] .plan-step-head').click()
        assert expanded(page)["where"] is True
        page.locator('.plan-step[data-step="how"] .plan-step-head').click()
        assert expanded(page)["how"] is True
        # 모두 펼치기 → 새로고침 뒤에도.
        page.locator(".plan-steps-toggle").click()
        assert expanded(page) == {"where": True, "when": True, "how": True}
        assert page.evaluate(f"localStorage.getItem('{STEPS_KEY}')") == "all"
        open_home(page, server)
        assert expanded(page) == {"where": True, "when": True, "how": True}
        assert page.locator(".plan-steps-toggle").get_attribute("aria-pressed") == "true"
        # 다시 단계별로.
        page.locator(".plan-steps-toggle").click()
        assert page.evaluate(f"localStorage.getItem('{STEPS_KEY}')") is None
        assert sum(expanded(page).values()) == 1


@pytest.mark.parametrize("breaker,field", [
    ("f.visit_date.value=''", "visit_date"),
    ("f.visit_date.value='2020-01-01'", "visit_date"),
    ("f.start.value='15:00';f.end.value='12:00'", "end"),
], ids=["empty-date", "past-date", "end-before-start"])
def test_invalid_value_in_a_folded_step_opens_it(server, breaker, field):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and "/api/plan" in r.url else None)
        page.locator('.area-group .quick-chip[data-area="서울 성수"]').click()
        page.wait_for_function("document.querySelector('.plan-step[data-step=when] .plan-step-head').getAttribute('aria-expanded')==='true'")
        page.locator('.plan-step[data-step="when"] .plan-step-head').click()
        assert expanded(page)["when"] is False
        page.evaluate(f"(()=>{{const f=document.querySelector('#conditions').elements;{breaker};}})()")
        page.locator("#submit-plan").click()
        page.wait_for_function(f"document.activeElement===document.querySelector('#conditions').elements['{field}']", timeout=5000)
        assert expanded(page)["when"] is True
        page.wait_for_timeout(400)
        assert posts == []
        assert not page.evaluate("document.body.classList.contains('show-date-plan')")


def current_nav(page):
    return page.evaluate("[...document.querySelectorAll('body > header nav [aria-current=true]')].map(e=>e.id)")


def test_direct_hash_and_back_show_the_right_section(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.wait_for_timeout(200)
        assert current_nav(page) == ["nav-plan"]
        open_home(page, server, "/#planner-section")
        page.wait_for_timeout(300)
        assert page.locator("#conditions").is_visible()
        assert current_nav(page) == ["nav-plan"]
        assert page.evaluate("document.querySelector('#planner-section').getBoundingClientRect().top") < 844 / 2
        open_home(page, server, "/#curation")
        page.wait_for_timeout(300)
        assert current_nav(page) == ["nav-home"]
        assert 0 <= page.evaluate("document.querySelector('#curation').getBoundingClientRect().top") < 844 * 0.25
        # 메뉴로 코스 만들기 → 뒤로 가기 = 테마 추천.
        page.locator("#nav-plan").click()
        page.wait_for_timeout(300)
        assert current_nav(page) == ["nav-plan"]
        assert page.locator("#conditions").is_visible()
        page.go_back()
        page.wait_for_timeout(400)
        assert page.evaluate("location.hash") == "#curation"
        assert current_nav(page) == ["nav-home"]
        page.go_forward()
        page.wait_for_timeout(400)
        assert current_nav(page) == ["nav-plan"]
        assert page.locator("#conditions").is_visible()


def test_desktop_two_columns_and_results_keep_full_width(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        box = page.evaluate("""(()=>{const r=s=>document.querySelector(s).getBoundingClientRect();
          return {copy:r('.hero-copy'),form:r('#planner-section'),preview:r('.hero-preview'),
                  sticky:getComputedStyle(document.querySelector('.hero-preview')).position};})()""")
        assert box["preview"]["left"] >= box["form"]["right"] - 1, box
        assert box["copy"]["bottom"] <= box["form"]["top"] + 1 and abs(box["copy"]["left"] - box["form"]["left"]) < 2, box
        assert box["sticky"] == "sticky"
        page.evaluate("showPlannerPage(true,false)")
        page.wait_for_timeout(200)
        measure = """(()=>({w:Math.round(document.querySelector('.results-area').getBoundingClientRect().width),
          planner:Math.round(document.querySelector('#planner-section').getBoundingClientRect().width),
          hero:getComputedStyle(document.querySelector('.hero')).display,form:document.querySelector('.conditions.panel').hidden}))()"""
        res = page.evaluate(measure)
        assert res["hero"] == "none" and res["form"] is True, res
        # 무대(.home-stage) 배치가 결과 화면을 좁히지 않는다: 무대 클래스를 뗀 화면과 폭이 같다.
        page.evaluate("document.querySelector('.home-stage').classList.replace('home-stage','home-stage-off')")
        plain = page.evaluate(measure)
        # 2026-12-28 iOS 느낌 개편: 오른쪽 지도 칸을 약 40% 로 키워 일정 칸은 결과 화면의 55% 이상(예전 900px 이상)이다.
        assert res == plain and res["w"] >= res["planner"] * .55, (res, plain)


def test_phone_order_title_scene_form(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        top = page.evaluate("""(()=>{const t=s=>document.querySelector(s).getBoundingClientRect().top;
          return [t('.hero-copy h1'),t('.hero-preview'),t('#planner-section')];})()""")
        assert top[0] < top[1] < top[2], top


@pytest.mark.parametrize("width", [320, 390, 1440])
def test_quick_start_chips_scroll_in_one_row(server, width):
    with browser_page(server, {"width": width, "height": 800}) as (page, _):
        open_home(page, server)
        info = page.evaluate("""(()=>{const q=document.querySelector('#hero-quick');const tops=new Set([...q.querySelectorAll('button')].map(b=>Math.round(b.getBoundingClientRect().top)));
          return {rows:tops.size,overflow:getComputedStyle(q).overflowX,h:q.getBoundingClientRect().height,count:q.querySelectorAll('button').length,
                  sw:document.documentElement.scrollWidth};})()""")
        assert info["count"] == 4 and info["rows"] == 1, info
        assert info["overflow"] in ("auto", "scroll") and info["h"] < 60, info
        assert info["sw"] <= width, info


# 2026-12-25 사용자 캡처(PC 에서 넷째 칩 '어색함 없는 서촌 소개팅'이 오른쪽에서 잘림): 601px 이상은 넘치면 줄을 바꿔 칩 넷이 모두 온전히 보이고,
# 첫 칩 왼쪽이 제목 왼쪽과 맞는다. 자리 칩(index.html data-placeholder)도 같은 규칙이라 그리기 전후 높이가 같다(첫 화면 CLS).
@pytest.mark.parametrize("width", [601, 768, 1024, 1100, 1280, 1366, 1920])
def test_quick_start_chips_are_all_whole_from_tablet_up(server, width):
    with browser_page(server, {"width": width, "height": 900}) as (page, _):
        open_home(page, server)
        info = page.evaluate("""(()=>{const q=document.querySelector('#hero-quick'),qb=q.getBoundingClientRect(),h1=document.querySelector('.hero-copy h1').getBoundingClientRect();
          const chips=[...q.querySelectorAll('button')].map(b=>b.getBoundingClientRect());
          return {count:chips.length,whole:chips.every(c=>c.left>=qb.left-.5&&c.right<=qb.right+.5&&c.right<=innerWidth),
            scroll:q.scrollWidth-q.clientWidth,scrollLeft:q.scrollLeft,firstLeft:chips[0].left,titleLeft:h1.left,h:qb.height,sw:document.documentElement.scrollWidth};})()""")
        assert info["count"] == 4 and info["whole"] and info["scroll"] <= 0 and info["scrollLeft"] == 0, info
        assert abs(info["firstLeft"] - info["titleLeft"]) <= 1, info
        assert info["sw"] <= width, info
        # 자리 칩(서버가 준 index.html 그대로)을 같은 자리에 넣어 잰 높이 = 실제 칩 높이.
        placeholder = page.evaluate("""(async()=>{const html=await (await fetch('/')).text();const doc=new DOMParser().parseFromString(html,'text/html');
          const ghost=doc.querySelector('#hero-quick');ghost.id='hero-quick-ghost';const q=document.querySelector('#hero-quick');q.after(ghost);
          const h=ghost.getBoundingClientRect().height;ghost.remove();return {has:ghost.hasAttribute('data-placeholder'),h};})()""")
        assert placeholder["has"] and abs(placeholder["h"] - info["h"]) < 0.5, (placeholder, info)


def test_preview_list_uses_general_names_only(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        text = page.locator(".hero-preview").inner_text()
        for name in ("성수", "서울숲", "한남", "서촌", "해운대"):
            assert name not in text, (name, text)
        assert "예시" in text


# ── 2026-12-25 합친 화면 다듬기: 고정 줄이 지역 칩을 가리지 않는다 · 좁은 화면의 시각 칸 · 고정 줄 요약 ──
FULL_CHIPS = """(()=>{const bar=document.querySelector('.plan-submit-bar').getBoundingClientRect(),head=document.querySelector('body > header').getBoundingClientRect();
  return [...document.querySelectorAll('.area-group .quick-chip')].map(c=>c.getBoundingClientRect())
    .filter(r=>r.width>0&&r.top>=head.bottom&&r.bottom<=bar.top&&r.left>=0&&r.right<=innerWidth).length;})()"""


@pytest.mark.parametrize("width,height,least", [(320, 700, 2), (390, 844, 4), (768, 1024, 5), (1440, 900, 5)])
def test_sticky_submit_bar_leaves_area_chips_fully_visible(server, width, height, least):
    with browser_page(server, {"width": width, "height": height}) as (page, _):
        open_home(page, server)
        assert page.evaluate("scrollY") == 0
        count = page.evaluate(FULL_CHIPS)
        assert count >= least, (width, count)
        submit = page.evaluate(VISIBLE, "#submit-plan")
        assert submit["hit"] and submit["bottom"] <= height, submit
        assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("width", [320, 390])
def test_time_fields_show_hours_and_minutes(server, width):
    with browser_page(server, {"width": width, "height": 800}) as (page, _):
        open_home(page, server)
        page.locator('.plan-step[data-step="when"] .plan-step-head').click()
        widths = page.evaluate("['start','end'].map(n=>Math.round(document.querySelector('#conditions').elements[n].getBoundingClientRect().width))")
        # '오후 07:00' 과 시계 그림이 들어가는 폭(390px 의 두 칸 배치에서 다 보이던 폭 142px 이상).
        assert all(w >= 140 for w in widths), (width, widths)


def test_phone_submit_summary_is_short_and_not_cut(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        cut = "(()=>{const s=document.querySelector('.plan-submit-summary');return [s.innerText.trim(),s.scrollHeight>s.clientHeight+1||s.scrollWidth>s.clientWidth+1];})()"
        text, clipped = page.evaluate(cut)
        assert text == "지역을 골라 주세요" and not clipped, (text, clipped)
        page.locator('.area-group .quick-chip[data-area="부산 해운대"]').click()
        page.wait_for_function("document.querySelector('.plan-submit-summary').innerText.includes('부산 해운대')")
        text, clipped = page.evaluate(cut)
        assert text.startswith("부산 해운대 · ") and not clipped, (text, clipped)


@pytest.mark.parametrize("width", [721, 768, 800])
def test_tablet_header_fits_two_rows_with_menu_marker_on_top(server, width):
    with browser_page(server, {"width": width, "height": 1024}) as (page, _):
        open_home(page, server)
        # 첫 줄: 이름·검색, 둘째 줄: 메뉴(예전에는 검색·모드 전환이 셋째 줄로 밀려 196px).
        rows = page.evaluate("""(()=>{const nav=document.querySelector('body > header nav').getBoundingClientRect();
          return [...document.querySelectorAll('body > header > :is(a.brand,.quick-search-open)')].map(e=>e.getBoundingClientRect().bottom<=nav.top);})()""")
        height = page.evaluate("document.querySelector('body > header').getBoundingClientRect().height")
        assert all(rows) and height <= 160, (rows, height)
        # 고른 메뉴의 흰 알약(.nav-indicator, 눌림 판정 없음)이 메뉴 바탕에 가려지지 않는다: 알약 안쪽 한 점이 흰색이다.
        page.wait_for_function("getComputedStyle(document.querySelector('.nav-indicator')).opacity==='1'")
        page.wait_for_timeout(400)
        box = page.evaluate("(()=>{const r=document.querySelector('#nav-plan').getBoundingClientRect();return {x:r.left+8,y:r.top+r.height/2}})()")
        pixel = Image.open(BytesIO(page.screenshot(clip={"x": box["x"], "y": box["y"], "width": 1, "height": 1}))).convert("RGB").getpixel((0, 0))
        assert min(pixel) >= 248, pixel
