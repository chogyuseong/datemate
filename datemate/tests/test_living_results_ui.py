"""결과가 먼저 보이는 화면과 기다리는 장면(2026-12-25 화면 개편 Task 3, docs/superpowers/plans/2026-12-25-living-ui.md).

- 휴대폰(390×844) 데모 코스: 코스 탭이 0.8화면 안, 첫 장소 카드가 2.0화면 안에서 시작하고 결과 구역의 보이는 단추·링크·접힘 제목이 70개 이하.
- 조건을 넓혔거나 달라진 코스는 그 사실 한 줄이 탭 바로 아래에 늘 보이고, 세부를 펼치면 전과 같은 내용이 다 있다.
- 장소 카드에 늘 보이는 단추는 네이버 지도 보기(실제 장소)·다른 장소로 바꾸기·장소 정보뿐. 나머지는 '더보기'(펼침 기억 datemate:stop-more).
- 장소 카드 등장 효과는 새 코스를 처음 보일 때와 코스를 바꿀 때만. 탭을 빠르게 눌러도 마지막 코스가 남고 투명한 카드가 없다.
- 기다리는 동안 '핀 → 길 → 다음 핀' 장면이 서버 단계에 따라 1→2→3 으로 나아가고, 실패·취소하면 사라진다.
다른 화면 테스트는 conftest.py PLAN_FOLDS_OPEN 이 '더보기'를 미리 펼친다. 기본 접힘은 여기서 sessionStorage 표시로 끄고 본다."""
import json

import pytest

from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (pytest fixture)

VISIBLE = """()=>[...document.querySelectorAll('.results-area :is(button,a,summary)')].filter(e=>e.checkVisibility())"""


def default_folds(page, base, plan_more_open=True):
    """conftest 의 '미리 펼침'을 끄고 첫 방문처럼 연다. 일정 아래 '더 할 수 있는 것'은 한 번 펼쳐 기억한 사람으로 둔다(가장 많은 단추가 보이는 경우)."""
    page.evaluate("sessionStorage.setItem('datemate-test-folds','default');localStorage.removeItem('datemate:stop-more');"
                  "localStorage.removeItem('datemate:plan-extras-more');"
                  + ("localStorage.setItem('datemate:plan-more','open')" if plan_more_open else "localStorage.removeItem('datemate:plan-more')"))
    page.goto(base, wait_until='networkidle')
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')")


def test_phone_reaches_the_courses_and_first_stop_quickly(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    # 첫 방문(접힘 기억 없음)의 화면으로 잰다. 일정 아래 '더 할 수 있는 것'을 펼쳐 기억한 사람은 그 안의 단추가 더 보인다.
    default_folds(page, base, plan_more_open=False)
    generate(page)
    wait_for_selected_detail(page)
    at = page.evaluate("""()=>{const y=s=>(document.querySelector(s).getBoundingClientRect().top+scrollY)/innerHeight;
      return {tabs:y('#results .plan-option-tabs'),stop:y('#plan-detail .detail .stop')}}""")
    assert at['tabs'] <= 0.8, at
    assert at['stop'] <= 2.0, at
    count = page.evaluate(f'({VISIBLE})().length')
    assert count <= 70, count
    # 장소 카드 하나에 보이는 조작은 넷 이하(방문 팁 접힘 · 다른 장소로 바꾸기 · 장소 정보 · 더보기, 실제 장소는 네이버 지도 보기 하나 더).
    per_stop = page.evaluate(f"[...document.querySelectorAll('#plan-detail .stop')].map(s=>({VISIBLE})().filter(e=>s.contains(e)).length)")
    assert per_stop and max(per_stop) <= 4, per_stop
    # 순서: 코스 탭 → (달라진 조건) → 핵심 수치 → 짧은 코스 카드 → 일정.
    order = page.evaluate("""()=>['.plan-option-tabs','.results-kpis','.plan-card','#plan-detail'].map(s=>document.querySelector('#results>'+s))
      .every((el,i,all)=>!i||(all[i-1].compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING))""")
    assert order
    # 세 코스는 가로로 넘겨 보되 화면 밖으로 넘치지 않고, 고른 코스가 보인다.
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.locator('#results .plan-option-tabs > button').nth(2).click()
    wait_for_selected_detail(page)
    page.wait_for_timeout(400)
    box = page.evaluate("""()=>{const strip=document.querySelector('#results .plan-option-tabs').getBoundingClientRect(),
      tab=document.querySelector('#results .plan-option-tabs > button[aria-pressed=true]').getBoundingClientRect();
      return {left:tab.left>=strip.left-1,right:tab.right<=strip.right+1}}""")
    assert box == {'left': True, 'right': True}, box
    assert errors == []


ADJUSTMENTS = {'messages': ['구간 이동 시간을 30분에서 45분으로 넓혔어요.', '예산을 10% 넓혔어요.', '실내 조건을 함께 봤어요.', '종료 시간을 30분 늘렸어요.'],
               'attempts': [{'step': 1}, {'step': 2}],
               'differences': [{'label': '구간 이동', 'message': '최대 45분 구간이 있어요'}]}


def test_widened_conditions_stay_visible_right_under_the_tabs(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    default_folds(page, base)
    generate(page)
    wait_for_selected_detail(page)
    texts = page.evaluate("""a=>{plans[0].search_adjustments=a;selected=plans[0];
      const box=conditionDifferences(plans[0]);return [...box.querySelectorAll('strong,p')].map(e=>e.textContent.trim()).filter(Boolean)}""", ADJUSTMENTS)
    page.evaluate('renderResults();renderDetail()')
    notice = page.locator('#results > .condition-differences')
    assert notice.count() == 1
    # 탭 바로 다음 칸이다.
    assert page.evaluate("document.querySelector('#results > .plan-option-tabs').nextElementSibling.matches('.condition-differences')")
    # 아무것도 펼치지 않아도 '조건을 조정해 찾았다'는 사실과 요약 한 줄이 보인다.
    assert notice.locator('strong').first.is_visible() and '조건을 조정해 찾았어요' in notice.locator('strong').first.inner_text()
    assert notice.locator('.condition-summary').is_visible()
    fold = notice.locator('details.condition-more')
    assert fold.count() == 1 and not fold.evaluate('el=>el.open')
    fold.locator(':scope > summary').click()
    shown = notice.inner_text()
    for text in texts:
        assert text in shown, text
    for message in ADJUSTMENTS['messages']:
        assert message in shown, message
    # 닫힌 접힘 안에 경고(.warning)를 넣지 않는다(test_results_flow_ui 와 같은 규칙).
    assert page.evaluate("document.querySelectorAll('main details:not([open]) .warning').length") == 0
    assert errors == []


def stop_row(page, i=0):
    return page.evaluate("""i=>{const stop=document.querySelectorAll('#plan-detail .stop')[i],card=stop.querySelector('.timeline-card');
      const shown=[...card.querySelectorAll('button,a')].filter(e=>e.checkVisibility()&&!e.closest('.stop-tips,.place-photos,.naver-attribution,.review-facts'));
      return shown.map(e=>e.textContent.trim())}""", i)


def test_stop_cards_keep_three_main_actions_and_fold_the_rest(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    default_folds(page, base)
    generate(page)
    wait_for_selected_detail(page)
    assert stop_row(page) == ['↻ 다른 장소로 바꾸기', '장소 정보 · 질문']
    more = page.locator('#plan-detail .stop').first.locator('details.stop-more')
    assert more.count() == 1 and not more.evaluate('el=>el.open')
    for selector in ('.stay-stepper', '.order-buttons', '.stop-map-focus'):
        assert more.locator(selector).count() == 1, selector
    assert more.locator('button', has_text='○ 장소 고정').count() == 1
    # 실제 장소 코스 모양: 네이버 지도 보기가 첫 줄에, 카카오맵 길찾기는 '더보기' 안에.
    page.evaluate("selected.conditions.mode='real';renderDetail()")
    row = stop_row(page)
    assert row[0] == '네이버 지도 보기 ↗' and row[1:] == ['↻ 다른 장소로 바꾸기', '장소 정보 · 질문'], row
    assert page.locator('#plan-detail .stop').first.locator('details.stop-more .stop-kakao-link').count() == 1
    page.evaluate("selected.conditions.mode='demo';renderDetail()")
    # 더보기 안의 조작은 전처럼 동작한다: 고정, 체류 시간.
    more = page.locator('#plan-detail .stop').first.locator('details.stop-more')
    more.locator(':scope > summary').click()
    # 저장은 접힘의 toggle 이벤트에서 하고, 이 이벤트는 누른 뒤 조금 늦게 온다(느린 CI 에서 바로 읽으면 아직 비어 있다).
    page.wait_for_function("localStorage.getItem('datemate:stop-more')==='open'")
    value = more.locator('.stay-value').inner_text()
    more.locator('.stay-plus').click()
    page.wait_for_function("v=>document.querySelector('#plan-detail .stop .stay-value').textContent!==v", arg=value)
    more = page.locator('#plan-detail .stop').first.locator('details.stop-more')
    more.get_by_role('button', name='○ 장소 고정', exact=True).click()
    page.wait_for_function("locks.has(0)&&document.querySelector('#plan-detail .stop details.stop-more')")
    # 한 번 펼치면 다음 그리기에서는 모두 펼친 채로 시작한다.
    assert page.evaluate("[...document.querySelectorAll('#plan-detail details.stop-more')].every(d=>d.open)")
    # 접어 두어도 고정한 장소에는 '고정됨' 표시가 보인다.
    page.evaluate("localStorage.setItem('datemate:stop-more','closed');renderDetail()")
    first = page.locator('#plan-detail .stop').first
    assert not first.locator('details.stop-more').evaluate('el=>el.open')
    assert first.locator('.stop-tag.is-locked').is_visible() and first.locator('.stop-tag.is-locked').inner_text() == '고정됨'
    assert page.locator('#plan-detail .stop').nth(1).locator('.stop-tag.is-locked').count() == 0
    # 인쇄에는 '더보기' 칸이 나오지 않는다.
    page.emulate_media(media='print')
    assert page.evaluate("[...document.querySelectorAll('#plan-detail .stop-more')].every(e=>!e.getClientRects().length)")
    page.emulate_media(media='screen')
    assert errors == []


ANIMATING = """()=>[...document.querySelectorAll('#plan-detail .stop')].map(s=>s.getAnimations().length)"""


def test_entrance_only_for_new_or_switched_courses_and_quick_taps_settle(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 1000})
    generate(page)
    wait_for_selected_detail(page)
    # 처음 보일 때: 장소 카드가 차례로(늦게 시작할수록 뒤 카드) 들어오고, 지도 표시도 같은 순서 번호를 받는다.
    delays = page.evaluate("[...document.querySelectorAll('#plan-detail .stop')].map(s=>parseFloat(getComputedStyle(s).animationDelay)*1000)")
    assert delays == sorted(delays) and delays[-1] > delays[0], delays
    # 지도는 처음 맞춤(확대·축소) 뒤 표시를 다시 그릴 수 있어, 효과 창이 지난 뒤 다시 그린 표시에는 번호가 없다. 한 번에 읽어 번호가 있는 것의 순서를 본다.
    marks = page.wait_for_function("""(()=>{const m=[...document.querySelectorAll('.plan-map-card [data-enter-i]')].map(e=>e.dataset.enterI);
      return m.length?m:null})()""", timeout=10000).json_value()
    assert marks and marks == sorted(marks, key=int), marks
    page.wait_for_timeout(900)
    assert sum(page.evaluate(ANIMATING)) == 0
    # 고정·체류 시간 같은 다시 그리기에는 효과가 없다(깜빡임).
    page.evaluate('renderDetail()')
    assert sum(page.evaluate(ANIMATING)) == 0
    page.locator('#plan-detail .stop').first.get_by_role('button', name='○ 장소 고정', exact=True).click()
    page.wait_for_function("locks.has(0)&&document.querySelector('#plan-detail .stop')")
    assert sum(page.evaluate(ANIMATING)) == 0
    page.wait_for_timeout(600)
    assert page.locator('.plan-map-card [data-enter-i]').count() == 0
    if page.evaluate('plans.length') < 3:
        return
    # 탭을 빠르게 1→2→3: 3번 코스가 남고, 600ms 뒤에는 모든 장소 카드가 다 보인다(투명한 채 멈춘 카드 없음).
    page.evaluate("""()=>{const tabs=()=>document.querySelectorAll('#results .plan-option-tabs > button');tabs()[0].click();tabs()[1].click();tabs()[2].click();}""")
    page.wait_for_timeout(600)
    assert page.evaluate('selected.id') == page.evaluate('plans[2].id')
    wait_for_selected_detail(page)
    opacity = page.evaluate("[...document.querySelectorAll('#plan-detail .stop')].map(s=>getComputedStyle(s).opacity)")
    assert opacity and set(opacity) == {'1'}, opacity
    # 코스를 바꾸면 등장 효과가 있다.
    page.wait_for_timeout(700)
    page.evaluate("document.querySelectorAll('#results .plan-option-tabs > button')[0].click()")
    wait_for_selected_detail(page)
    assert sum(page.evaluate(ANIMATING)) > 0
    assert errors == []


def test_reduced_motion_shows_finished_results_at_once(audit_page):
    page, base, errors = audit_page
    page.emulate_media(reduced_motion='reduce')
    page.set_viewport_size({'width': 390, 'height': 844})
    generate(page)
    wait_for_selected_detail(page)
    assert sum(page.evaluate(ANIMATING)) == 0
    assert set(page.evaluate("[...document.querySelectorAll('#plan-detail .stop')].map(s=>getComputedStyle(s).opacity)")) == {'1'}
    page.evaluate("document.querySelectorAll('#results .plan-option-tabs > button')[1].click()")
    wait_for_selected_detail(page)
    assert sum(page.evaluate(ANIMATING)) == 0
    # 기다리는 장면도 멈춘 완성 그림이다.
    page.evaluate('beginPlanSearch()')
    scene = page.locator('#progress .search-route')
    assert scene.count() == 1
    assert scene.evaluate("el=>el.getAnimations({subtree:true}).filter(a=>a.playState==='running').length") == 0
    assert errors == []


def fake_jobs(page, state):
    """추천 작업을 흉내 낸다: 만들기는 id 만, 조회는 state['now'] 를 그대로 돌려준다(서버 단계 이름은 app/recommendation_service.py)."""
    def handle(route):
        method = route.request.method
        if method == 'POST':
            return route.fulfill(json={'id': 'fake-job'})
        if method == 'DELETE':
            state['deleted'] = True
            return route.fulfill(json={'ok': True})
        return route.fulfill(json=dict(state['now'], id='fake-job'))
    page.route('**/api/plan-jobs', handle)
    page.route('**/api/plan-jobs/*', handle)


def start_search(page):
    page.evaluate("form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));form.elements.visit_date.value='2026-10-24';form.elements.start.value='11:00';form.elements.end.value='19:00';form.elements.max_leg.value=180;form.elements.budget.value=1000000;")
    page.locator('#submit-plan').click()


def step(page, value):
    page.wait_for_function("v=>document.querySelector('#progress .search-route')?.dataset.step===v", arg=value, timeout=15000)


def test_search_scene_follows_server_stages_and_leaves_on_failure(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    state = {'now': {'status': 'running', 'stage': '접수 완료', 'message': '조건을 확인하고 있어요'}}
    fake_jobs(page, state)
    start_search(page)
    step(page, '1')
    scene = page.locator('#progress .search-route')
    assert scene.get_attribute('aria-hidden') == 'true'
    assert page.locator('#progress').get_attribute('role') == 'status'
    assert page.locator('#progress .search-spinner').count() == 0
    assert page.locator('#progress').get_by_role('button', name='검색 취소').count() == 1
    state['now'] = {'status': 'running', 'stage': '장소 검색', 'message': '선택 지역의 실제 장소를 찾고 있어요'}
    page.wait_for_function("document.querySelector('#progress .search-progress-copy strong')?.textContent==='장소 검색'", timeout=15000)
    step(page, '1')
    state['now'] = {'status': 'running', 'stage': '코스 구성', 'message': '취향·필수 조건·이동 동선을 비교하고 있어요'}
    step(page, '2')
    state['now'] = {'status': 'running', 'stage': '가격 확인', 'message': '코스 후보를 찾았어요. 가격과 필수 조건을 마지막으로 확인해요'}
    step(page, '3')
    # 안내 글(role=status)은 전과 같다: 단계 이름 · 서버 문구 · 단계 순서.
    copy = page.locator('#progress .search-progress-copy').inner_text()
    assert '가격 확인' in copy and '마지막으로 확인해요' in copy and '장소 검색 → 코스 구성 → 가격 확인' in copy
    state['now'] = {'status': 'failed', 'stage': '가격 확인', 'message': '가격 확인 단계에서 처리 오류가 발생했어요.'}
    page.wait_for_function("document.querySelector('#progress').innerText.includes('검색을 완료하지 못했어요')", timeout=15000)
    assert page.locator('.search-route').count() == 0
    assert '가격 확인 단계에서 처리 오류가 발생했어요.' in page.locator('#progress').inner_text()
    assert page.locator('#progress').get_by_role('button', name='조건 확인하고 다시 검색').count() == 1
    assert errors == []


def test_search_scene_leaves_when_cancelled(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    state = {'now': {'status': 'running', 'stage': '코스 구성', 'message': '취향·필수 조건·이동 동선을 비교하고 있어요'}}
    fake_jobs(page, state)
    start_search(page)
    step(page, '2')
    page.wait_for_timeout(700)
    page.locator('#progress').get_by_role('button', name='검색 취소').click()
    page.wait_for_function("!document.querySelector('#progress').classList.contains('is-searching')", timeout=15000)
    assert page.locator('.search-route').count() == 0
    assert state.get('deleted')
    assert errors == [] or all('abort' in json.dumps(e).lower() for e in errors), errors


def test_phone_default_conditions_reach_the_first_stop_within_two_screens(audit_page):
    """첫 화면 기본 조건(예산 12만원 · 구간 30분 · 22:00 종료 → 조건 확인 칩 셋이 두 줄)으로도 첫 장소 카드가 2.0화면 안에서 시작한다.
    위 테스트(예산 100만원, 칩이 덜 길다)보다 조건 확인 칸이 길어 더 아래로 밀리는 경우다. 조건 안내·경고·핵심 수치·칩은 다 보인 채로 잰다."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    default_folds(page, base, plan_more_open=False)
    page.evaluate("form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));form.elements.visit_date.value='2026-10-24';"
                  "form.elements.start.value='17:00';form.elements.end.value='22:00';form.elements.max_leg.value=30;form.elements.budget.value=120000;")
    page.locator('#submit-plan').click()
    page.wait_for_function('selected?.id&&!document.querySelector("#submit-plan").disabled', timeout=45000)
    wait_for_selected_detail(page)
    shown = page.evaluate("""()=>['.condition-differences','.results-kpis','.results-checks'].map(s=>document.querySelector('#results>'+s)?.checkVisibility()??null)
      .concat([document.querySelectorAll('#results>.results-checks .results-check-chips>*').length])""")
    assert shown == [True, True, True, 3], shown
    at = page.evaluate("(document.querySelector('#plan-detail .detail .stop').getBoundingClientRect().top+scrollY)/innerHeight")
    assert at <= 2.0, at
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert errors == []


def test_search_scene_is_large_enough_to_watch(audit_page):
    """기다리는 장면은 몇 초 동안 가장 오래 보는 움직임이다: 휴대폰은 안내 상자 안쪽 폭을 채우고 높이 64~80px, 데스크톱은 220×60 이상.
    핀(그린 크기 24px 이상)과 길(선 굵기 3px 이상으로 보임)이 또렷하고, 단계가 바뀌어도 장면 크기는 그대로다(글자 줄이 갑자기 밀리지 않게)."""
    page, base, errors = audit_page
    state = {'now': {'status': 'running', 'stage': '장소 검색', 'message': '선택 지역의 실제 장소를 찾고 있어요'}}
    fake_jobs(page, state)
    measure = """()=>{const s=document.querySelector('#progress .search-route'),p=document.querySelector('#progress'),r=s.getBoundingClientRect(),c=getComputedStyle(p),
      svg=s.querySelector('svg'),k=svg.getBoundingClientRect().width/svg.viewBox.baseVal.width,
      pins=[...s.querySelectorAll('.search-route-pin')].map(g=>g.getBoundingClientRect().height),
      leg=parseFloat(getComputedStyle(s.querySelector('.search-route-leg')).strokeWidth)*k;
      return {w:r.width,h:r.height,inner:p.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight),pin:Math.min(...pins),leg,
        overflow:document.documentElement.scrollWidth>innerWidth}}"""
    sizes = ((320, 700), (390, 844), (768, 1024), (1440, 900))
    page.set_viewport_size({'width': 390, 'height': 844})
    start_search(page)
    step(page, '1')
    first = {}
    for width, height in sizes:
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_timeout(100)
        got = first[width] = page.evaluate(measure)
        if width <= 600:
            assert got['w'] >= got['inner'] - 1 and 64 <= got['h'] <= 80, (width, got)
        else:
            assert got['w'] >= 220 and got['h'] >= 60, (width, got)
        assert got['pin'] >= 24 and got['leg'] >= 3, (width, got)
        assert not got['overflow'], width
    state['now'] = {'status': 'running', 'stage': '가격 확인', 'message': '코스 후보를 찾았어요. 가격과 필수 조건을 마지막으로 확인해요'}
    step(page, '3')
    for width, height in sizes:
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_timeout(100)
        last = page.evaluate(measure)
        assert (last['w'], last['h']) == (first[width]['w'], first[width]['h']), (width, first[width], last)
    assert errors == [] or all('abort' in json.dumps(e).lower() for e in errors), errors


# ---------- 검색을 시작해 결과가 나올 때까지 화면이 밀리지 않는다(2026-12-25 fix/search-shift-1225) ----------
# 고치기 전: 검색 중에 보이던 축제 구역·바닥글이 결과에 밀려 내려가고, 안내 글 줄 수가 바뀌어 취소 단추·적용 조건이 밀리고,
# 휴대폰은 안내 상자가 줄며 결과가 위로 올라오고, 데스크톱은 지도 칸이 생기며 결과 구역 전체가 왼쪽으로 옮겨 갔다
# (cls 0.23~0.87, 0.1 이하가 '좋음'). 브라우저가 재는 layout-shift 값(입력 직후 0.5초 제외)을 그대로 더한다.
SHIFTS = """window.__shifts=[];new PerformanceObserver(list=>{for(const e of list.getEntries())if(!e.hadRecentInput)window.__shifts.push({v:e.value,
  src:e.sources.map(s=>{const n=s.node,el=n&&(n.nodeType===1?n:n.parentElement);return el?(el.id?'#'+el.id:el.tagName.toLowerCase()+'.'+el.classList[0]):'?'})})}).observe({type:'layout-shift'})"""
SHIFT_LIMIT = 0.1


def held_search(page, state):
    """실제 서버로 데모 추천을 돌리되, 첫 조회는 0.7초 늦게 답하고(입력 직후 0.5초가 지난 뒤 안내 글이 바뀌게) 완료 응답은
    state['release'] 전까지 '가격 확인 중' + 확정 전 후보(preview_options)로 바꿔 준다. state['fail'] 이면 실패로 끝낸다."""
    def handle(route):
        if route.request.method != 'GET':
            return route.continue_()
        if not state.get('asked'):
            state['asked'] = True
            page.wait_for_timeout(700)
        response = route.fetch()
        data = response.json()
        if data.get('status') == 'complete' and not state.get('release'):
            if state.get('fail'):
                data = dict(id=data['id'], status='failed', stage='가격 확인', message='가격 확인 단계에서 처리 오류가 발생했어요.')
            else:
                data = dict(HELD_STAGE, id=data['id'], preview=data.get('preview'), preview_options=data.get('preview_options'))
        route.fulfill(response=response, json=data)
    page.route('**/api/plan-jobs/*', handle)


HELD_STAGE = dict(status='running', stage='가격 확인', message='코스 후보를 찾았어요. 가격과 필수 조건을 마지막으로 확인해요')


def shift_total(page):
    shifts = page.evaluate('window.__shifts')
    return round(sum(s['v'] for s in shifts), 4), [s for s in shifts if s['v'] >= 0.005]


@pytest.mark.parametrize('width,height', [(390, 844), (768, 1024), (1440, 900)])
def test_search_until_results_does_not_shift_the_screen(audit_page, width, height):
    """검색 시작 → 안내 글 바뀜 → 확정 전 후보 → 결과까지 밀림 합이 0.1 이하. 결과가 나온 뒤에는 자리 잡기를 풀어 큰 빈칸이 남지 않는다."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    default_folds(page, base, plan_more_open=False)
    state = {}
    held_search(page, state)
    page.evaluate("form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));form.elements.visit_date.value='2026-10-24';"
                  "form.elements.start.value='11:00';form.elements.end.value='19:00';form.elements.max_leg.value=180;form.elements.budget.value=1000000;")
    page.wait_for_timeout(300)
    page.evaluate(SHIFTS)
    page.locator('#submit-plan').click()
    page.wait_for_function('document.querySelectorAll(".plan-preview-card").length>0', timeout=45000)
    page.wait_for_timeout(1200)
    during, _ = shift_total(page)
    state['release'] = True
    page.wait_for_function('selected?.id&&!document.querySelector("#submit-plan").disabled', timeout=45000)
    wait_for_selected_detail(page)
    page.wait_for_timeout(1500)
    total, big = shift_total(page)
    assert total <= SHIFT_LIMIT, (width, during, total, big)
    # 결과 뒤 빈칸 없음: 결과 바로 아래 축제 구역이 이어지고(축제 구역이 숨었으면 다음 칸), 자리 잡기 최소 높이가 풀렸다.
    gap = page.evaluate("""()=>{const r=document.querySelector('#results'),f=[...document.querySelectorAll('#results ~ *')].find(e=>e.checkVisibility());
      return {min:getComputedStyle(r).minHeight,gap:f?f.getBoundingClientRect().top-r.getBoundingClientRect().bottom:0}}""")
    assert gap['min'] in ('0px', 'auto') and gap['gap'] <= 60, gap
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert errors == []


@pytest.mark.parametrize('width,height', [(390, 844), (1440, 900)])
def test_search_failure_keeps_the_screen_steady_and_tight(audit_page, width, height):
    """확정 전 후보까지 보인 뒤 실패해도 크게 밀리지 않고(0.1 이하), 실패 안내 아래 큰 빈칸이 남지 않는다."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    default_folds(page, base, plan_more_open=False)
    state = {}
    held_search(page, state)
    start = "form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));form.elements.visit_date.value='2026-10-24';"
    page.evaluate(start + "form.elements.max_leg.value=180;form.elements.budget.value=1000000;")
    page.wait_for_timeout(300)
    page.evaluate(SHIFTS)
    page.locator('#submit-plan').click()
    page.wait_for_function('document.querySelectorAll(".plan-preview-card").length>0', timeout=45000)
    page.wait_for_timeout(1200)
    state['fail'] = True
    page.wait_for_function("document.querySelector('#progress').innerText.includes('검색을 완료하지 못했어요')", timeout=20000)
    page.wait_for_timeout(1500)
    total, big = shift_total(page)
    assert total <= SHIFT_LIMIT, (width, total, big)
    gap = page.evaluate("""()=>{const p=document.querySelector('#progress'),f=[...document.querySelectorAll('#progress ~ *')].find(e=>e.checkVisibility()&&e.getBoundingClientRect().height>0);
      return f?f.getBoundingClientRect().top-p.getBoundingClientRect().bottom:0}""")
    assert gap <= 60, gap
    assert errors == []


# 결과가 나온 뒤 축제 수가 오면 머리말의 축제 바로가기 글이 길어진다('서울 축제 보기 ↓' → '서울 축제 18건 보기 ↓').
# 2026-12-29 133번째 배포 운영 확인(1440px 밀림 합 0.127): 길어진 단추가 제목 줄에서 다음 줄로 내려가며 아래 결과 전체가 47px 밀렸다
# (로컬 재현 0.039). 넓은 화면에서도 바로가기는 제목 아래 제 줄에서 시작한다(results-flow.css ⑤ 아래). 축제 응답을 결과 뒤로 붙잡아 둔다.
FESTIVAL_ROWS = [dict(id=f'f{i}', title=f'점검 축제 {i}', start='2026-10-01', end='2026-10-31', region='서울', address='서울특별시 성동구 점검로',
                      source_url='https://korean.visitkorea.or.kr/search/search_list.do?keyword=x', image_url=None, image_license=None,
                      lat=37.54 + i * .001, lon=127.05) for i in range(18)]


@pytest.mark.parametrize('width,height', [(390, 844), (768, 1024), (1440, 900)])
def test_late_festival_count_does_not_push_the_results_down(audit_page, width, height):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    default_folds(page, base, plan_more_open=False)
    held = []
    page.route('**/api/festivals?*', lambda route: held.append(route))
    # 운영에서 잰 흐름 그대로: '서울 성수' 칩 → 실제 장소 코스(제목 '서울 맞춤 데이트 코스 3가지를 찾았어요').
    page.locator('#conditions').get_by_role('button', name='서울 성수', exact=True).click()
    page.wait_for_timeout(300)
    page.evaluate("form.elements.visit_date.value='2026-10-24';form.elements.start.value='11:00';form.elements.end.value='19:00';")
    page.wait_for_timeout(300)
    page.locator('#submit-plan').click()
    page.wait_for_function('selected?.id&&!document.querySelector("#submit-plan").disabled', timeout=45000)
    wait_for_selected_detail(page)
    assert page.evaluate('selected.conditions.mode') == 'real'
    page.wait_for_timeout(800)
    page.evaluate(SHIFTS)
    assert held, '축제 요청이 없었다'
    for route in held:
        route.fulfill(json=dict(status='available', festivals=FESTIVAL_ROWS, total_matches=18, truncated=False, message=''))
    page.wait_for_function("document.querySelector('#festival-jump').textContent.includes('18건')")
    page.wait_for_timeout(800)
    total, big = shift_total(page)
    assert total <= 0.005, (width, total, big)
    # 휴대폰 배치(결과 수 아래 제 줄, 왼쪽 끝)는 그대로, 데스크톱은 제목 아래 왼쪽 끝에서 시작한다(768px 은 제목 옆 그대로).
    title, jump = page.locator('#results-title').bounding_box(), page.locator('#festival-jump').bounding_box()
    below = jump['y'] >= title['y'] + title['height'] - 1 and abs(jump['x'] - title['x']) < 2
    assert below == (width != 768), (width, title, jump)
    assert errors == []
