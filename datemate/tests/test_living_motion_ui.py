"""살아 움직이는 화면 개편 Task 2: 움직이는 지도 그림과 화면의 반응(docs/superpowers/plans/2026-12-25-living-ui.md).

여기서 보는 것
1. 지역을 고르면 예시 그림(.hero-preview svg.route-scene)이 그 지역 이름과 '예시'를 보이고 drawing → idle 로 다시 그린다.
   목록에는 다른 지역 이름이 남지 않는다. 걷는 점이 지나는 줄이 차례로 밝아진다.
2. 그림이 화면 밖이거나 탭이 가려지면 paused, 재생 중인 끝없는 애니메이션 0개. 움직임 줄이기에서는 처음부터 0개이고 핀·길이 다 보인다.
3. 홈에서 끝없는 애니메이션을 가진 요소는 모두 .route-scene 안에 있고, transform·opacity 만 바꾼다. 걷는 점은 세 핀 위를 지난다.
4. 움직임 줄이기에서 폼·그림·테마 카드가 완성된 모습(투명도 1, 제자리)으로 보인다(Review Focus 4).
5. 바닥글 '내 데이터 관리' → 대화상자 안에 기존 삭제 단추. Esc 로 닫히고 포커스가 돌아온다. 홈 본문에는 .privacy-controls 가 없다.
6. 스크립트가 없어도 그림·카드가 보인다(숨겼다가 나타나기는 JS 가 html 에 붙인 클래스가 있을 때만).
"""

import os

import pytest

from test_living_home_ui import DESKTOP, PHONE, browser_page, open_home, server  # noqa: F401 (fixture)

INFINITE = """(()=>document.getAnimations().filter(a=>a.playState==='running'&&a.effect&&a.effect.getComputedTiming().iterations===Infinity)
  .map(a=>{const t=a.effect.target;return {inScene:!!(t&&t.closest&&t.closest('.route-scene')),name:a.animationName||a.id||'',cls:t&&t.getAttribute&&t.getAttribute('class')};}))()"""


def scene_state(page):
    return page.evaluate("document.querySelector('.route-scene').dataset.state")


def test_choosing_an_area_redraws_the_scene_for_that_area(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=8000)
        page.evaluate("""window.__states=[];new MutationObserver(()=>window.__states.push(document.querySelector('.route-scene').dataset.state))
          .observe(document.querySelector('.route-scene'),{attributes:true,attributeFilter:['data-state']});""")
        page.locator('.area-group .quick-chip[data-area="부산 해운대"]').click()
        page.wait_for_function("window.__states.includes('drawing')", timeout=3000)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=6000)
        pill = page.locator(".hero-preview-pill").inner_text()
        assert "부산 해운대" in pill and "예시" in pill, pill
        listing = page.locator(".hero-preview-list").inner_text()
        for name in ("서울", "성수", "강릉", "제주", "해운대"):
            assert name not in listing, (name, listing)
        # 다른 지역으로 바꾸면 그 지역만 남는다.
        page.locator('.plan-step[data-step="where"] .plan-step-head').click()
        page.locator('.area-group .quick-chip[data-area="제주 애월"]').click()
        page.wait_for_function("document.querySelector('.hero-preview-pill').textContent.includes('제주 애월')", timeout=3000)
        assert "부산" not in page.locator(".hero-preview").inner_text()


def test_walker_lights_each_stop_in_turn(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=8000)
        page.evaluate("""window.__lit=[];setInterval(()=>{const on=[...document.querySelectorAll('.hero-preview-stop')].findIndex(s=>s.classList.contains('is-active'));
          if(on>=0&&window.__lit[window.__lit.length-1]!==on)window.__lit.push(on);},50);""")
        # 차례대로 한 바퀴(0→1→2)를 도는지 본다. CI 컴퓨터가 잠깐 멈추면 한 칸을 못 보고 [0, 1, 0] 이 되기도 해서(2026-12-29) 다음 바퀴까지 기다린다.
        page.wait_for_function("window.__lit.some((v,i,a)=>v===0&&a[i+1]===1&&a[i+2]===2)", timeout=30000)
        assert len(page.locator(".route-scene .scene-pin").all()) == 3
        assert page.locator(".route-scene .scene-route").count() == 1 and page.locator(".route-scene .scene-walker").count() == 1


def test_route_follows_the_card_when_the_size_changes_while_drawing(server):
    """그리는 중(약 1.2초)에 그림 크기가 바뀌어도 길과 핀은 예시 카드 아래에 놓인다. 2026-12-30 까지는 새 폭만 적어 두고 그림은 옛 자리에 남아,
    Safari 계열 컴퓨터 화면에서 길이 가끔 조건 입력 카드 뒤에 가려졌다(첫 그리기 때 그림 크기가 아직 정해지지 않은 경우)."""
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=8000)
        # 크기를 잴 수 없는 때(0)의 첫 그리기를 흉내 낸다: 그림을 숨긴 채 다시 그리고, 그리는 중에 보인다.
        page.evaluate("""()=>{const s=document.querySelector('.route-scene');s.style.display='none';
          document.dispatchEvent(new CustomEvent('datemate:plan-draft',{detail:{region:'부산 해운대',start:'11:00'}}));
          new MutationObserver((_,o)=>{if(s.dataset.state==='drawing'){o.disconnect();s.style.display='';}}).observe(s,{attributes:true,attributeFilter:['data-state']});}""")
        page.wait_for_function("document.querySelector('.hero-preview-pill').textContent.includes('부산 해운대')", timeout=3000)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=6000)
        page.wait_for_timeout(300)
        got = page.evaluate("""()=>{const c=document.querySelector('.hero-preview').getBoundingClientRect(),r=document.querySelector('.scene-route').getBoundingClientRect();
          return {card:[c.left,c.right],route:[r.left,r.right],pins:[...document.querySelectorAll('.scene-pin-at')].map(p=>p.getBoundingClientRect()).map(b=>b.left+b.width/2)};}""")
        left, right = got["card"]
        assert left <= got["route"][0] and got["route"][1] <= right, got
        assert len(got["pins"]) == 3 and all(left <= x <= right for x in got["pins"]), got


# 끝없이 도는 애니메이션이 바꾸는 속성: transform·opacity 만(합성 단계에서 움직인다). offset-path·offset-distance 로 걷던 때는
# 매 프레임 메인 스레드에서 다시 그려 CPU 6배 느린 조건에서 가만히 둬도 27~43% 를 썼다(2026-12-25, route-scene.js 머리말).
LOOP_PROPS = """document.getAnimations().filter(a=>a.effect&&a.effect.getComputedTiming().iterations===Infinity)
  .map(a=>[...new Set(a.effect.getKeyframes().flatMap(k=>Object.keys(k)))].filter(k=>!['offset','computedOffset','easing','composite'].includes(k)))"""


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["phone", "desktop"])
def test_endless_walk_changes_only_transform_and_opacity_and_crosses_each_pin(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=8000)
        props = page.evaluate(LOOP_PROPS)
        assert props and all(set(p) <= {"transform", "opacity"} for p in props), props
        # 핀마다 멈추는 때(LIT 구간 가운데)로 옮겨 점의 가운데가 핀 끝(.scene-pin-at 자리)과 맞는지 본다.
        gaps = page.evaluate("""(()=>{const s=document.querySelector('.route-scene'),w=s.querySelector('.scene-walker');
          const anim=document.getAnimations().find(a=>a.effect&&a.effect.target===w);anim.pause();
          const pins=[...s.querySelectorAll('.scene-pin-at')].map(g=>{const m=g.transform.baseVal.consolidate().matrix,p=new DOMPoint(m.e,m.f).matrixTransform(s.getScreenCTM());return [p.x,p.y];});
          return [0.1,0.47,0.88].map((t,i)=>{anim.currentTime=9000*t;const r=w.getBoundingClientRect();return Math.hypot(r.left+r.width/2-pins[i][0],r.top+r.height/2-pins[i][1]);});})()""")
        assert all(gap < 1.5 for gap in gaps), gaps


def test_scene_pauses_off_screen_and_only_the_scene_loops(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=8000)
        running = page.evaluate(INFINITE)
        assert running, '첫 화면 그림은 움직인다'
        assert all(item["inScene"] for item in running), running
        page.evaluate("document.querySelector('#curation').scrollIntoView({block:'start'})")
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='paused'", timeout=3000)
        assert page.evaluate(INFINITE) == []
        page.evaluate("scrollTo(0,0)")
        page.wait_for_function("document.querySelector('.route-scene').dataset.state!=='paused'", timeout=3000)
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='idle'", timeout=6000)
        assert page.evaluate(INFINITE)
        # 탭이 가려지면 멈춘다.
        page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
        page.wait_for_function("document.querySelector('.route-scene').dataset.state==='paused'", timeout=3000)
        assert page.evaluate(INFINITE) == []


def test_reduced_motion_shows_everything_finished(server):
    with browser_page(server, PHONE, reduced=True) as (page, _):
        open_home(page, server)
        page.wait_for_timeout(600)
        assert page.evaluate("document.getAnimations().filter(a=>a.playState==='running').length") == 0
        scene = page.evaluate("""(()=>{const s=document.querySelector('.route-scene');const route=s.querySelector('.scene-route');
          return {pins:[...s.querySelectorAll('.scene-pin')].map(p=>getComputedStyle(p).opacity),
                  dash:getComputedStyle(route).strokeDashoffset,routeOpacity:getComputedStyle(route).opacity};})()""")
        assert scene["pins"] == ["1", "1", "1"], scene
        assert scene["dash"] in ("0", "0px") and scene["routeOpacity"] == "1", scene
        page.locator('.area-group .quick-chip[data-area="부산 해운대"]').click()
        page.wait_for_timeout(300)
        assert page.evaluate("document.getAnimations().filter(a=>a.playState==='running').length") == 0
        assert "부산 해운대" in page.locator(".hero-preview-pill").inner_text()
        # 폼·테마 카드도 완성된 모습. 하늘 장면(.home-sky — 장식층·별·해·달, 2026-12-28)은 지금 단계가 아닌 하늘 층·해·달이 투명도 0 으로 겹쳐 있어 뺀다
        # (움직임 줄이기에서는 그 층의 전환도 끈다 — motion.css 5)). 땅 위 예시 길(svg.route-scene)은 그대로 본다.
        page.evaluate("document.querySelector('#curation').scrollIntoView({block:'start'})")
        page.wait_for_function("document.querySelectorAll('#curation .curation-card').length>0")
        page.wait_for_timeout(300)
        faded = page.evaluate("""[...document.querySelectorAll('.home-stage *, #curation *')].filter(e=>e.getClientRects().length&&!e.closest('[hidden],[inert],.visually-hidden')&&(!e.closest('.home-sky')||e.closest('.route-scene'))&&!e.matches('input[type=checkbox],input[type=radio]')&&
          (getComputedStyle(e).opacity!=='1'||(e.matches('.curation-card,.curation-heading,.plan-step-body,.hero-preview-stop,.scene-pin,.scene-route')&&!['none','matrix(1, 0, 0, 1, 0, 0)'].includes(getComputedStyle(e).transform))))
          .map(e=>e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className).slice(0,10)""")
        assert faded == [], faded


def test_theme_cards_rise_once_when_scrolled_in(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        assert page.evaluate("document.documentElement.classList.contains('motion-reveal')")
        page.wait_for_function("document.querySelectorAll('#curation-do .curation-card').length>0")
        before = page.evaluate("getComputedStyle(document.querySelector('#curation-do .curation-card')).opacity")
        assert before == "0", before
        page.evaluate("document.querySelector('#curation').scrollIntoView({block:'start'})")
        page.wait_for_function("[...document.querySelectorAll('#curation-do .curation-card')].slice(0,2).every(c=>getComputedStyle(c).opacity==='1')", timeout=4000)
        page.evaluate("scrollTo(0,0)")
        page.wait_for_timeout(200)
        assert page.evaluate("getComputedStyle(document.querySelector('#curation-do .curation-card')).opacity") == "1"


def test_without_scripts_scene_and_cards_are_visible(server):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("DATEMATE_BROWSER_CHANNEL", "msedge"), headless=True)
        try:
            page = browser.new_page(viewport=PHONE, java_script_enabled=False)
            page.goto(server + "/", wait_until="networkidle")
            pins = page.locator(".route-scene .scene-pin")
            assert pins.count() == 3
            assert page.locator(".route-scene").is_visible()
            # 상황 카드는 스크립트가 그린다 — 테마 구역 제목과 안내가 숨지 않았는지 본다.
            for selector in ("#curation .curation-heading", "#curation .data-banner"):
                assert page.locator(selector).is_visible(), selector
                assert page.evaluate(f"getComputedStyle(document.querySelector('{selector}')).opacity") == "1"
            # 2026-12-28 iOS 느낌 개편: 휴대폰은 예시 목록 세 줄을 빼고 그림 위 '예시' 알약만 둔다(넓은 화면 오른쪽 카드에 목록이 있다).
            assert page.locator(".hero-preview-pill").is_visible() and "예시" in page.locator(".hero-preview-pill").inner_text()
            page.set_viewport_size({"width": 1280, "height": 900})
            assert page.locator(".hero-preview-list").is_visible()
        finally:
            browser.close()


def test_privacy_controls_live_in_a_footer_dialog(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        assert page.locator("main .privacy-controls").count() == 0 or not page.locator("main .privacy-controls").is_visible()
        assert not page.locator(".privacy-controls").is_visible()
        opener = page.locator("footer .footer-privacy")
        assert opener.inner_text().strip() == "내 데이터 관리"
        opener.click()
        dialog = page.locator("dialog.privacy-dialog")
        assert page.evaluate("document.querySelector('dialog.privacy-dialog').open")
        delete = dialog.get_by_role("button", name="이 브라우저의 저장 데이터 삭제", exact=True)
        assert delete.is_visible()
        box = page.evaluate("(()=>{const b=document.querySelector('footer .footer-privacy').getBoundingClientRect();return b.height})()")
        assert box >= 44
        page.keyboard.press("Escape")
        page.wait_for_function("!document.querySelector('dialog.privacy-dialog').open")
        assert page.evaluate("document.activeElement===document.querySelector('footer .footer-privacy')")
        # 닫기 단추로도 닫힌다.
        opener.click()
        dialog.get_by_role("button", name="닫기").click()
        page.wait_for_function("!document.querySelector('dialog.privacy-dialog').open")


def test_service_details_sits_right_above_the_footer(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        last = page.evaluate("[...document.querySelector('main').children].filter(e=>!e.hidden&&getComputedStyle(e).display!=='none').pop().className")
        assert "service-details" in last
