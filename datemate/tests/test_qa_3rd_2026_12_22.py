"""2026-12-22 3차 운영 QA(docs/QA_REPORT-2026-12-22.ko.md 3장)의 낮음 항목 회귀 테스트.

QA-22: 코스 만들기 '이 마음으로 조건 채우기'(#parse, 폭 100%)가 접힘 카드(details.simple-dream)의 좌우 여백 20px 만큼 오른쪽 밖으로 나갔다
       (1366px: 카드 끝 1150, 단추 끝 1169). 단추로 스크롤되면 카드 안 내용이 왼쪽으로 20px 밀렸다 → 위 입력 칸과 같은 좌우 끝.
QA-23: 서버가 계속 답하지 않아도 '30초~1분쯤' 안내가 5분(GIVE_UP_MS)까지 그대로였다 → 90초가 지나면 '평소보다 오래 걸리고 있어요' 안내.
QA-24: 휴대폰 폭·손가락 입력에서 피드백 '홈으로 돌아가기'(101×19)·공유 화면 '나의 코스 만들기'(105×19)·이동 수단/실내외 칩(높이 40)이
       권장 44px 보다 작았다 → 누르는 높이 44px(글자 크기는 그대로).
QA-25: 데스크톱에서 '지도에서 고르기'가 위 검색칸에 붙고(0px), '내 데이터 관리' 카드가 코스 만들기 카드에 붙었다(0px) → 12px·24px 이상.
       휴대폰(10px·28px)은 그대로.
QA-21: 둘러보기에서 처음 찾는 동네가 느렸다(서버 안에서만 3.7~7.3초). app/explore.py public_list 가 관광공사 이름 검색을 받은 뒤에야
       상가정보 묶음을 차례로 불렀다 → 동시에 부른다(결과·호출 수는 차례로 부를 때와 같다). 화면은 5초가 지나면 안내를 바꾼다(static/explore.js).
외부 API 는 부르지 않는다. 90초는 실제로 기다리지 않고 Playwright 시계로 넘긴다.
"""

import concurrent.futures
import os
import threading
import time
from contextlib import contextmanager

import pytest
import uvicorn

from app import explore, public_places, store
from app.main import app
from browser_port import browser_socket
from public_fakes import fake_public_api, store_item, tour_item

DESKTOP = {"width": 1366, "height": 900}
PHONE = {"width": 390, "height": 844}
WAITING = "서버를 준비하고 있어요"
SLOW = "평소보다 오래 걸리고 있어요"


@pytest.fixture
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
def browser_page(base, viewport, *, touch=False, clock=False):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel=os.getenv("DATEMATE_BROWSER_CHANNEL", "msedge"), headless=True
        )
        try:
            # Playwright wait_for_function evaluates text with eval, which CSP blocks.
            ctx = browser.new_context(
                viewport=viewport,
                timezone_id="Asia/Seoul",
                bypass_csp=True,
                has_touch=touch,
                is_mobile=touch,
            )
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route(
                "**/*",
                lambda route: route.continue_()
                if route.request.url.startswith(base)
                else route.abort(),
            )
            if clock:
                page.clock.install(time="2026-12-22T09:00:00+09:00")
            yield page, errors
            assert not errors, errors
        finally:
            browser.close()


def open_home(page, base):
    page.goto(base, wait_until="networkidle")
    page.wait_for_function(
        "typeof statusData!=='undefined'&&!!statusData&&document.querySelector('#conditions details.simple-dream')"
    )


# ── QA-22 ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["1366", "390"])
def test_parse_button_stays_inside_the_dream_card(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        box = page.evaluate("""()=>{
          const card=document.querySelector('#conditions details.simple-dream');card.open=true;
          const r=e=>{const b=e.getBoundingClientRect();return {l:b.left,r:b.right}};
          return {card:r(card),parse:r(document.querySelector('#parse')),
                  request:r(card.querySelector('textarea[name=request]')),
                  scroll:card.scrollWidth,client:card.clientWidth};}""")
        assert abs(box["parse"]["l"] - box["request"]["l"]) <= 1, box
        assert abs(box["parse"]["r"] - box["request"]["r"]) <= 1, box
        assert box["parse"]["r"] < box["card"]["r"], box
        assert box["scroll"] <= box["client"], box
        # 단추로 초점이 가도(Tab) 카드 안 내용이 옆으로 밀리지 않는다.
        page.focus("#parse")
        assert page.evaluate(
            "document.querySelector('#conditions details.simple-dream').scrollLeft"
        ) == 0


@pytest.mark.parametrize("viewport", [DESKTOP, PHONE], ids=["1366", "390"])
def test_detail_options_card_has_no_overflow_even_with_return_home(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        page.evaluate("document.querySelector('#conditions .simple-extra-options').open=true")
        # 귀가를 켜면 귀가지 칸(#home-location, 폭 100% 단추 포함)이 카드에 들어온다.
        page.locator("#conditions input[name=return_home]").check(force=True)
        page.wait_for_function("getComputedStyle(document.querySelector('#home-location')).display!=='none'")
        result = page.evaluate("""()=>{
          const card=document.querySelector('#conditions .simple-extra-options');
          card.querySelectorAll('details').forEach(d=>d.open=true);
          const right=card.getBoundingClientRect().right;
          const over=[...card.children].filter(e=>e.tagName!=='SUMMARY'&&e.getClientRects().length)
            .flatMap(e=>[e,...e.querySelectorAll('*')]).filter(e=>e.getClientRects().length&&e.getBoundingClientRect().right>right-1)
            .map(e=>e.tagName+'#'+e.id+'.'+e.className);
          return {scroll:card.scrollWidth,client:card.clientWidth,over};}""")
        assert result["scroll"] <= result["client"], result
        assert result["over"] == [], result


# ── QA-23 ─────────────────────────────────────────────────────────────────────────────


def banner_text(page):
    return page.evaluate("document.querySelector('#server-wake')?.textContent||''")


def banner_hidden(page):
    return page.evaluate("!document.querySelector('#server-wake')||document.querySelector('#server-wake').hidden")


def test_wake_notice_turns_to_a_slow_notice_after_90_seconds_and_clears_its_timers(server):
    with browser_page(server, PHONE, clock=True) as (page, _):
        statuses, awake = [], []

        # 서버가 전혀 답하지 않는 상태: /api/status 를 붙잡아 둔다(요청마다 20초 뒤 스스로 끊고 다시 묻는다).
        def status(route):
            if awake:
                return route.continue_()
            statuses.append(route)

        page.route("**/api/status", status)
        page.goto(server)
        page.wait_for_selector(".simple-plan-form")
        page.clock.fast_forward(2000)
        page.wait_for_selector("#server-wake:not([hidden])")
        assert WAITING in banner_text(page)
        # 89초까지는 처음 안내 그대로(그 사이 다시 묻기도 한다).
        for _ in range(87):
            page.clock.fast_forward(1000)
        page.wait_for_timeout(50)
        assert len(statuses) >= 2, '20초가 지나면 다시 묻는다'
        assert WAITING in banner_text(page) and SLOW not in banner_text(page)
        # 90초가 지나면 요청 중간이어도(재시도를 기다리지 않고) 안내가 바뀐다.
        page.clock.fast_forward(1500)
        page.wait_for_function(f"document.querySelector('#server-wake').textContent.includes('{SLOW}')")
        text = banner_text(page)
        assert "계속 연결해 볼게요" in text and "30초" not in text, text
        assert not page.evaluate("document.querySelector('#server-wake').classList.contains('stalled')")
        assert page.evaluate("ServerWake.waiting")
        # 다음 재시도 뒤에도 '30초~1분' 안내로 되돌아가지 않는다.
        before = len(statuses)
        for _ in range(25):
            page.clock.fast_forward(1000)
        page.wait_for_timeout(50)
        assert len(statuses) > before
        assert SLOW in banner_text(page) and WAITING not in banner_text(page)
        # 서버가 답하면 지금처럼 띠를 숨긴다.
        awake.append(True)
        for route in statuses:
            try:
                route.continue_()
            except Exception:  # 브라우저가 이미 끊은(시간 초과) 요청
                pass
        for _ in range(30):
            if page.evaluate("!!statusData"):
                break
            page.clock.fast_forward(1000)
            page.wait_for_timeout(100)
        page.wait_for_function("!!statusData")
        assert banner_hidden(page)
        # 다시 부른 load 는 처음 안내부터 시작하고, 끝난 load 의 타이머는 남아 있지 않다.
        page.evaluate("""()=>{window.__wake=new Promise(r=>window.__done=r);
          window.__result=ServerWake.load(()=>window.__wake);}""")
        page.clock.fast_forward(2000)
        page.wait_for_selector("#server-wake:not([hidden])")
        assert WAITING in banner_text(page) and SLOW not in banner_text(page)
        page.clock.fast_forward(85_000)
        page.wait_for_timeout(50)
        assert WAITING in banner_text(page)
        page.clock.fast_forward(5000)
        page.wait_for_function(f"document.querySelector('#server-wake').textContent.includes('{SLOW}')")
        page.evaluate("window.__done('ok')")
        assert page.evaluate("window.__result") == "ok"
        assert banner_hidden(page)
        page.clock.fast_forward(10 * 60 * 1000)
        page.wait_for_timeout(50)
        assert banner_hidden(page), "끝난 뒤 90초 타이머가 띠를 다시 띄우면 안 된다"


def test_wake_still_gives_up_with_the_same_failure_text(server):
    with browser_page(server, PHONE, clock=True) as (page, _):
        page.goto(server)
        page.wait_for_selector(".simple-plan-form")
        page.evaluate("""()=>{window.__outcome=ServerWake.load(()=>Promise.reject({status:503}))
          .then(()=>'ok',()=>'failed');}""")
        for _ in range(70):
            page.clock.fast_forward(5000)
        page.wait_for_function("document.querySelector('#server-wake')?.classList.contains('stalled')")
        assert page.evaluate("window.__outcome") == "failed"
        assert banner_text(page) == "서버 준비가 늦어지고 있어요. 잠시 후 새로고침해 주세요."
        page.clock.fast_forward(10 * 60 * 1000)
        page.wait_for_timeout(50)
        assert banner_text(page) == "서버 준비가 늦어지고 있어요. 잠시 후 새로고침해 주세요."


# ── QA-24 ─────────────────────────────────────────────────────────────────────────────


def tap_box(page, selector_js):
    return page.evaluate(
        f"""()=>{{const e={selector_js};if(!e||e.closest('[hidden]')||!e.getClientRects().length)return null;
        const b=e.getBoundingClientRect();return {{w:Math.round(b.width),h:Math.round(b.height),
        font:getComputedStyle(e).fontSize}}}}"""
    )


@pytest.mark.parametrize(
    ("viewport", "touch"),
    [(PHONE, False), ({"width": 1366, "height": 900}, True)],
    ids=["390", "1366-touch"],
)
def test_small_links_and_chips_have_44px_tap_height(server, viewport, touch):
    with browser_page(server, viewport, touch=touch) as (page, _):
        page.goto(server + "/feedback", wait_until="networkidle")
        home = tap_box(page, "document.querySelector('.feedback-back a')")
        assert home and home["h"] >= 44 and home["font"] == "16px", home
        page.goto(server + "/shared#token-for-test", wait_until="networkidle")
        # 2026-12-28 iOS 느낌 개편: 열리지 않는 링크 화면은 안내 카드 안의 '처음 화면으로' 단추가 홈 링크다(아래 '나의 코스 만들기'는 겹쳐서 숨긴다).
        back = tap_box(page, "[...document.querySelectorAll('main a[href=\"/\"]')].find(a=>a.getClientRects().length)")
        assert back and back["h"] >= 44, back
        open_home(page, server)
        page.evaluate("document.querySelector('#conditions .simple-extra-options').open=true")
        chips = page.evaluate("""()=>[...document.querySelectorAll('#conditions :is(.transport-group,.detail-setting) .quick-chip')]
          .map(e=>[e.textContent.trim(),Math.round(e.getBoundingClientRect().height),getComputedStyle(e).fontSize])""")
        names = [name for name, _, _ in chips]
        assert names == ["도보", "대중교통", "자가용", "자전거", "모두", "실내만", "실외만"], names
        assert all(height >= 44 and font == "14px" for _, height, font in chips), chips


def test_desktop_mouse_keeps_link_line_height(server):
    """넓은 화면 마우스에서도 홈 링크가 필요 이상 커지지 않는다(QA-17). 2026-12-28 iOS 느낌 개편: 글 링크가 아니라 44px 알약 단추다(예전 기준 30px 미만)."""
    with browser_page(server, DESKTOP) as (page, _):
        page.goto(server + "/feedback", wait_until="networkidle")
        home = tap_box(page, "document.querySelector('.feedback-back a')")
        assert home and 44 <= home["h"] <= 48, home


# ── QA-25 ─────────────────────────────────────────────────────────────────────────────


# 2026-12-28 iOS 느낌 개편: '지도에서 고르기'는 '어디서' 맨 위 두 단추 줄(.locate-row)로 옮겼다. QA-25(단추가 붙어 있음)는 그 줄과 아래 동네 칩 사이로 본다.
GAPS = """()=>{
  const pick=document.querySelector('#conditions .area-group .quick-chips');
  const search=document.querySelector('#conditions .locate-row');
  const form=document.querySelector('#planner-section form');
  const next=document.querySelector('#curation');
  return {pick:Math.round(pick.getBoundingClientRect().top-search.getBoundingClientRect().bottom),
          next:Math.round(next.getBoundingClientRect().top-form.getBoundingClientRect().bottom)};}"""


@pytest.mark.parametrize(
    ("viewport", "pick", "after"),
    # 2026-12-25 화면 개편: '내 데이터 관리' 카드는 바닥글 대화상자로 옮겨, 코스 만들기 카드 바로 아래는 테마 구역(#curation)이다.
    # 그 사이도 붙지 않는다(데스크톱은 첫 화면 무대 아래 여백 56px, 휴대폰은 예전과 같은 28px).
    # 2026-12-28 iOS 느낌 개편: 넓은 화면은 폼 판 아래에 하늘 장면의 도시·길 자리(무대 아래 여백 220px)를 두고 테마 판이 44px 겹쳐 올라와 176px,
    # 휴대폰은 폼이 겹쳐 올라오는 판(아래 안쪽 여백 8px) 안에 있어 28 + 8 = 36px. 붙지 않는다는 기준은 그대로다.
    [(DESKTOP, (10, 14), (160, 190)), (PHONE, (10, 10), (36, 36))],
    ids=["1366", "390"],
)
def test_course_builder_spacing(server, viewport, pick, after):
    # 첫 화면 밀림(CLS)은 여기서 보지 않는다. 안내 띠(.data-banner)와 제목 글꼴 교체로 생기는 0.03~0.05 가 고치기 전 코드에도 있다
    # (2026-12-22 리눅스 chromium 으로 전후 비교, 390px 은 둘 다 0.0313).
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        gaps = page.evaluate(GAPS)
        assert pick[0] <= gaps["pick"] <= pick[1], gaps
        assert after[0] <= gaps["next"] <= after[1], gaps


# ── QA-21 ─────────────────────────────────────────────────────────────────────────────


class InOrder:
    """차례로 부르는 실행기(submit 하자마자 그 자리에서 실행). 예전 public_list 와 같은 호출 순서가 된다."""

    def __init__(self, max_workers=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def submit(self, fn, *args):
        future = concurrent.futures.Future()
        try:
            future.set_result(fn(*args))
        except BaseException as error:  # noqa: BLE001 - Future 에 그대로 담는다
            future.set_exception(error)
        return future


@pytest.fixture
def public(monkeypatch):
    box = fake_public_api(monkeypatch)
    box["tour"] += [
        tour_item(1, "해운대 해수욕장", 35.1587, 129.1604, cat3="A01011200", type_id="12", address="부산광역시 해운대구 우동 1", photo=False),
        tour_item(2, "부산시립미술관", 35.1667, 129.1370, cat3="A02060500", type_id="14", address="부산광역시 해운대구 APEC로 58"),
        tour_item(3, "해운대 전통찻집", 35.1630, 129.1630, cat3="A05020900", address="부산광역시 해운대구 구남로 1"),
        tour_item(4, "광안리 해변 공방", 35.1532, 129.1186, cat3="A04010700", type_id="38", address="부산광역시 수영구 광안해변로 1"),
        tour_item(5, "광안리 전통찻집", 35.1550, 129.1200, cat3="A05020900", address="부산광역시 수영구 광안해변로 2"),
    ]  # fmt: skip
    box["stores"] += [
        store_item("C1", "동네 카페", 35.1635, 129.1640, code="I21201", label="카페", address="부산광역시 해운대구 구남로 2"),
        store_item("C2", "체인 카페", 35.1632, 129.1637, code="I21201", label="카페", branch="해운대점", address="부산광역시 해운대구 구남로 3"),
        store_item("P1", "해운대 보드게임", 35.1638, 129.1642, code="R10404", label="보드게임카페", address="부산광역시 해운대구 구남로 5"),
        store_item("P2", "해운대 만화카페", 35.1636, 129.1639, code="N11003", label="만화방", address="부산광역시 해운대구 구남로 6"),
        store_item("G1", "광안리 보드게임", 35.1545, 129.1195, code="R10404", label="보드게임카페", address="부산광역시 수영구 광안해변로 3"),
        store_item("G2", "광안리 카페", 35.1546, 129.1196, code="I21201", label="카페", address="부산광역시 수영구 광안해변로 4"),
    ]  # fmt: skip
    return box


def forget_public_cache():
    with store.connect() as db:
        db.execute("DELETE FROM cache WHERE key LIKE 'public-%'")


def without_time(value):
    if isinstance(value, dict):
        return {k: without_time(v) for k, v in value.items() if k != "checked_at"}
    if isinstance(value, list):
        return [without_time(v) for v in value]
    return value


def call_log(box, start):
    return sorted(repr((kind, sorted(params.items()))) for kind, params in box["calls"][start:])


def same_as_in_order(box, monkeypatch, region, activity, q):
    """동시에 부른 결과와 차례로 부른 결과(같은 가짜 응답, 캐시 없이)가 같고, 부른 API 도 같은지."""
    forget_public_cache()
    start = len(box["calls"])
    together = explore.public_list(region, activity, q)
    together_calls = call_log(box, start)
    forget_public_cache()
    start = len(box["calls"])
    with monkeypatch.context() as m:
        m.setattr(concurrent.futures, "ThreadPoolExecutor", InOrder)
        in_order = explore.public_list(region, activity, q)
    assert without_time(together) == without_time(in_order)
    assert together_calls == call_log(box, start)
    return together, together_calls


def gate(monkeypatch, names, parties):
    """names 의 공공 API 함수가 parties 개 모두 동시에 들어와야 지나가는 문. 차례로 부르면 5초 뒤 BrokenBarrierError."""
    barrier = threading.Barrier(parties, timeout=5)
    events = []
    for name in names:
        real = getattr(public_places, name)

        def waiting(*args, _real=real, _name=name, **kwargs):
            events.append(("in", _name))
            barrier.wait()
            try:
                return _real(*args, **kwargs)
            finally:
                events.append(("out", _name))

        monkeypatch.setattr(public_places, name, waiting)
    return events


def test_dictionary_neighbourhood_calls_tour_keyword_and_store_sheets_together(public, monkeypatch):
    # '이색체험' 은 상가정보 묶음이 둘(play·comic). 해운대는 사전에 있어 관광공사 이름 검색과 세 갈래가 함께 들어와야 한다.
    expected, expected_calls = same_as_in_order(public, monkeypatch, "부산", "이색체험", "해운대")
    forget_public_cache()
    start = len(public["calls"])
    with monkeypatch.context() as m:
        gate(m, ("tour_keyword", "stores_near"), 3)
        result = explore.public_list("부산", "이색체험", "해운대")
    assert without_time(result) == without_time(expected)
    assert call_log(public, start) == expected_calls
    assert result["center"]["basis"] == "dictionary"
    assert [s["source"] for s in result["sources"]] == ["tour_keyword", "store:play", "store:comic"]
    assert [p["name"] for p in result["places"]] == ["해운대 만화카페", "해운대 보드게임"]


def test_unknown_neighbourhood_finds_the_centre_first_then_calls_sheets_together(public, monkeypatch):
    expected, _ = same_as_in_order(public, monkeypatch, "부산", "이색체험", "광안리")
    assert expected["center"]["basis"] == "tour_keyword"
    forget_public_cache()
    with monkeypatch.context() as m:
        events = gate(m, ("stores_near",), 2)
        real = public_places.tour_keyword
        m.setattr(public_places, "tour_keyword", lambda *a, **k: (events.append(("tour", "done")), real(*a, **k))[1])
        result = explore.public_list("부산", "이색체험", "광안리")
    assert without_time(result) == without_time(expected)
    # 관광공사 결과로 중심을 정한 뒤에야 상가정보를 부른다.
    assert events[0] == ("tour", "done") and events[1:3] == [("in", "stores_near")] * 2
    assert [s["source"] for s in result["sources"]] == ["tour_keyword", "store:play", "store:comic"]


def test_list_without_query_calls_tour_lists_together(public, monkeypatch):
    expected, _ = same_as_in_order(public, monkeypatch, "부산", "", "")
    forget_public_cache()
    with monkeypatch.context() as m:
        gate(m, ("tour_area",), 2)
        result = explore.public_list("부산", "", "")
    assert without_time(result) == without_time(expected)
    assert [s["source"] for s in result["sources"]] == ["tour_area:12:all", "tour_area:14:all"]
    assert result["center"] is None


def test_store_failure_too_short_and_rejected_keep_old_results_and_calls(public, monkeypatch):
    import httpx

    public["fail"].add("store")
    failed, _ = same_as_in_order(public, monkeypatch, "부산", "카페", "해운대")
    assert failed["status"] == "ready" and failed["message"] == "일부 자료를 받지 못해 받은 곳만 보여 드려요."
    assert [s["status"] for s in failed["sources"]] == ["available", "unavailable"]
    public["fail"].clear()
    # 한 글자 검색어: 관광공사도 상가정보도 부르지 않는다.
    short, calls_ = same_as_in_order(public, monkeypatch, "부산", "카페", "해")
    assert calls_ == [] and short["status"] == "empty" and short["message"] == explore.KEYWORD_HINT
    assert short["sources"] == [dict(source="tour_keyword", status="too_short", rows=0)]
    # 관광공사가 검색어를 거절해도 사전의 동네(해운대)면 예전처럼 상가정보는 부른다.
    public["answer"]["tour_keyword"] = httpx.Response(
        400,
        json={"OpenAPI_ServiceResponse": {"cmmMsgHeader": {"returnReasonCode": "10", "errMsg": "INVALID_REQUEST_PARAMETER_ERROR"}}},
    )
    rejected, calls_ = same_as_in_order(public, monkeypatch, "부산", "카페", "해운대 script")
    assert [s["status"] for s in rejected["sources"]] == ["rejected", "available"]
    assert [p["name"] for p in rejected["places"]] == ["동네 카페", "체인 카페 해운대점"]
    # 거절된 검색어가 사전에 없는 동네면 상가정보를 새로 부르지 않는다.
    nowhere, calls_ = same_as_in_order(public, monkeypatch, "부산", "카페", "없는동네 script")
    assert [c for c in calls_ if "'store'" in c] == [] and nowhere["status"] == "empty"
    assert nowhere["message"] == explore.KEYWORD_HINT


LOADING = "장소를 찾고 있어요."
SLOW_SEARCH = "처음 찾는 동네는 조금 더 걸려요. 계속 찾고 있어요."


def catalog_text(page):
    return page.evaluate("document.querySelector('#catalog').innerText.trim()")


def test_explore_search_shows_a_slow_notice_after_5_seconds_only_for_the_current_search(server):
    with browser_page(server, PHONE, clock=True) as (page, _):
        held = []
        page.route("**/api/explore?*", lambda route: held.append(route))
        open_home(page, server)
        page.evaluate("document.getElementById('nav-explore').click()")
        page.wait_for_function("document.querySelector('#catalog [role=status]')")
        for _ in range(20):
            if held:
                break
            page.wait_for_timeout(100)
        assert len(held) == 1 and catalog_text(page) == LOADING
        page.clock.fast_forward(4500)
        page.wait_for_timeout(50)
        assert catalog_text(page) == LOADING
        page.clock.fast_forward(1000)
        page.wait_for_function(f"document.querySelector('#catalog [role=status]')?.textContent==='{SLOW_SEARCH}'")
        # 새 검색(활동 바꾸기): 처음 안내부터, 앞 검색의 타이머·응답은 새 화면을 바꾸지 못한다.
        page.select_option("#explore-activity", "카페")
        for _ in range(20):
            if len(held) == 2:
                break
            page.wait_for_timeout(100)
        assert len(held) == 2 and catalog_text(page) == LOADING
        page.clock.fast_forward(3000)
        held[0].fulfill(json=dict(status="ready", places=[], total=0, has_more=False, message="예전 검색", region="부산", activity="전체"))
        page.wait_for_timeout(200)
        assert catalog_text(page) == LOADING
        page.clock.fast_forward(1500)
        page.wait_for_timeout(50)
        assert catalog_text(page) == LOADING
        page.clock.fast_forward(1000)
        page.wait_for_function(f"document.querySelector('#catalog [role=status]')?.textContent==='{SLOW_SEARCH}'")
        held[1].fulfill(json=dict(status="empty", places=[], total=0, has_more=False, message="찾지 못했어요", region="부산", activity="카페"))
        page.wait_for_function("document.querySelector('#catalog').innerText.includes('찾지 못했어요')")
        # 응답이 5초 전에 오면 안내가 바뀌지 않고, 끝난 검색의 타이머도 남지 않는다.
        page.select_option("#explore-activity", "맛집")
        for _ in range(20):
            if len(held) == 3:
                break
            page.wait_for_timeout(100)
        page.clock.fast_forward(2000)
        held[2].fulfill(status=500, json=dict(detail="잠시 후 다시 시도해 주세요."))
        page.wait_for_function("document.querySelector('#catalog').innerText.includes('다시 불러오기')")
        page.clock.fast_forward(10_000)
        page.wait_for_timeout(50)
        assert SLOW_SEARCH not in catalog_text(page)
        assert page.evaluate("document.querySelector('#catalog [role=status]')") is None
