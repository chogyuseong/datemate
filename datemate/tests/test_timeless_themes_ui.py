"""'테마로 고르는 하루'를 유행을 타지 않는 항목으로(2026-12-25 사용자 요청 '계절별·지역별 특성을 부여하는 유행 타는 주제 말고 365일 추천에
유행을 타지 않는 항목들로 재구성해').

- 탭 둘('하고 싶은 것'·'만나는 상황'), 여섯 장씩. 달이 바뀌어도 열두 장의 글과 순서가 같다. 계절·달·날씨·유행 낱말과 지역 이름이 카드에 없다.
- 카드마다 채우는 조건(static/theme-cards.js DO_THEMES·MEET_THEMES values)이 서버 검사(app.models.Conditions)를 통과한다.
- '주말 떠나기 좋은 동네' 카드를 없애도 조건 화면 지역 칩과 바로 시작 칩 '강릉 커피거리 드라이브'는 전과 같은 출발지를 넣는다
  (자료는 theme-cards.js AREA_PRESETS 로 옮겼다).
- 빠른 검색에서 새 카드와 지역을 찾는다. 넓은 화면 3열×2줄, 중간 2열×3줄, 휴대폰 가로 넘김. 탭은 화살표·Home·End."""
import datetime
import re
import time

import pytest

from app.models import Conditions
from test_functional_audit import DATE_SHIFT, audit_page  # noqa: F401  (pytest fixture)
from test_nationwide_home import intercept_plan_jobs, wait_for_job

DO = ['맛있는 한 끼와 카페', '전시·공연 보기', '함께 만들기', '함께 놀기', '천천히 산책하기', '푹 쉬기']
MEET = ['처음 만나는 날', '기념일', '평일 저녁 3시간', '실내에서만', '적게 걷기', '예산 가볍게']
KEYS = ['meal-cafe', 'culture', 'craft', 'play', 'walk', 'rest', 'first-date', 'anniversary', 'after-work', 'indoor', 'short-walk', 'light-budget']
CARDS = """()=>[...document.querySelectorAll('#curation [role=tabpanel]')].map(panel=>({panel:panel.id,
  cards:[...panel.querySelectorAll('.curation-card')].map(c=>({key:c.dataset.themeKey,badge:c.querySelector('.curation-badge').textContent,
    title:c.querySelector('.curation-mood').textContent,copy:c.querySelector('.curation-copy').textContent,
    tags:[...c.querySelectorAll('.curation-tags span')].map(t=>t.textContent)}))}))"""
REGIONS = ['서울', '부산', '대구', '인천', '광주', '대전', '울산', '세종', '경기', '강원', '충북', '충남', '전북', '전남', '경북', '경남', '제주',
           '성수', '한남', '서촌', '연남', '홍대', '해운대', '광안리', '강릉', '안목', '경주', '황리단길', '애월']
TREND = ['봄', '여름', '가을', '겨울', '시즌', '트렌디', '추위', '우산', '연말', '썸', '야경', '날씨', '비 오는', '비·', '오늘', 'ZERO']

# 카드를 누른 뒤 폼에 들어가야 하는 값(theme-cards.js values 그대로). 예산은 1인 금액 × 인원 2명.
EXPECTED = {
    'meal-cafe': {'include_meal': True, 'priority': 'food', 'themes': ['카페·미식']},
    'culture': {'include_meal': True, 'themes': ['문화·예술']},
    'craft': {'theme_mode': 'mix', 'priority': 'activity', 'include_meal': True, 'reservation': True, 'themes': ['카페·미식', '체험·제작']},
    'play': {'theme_mode': 'mix', 'priority': 'activity', 'include_meal': True, 'themes': ['레저·활동', '카페·미식', '오락·놀이']},
    'walk': {'include_meal': True, 'themes': ['산책·풍경']},
    'rest': {'stay_minutes': '120', 'count': '2', 'themes': ['카페·미식', '휴식·힐링']},
    'first-date': {'start': '14:00', 'end': '17:00', 'count': '2', 'max_walk': '15', 'meeting_type': 'first', 'priority': 'talk', 'themes': ['카페·미식', '문화·예술']},
    'anniversary': {'reservation': True, 'count': '3', 'meeting_type': 'anniversary', 'budget': '200000', 'budget_unlimited': False, 'include_meal': True, 'themes': ['문화·예술']},
    'after-work': {'start': '18:30', 'end': '21:30', 'count': '2', 'include_meal': True, 'themes': ['산책·풍경']},
    'indoor': {'setting': 'indoor', 'max_walk': '15', 'max_leg': '15', 'themes': ['카페·미식', '문화·예술', '체험·제작']},
    'short-walk': {'max_walk': '10', 'max_leg': '10', 'themes': []},
    'light-budget': {'budget': '60000', 'budget_unlimited': False, 'themes': []},
}
STATE = """()=>{const e=form.elements,v=n=>e[n]?.type==='checkbox'?e[n].checked:e[n]?.value;
  return {...Object.fromEntries(['include_meal','priority','theme_mode','reservation','stay_minutes','count','start','end','max_walk','max_leg','meeting_type','setting','budget','budget_unlimited'].map(n=>[n,v(n)])),
    themes:[...document.querySelectorAll('[name=themes]:checked')].map(i=>i.value)}}"""


def ready(page):
    page.wait_for_function("!!statusData&&!!document.querySelector('[name=themes]')&&!!form.elements.meeting_type")


def pick(page, key):
    page.evaluate("document.body.classList.remove('show-date-plan')")
    card = page.locator(f'#curation [data-theme-key="{key}"]')
    if card.is_hidden():
        panel = card.evaluate('c=>c.closest("[role=tabpanel]").id')
        page.locator(f'#curation [role=tab][aria-controls="{panel}"]').click()
    card.click()


def open_at(page, base, when):
    other = page.context.browser.new_page(viewport={'width': 1366, 'height': 900}, bypass_csp=True, timezone_id='Asia/Seoul')
    other.add_init_script(DATE_SHIFT % round(1000 * (when.timestamp() - time.time())))
    other.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
    other.goto(base + '/', wait_until='networkidle')
    return other


def test_cards_are_the_same_in_every_month_and_name_no_season_or_region(audit_page):
    page, base, _ = audit_page
    kst = datetime.timezone(datetime.timedelta(hours=9))
    seen = []
    for month in (1, 4, 7, 10):
        other = open_at(page, base, datetime.datetime(2027, month, 15, 10, tzinfo=kst))
        assert other.evaluate('new Date().getMonth()+1') == month
        seen.append(other.evaluate(CARDS))
        other.close()
    assert all(s == seen[0] for s in seen), seen
    panels = seen[0]
    assert [p['panel'] for p in panels] == ['curation-do', 'curation-meet']
    assert [c['title'] for c in panels[0]['cards']] == DO and [c['title'] for c in panels[1]['cards']] == MEET
    assert [c['key'] for p in panels for c in p['cards']] == KEYS
    assert page.locator('#curation [role=tab]').all_inner_texts() == ['하고 싶은 것', '만나는 상황']
    for card in (c for p in panels for c in p['cards']):
        text = ' '.join([card['badge'], card['title'], card['copy'], *card['tags']])
        found = [w for w in REGIONS + TREND if w in text] + re.findall(r'\d+월', text)
        assert not found, (card['key'], found, text)
        # 배지·제목·문구가 서로 같은 말을 되풀이하지 않는다.
        assert len({card['badge'], card['title'], card['copy']}) == 3, card
    heading = page.locator('#curation .curation-heading').inner_text()
    assert 'Curated' not in heading and '오늘' not in heading
    assert page.locator('#curation-areas, #curation [data-preset], [data-preset]').count() == 0


@pytest.mark.parametrize('key', KEYS)
def test_each_card_fills_its_conditions(audit_page, key):
    page, _, errors = audit_page
    ready(page)
    pick(page, key)
    page.wait_for_function("location.hash==='#planner-section'")
    state = page.evaluate(STATE)
    want = EXPECTED[key]
    got = {name: state[name] for name in want}
    got['themes'] = sorted(got['themes'])
    assert got == {**want, 'themes': sorted(want['themes'])}, (key, got)
    # 테마는 지역을 정하지 않는다. 안내는 지역을 고르라고 한다.
    assert page.evaluate('locationState.origin') is None
    assert '데이트할 지역과 날짜만 골라 주세요' in page.locator('#preset-tags').inner_text()
    assert not errors


def test_every_card_passes_the_server_check(audit_page):
    page, _, errors = audit_page
    ready(page)
    bodies = intercept_plan_jobs(page)
    sent = {}
    for key in KEYS:
        pick(page, key)
        page.get_by_role('group', name='인기 동네').get_by_role('button', name='서울 성수', exact=True).click()
        page.locator('#preset-tags').get_by_role('button', name='이 조건으로 바로 추천받기').click()
        sent[key] = wait_for_job(page, bodies)
    for key, body in sent.items():
        c = Conditions.model_validate(body)
        assert c.region == '서울' and c.origin.name == '서울 성수역 지역 중심', key
        assert sorted(body['themes']) == sorted(EXPECTED[key]['themes']), (key, body['themes'])
    assert not errors


AREA_CHIPS = {
    '서울 성수': ('서울', '서울 성수역 지역 중심', 37.5446, 127.0559),
    '부산 해운대': ('부산', '부산 해운대역 지역 중심', 35.1631, 129.1636),
    '강릉 안목': ('강원', '강원 강릉 안목해변 지역 중심', 37.7716, 128.9477),
    '경주 황리단길': ('경북', '경북 경주 황리단길 지역 중심', 35.8375, 129.2097),
    '제주 애월': ('제주', '제주 애월 한담해변 지역 중심', 33.4621, 126.3104),
}


def test_area_chips_and_the_gangneung_quick_start_keep_their_origins(audit_page):
    page, _, errors = audit_page
    ready(page)
    group = page.get_by_role('group', name='인기 동네')
    for label, (state, origin, lat, lon) in AREA_CHIPS.items():
        group.get_by_role('button', name=label, exact=True).click()
        page.wait_for_function(f"locationState.origin?.name==={origin!r}")
        assert page.evaluate('[form.elements.region.value,locationState.origin.lat,locationState.origin.lon]') == [state, lat, lon], label
    # 바로 시작 칩 '강릉 커피거리 드라이브': 출발지 + 분위기(사교적인 → 타입별) + 자가용(2026-11-24 동네 카드 값 그대로).
    page.evaluate("document.body.classList.remove('show-date-plan');scrollTo(0,0)")
    page.locator('#hero-quick button', has_text='강릉 커피거리 드라이브').click()
    page.wait_for_function("locationState.origin?.name==='강원 강릉 안목해변 지역 중심'")
    assert page.evaluate("[form.elements.region.value,form.elements.transport.value,form.elements.date_category.value,form.querySelector('[name=date_subcategory]:checked')?.value]") == ['강원', 'car', '타입별', '사교적인']
    banner = page.locator('#preset-tags').inner_text()
    assert '‘강릉 안목해변’ 추천 조건을 채웠어요' in banner and '자가용' in banner
    # 다른 지역을 고르면 그 동네 안내는 접힌다.
    group.get_by_role('button', name='서울 성수', exact=True).click()
    page.wait_for_function("document.getElementById('preset-tags').hidden")
    assert not errors


@pytest.mark.parametrize('query,group,label', [('기념일', '테마', '기념일'), ('공방', '테마', '함께 만들기'), ('적게', '테마', '적게 걷기'),
                                               ('애월', '인기 동네', '제주 애월'), ('해운대', '인기 동네', '부산 해운대')])
def test_quick_search_finds_new_cards_and_areas(audit_page, query, group, label):
    page, _, _ = audit_page
    page.keyboard.press('Control+k')
    page.wait_for_function("document.getElementById('quick-search').open")
    page.locator('#quick-search-input').fill(query)
    options = page.evaluate("""()=>[...document.querySelectorAll('#quick-search-list li')].map(li=>li.textContent)""")
    assert any(label in o for o in options), options
    page.keyboard.press('Enter')
    if group == '테마':
        page.wait_for_function("document.querySelector('#curation [aria-pressed=true]')")
        assert page.locator('#curation [aria-pressed=true] .curation-mood').inner_text() == label
    else:
        page.wait_for_function(f"locationState.origin?.name==={AREA_CHIPS[label][1]!r}")


@pytest.mark.parametrize('width,height,cols,rows', [(1920, 1080, 3, 2), (1366, 768, 3, 2), (1024, 768, 3, 2), (768, 1024, 2, 3), (601, 900, 2, 3)])
def test_six_cards_fill_the_grid_without_gaps(audit_page, width, height, cols, rows):
    page, _, _ = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    for tab in ('하고 싶은 것', '만나는 상황'):
        page.locator('#curation [role=tab]', has_text=tab).click()
        boxes = page.evaluate("""()=>[...document.querySelectorAll('#curation [role=tabpanel]:not([hidden]) .curation-card')].map(c=>{const b=c.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)]})""")
        assert len(boxes) == 6
        assert len({b[0] for b in boxes}) == cols and len({b[1] for b in boxes}) == rows, (tab, boxes)
        assert len({b[2] for b in boxes}) == 1, ('카드 폭이 모두 같다', boxes)
        assert min(b[3] for b in boxes) >= 44
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')


@pytest.mark.parametrize('width', [320, 390])
def test_phone_cards_swipe_in_one_row_without_page_overflow(audit_page, width):
    page, _, _ = audit_page
    page.set_viewport_size({'width': width, 'height': 800})
    for tab in ('하고 싶은 것', '만나는 상황'):
        page.locator('#curation [role=tab]', has_text=tab).click()
        info = page.evaluate("""()=>{const g=document.querySelector('#curation [role=tabpanel]:not([hidden])');const tops=new Set([...g.children].map(c=>Math.round(c.getBoundingClientRect().top)));
          return {rows:tops.size,scrolls:g.scrollWidth>g.clientWidth,sw:document.documentElement.scrollWidth,minH:Math.min(...[...g.children].map(c=>c.getBoundingClientRect().height)),
            tabH:Math.min(...[...document.querySelectorAll('#curation [role=tab]')].map(t=>t.getBoundingClientRect().height))}}""")
        assert info['rows'] == 1 and info['scrolls'] and info['sw'] <= width, info
        assert info['minH'] >= 44 and info['tabH'] >= 44, info


def test_tabs_move_with_arrow_home_and_end_keys(audit_page):
    page, _, _ = audit_page
    first, second = page.locator('#curation-tab-do'), page.locator('#curation-tab-meet')
    assert first.get_attribute('aria-selected') == 'true' and page.locator('#curation-meet').is_hidden()
    first.focus()
    page.keyboard.press('ArrowRight')
    assert second.get_attribute('aria-selected') == 'true' and page.evaluate('document.activeElement.id') == 'curation-tab-meet'
    assert page.locator('#curation-do').is_hidden() and page.locator('#curation-meet').is_visible()
    page.keyboard.press('ArrowRight')
    assert first.get_attribute('aria-selected') == 'true'
    page.keyboard.press('End')
    assert second.get_attribute('aria-selected') == 'true'
    page.keyboard.press('Home')
    assert first.get_attribute('aria-selected') == 'true' and page.evaluate('document.activeElement.id') == 'curation-tab-do'
