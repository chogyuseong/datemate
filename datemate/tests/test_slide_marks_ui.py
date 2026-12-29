"""고른 자리로 미끄러지는 유리 표시(2026-12-29, docs/superpowers/specs/2026-12-29-glass-slide-marks-design.md).

여기서 보는 것
1. 휴대폰(390px) 아래 메뉴: 고른 칸 뒤의 유리 알약(nav::after)이 전 칸에서 새 칸으로 미끄러진다(가는 동안 살짝 늘어남).
   스크롤로 '테마 추천'이 될 때도 같다. 메뉴가 동그라미로 줄면(dock-mini) 표시를 감추고, 펴면 다시 맞는다.
   390 → 1440 → 390 으로 바꿔도 맞고 가로 스크롤이 없다. 움직임 줄이기면 누른 다음 프레임에 이미 새 칸.
2. 컴퓨터 메뉴(.nav-indicator): 첫 배치는 전환 없이, 고른 칸이 바뀔 때만 미끄러진다.
3. 하나만 고르는 묶음(slide-mark.js): 이동하는 동안만 표시 하나, 바탕이 칠해진 칩은 전 칸·새 칸 자리에 고르지 않은 바탕(.slide-bed)을 깔고
   두 칸의 글자를 표시 위로 올린다. 끝나면 남는 요소·인라인 모양이 없다.
외부 API 는 부르지 않는다(화면 밖 요청은 끊는다).

시간: 느린 CI 에서도 흔들리지 않게, 이동 중의 모양은 고정 대기 대신 애니메이션을 멈추고 currentTime 을 정해 본다(window.__freeze).
끝난 상태는 정해진 대기 대신 '남은 표시가 없을 때까지' 기다린다.
"""

import time

import pytest

from test_living_home_ui import DESKTOP, PHONE, browser_page, open_home, server  # noqa: F401  (pytest fixture)

# 이동 중 모양을 정해진 시각으로 본다: 지금 도는 애니메이션(CSS 전환 포함)을 멈추고 currentTime 을 t 로. __thaw 는 멈춘 것만 다시 돌린다.
# 취소된 애니메이션은 다시 틀지 않는다(색이 남는다). __waitMark: 표시가 생길 때까지(인기 동네처럼 누른 뒤 조금 있다 고르는 칩이 있다). __holdNext: 다음 표시가 생기는 순간 멈춘다(실제 포인터 누름).
HELPERS = """(()=>{if(window.__freeze)return;const held=new Set();
  window.__freeze=t=>{for(const a of document.getAnimations()){if(a.playState==='running'||held.has(a)){held.add(a);a.pause();a.currentTime=t;}}};
  window.__thaw=()=>{for(const a of held){if(a.playState==='paused')a.play();}held.clear();};
  window.__waitMark=async(root=document)=>{const t0=performance.now();
    while(!root.querySelector('.slide-mark')&&performance.now()-t0<3000)await new Promise(r=>setTimeout(r,0));return !!root.querySelector('.slide-mark');};
  window.__holdNext=()=>{const o=new MutationObserver(()=>{if(document.querySelector('.slide-mark')){o.disconnect();window.__freeze(0);}});
    o.observe(document.body,{subtree:true,childList:true});};})()"""
LEFTOVER = "document.querySelectorAll('.slide-mark,.slide-bed,.is-slide-target').length"


def helpers(page):
    page.evaluate(HELPERS)


def settled(page, timeout=5000):
    """남은 이동 표시가 없을 때까지 기다린다(정해진 시간 대신)."""
    page.wait_for_function(f"{LEFTOVER}===0", timeout=timeout)


# 아래 메뉴의 유리 알약(nav::after)이 지금 있는 자리(화면 기준). 지나가는 중이면 그 순간의 자리.
MARK = """(()=>{const n=document.querySelector('body > header nav'),s=getComputedStyle(n,'::after'),r=n.getBoundingClientRect();
  const t=s.translate==='none'?[0,0]:s.translate.split(' ').map(parseFloat);
  return {left:r.left+n.clientLeft+t[0],top:r.top+n.clientTop+(t[1]||0),width:parseFloat(s.width),height:parseFloat(s.height),
          opacity:+s.opacity,scale:s.scale,shown:s.content!=='none'&&s.display!=='none'};})()"""
CELL = "sel=>{const r=document.querySelector(sel).getBoundingClientRect();return {left:r.left,top:r.top,width:r.width,height:r.height};}"


def mark(page):
    return page.evaluate(MARK)


def cell(page, selector):
    return page.evaluate(CELL, selector)


def lined_up(page, selector):
    m, c = mark(page), cell(page, selector)
    return m["shown"] and m["opacity"] > 0.99 and abs(m["left"] - c["left"]) < 2 and abs(m["width"] - c["width"]) < 2 and abs(m["top"] - c["top"]) < 2, (m, c)


def wait_lined_up(page, selector, timeout=5.0):
    """표시가 칸에 맞을 때까지(정해진 대기 대신) 기다린다."""
    deadline = time.monotonic() + timeout
    while True:
        ok, info = lined_up(page, selector)
        if ok or time.monotonic() > deadline:
            return ok, info
        page.wait_for_timeout(50)


def test_phone_menu_mark_glides_from_the_old_cell_to_the_new_one(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        helpers(page)
        ok, info = lined_up(page, "#nav-plan")
        assert ok, info
        # 표시는 메뉴 안의 요소가 아니다(메뉴 항목 수를 세는 테스트·화면 읽기 순서 그대로).
        assert page.locator("body > header nav > :not(a,button)").count() == 0
        # 칸 글자는 표시 위에 그려진다.
        assert page.evaluate("getComputedStyle(document.getElementById('nav-plan')).zIndex") == "1"
        start = cell(page, "#nav-plan")["left"]
        end = cell(page, "#nav-explore")["left"]
        middle = page.evaluate(f"""()=>{{document.getElementById('nav-explore').click();{MARK};window.__freeze(150);return {MARK};}}""")
        page.evaluate("window.__thaw()")
        assert start + 4 < middle["left"] < end - 4, (start, middle, end)
        # 가는 동안 살짝 늘어난다(scale).
        assert middle["scale"] not in ("none", "1"), middle
        ok, info = wait_lined_up(page, "#nav-explore")
        assert ok, info
        page.wait_for_function("['none','1'].includes(getComputedStyle(document.querySelector('body > header nav'),'::after').scale)")


@pytest.mark.parametrize("width", [320, 390, 430])
def test_phone_menu_mark_crosses_the_whole_bar_and_keeps_going_on_a_second_tap(server, width):
    with browser_page(server, {"width": width, "height": 844}) as (page, _):
        open_home(page, server)
        helpers(page)
        # 끝 칸 사이(코스 만들기 → 장소 둘러보기) 도중(120ms)에 '테마 추천'을 누르면, 떠 있는 자리에서 되돌아간다(처음 칸으로 튀지 않는다).
        trace = page.evaluate(f"""()=>{{document.getElementById('nav-explore').click();{MARK};window.__freeze(120);const a={MARK}.left;
          document.getElementById('nav-home').click();{MARK};window.__freeze(0);const b={MARK}.left;window.__freeze(200);const c={MARK}.left;
          return [a,b,c];}}""")
        page.evaluate("window.__thaw()")
        start, home = cell(page, "#nav-plan")["left"], cell(page, "#nav-home")
        a, b, c = trace
        assert start + 4 < a, trace  # 첫 이동이 이미 떠났다
        assert abs(b - a) < home["width"] * 0.25, trace  # 두 번째 누름은 떠 있는 자리에서 시작(순간 이동 없음)
        assert min(a, home["left"]) - 2 <= c <= max(a, home["left"]) + 2 and c > start + 2, trace  # 테마 추천 쪽으로 가는 중
        ok, info = wait_lined_up(page, "#nav-home")
        assert ok, info
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def test_phone_menu_mark_follows_scroll_to_the_theme_section(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.evaluate("window.scrollTo(0, document.getElementById('curation').getBoundingClientRect().top + scrollY - 100)")
        page.wait_for_function("document.getElementById('nav-home').classList.contains('active')")
        ok, info = wait_lined_up(page, "#nav-home")
        assert ok, info


def test_phone_menu_mark_hides_in_the_mini_dock_and_returns(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.evaluate("document.documentElement.classList.add('dock-mini')")
        page.wait_for_function("+getComputedStyle(document.querySelector('body > header nav'),'::after').opacity===0")
        page.evaluate("document.documentElement.classList.remove('dock-mini')")
        ok, info = wait_lined_up(page, "#nav-plan")
        assert ok, info


def test_phone_menu_mark_survives_rotation_to_desktop_and_back(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        page.set_viewport_size(DESKTOP)
        page.wait_for_function("['none','normal'].includes(getComputedStyle(document.querySelector('body > header nav'),'::after').content)")
        page.set_viewport_size(PHONE)
        ok, info = wait_lined_up(page, "#nav-plan")
        assert ok, info
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def test_phone_menu_mark_jumps_at_once_with_reduced_motion(server):
    with browser_page(server, PHONE, reduced=True) as (page, _):
        open_home(page, server)
        page.evaluate("""async()=>{document.getElementById('nav-explore').click();
          await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));}""")
        ok, info = lined_up(page, "#nav-explore")
        assert ok, info


def test_phone_menu_mark_is_glass_and_text_stays_readable(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        style = page.evaluate("""(()=>{const s=getComputedStyle(document.querySelector('body > header nav'),'::after');
          return [s.backgroundColor,s.backgroundImage,s.boxShadow,s.pointerEvents];})()""")
        color, image, shadow, pointer = style
        # 옅은 남색 유리(흰 유리 메뉴 위라 흰 알약은 묻힌다) + 위쪽 빛 + 밝은 테두리·그림자. 누름은 칸이 받는다.
        assert color not in ("rgba(0, 0, 0, 0)", "rgb(255, 255, 255)") and "gradient" in image and shadow != "none" and pointer == "none", style


def test_desktop_menu_mark_places_without_glide_then_glides_on_change(server):
    with browser_page(server, DESKTOP) as (page, _):
        open_home(page, server)
        helpers(page)
        # 첫 배치는 전환 없이 이미 고른 칸(예전에는 왼쪽 끝에서 미끄러져 왔다).
        first = page.evaluate("""(()=>{const m=document.querySelector('.nav-indicator').getBoundingClientRect(),
          a=document.getElementById('nav-plan').getBoundingClientRect();return Math.abs(m.left-a.left);})()""")
        assert first < 2, first
        start = cell(page, "#nav-plan")["left"]
        end = cell(page, "#nav-explore")["left"]
        middle = page.evaluate("""()=>{document.getElementById('nav-explore').click();const m=document.querySelector('.nav-indicator');
          getComputedStyle(m).translate;window.__freeze(150);return m.getBoundingClientRect().left;}""")
        page.evaluate("window.__thaw()")
        assert start + 4 < middle < end - 4, (start, middle, end)
        page.wait_for_function("""(()=>{const m=document.querySelector('.nav-indicator').getBoundingClientRect(),
          a=document.getElementById('nav-explore').getBoundingClientRect();return Math.abs(m.left-a.left)<2&&Math.abs(m.width-a.width)<2;})()""")


# ── 2. 공통 이동 표시(slide-mark.js) ──────────────────────────────────────────────
# 묶음 선택자 → 고를 수 있는 칸. 하나만 고르는 첫 화면 묶음.
ONE_CHOICE = {
    "transport": "#conditions .transport-group .quick-chips",
    "budget": "#conditions .budget-group .quick-chips",
    "setting": "#conditions .detail-setting .quick-chips",
    "area": "#conditions .area-group .quick-chips",
    "weather": ".weather-chips",
    "theme-tabs": "#curation .curation-tabs",
}
ITEMS = "[...group.querySelectorAll('[aria-pressed],[aria-selected]')].filter(e=>e.getClientRects().length&&!e.disabled)"
CHOICES = f"""g=>{{const group=document.querySelector(g);if(!group)return null;const items={ITEMS};
  const on=e=>(e.getAttribute('aria-pressed')??e.getAttribute('aria-selected'))==='true';
  return {{count:items.length,on:items.findIndex(on)}};}}"""
# 칸 i 를 누르고, 표시가 생기면 t ms 에 멈춰 그 순간을 적는다(from: 전에 고른 칸).
PICK = f"""async([g,i,t,from])=>{{const group=document.querySelector(g);const items={ITEMS};
  items[i].click();const made=await window.__waitMark(group);if(made)window.__freeze(t);
  const marks=document.querySelectorAll('.slide-mark'),m=marks[0],box=e=>{{const r=e.getBoundingClientRect();return {{x:r.left,y:r.top,w:r.width,h:r.height}};}};
  const f=from==null?null:items[from],s=f&&getComputedStyle(f);
  const out={{marks:marks.length,inGroup:group.querySelectorAll(':scope > .slide-mark').length,targets:document.querySelectorAll('.is-slide-target').length,
          hidden:[...marks].every(m=>m.getAttribute('aria-hidden')==='true'),box:m?box(m):null,markZ:m?+getComputedStyle(m).zIndex:null,
          beds:[...group.querySelectorAll(':scope > .slide-bed')].map(b=>({{...box(b),bg:getComputedStyle(b).backgroundColor,z:+getComputedStyle(b).zIndex,hidden:b.getAttribute('aria-hidden')}})),
          fromZ:s?+s.zIndex:null,fromColor:s?s.color:null,fromBg:s?s.backgroundColor:null}};
  window.__thaw();return out;}}"""
ITEM = f"""([g,i])=>{{const group=document.querySelector(g);const e={ITEMS}[i];
  const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {{x:r.left,y:r.top,w:r.width,h:r.height,bg:s.backgroundColor,color:s.color,style:e.getAttribute('style')||''}};}}"""
CLEAR = "rgba(0, 0, 0, 0)"


def prepare(page, key):
    helpers(page)
    selector = ONE_CHOICE[key]
    if key == "budget":
        # 예산 무관이면 칩이 꺼져 있다 — 먼저 한 칸을 고른다.
        page.evaluate("""(()=>{const free=document.querySelector('#conditions [name=budget_unlimited]');if(free&&free.checked)free.click();})()""")
    page.locator(selector).first.scroll_into_view_if_needed()
    state = page.evaluate(CHOICES, selector)
    assert state and state["count"] >= 2, (key, state)
    if state["on"] < 0:
        page.evaluate(f"([g,i])=>{{const group=document.querySelector(g);{ITEMS}[i].click();}}", [selector, 0])
        page.wait_for_function(f"g=>({CHOICES})(g).on>=0", arg=selector)
        settled(page)
        state = page.evaluate(CHOICES, selector)
    return selector, state


def other(state):
    return 1 if state["on"] == 0 else 0


def near(a, b, tolerance=2):
    return abs(a["x"] - b["x"]) < tolerance and abs(a["y"] - b["y"]) < tolerance and abs(a["w"] - b["w"]) < tolerance and abs(a["h"] - b["h"]) < tolerance


@pytest.mark.parametrize("key", list(ONE_CHOICE))
def test_one_choice_groups_glide_and_leave_nothing_behind(server, key):
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, state = prepare(page, key)
        before = page.evaluate(ITEM, [selector, state["on"]])
        to = other(state)
        target_before = page.evaluate(ITEM, [selector, to])
        start = page.evaluate(PICK, [selector, to, 0, state["on"]])
        assert start["marks"] == 1 and start["inGroup"] == 1 and start["targets"] == 1 and start["hidden"], (key, start)
        # 출발 순간: 전 칸 글자는 표시 위 층에서 고른 색 그대로(덮여 사라지지 않는다).
        assert start["fromZ"] > start["markZ"] and start["fromColor"] == before["color"], (key, before, start)
        if target_before["bg"] != CLEAR:
            # 바탕이 칠해진 칩: 새 칸 자리에는 고르지 않은 바탕이 남고(흰 바탕으로 튀지 않는다), 전 칸 자리에도 깔린다. 둘 다 표시 아래.
            beds = start["beds"]
            assert len(beds) == 2 and all(b["z"] < start["markZ"] and b["hidden"] == "true" for b in beds), (key, start)
            assert any(near(b, target_before) and b["bg"] == target_before["bg"] for b in beds), (key, target_before, beds)
            assert any(near(b, before) and b["bg"] == target_before["bg"] for b in beds), (key, before, beds)
            assert start["fromBg"] == CLEAR, (key, start)
        else:
            assert start["beds"] == [], (key, start)
        settled(page)
        after = page.evaluate(ITEM, [selector, to])
        old = page.evaluate(ITEM, [selector, state["on"]])
        # 고른 칸의 바탕은 지금 값 그대로(전에 고른 칸의 고른 바탕과 같다), 두 칸에 남은 인라인 모양 없음.
        assert after["bg"] == before["bg"] and after["color"] == before["color"], (key, before, after)
        assert after["style"] == target_before["style"] and old["style"] == before["style"], (key, before, old, target_before, after)
        assert old["bg"] == target_before["bg"] and old["color"] == target_before["color"], (key, target_before, old)


def test_ink_turns_when_the_mark_half_covers_and_half_leaves(server):
    """진한 남색 칩: 새 칸 글자는 표시가 반쯤 덮은 뒤에 흰색, 전 칸 글자는 반쯤 벗어날 때까지 흰색."""
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, state = prepare(page, "budget")
        to = other(state)
        pressed, plain = page.evaluate(ITEM, [selector, state["on"]])["color"], page.evaluate(ITEM, [selector, to])["color"]
        assert pressed != plain
        frames = page.evaluate(f"""async([g,i,from])=>{{const group=document.querySelector(g);const items={ITEMS};items[i].click();
          await window.__waitMark(group);const m=group.querySelector(':scope > .slide-mark'),out=[];
          const cover=(e)=>{{const a=m.getBoundingClientRect(),b=e.getBoundingClientRect();
            return Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top))/(b.width*b.height);}};
          for(let t=0;t<=440;t+=20){{window.__freeze(t);out.push({{t,to:[cover(items[i]),getComputedStyle(items[i]).color],from:[cover(items[from]),getComputedStyle(items[from]).color]}});}}
          window.__thaw();return out;}}""", [selector, to, state["on"]])
        for f in frames:
            for side in ("to", "from"):
                c, color = f[side]
                # 덮인 정도가 확실할 때(0.3 아래·0.7 위)는 그 바탕에 맞는 색이다(바꾸는 순간 근처만 중간색).
                if c > 0.7:
                    assert color == pressed, (side, f, frames)
                elif c < 0.3:
                    assert color == plain, (side, f, frames)
        settled(page)


def test_second_tap_mid_glide_continues_from_where_the_mark_floats(server):
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, state = prepare(page, "setting")
        first, final = (state["on"] + 1) % 3, (state["on"] + 2) % 3
        # 120ms 에 멈춘 채로 다른 칸을 누르면, 새 표시는 떠 있던 자리에서 출발한다.
        result = page.evaluate(f"""async([g,a,b])=>{{const group=document.querySelector(g);const items={ITEMS};items[a].click();await window.__waitMark(group);
          window.__freeze(120);const r=group.querySelector(':scope > .slide-mark').getBoundingClientRect();items[b].click();
          while(items[b].getAttribute('aria-pressed')!=='true')await new Promise(r=>setTimeout(r,0));
          window.__freeze(0);const marks=group.querySelectorAll(':scope > .slide-mark');const n=marks[0].getBoundingClientRect();
          const out={{marks:marks.length,targets:document.querySelectorAll('.is-slide-target').length,dx:Math.abs(n.left-r.left),dy:Math.abs(n.top-r.top)}};
          window.__thaw();return out;}}""", [selector, first, final])
        assert result["marks"] == 1 and result["targets"] == 1 and result["dx"] < 3 and result["dy"] < 3, result
        settled(page)
        assert page.evaluate(CHOICES, selector)["on"] == final
        # 앞 이동에서 바꾼 인라인 모양도 남지 않는다.
        assert page.evaluate(f"g=>{{const group=document.querySelector(g);return {ITEMS}.every(e=>!e.getAttribute('style'))}}", selector)


def test_no_glide_without_a_previous_choice_or_on_the_same_choice(server):
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, state = prepare(page, "transport")
        same = page.evaluate(f"""async([g,i])=>{{const group=document.querySelector(g);{ITEMS}[i].click();
          await new Promise(r=>setTimeout(r,60));return document.querySelectorAll('.slide-mark').length;}}""", [selector, state["on"]])
        assert same == 0
        # 여러 개 고르는 '선호 활동' 칩에는 생기지 않는다.
        activity = page.evaluate("""async()=>{const c=[...document.querySelectorAll('#conditions .activity-group .quick-chips button')].filter(e=>e.getClientRects().length);
          c[0].click();await new Promise(r=>setTimeout(r,60));c[1].click();await new Promise(r=>setTimeout(r,60));return document.querySelectorAll('.slide-mark').length;}""")
        assert activity == 0
        # 숨긴 묶음에서 고른 것이 바뀌어도 이동하지 않는다.
        hidden = page.evaluate("""async(g)=>{const group=document.querySelector(g);group.hidden=true;
          const items=[...group.querySelectorAll('[aria-pressed]')];const off=items.find(e=>e.getAttribute('aria-pressed')!=='true');
          off.click();await new Promise(r=>setTimeout(r,60));const n=document.querySelectorAll('.slide-mark').length;group.hidden=false;return n;}""", selector)
        assert hidden == 0


def test_glide_crosses_wrapped_rows_diagonally(server):
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, _ = prepare(page, "area")
        rows = page.evaluate("""g=>[...document.querySelector(g).querySelectorAll('button')].map(e=>Math.round(e.getBoundingClientRect().top))""", selector)
        first_row = [i for i, y in enumerate(rows) if y == rows[0]]
        second = next(i for i, y in enumerate(rows) if y > rows[0])
        start = first_row[-1] if page.evaluate(ITEM, [selector, first_row[-1]])["x"] > page.evaluate(ITEM, [selector, second])["x"] else first_row[0]
        page.evaluate("([g,i])=>document.querySelector(g).querySelectorAll('button')[i].click()", [selector, start])
        page.wait_for_function("([g,i])=>document.querySelector(g).querySelectorAll('button')[i].getAttribute('aria-pressed')==='true'", arg=[selector, start])
        settled(page)
        a, b = page.evaluate(ITEM, [selector, start]), page.evaluate(ITEM, [selector, second])
        # 정해진 시각마다 멈춰 표시의 가운데를 적는다.
        frames = page.evaluate("""async([g,i])=>{const group=document.querySelector(g),out=[];group.querySelectorAll('button')[i].click();
          await window.__waitMark(group);const m=group.querySelector(':scope > .slide-mark');
          for(let t=0;t<=420;t+=30){window.__freeze(t);const r=m.getBoundingClientRect();out.push([r.left+r.width/2,r.top+r.height/2]);}
          window.__thaw();return out;}""", [selector, second])
        ax, ay, bx, by = a["x"] + a["w"] / 2, a["y"] + a["h"] / 2, b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
        lo, hi = sorted([ax, bx])
        # 줄을 넘는 이동은 대각선: 가로·세로가 함께 바뀌는 중간 프레임이 있다. 처음은 전 칸, 끝은 새 칸.
        assert any(lo + 2 < x < hi - 2 and ay + 2 < y < by - 2 for x, y in frames), (a, b, frames)
        assert abs(frames[0][0] - ax) < 3 and abs(frames[0][1] - ay) < 3 and abs(frames[-1][0] - bx) < 3 and abs(frames[-1][1] - by) < 3, (a, b, frames)
        settled(page)


def test_no_glide_with_reduced_motion(server):
    with browser_page(server, PHONE, steps="all", reduced=True) as (page, _):
        open_home(page, server)
        selector, state = prepare(page, "transport")
        n = page.evaluate(f"""async([g,i])=>{{const group=document.querySelector(g);{ITEMS}[i].click();
          await new Promise(r=>setTimeout(r,60));return {LEFTOVER};}}""", [selector, other(state)])
        assert n == 0


@pytest.mark.parametrize("key", ["transport", "budget"])
def test_real_pointer_tap_uses_the_measure_taken_before_the_tap(server, key):
    """손가락·마우스로 누르면 누르기 직전(pointerdown)에 잰 자리로 그린다(누른 뒤에는 읽지 않는다). 결과는 같은 이동이어야 한다."""
    with browser_page(server, PHONE, steps="all") as (page, _):
        open_home(page, server)
        selector, state = prepare(page, key)
        to = other(state)
        a, b = page.evaluate(ITEM, [selector, state["on"]]), page.evaluate(ITEM, [selector, to])
        page.evaluate("window.__holdNext()")
        page.locator(selector).locator('[aria-pressed]').nth(to).click()
        page.wait_for_function("!!document.querySelector('.slide-mark')")
        frames = page.evaluate("""g=>{const group=document.querySelector(g),m=group.querySelector(':scope > .slide-mark'),out=[];
          for(let t=0;t<=420;t+=30){window.__freeze(t);const r=m.getBoundingClientRect();out.push([r.left+r.width/2,r.top+r.height/2]);}
          const beds=group.querySelectorAll(':scope > .slide-bed').length;window.__thaw();return {out,beds};}""", selector)
        ax, bx = a["x"] + a["w"] / 2, b["x"] + b["w"] / 2
        lo, hi = sorted([ax, bx])
        pts = frames["out"]
        # 전 자리에서 출발해 중간을 지나 새 자리에 닿는다.
        assert abs(pts[0][0] - ax) < 3 and any(lo + 2 < x < hi - 2 for x, _ in pts) and abs(pts[-1][0] - bx) < 3, (a, b, pts)
        assert frames["beds"] == (2 if b["bg"] != CLEAR else 0), (b, frames)
        settled(page)
        after = page.evaluate(ITEM, [selector, to])
        assert after["bg"] == a["bg"], (a, after)


def test_theme_tabs_glide_with_arrow_keys_and_keep_the_focus_ring_on_top(server):
    with browser_page(server, PHONE) as (page, _):
        open_home(page, server)
        helpers(page)
        tab = page.locator('#curation [role=tab][aria-selected=true]')
        tab.scroll_into_view_if_needed()
        tab.focus()
        page.evaluate("window.__holdNext()")
        page.keyboard.press('ArrowRight')
        page.wait_for_function("!!document.querySelector('#curation .slide-mark')")
        state = page.evaluate("""()=>{const t=document.querySelector('#curation .is-slide-target'),m=document.querySelector('#curation .slide-mark');
          const out={mark:!!m,focused:t===document.activeElement,z:t&&+getComputedStyle(t).zIndex,markZ:m&&+getComputedStyle(m).zIndex,outline:t&&getComputedStyle(t).outlineStyle};
          window.__thaw();return out;}""")
        assert state["mark"] and state["focused"] and state["z"] > state["markZ"] and state["outline"] != "none", state
        settled(page)


# ── 3. 결과·지도·창 ─────────────────────────────────────────────────────────────
from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: E402,F401  (pytest fixture)

# 누른 뒤 0.65초 동안 화면마다 표시(묶음 안 .slide-mark)의 가운데 x 와 묶음이 새로 그려졌는지 적는다.
# (다시 그리기를 넘어 이어 가는 것은 실제 시간에 걸린 일이라 멈추지 않고 본다. 검사는 순서·방향만 보고 시각에 기대지 않는다.)
TRACE = """async([g,i])=>{const first=document.querySelector(g);const tab=first.querySelectorAll(':scope>button')[i];
  const start=performance.now(),out=[];tab.click();
  while(performance.now()-start<650){await new Promise(r=>requestAnimationFrame(r));
    const group=document.querySelector(g),m=group&&group.querySelector(':scope>.slide-mark');
    const r=m&&m.getBoundingClientRect();
    out.push({t:Math.round(performance.now()-start),fresh:group!==first,x:r?r.left+r.width/2:null,
              marks:document.querySelectorAll('.slide-mark').length,targets:document.querySelectorAll('.is-slide-target').length});}
  return out;}"""


def tab_center(page, selector, index):
    return page.evaluate("([g,i])=>{const r=document.querySelector(g).querySelectorAll(':scope>button')[i].getBoundingClientRect();return r.left+r.width/2;}", [selector, index])


def assert_glides_through_redraw(trace, start, end):
    moving = [s for s in trace if s["x"] is not None]
    assert moving, trace
    # 다시 그린 뒤에도 표시가 이어진다(다시 그리기가 이동 시간 안에 끝났을 때).
    if any(s["fresh"] and s["t"] < 300 for s in trace):
        assert any(s["fresh"] and s["x"] is not None for s in trace), trace
    # 처음부터 다시 시작하지 않는다: 가운데가 시작 쪽으로 크게 되돌아가지 않는다(스프링의 작은 넘침은 허용).
    sign = 1 if end > start else -1
    progress = [(s["x"] - start) * sign for s in moving]
    assert all(b >= a - 12 for a, b in zip(progress, progress[1:])), trace
    assert progress[0] < abs(end - start), trace


def test_course_tab_ring_glides_through_the_redraw(audit_page):
    page, _, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    selector = "#results .plan-option-tabs"
    if page.evaluate("plans.length") < 2:
        return
    start, end = tab_center(page, selector, 0), tab_center(page, selector, 1)
    trace = page.evaluate(TRACE, [selector, 1])
    assert_glides_through_redraw(trace, start, end)
    wait_for_selected_detail(page)
    settled(page)
    # 남은 인라인 모양 없음(고리 변수 포함), 고른 탭의 고리는 원래대로.
    assert page.evaluate("[...document.querySelectorAll('#results .plan-option-tabs > button')].every(b=>!b.style.getPropertyValue('--tab-ring'))")
    assert page.evaluate("getComputedStyle(document.querySelector('#results .plan-option-tabs > button[aria-pressed=true]')).borderTopColor") != "rgba(0, 0, 0, 0)"
    assert not errors


def test_map_tab_glides_although_the_card_is_redrawn(audit_page):
    page, _, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    selector = ".plan-map-card .map-option-tabs"
    if page.evaluate("plans.length") < 2:
        return
    page.locator(selector).scroll_into_view_if_needed()
    start, end = tab_center(page, selector, 0), tab_center(page, selector, 1)
    trace = page.evaluate(TRACE, [selector, 1])
    assert_glides_through_redraw(trace, start, end)
    settled(page)
    assert not errors


def glides_once(page, selector, index):
    """묶음의 index 칸을 누르면 표시가 생기고, 끝나면 남지 않는다."""
    helpers(page)
    made = page.evaluate("""async([g,i])=>{const group=document.querySelector(g);group.querySelectorAll('button')[i].click();
      return window.__waitMark(group);}""", [selector, index])
    assert made
    settled(page)


def test_delay_pills_glide(audit_page):
    page, _, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    selector = ".delay-sim-pills"
    page.locator(selector).scroll_into_view_if_needed()
    glides_once(page, selector, 1)
    assert not errors


def test_condition_editor_area_spots_glide(audit_page):
    page, _, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    page.locator('#results-meta [data-condition=area]').click()
    selector = ".condition-area-spots"
    page.wait_for_selector(selector)
    page.evaluate("g=>document.querySelector(g).querySelectorAll('button')[0].click()", selector)
    page.wait_for_function("g=>document.querySelector(g).querySelectorAll('button')[0].getAttribute('aria-pressed')==='true'", arg=selector)
    settled(page)
    glides_once(page, selector, 1)
    assert not errors


def test_leisure_sport_filter_glides(audit_page, monkeypatch):
    """레저 종목 필터: 레저 후보를 넣어(test_leisure_sports_ui 와 같은 방식) 패널을 열고 종목을 바꾸면 미끄러진다."""
    from test_leisure_sports_ui import leisure_rows
    page, _, errors = audit_page
    page.set_viewport_size(PHONE)
    generate(page)
    leisure_rows(page, monkeypatch)
    panel = page.locator('.leisure-results').first
    panel.locator('summary').click()
    selector = '.leisure-filter'
    page.locator(selector).first.wait_for()
    page.locator(selector).first.scroll_into_view_if_needed()
    helpers(page)
    result = page.evaluate("""async(g)=>{const group=document.querySelector(g),chips=group.querySelectorAll('button');
      const on=[...chips].findIndex(c=>c.getAttribute('aria-pressed')==='true');chips[on===0?1:0].click();
      const made=await window.__waitMark(group);if(made)window.__freeze(150);
      const out={made,inGroup:group.querySelectorAll(':scope > .slide-mark').length,targets:group.querySelectorAll('.is-slide-target').length};window.__thaw();return out;}""", selector)
    assert result == {"made": True, "inGroup": 1, "targets": 1}, result
    settled(page)
    assert page.evaluate("g=>[...document.querySelector(g).querySelectorAll('button')].every(b=>!b.getAttribute('style'))", selector)
    assert not errors


# ── 4. 의견·공유 화면 ───────────────────────────────────────────────────────────
from test_shared_ios_ui import open_shared, shared_plan  # noqa: E402

COUNT = "document.querySelectorAll('.slide-mark').length"
LABELS = "document.querySelectorAll('{row} .feedback-chip-row label')"
MOOD, KIND = '.feedback-mood', '.feedback-chips:not(.feedback-mood)'


def pressed_look(page, row, index):
    """칩 자신의 색 전환(.2s)이 끝난 뒤의 고른 바탕."""
    page.wait_for_function(f"{LABELS.format(row=row)}[{index}].getAnimations().length===0")
    return page.evaluate(f"getComputedStyle({LABELS.format(row=row)}[{index}]).backgroundColor")


def radio_glide(page, row, index):
    """의견 라디오 index 를 눌러, 출발 순간(0ms)의 표시·새 칸 모양을 적는다."""
    return page.evaluate(f"""async()=>{{const ls={LABELS.format(row=row)},group=ls[0].parentElement;ls[{index}].click();
      const made=await window.__waitMark(group);if(made)window.__freeze(0);const m=group.querySelector(':scope > .slide-mark');
      const out={{made,marks:group.querySelectorAll(':scope > .slide-mark').length,markBg:m&&getComputedStyle(m).backgroundColor}};window.__thaw();return out;}}""")


def test_feedback_radios_glide_with_mouse_and_arrow_keys(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size(PHONE)
    page.goto(base + '/feedback', wait_until='networkidle')
    helpers(page)
    page.locator(f'{MOOD} .feedback-chip-row label').nth(0).click()
    # 처음 고름은 이동 없음.
    page.wait_for_timeout(100)
    assert page.evaluate(COUNT) == 0
    settled(page)
    pressed_bg = pressed_look(page, MOOD, 0)
    moved = radio_glide(page, MOOD, 2)
    # 표시는 고른 모양으로 그린다(칩의 색 전환이 막 시작된 값 — 고르지 않은 모양 — 을 읽지 않는다).
    assert moved["made"] and moved["marks"] == 1 and moved["markBg"] == pressed_bg, (moved, pressed_bg)
    settled(page)
    # 화살표 글쇠로 고를 때도 이동하고, 포커스 테두리는 표시 위에 그려진다(도착 칸이 표시보다 위층).
    page.locator(f'{MOOD} input:checked').focus()
    page.evaluate("window.__holdNext()")
    page.keyboard.press('ArrowLeft')
    page.wait_for_function(f"!!document.querySelector('{MOOD} .slide-mark')")
    state = page.evaluate(f"""()=>{{const t=document.querySelector('.is-slide-target');
      const out={{marks:document.querySelectorAll('{MOOD} .slide-mark').length,z:t&&getComputedStyle(t).zIndex,outline:t&&getComputedStyle(t).outlineStyle}};window.__thaw();return out;}}""")
    assert state["marks"] == 1 and state["z"] == "2" and state["outline"] != "none", state
    settled(page)
    # 문의 유형(진한 남색 칩)도 같다.
    page.locator(f'{KIND} .feedback-chip-row label').nth(0).click()
    settled(page)
    kind_bg = pressed_look(page, KIND, 0)
    moved = radio_glide(page, KIND, 1)
    assert moved["made"] and moved["markBg"] == kind_bg, (moved, kind_bg)
    settled(page)
    assert not errors


def test_feedback_radios_start_fresh_after_the_form_is_sent(audit_page):
    """보낸 뒤 form.reset() 으로 고른 것이 풀리면, 다음 고름은 (풀린 칸에서 미끄러지지 않고) 이동 없이 고른다."""
    page, base, errors = audit_page
    page.set_viewport_size(PHONE)
    page.goto(base + '/feedback', wait_until='networkidle')
    helpers(page)
    page.locator(f'{KIND} .feedback-chip-row label').nth(0).click()
    settled(page)
    page.evaluate("document.querySelector('.feedback-form').reset()")
    page.wait_for_function("!document.querySelector('.feedback-form input[type=radio]:checked')")
    page.wait_for_timeout(50)  # reset 뒤 다시 적기(setTimeout 0)
    page.locator(f'{KIND} .feedback-chip-row label').nth(2).click()
    page.wait_for_timeout(100)
    assert page.evaluate(COUNT) == 0
    # 그 뒤로는 다시 이동한다(새로 고른 칸에서 출발).
    moved = radio_glide(page, KIND, 1)
    assert moved["made"], moved
    settled(page)
    assert not errors


def test_shared_vote_buttons_glide_but_not_when_cleared(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size(PHONE)
    shared_plan(page)
    open_shared(page, base)
    helpers(page)
    group = page.locator('.shared-vote').first
    group.locator('button').nth(0).click()
    page.wait_for_timeout(100)
    assert page.evaluate(COUNT) == 0
    settled(page)
    moved = page.evaluate("""async()=>{const g=document.querySelector('.shared-vote');g.querySelectorAll('button')[3].click();
      return window.__waitMark(g);}""")
    assert moved
    settled(page)
    # 고른 것을 다시 눌러 끄면(아무것도 안 고름) 이동 없음.
    cleared = page.evaluate("""async()=>{const g=document.querySelector('.shared-vote');g.querySelectorAll('button')[3].click();
      await new Promise(r=>setTimeout(r,60));return [document.querySelectorAll('.slide-mark').length,g.querySelectorAll('[aria-pressed=true]').length];}""")
    assert cleared == [0, 0]
    assert not errors
