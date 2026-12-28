"""공유 화면 iOS 느낌 개편(2026-12-28, static/shared.html·shared.css·shared.js)과 피드백·404 화면의 공통 바탕.

상대가 메신저에서 링크를 눌러 처음 보는 화면이라 다음을 지킨다.
- 하늘: 코스 첫 장소 도착 시각의 하늘 단계(sky.js)가 html[data-sky]·브라우저 위 막대 색(theme-color)이 된다. 시각이 없으면 낮.
  장소마다 레일 색은 그 장소 도착 시각의 단계에서 다음 장소 도착 시각의 단계로 이어진다.
- 의견 단추: 장소마다 넷(좋아요·꼭 가고 싶어요·상관없어요·빼주세요, 서버 값 yes·must·neutral·no 그대로), 누르는 자리 44px 이상,
  고른 단추는 aria-pressed=true 와 체크 표시(색만이 아님). 다시 누르면 풀린다(예전 '아직 안 정했어요').
- 상태: 만료(404)·주소 잘림(# 뒤 없음)·전달 실패·전달 완료마다 다음에 할 일을 적은 카드. 전달 단추는 키보드 순서에서 의견 단추 뒤.
- 배치: 넓은 화면은 왼쪽 안내·오른쪽 목록, 좁은 화면은 전달 막대가 아래에 떠 있고 본문 끝을 가리지 않는다.
API 는 고정 응답으로 바꿔 시각·장소를 정한다(서버 동작은 tests/test_plan_owner_check.py 등이 본다).
"""
import json
import re

from app.config import ROOT
from test_functional_audit import audit_page  # noqa: F401  (브라우저 고정 장치)

STATIC = ROOT / 'static'
PLACES = [
    {'id': 'p1', 'name': '골목 카페', 'category': '카페·미식', 'arrival': '19:10', 'departure': '20:00', 'address': '서울 성동구'},
    {'id': 'p2', 'name': '작은 전시실', 'category': '문화·예술', 'arrival': '20:10', 'departure': '21:00', 'address': ''},
    {'id': 'p3', 'name': '강변 산책길', 'category': '산책·풍경', 'arrival': '21:10', 'departure': '22:00', 'address': ''},
]


def shared_plan(page, places=PLACES, day='2026-12-29', mine=None, vote=None):
    """공유 응답을 고정하고 공유 화면을 연다. vote 는 의견 전달 요청에 줄 답(route.fulfill 인자) 또는 'abort'."""
    body = {'notice': '공유용 코스예요. 영업·예약·이동 시간은 방문 전 확인해 주세요.', 'my_choices': mine or {}, 'expires': 0,
            'festival_search': {'region': '서울', 'visit_date': day} if day else None, 'places': places}
    page.route('**/api/shared-plan', lambda route: route.fulfill(json=body))
    page.route('**/api/festivals?*', lambda route: route.fulfill(json=dict(status='available', festivals=[], message='')))
    sent = []
    if vote:
        def answer(route):
            sent.append(json.loads(route.request.post_data))
            return route.abort('failed') if vote == 'abort' else route.fulfill(**vote)
        page.route('**/api/shared-plan/vote', answer)
    return sent


def open_shared(page, base, token='token-for-test'):
    page.goto(base + '/shared#' + token, wait_until='networkidle')
    page.wait_for_function("!document.getElementById('shared-form').hidden")


def test_pages_fit_the_phone_screen_edges():
    """세 화면 모두 노치·홈 표시줄까지 칠하고(viewport-fit=cover) 브라우저 위 막대 색을 정한다."""
    for name in ('shared.html', 'feedback.html', 'not-found.html'):
        html = (STATIC / name).read_text(encoding='utf-8')
        assert 'viewport-fit=cover' in html and '<meta name="theme-color"' in html, name
    css = (STATIC / 'shared.css').read_text(encoding='utf-8')
    for need in ('env(safe-area-inset-bottom)', '100dvh', '100lvh', '--dock-h'):
        assert need in css, need
    assert 'env(safe-area-inset-left)' in (STATIC / 'feedback.css').read_text(encoding='utf-8')
    page = (STATIC / 'not-found.html').read_text(encoding='utf-8')
    assert 'env(safe-area-inset-bottom)' in page and '100dvh' in page and '<link rel="stylesheet"' not in page and '<script' not in page
    # 유리 흐림은 요소 자신이 아니라 ::before(material.css .glass) — 공유 화면 CSS 에는 backdrop-filter 를 직접 쓰지 않는다.
    assert 'backdrop-filter' not in re.sub(r'/\*.*?\*/', '', css, flags=re.S)


def test_vote_buttons_toggle_with_pressed_state_and_a_check_mark(audit_page):  # noqa: F811
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    shared_plan(page, mine={'p2': 'no'})
    open_shared(page, base)
    groups = page.locator('#shared-places [role=group]')
    assert groups.count() == 3 and groups.first.get_attribute('aria-label') == '골목 카페에 대한 의견'
    assert groups.first.get_by_role('button').all_inner_texts() == ['좋아요', '꼭 가고 싶어요', '상관없어요', '빼주세요']
    # 전에 전달한 의견은 눌린 채로 연다.
    assert groups.nth(1).get_by_role('button', name='빼주세요').get_attribute('aria-pressed') == 'true'
    sizes = page.evaluate("[...document.querySelectorAll('#shared-places button[data-choice]')].map(b=>{const r=b.getBoundingClientRect();return [r.width,r.height]})")
    assert all(w >= 44 and h >= 44 for w, h in sizes), sizes
    must = groups.first.get_by_role('button', name='꼭 가고 싶어요')
    must.click()
    assert must.get_attribute('aria-pressed') == 'true'
    assert [b.get_attribute('aria-pressed') for b in groups.first.get_by_role('button').all()].count('true') == 1
    assert page.locator('#shared-places input[name=p1]').input_value() == 'must'
    # 고른 것은 색만이 아니라 체크 표시로도 보인다.
    assert must.locator('.vote-check').is_visible() and not groups.first.get_by_role('button', name='좋아요').locator('.vote-check').is_visible()
    assert page.locator('#shared-ring').inner_text() == '2/3' and page.locator('#shared-ring').get_attribute('aria-label') == '3곳 중 2곳에 의견을 골랐어요'
    # 다른 단추를 누르면 옮겨 가고, 고른 단추를 다시 누르면 풀린다(아직 안 정함 — 보내지 않는다).
    groups.first.get_by_role('button', name='좋아요').click()
    assert must.get_attribute('aria-pressed') == 'false' and page.locator('#shared-places input[name=p1]').input_value() == 'yes'
    groups.first.get_by_role('button', name='좋아요').click()
    assert page.locator('#shared-places input[name=p1]').input_value() == ''
    assert page.locator('#shared-ring').inner_text() == '1/3'
    assert not errors


def test_sky_follows_the_first_place_time_and_rails_follow_each_place(audit_page):  # noqa: F811
    page, base, errors = audit_page
    shared_plan(page)
    open_shared(page, base)
    # 12월 29일 19:10 은 해가 진 지 두 시간 가까이 지난 밤. 위 막대 색도 밤하늘 위쪽 색.
    assert page.evaluate('document.documentElement.dataset.sky') == 'night'
    top = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sky-night-top').trim()")
    assert page.evaluate("document.querySelector('meta[name=theme-color]').content") == top
    rails = page.evaluate("[...document.querySelectorAll('#shared-places article')].map(a=>[a.style.getPropertyValue('--rail-from'),a.style.getPropertyValue('--rail-to')])")
    assert rails[0] == ['var(--sky-night-rail)', 'var(--sky-night-rail)']
    # 노을·밤 하늘 위 제목은 흰 글자.
    assert page.evaluate("getComputedStyle(document.querySelector('.shared-intro h1')).color") == 'rgb(255, 255, 255)'
    assert not errors


def test_sky_is_daytime_without_times_and_changes_along_the_course(audit_page):  # noqa: F811
    page, base, errors = audit_page
    places = [dict(PLACES[0], arrival='15:20', departure='16:40'), dict(PLACES[1], arrival='17:30', departure='18:00'), dict(PLACES[2], arrival='', departure='')]
    shared_plan(page, places=places)
    open_shared(page, base)
    assert page.evaluate('document.documentElement.dataset.sky') == 'day'
    rails = page.evaluate("[...document.querySelectorAll('#shared-places article')].map(a=>[a.style.getPropertyValue('--rail-from'),a.style.getPropertyValue('--rail-to')])")
    # 15:20 한낮 → 17:30 노을(해 진 직후) → 시각 없는 곳은 낮.
    assert rails[0] == ['var(--sky-day-rail)', 'var(--sky-dusk-rail)'] and rails[1][0] == 'var(--sky-dusk-rail)' and rails[2][0] == 'var(--sky-day-rail)'
    page.unroute('**/api/shared-plan')
    shared_plan(page, places=[dict(PLACES[0], arrival='', departure='')])
    open_shared(page, base, 'another-token')
    assert page.evaluate('document.documentElement.dataset.sky') == 'day'
    assert not errors


def test_expired_and_cut_links_say_what_to_do_next(audit_page):  # noqa: F811
    page, base, errors = audit_page
    page.set_viewport_size({'width': 360, 'height': 740})
    page.route('**/api/shared-plan', lambda route: route.fulfill(status=404, json={'detail': '공유 링크가 만료되었거나 취소됐어요.'}))
    page.goto(base + '/shared#gone', wait_until='networkidle')
    page.wait_for_function("document.getElementById('shared-state').dataset.kind==='expired'")
    state = page.locator('#shared-state')
    assert page.locator('#shared-status').inner_text() == '공유 링크가 만료되었거나 취소됐어요.'
    assert '새 링크를 부탁해 주세요' in state.inner_text() and state.get_by_role('link', name='데이트메이트 처음 화면으로').get_attribute('href') == '/'
    assert page.locator('#shared-form').is_hidden() and page.locator('#shared-dock').is_hidden()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    # 주소의 # 뒤가 없으면 서버에 묻지 않고 링크가 잘렸다고 알린다.
    asked = []
    page.on('request', lambda request: asked.append(request.url) if '/api/shared-plan' in request.url else None)
    page.goto(base + '/shared', wait_until='networkidle')
    assert page.locator('#shared-state').get_attribute('data-kind') == 'missing' and '잘렸어요' in page.locator('#shared-state h2').inner_text()
    assert not asked
    # 404 응답은 브라우저가 콘솔에 적을 뿐 페이지 오류는 없다.
    assert not errors


def test_send_failure_keeps_choices_and_success_shows_the_done_card(audit_page):  # noqa: F811
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    sent = shared_plan(page, vote='abort')
    open_shared(page, base)
    page.locator('#shared-places [role=group]').first.get_by_role('button', name='꼭 가고 싶어요').click()
    send = page.get_by_role('button', name='내 의견 전달하기')
    send.click()
    page.wait_for_function("document.getElementById('shared-state').dataset.kind==='unsent'")
    assert sent[-1] == {'choices': {'p1': 'must'}}
    assert page.locator('.shared-dirty').inner_text().startswith('전달하지 못했어요.')
    assert '다시 눌러 주세요' in page.locator('#shared-state').inner_text()
    assert page.locator('#shared-places input[name=p1]').input_value() == 'must'
    page.unroute('**/api/shared-plan/vote')
    page.route('**/api/shared-plan/vote', lambda route: route.fulfill(json={'saved': True}))
    send.click()
    page.wait_for_function("document.getElementById('shared-state').dataset.kind==='sent'")
    assert "'둘이 함께 코스 고르기'" in page.locator('#shared-state').inner_text()
    assert page.locator('.shared-dirty').inner_text() == '전달한 의견과 지금 선택이 같아요.'
    # 아래 막대로 보냈으니 완료 카드로 옮겨 보여 준다(포커스도 그 제목으로).
    assert page.evaluate("document.activeElement.id") == 'shared-state-title'
    # 다시 고르면 완료 카드는 내려가고 '아직 전달하지 않은 곳'을 알린다.
    page.locator('#shared-places [role=group]').nth(1).get_by_role('button', name='좋아요').click()
    assert page.locator('#shared-state').is_hidden() and '아직 전달하지 않은 곳이 1곳' in page.locator('.shared-dirty').inner_text()
    assert not errors


def test_send_comes_after_the_choices_and_the_dock_never_hides_the_end(audit_page):  # noqa: F811
    page, base, errors = audit_page
    shared_plan(page)
    page.set_viewport_size({'width': 360, 'height': 740})
    open_shared(page, base)
    # 키보드 순서: 마지막 의견 단추 다음이 전달 단추(축제 구역보다 앞).
    order = page.evaluate("""()=>{const all=[...document.querySelectorAll('a[href],button:not([hidden])')].filter(e=>e.offsetParent||getComputedStyle(e).position==='fixed');
      return [all.indexOf([...document.querySelectorAll('#shared-places button[data-choice]')].at(-1)),all.indexOf(document.getElementById('shared-send')),all.indexOf(document.querySelector('.shared-make'))]}""")
    assert order[0] < order[1] < order[2], order
    dock = page.locator('#shared-dock')
    assert dock.evaluate('e=>getComputedStyle(e).position') == 'fixed'
    page.evaluate('scrollTo(0, document.documentElement.scrollHeight)')
    page.wait_for_timeout(200)
    last = page.locator('.shared-make').bounding_box()
    assert last['y'] + last['height'] <= dock.bounding_box()['y'], (last, dock.bounding_box())
    # 넓은 화면: 안내·전달 단추는 왼쪽, 장소 목록은 오른쪽. 전달 막대는 화면 안에 보인다.
    page.set_viewport_size({'width': 1280, 'height': 800})
    page.evaluate('scrollTo(0,0)')
    page.wait_for_timeout(200)
    intro, places, send = (page.locator(s).bounding_box() for s in ('.shared-intro', '#shared-places', '#shared-send'))
    assert intro['x'] + intro['width'] <= places['x'] and send['x'] < places['x'] and send['y'] + send['height'] <= 800
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors


def test_phone_note_shows_only_when_there_is_something_to_do(audit_page):  # noqa: F811
    """휴대폰의 안내 말풍선은 의견 단추를 가리므로 할 일이 있을 때만 보인다(처음·전달 뒤에는 화면 읽기용). 밤하늘의 밤 레일은 밝은 색을 쓴다."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    shared_plan(page)
    open_shared(page, base)
    height = "document.querySelector('.shared-dirty').getBoundingClientRect().height"
    assert page.evaluate(height) <= 1 and '아직 전달한 의견이 없어요' in page.locator('.shared-dirty').text_content()
    page.locator('#shared-send').click()
    assert page.evaluate(height) > 30 and '한 곳 이상 의견을 골라 주세요' in page.locator('.shared-dirty').text_content()
    page.locator('#shared-places [role=group]').first.get_by_role('button', name='좋아요').click()
    assert page.evaluate(height) > 30 and '아직 전달하지 않은 곳이 1곳' in page.locator('.shared-dirty').text_content()
    page.set_viewport_size({'width': 1280, 'height': 800})
    assert page.evaluate(height) > 15
    rail = "getComputedStyle(document.querySelector('#shared-places article')).getPropertyValue('--sky-night-rail').trim()"
    assert page.evaluate('document.documentElement.dataset.sky') == 'night'
    assert page.evaluate(rail) == page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sky-night-rail-lit').trim()") != ''
    assert not errors
