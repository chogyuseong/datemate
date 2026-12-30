"""결과 화면에서 조건 바로 고치기(2026-12-26, docs/superpowers/specs/2026-12-26-edit-conditions-on-results-design.md).

윗줄(#results-bar) 조건 칩(지역 · 날짜와 시간 · 인원 · 예산 · 도보 제한)은 단추다. 누르면 그 항목만 고치는 작은 창(#condition-editor)이 열리고,
[적용]하면 그 항목만 바꾸고 나머지는 보고 있는 코스의 조건(selected.conditions) 그대로 다시 찾는다(static/condition-edit.js).
여기서 보는 것: 요청(POST /api/plan-jobs) 본문이 바꾼 필드만 다른지, 인원만 바꾸면 총예산이 그대로인지, 값이 그대로면 찾지 않는지,
창 안의 시간 검사, 새로고침·?plan= 으로 연 코스, 자유 글보다 칩 값이 이기는지, 지난 날짜, 빈 결과·실패 뒤 칩, 출발지 보관, 키보드·휴대폰, 인쇄.
추천 작업을 가짜로 바꾸는 테스트(빈 결과·실패·지역)는 서버 검색을 부르지 않는다. 지역 검색(/api/locations/search)도 가짜 응답이다."""
import json
from urllib.parse import urlsplit

import pytest

from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (pytest fixture)

EDITOR = '#condition-editor'
TOAST = "document.querySelector('#toast').textContent"
# 비교에서 빼는 필드: 바꾼 칸 기록·측정 세션·고정 자리(고정 자리는 보고 있는 코스의 고정 상태를 따른다).
SKIP = ('explicit_fields', 'planning_session_id', 'locked')


def plan_posts(page):
    bodies = []

    def seen(request):
        if request.method == 'POST' and urlsplit(request.url).path == '/api/plan-jobs':
            bodies.append(json.loads(request.post_data))

    page.on('request', seen)
    return bodies


def same_except(after, before, changed):
    strip = lambda body: {k: v for k, v in body.items() if k not in SKIP}  # noqa: E731
    want, got = {**strip(before), **changed}, strip(after)
    assert got == want, {k: (got.get(k), want.get(k)) for k in set(got) | set(want) if got.get(k) != want.get(k)}


def chip(page, key):
    return page.locator(f'#results-meta [data-condition="{key}"]')


def open_editor(page, key):
    chip(page, key).click()
    page.wait_for_selector(f'{EDITOR}:not([hidden])')
    assert chip(page, key).get_attribute('aria-expanded') == 'true'
    return page.locator(EDITOR)


def apply(page):
    page.locator(EDITOR).get_by_role('button', name='적용').click()


def wait_search_done(page, check='true'):
    page.wait_for_function(f"!document.querySelector('#submit-plan').disabled&&selected?.id&&({check})", timeout=45000)
    wait_for_selected_detail(page)


def fake_jobs(page, result=None, failed=None, running=0):
    """추천 작업을 가짜로: 만들기는 id 만, 조회는 running 번 진행 중 뒤에 완료(result) 또는 실패(failed)."""
    calls = {'get': 0}

    def handle(route):
        request = route.request
        if request.method == 'POST':
            return route.fulfill(json={'id': 'fake-job', 'status': 'queued'})
        if request.method == 'DELETE':
            return route.fulfill(json={})
        calls['get'] += 1
        if calls['get'] <= running:
            return route.fulfill(json={'status': 'running', 'stage': '장소 검색', 'message': '가짜 검색 중'})
        if failed:
            return route.fulfill(json={'status': 'failed', 'message': failed})
        return route.fulfill(json={'status': 'complete', 'result': result or {'plans': [], 'reasons': ['조건에 맞는 코스를 찾지 못했어요.']}})

    page.route('**/api/plan-jobs**', handle)
    return calls


# ── Task 1: 날짜·시간, 인원, 예산, 도보 ───────────────────────────────────────────────────────────

CASES = {
    'when': ({'visit_date': '2026-10-25', 'start': '12:00', 'end': '20:00'}, '10.25(일) 12:00~20:00'),
    'people': ({'people': 3}, '3인'),
    'budget': ({'budget': 800000}, '예산 80만원'),
    'walk': ({'max_walk': 30}, '도보 30분 제한'),
}


@pytest.mark.parametrize('key', list(CASES))
def test_each_chip_changes_only_its_own_condition(audit_page, key):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    bodies = plan_posts(page)
    if key == 'walk':
        page.evaluate("form.elements.max_walk.value='40'")
    generate(page)
    wait_for_selected_detail(page)
    first = bodies[-1]
    changed, text = CASES[key]
    editor = open_editor(page, key)
    for name, value in changed.items():
        editor.locator(f'[name="{name}"]').fill(str(value))
    apply(page)
    wait_search_done(page, ' && '.join(f'selected.conditions.{k}==={json.dumps(v)}' for k, v in changed.items()))
    assert len(bodies) == 2
    same_except(bodies[-1], first, changed)
    assert page.evaluate("document.body.classList.contains('show-date-plan')")
    assert text in chip(page, key).inner_text()
    assert page.locator(EDITOR).is_hidden()
    assert not errors


def test_people_change_keeps_total_budget(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    assert '2인' in chip(page, 'people').inner_text()
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    # 총예산은 그대로이고 1인당 금액만 참고로 보인다.
    page.wait_for_function("document.querySelector('#condition-editor .condition-editor-note').textContent.includes('1인당')")
    note = editor.locator('.condition-editor-note').inner_text()
    assert '100만원' in note and '333,000원' in note, note
    apply(page)
    wait_search_done(page, 'selected.conditions.people===3')
    assert bodies[-1]['people'] == 3 and bodies[-1]['budget'] == 1000000
    assert page.evaluate('selected.conditions.budget') == 1000000
    assert '예산 100만원' in chip(page, 'budget').inner_text()


def test_unchanged_value_does_not_search(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    count = len(bodies)
    for key in ('people', 'when', 'budget'):
        open_editor(page, key)
        apply(page)
        page.wait_for_function(f"{TOAST}.includes('바뀐 조건이 없어요.')")
        assert page.locator(EDITOR).is_hidden()
        page.evaluate("document.querySelector('#toast').textContent=''")
    page.wait_for_timeout(400)
    assert len(bodies) == count


def test_bad_time_is_blocked_in_the_editor(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    count = len(bodies)
    editor = open_editor(page, 'when')
    alert = editor.get_by_role('alert')
    # 종료가 시작보다 늦지 않음
    editor.locator('[name=start]').fill('15:00')
    editor.locator('[name=end]').fill('14:00')
    apply(page)
    page.wait_for_function("document.querySelector('#condition-editor [role=alert]').textContent.includes('종료 시간')")
    # 지난 날짜(방문 날짜 칸의 가장 이른 날 = 서버의 오늘)
    editor.locator('[name=end]').fill('19:00')
    editor.locator('[name=visit_date]').fill('2025-12-31')
    apply(page)
    page.wait_for_function("document.querySelector('#condition-editor [role=alert]').textContent.includes('2025-12-31')")
    # 오늘인데 시작 시각이 지남(테스트 시계는 오늘 09:00 부터 흐른다)
    editor.locator('[name=visit_date]').fill(page.evaluate('today()'))
    editor.locator('[name=start]').fill('08:00')
    editor.locator('[name=end]').fill('10:00')
    apply(page)
    page.wait_for_function("document.querySelector('#condition-editor [role=alert]').textContent.includes('08:00 시작이 이미 지났')")
    assert page.locator(EDITOR).is_visible() and alert.is_visible()
    page.wait_for_timeout(400)
    assert len(bodies) == count


def test_edit_after_reload_uses_the_shown_course(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    # 장소 수·테마·이동 수단을 기본값과 다르게 추천받는다.
    page.evaluate("""form.elements.count.value='4';form.elements.transport.value='transit';form.elements.setting.value='indoor';
      form.querySelector('[name=themes][value="카페·미식"]').checked=true;form.elements.theme_mode.value='focus';""")
    generate(page)
    wait_for_selected_detail(page)
    first, plan_id = bodies[-1], page.evaluate('selected.id')
    assert first['count'] == 4 and first['transport'] == 'transit' and first['themes'] == ['카페·미식']

    def edit_people(people):
        editor = open_editor(page, 'people')
        editor.locator('[name=people]').fill(str(people))
        apply(page)
        wait_search_done(page, f'selected.conditions.people==={people}')
        same_except(bodies[-1], first, {'people': people})

    # 새로고침: 조건 폼은 기본값이지만 칩이 고친 조건의 나머지는 그 코스의 조건이다.
    page.reload(wait_until='networkidle')
    page.wait_for_function(f"DatemateLater.loaded&&selected?.id==={json.dumps(plan_id)}")
    wait_for_selected_detail(page)
    assert page.evaluate("[form.elements.count.value,form.elements.transport.value,form.elements.mode.value]") != ['4', 'transit', 'demo']
    edit_people(3)
    # 링크(?plan=)로 연 코스도 같다.
    page.goto(f'{base}/?plan={plan_id}', wait_until='networkidle')
    page.wait_for_function(f"DatemateLater.loaded&&selected?.id==={json.dumps(plan_id)}")
    wait_for_selected_detail(page)
    edit_people(4)
    assert not errors


def test_chip_value_beats_the_request_text(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    page.evaluate("form.elements.request.value='4명 1인당 5만원'")
    generate(page)
    wait_for_selected_detail(page)
    c = page.evaluate('({people:selected.conditions.people,budget:selected.conditions.budget})')
    assert c['people'] == 4
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    wait_search_done(page, 'selected.conditions.people===3')
    assert bodies[-1]['people'] == 3 and bodies[-1]['budget'] == c['budget']
    assert page.evaluate('[selected.conditions.people,selected.conditions.budget]') == [3, c['budget']]


def test_past_course_asks_for_a_date(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    count = len(bodies)
    # 서버의 오늘이 코스 방문일(2026-10-24) 뒤로 넘어간 상황.
    page.evaluate("applyVisitDateMin('2026-12-01')")
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    page.wait_for_function("document.querySelector('#results-meta [data-condition=when]')?.getAttribute('aria-expanded')==='true'")
    assert editor.get_by_role('alert').inner_text().find('지났') >= 0
    assert editor.locator('[name=visit_date]').is_visible()
    page.wait_for_timeout(400)
    assert len(bodies) == count
    # 날짜를 고치면 앞서 바꾼 인원도 함께 실린다.
    editor.locator('[name=visit_date]').fill('2026-12-05')
    apply(page)
    wait_search_done(page, "selected.conditions.visit_date==='2026-12-05'")
    assert bodies[-1]['people'] == 3 and bodies[-1]['visit_date'] == '2026-12-05'


@pytest.mark.parametrize('outcome', ['empty', 'failed'])
def test_chips_stay_after_empty_or_failed_search(audit_page, outcome):
    page, base, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    fake_jobs(page, failed='가짜 실패' if outcome == 'failed' else None, running=2)
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('5')
    apply(page)
    # 검색 중: 칩은 새 조건으로 보이고 눌리지 않는다.
    page.wait_for_function("document.querySelector('#submit-plan').disabled&&document.querySelector('#results-meta [data-condition=people]')?.disabled")
    assert '5인' in chip(page, 'people').inner_text()
    page.wait_for_function("!document.querySelector('#submit-plan').disabled", timeout=20000)
    # 끝나면 칩이 남고 눌린다.
    assert '5인' in chip(page, 'people').inner_text()
    assert chip(page, 'people').is_enabled()
    open_editor(page, 'budget')
    assert not errors


def test_unknown_origin_is_not_saved_for_next_time(audit_page):
    page, base, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    plan_id = page.evaluate('selected.id')
    page.evaluate("localStorage.removeItem('datemate-last-conditions')")

    # 새로고침 뒤 받은 코스가 실제 장소 코스이고 출발지가 네이버 검색에서 왔을 수 있는 이름이다(받은 시각은 남아 있지 않다).
    def real(route):
        body = route.fetch().json()
        body['conditions'].update(mode='real', region='서울', origin={'name': '서울 망원동 어느 카페', 'lat': 37.556, 'lon': 126.901})
        route.fulfill(json=body)

    page.route(f'**/api/plans/{plan_id}', real)
    page.reload(wait_until='networkidle')
    page.wait_for_function(f"DatemateLater.loaded&&selected?.id==={json.dumps(plan_id)}")
    wait_for_selected_detail(page)
    bodies = plan_posts(page)
    fake_jobs(page, failed='가짜 실패')
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&document.querySelector('#results-meta [data-condition=people]')?.textContent.includes('3인')")
    assert bodies[-1]['origin'] == {'name': '서울 망원동 어느 카페', 'lat': 37.556, 'lon': 126.901}
    assert bodies[-1]['mode'] == 'real' and bodies[-1]['people'] == 3
    saved = page.evaluate("localStorage.getItem('datemate-last-conditions')")
    assert saved is None or '망원동' not in saved, saved


@pytest.mark.parametrize('width', [390, 320])
def test_editor_keyboard_and_phone(audit_page, width):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 800})
    generate(page)
    wait_for_selected_detail(page)
    boxes = [b.bounding_box() for b in page.locator('#results-meta button.condition-chip').all()]
    assert len(boxes) >= 4 and all(b['height'] >= 44 for b in boxes), boxes
    people = chip(page, 'people')
    people.focus()
    page.keyboard.press('Enter')
    page.wait_for_selector(f'{EDITOR}:not([hidden])')
    assert page.evaluate("document.querySelector('#condition-editor').contains(document.activeElement)")
    assert page.evaluate("document.activeElement.name") == 'people'
    assert page.locator(EDITOR).get_attribute('role') == 'dialog'
    label = page.evaluate("document.getElementById(document.querySelector('#condition-editor').getAttribute('aria-labelledby'))?.textContent")
    assert '인원' in label
    box = page.locator(EDITOR).bounding_box()
    assert box['x'] >= 0 and box['x'] + box['width'] <= width + 1, box
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    for button in page.locator(f'{EDITOR} button').all():
        assert button.bounding_box()['height'] >= 44
    page.keyboard.press('Escape')
    page.wait_for_selector(EDITOR, state='hidden')
    assert page.evaluate("document.activeElement?.dataset?.condition") == 'people'
    assert people.get_attribute('aria-expanded') == 'false'
    # 바깥을 누르면 닫힌다.
    open_editor(page, 'budget')
    page.locator('#results-title').click()
    page.wait_for_selector(EDITOR, state='hidden')
    assert not errors


def test_print_still_shows_conditions_as_text(audit_page):
    page, base, errors = audit_page
    generate(page)
    wait_for_selected_detail(page)
    texts = [b.inner_text() for b in page.locator('#results-meta button.condition-chip').all()]
    open_editor(page, 'people')
    page.emulate_media(media='print')
    assert page.evaluate("[...document.querySelectorAll('#results-bar button')].filter(e=>e.getClientRects().length).length") == 0
    assert page.locator(EDITOR).is_hidden()
    printed = page.locator('#results-meta .condition-print')
    assert printed.is_visible()
    for text in texts:
        assert text in printed.inner_text()
    page.emulate_media(media='screen')
    assert page.locator('#results-meta .condition-print').is_hidden()


# ── Task 2: 지역 칩 ─────────────────────────────────────────────────────────────────────────────

def fake_area_search(page, results):
    """지역 검색(/api/locations/search)을 가짜로. 받은 검색어를 모은다."""
    queries = []

    def handle(route):
        queries.append(json.loads(route.request.post_data)['query'])
        route.fulfill(json={'results': results})

    page.route('**/api/locations/search', handle)
    return queries


def search_area(page, query):
    editor = page.locator(EDITOR)
    editor.locator('[name=area_query]').fill(query)
    editor.get_by_role('button', name='검색').click()
    page.wait_for_selector(f'{EDITOR} .condition-area-result')
    return editor


def test_area_chip_spot_changes_region_and_origin_only(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    first = bodies[-1]
    fake_jobs(page)
    editor = open_editor(page, 'area')
    spot = editor.locator('[data-area="부산 해운대"]')
    spot.click()
    assert spot.get_attribute('aria-pressed') == 'true'
    # 고르기만 해서는 찾지 않는다(적용에서 찾는다).
    page.wait_for_timeout(300)
    assert len(bodies) == 1
    apply(page)
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&document.querySelector('#results-meta [data-condition=area]')?.textContent.includes('부산')")
    # 체험 코스에서 지역을 바꾸면 실제 장소로 찾는다.
    same_except(bodies[-1], first, {'region': '부산', 'mode': 'real',
                                    'origin': {'name': '부산 해운대역 지역 중심', 'lat': 35.1631, 'lon': 129.1636}})
    assert not errors


def test_area_search_result_applies(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    fake_jobs(page)
    place = {'place_name': '망원한강공원', 'road_address': '서울 마포구 마포나루길 467', 'jibun_address': '서울 마포구 망원동 205-6',
             'name': '서울 마포구 마포나루길 467', 'lat': 37.5555, 'lon': 126.8955}
    queries = fake_area_search(page, [place])
    open_editor(page, 'area')
    editor = search_area(page, '망원한강공원')
    assert queries == ['망원한강공원']
    # 네이버 지역 검색 결과는 '네이버 검색결과' 블록 안에 API 값만 받은 순서로. 우리 글은 블록 안·바로 위에 보이지 않는다.
    body = editor.locator('.naver-result-block .naver-result-body')
    assert body.locator('> *').count() == 1
    assert body.inner_text().split('\n') == ['망원한강공원', '서울 마포구 마포나루길 467', '서울 마포구 망원동 205-6']
    status = editor.locator('.condition-area-status')
    assert status.evaluate("e=>e.classList.contains('visually-hidden')||!e.textContent.trim()")
    editor.locator('.condition-area-result').first.click()
    assert '망원한강공원' in editor.locator('.condition-area-picked').inner_text()
    apply(page)
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&document.querySelector('#results-meta [data-condition=area]')?.textContent.includes('마포')")
    sent = bodies[-1]
    assert sent['region'] == '서울' and sent['mode'] == 'real'
    assert sent['origin'] == {'name': '서울 마포구 마포나루길 467', 'lat': 37.5555, 'lon': 126.8955}
    assert 'naver_at' not in json.dumps(sent) and 'naver_query' not in json.dumps(sent)
    # 주소 검색(지오코딩) 결과는 블록 없이.
    address = {'name': '부산 해운대구 해운대로 264', 'road_address': '부산 해운대구 해운대로 264', 'jibun_address': '부산 해운대구 우동 1411',
               'lat': 35.1631, 'lon': 129.1588}
    page.unroute('**/api/locations/search')
    fake_area_search(page, [address])
    open_editor(page, 'area')
    editor = search_area(page, '해운대로 264')
    assert editor.locator('.naver-result-block').count() == 0
    editor.locator('.condition-area-result').first.click()
    apply(page)
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&document.querySelector('#results-meta [data-condition=area]')?.textContent.includes('부산')")
    assert bodies[-1]['region'] == '부산'
    assert bodies[-1]['origin'] == {'name': '부산 해운대구 해운대로 264', 'lat': 35.1631, 'lon': 129.1588}
    assert not errors


def test_area_change_releases_locked_and_basket_places(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    # 고정한 장소는 다른 항목을 바꿀 때는 그대로 간다.
    first_place = page.evaluate('locks.add(0);selected.places[0].id')
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    wait_search_done(page, 'selected.conditions.people===3')
    assert bodies[-1]['locked'] == {'0': first_place}
    # 지역을 바꾸면 고정한 장소와 둘러보기에서 담은 장소를 푼다.
    page.evaluate("locks.add(0);includedPlaces=[{id:'tour:1',name:'담은 곳'}];includedOrigin=locationState.origin?.name||'x'")
    fake_jobs(page)
    editor = open_editor(page, 'area')
    editor.locator('[data-area="서울 성수"]').click()
    apply(page)
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&searchConditions?.origin?.name.includes('성수')")
    assert bodies[-1]['origin']['name'] == '서울 성수역 지역 중심'
    assert bodies[-1]['locked'] == {}
    assert page.evaluate('includedPlaces.length') == 0
    assert not errors


def test_area_search_unknown_region_cannot_be_chosen(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    count = len(bodies)
    fake_area_search(page, [{'place_name': '이름만 있는 곳', 'lat': 37.5, 'lon': 127.0}])
    open_editor(page, 'area')
    editor = search_area(page, '이름만')
    option = editor.locator('.condition-area-result').first
    assert option.get_attribute('aria-disabled') == 'true'
    option.click(force=True)  # aria-disabled 는 Playwright 가 누를 수 없는 단추로 본다 — 사용자가 누른 것처럼 누른다.
    assert option.get_attribute('aria-pressed') != 'true'
    assert '시·도' in editor.locator('.condition-area-status').inner_text()
    apply(page)
    page.wait_for_function(f"{TOAST}.includes('바뀐 조건이 없어요.')")
    page.wait_for_timeout(300)
    assert len(bodies) == count


# ── 검토 뒤 고침(2026-12-26) ─────────────────────────────────────────────────────────────────────

def generate_today(page, start, end, request=''):
    """오늘(테스트 시계 09:00) start–end 코스. 서버의 지난 날짜 검사 기준은 2026-01-01 이라 받아 준다(tests/conftest.py)."""
    page.evaluate("""([start,end,request])=>{form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));
      form.elements.visit_date.value=today();form.elements.start.value=start;form.elements.end.value=end;
      form.elements.max_leg.value=180;form.elements.budget.value=1000000;form.elements.request.value=request;}""", [start, end, request])
    page.locator('#submit-plan').click()
    page.wait_for_function('selected?.id&&!document.querySelector("#submit-plan").disabled', timeout=45000)
    wait_for_selected_detail(page)


def test_started_course_today_accepts_other_changes(audit_page):
    # 서버(app/service_time.past_visit_message)처럼 '시작만 지난 오늘'은 막지 않는다.
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate_today(page, '08:00', '19:00')
    day = page.evaluate('today()')
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    wait_search_done(page, 'selected.conditions.people===3')
    assert len(bodies) == 2
    assert (bodies[-1]['visit_date'], bodies[-1]['start'], bodies[-1]['end']) == (day, '08:00', '19:00')
    # 날짜·시간 창에서 종료만 바꿔도 받는다(시작을 바꾸지 않았으니).
    editor = open_editor(page, 'when')
    editor.locator('[name=end]').fill('20:00')
    apply(page)
    wait_search_done(page, "selected.conditions.end==='20:00'")
    assert len(bodies) == 3 and bodies[-1]['start'] == '08:00'
    # 시작을 바꾸면 지난 시작은 막는다.
    editor = open_editor(page, 'when')
    editor.locator('[name=start]').fill('08:30')
    apply(page)
    page.wait_for_function("document.querySelector('#condition-editor [role=alert]').textContent.includes('08:30 시작이 이미 지났')")
    assert len(bodies) == 3


def test_course_whose_end_passed_today_asks_for_a_date(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate_today(page, '07:00', '08:30')
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    page.wait_for_function("document.querySelector('#results-meta [data-condition=when]')?.getAttribute('aria-expanded')==='true'")
    assert '종료 시각 08:30' in editor.get_by_role('alert').inner_text()
    # 종료만 늦춰도(아직 안 지난 시각) 받고, 앞서 바꾼 인원도 함께 싣는다.
    editor.locator('[name=end]').fill('21:00')
    apply(page)
    wait_search_done(page, "selected.conditions.end==='21:00'")
    assert len(bodies) == 2 and bodies[-1]['people'] == 3 and bodies[-1]['start'] == '07:00'


def test_area_change_drops_the_old_neighborhood_from_the_request(audit_page):
    from app.course_search import course_query
    from app.models import Conditions
    from app.quality import configure

    page, base, errors = audit_page
    bodies = plan_posts(page)
    page.evaluate("form.elements.request.value='성수동에서 조용한 데이트, 실내활동 위주'")
    generate(page)
    wait_for_selected_detail(page)
    assert '성수동' in page.evaluate('selected.conditions.request')
    # 지역이 아닌 칩은 글을 그대로 둔다.
    editor = open_editor(page, 'people')
    editor.locator('[name=people]').fill('3')
    apply(page)
    wait_search_done(page, 'selected.conditions.people===3')
    assert bodies[-1]['request'] == '성수동에서 조용한 데이트, 실내활동 위주'
    # 지역을 바꾸면 글의 옛 동네(와 붙은 조사)를 빼고 알린다. 동네가 아닌 '실내활동'은 남긴다.
    fake_jobs(page)
    editor = open_editor(page, 'area')
    editor.locator('[data-area="서울 연남·홍대"]').click()
    apply(page)
    page.wait_for_function(f"{TOAST}.includes('성수동')")
    page.wait_for_function("!document.querySelector('#submit-plan').disabled&&searchConditions?.origin?.name.includes('연남')")
    page.wait_for_timeout(800)
    assert '글에 적은 동네(성수동)는 빼고' in page.evaluate(TOAST)  # 새 검색 안내에 바로 덮이지 않는다
    sent = bodies[-1]
    assert '성수동' not in sent['request'] and '조용한 데이트' in sent['request'] and '실내활동' in sent['request']
    c = Conditions.model_validate({k: v for k, v in sent.items() if k != 'planning_session_id'})
    # 새 지역(연남) 기준이다. 서버는 남은 '실내활동'도 '…동' 낱말로 읽어 동네 이름 대신 출발지 자체를 중심으로 쓴다(app/course_search.py).
    center = configure(c, course_query(c)).area_center
    assert center.name != '성수동 중심' and abs(center.lat - 37.5572) < 0.01 and abs(center.lon - 126.9245) < 0.01, center
    # 고치지 않은 글이면 옛 동네 중심이었다(재현 확인).
    old = c.model_copy(update={'request': '성수동에서 조용한 데이트, 실내활동 위주'})
    assert configure(old, course_query(old)).area_center.name == '성수동 중심'


def test_budget_not_in_thousands_left_as_is_is_unchanged(audit_page):
    page, base, errors = audit_page
    bodies = plan_posts(page)
    generate(page)
    wait_for_selected_detail(page)
    count = len(bodies)
    page.evaluate('selected.conditions.budget=1234567;syncConditionChips()')
    open_editor(page, 'budget')
    apply(page)
    page.wait_for_function(f"{TOAST}.includes('바뀐 조건이 없어요.')")
    page.wait_for_timeout(300)
    assert len(bodies) == count
