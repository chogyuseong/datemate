"""2026-11-25 사용자 시안(Downloads/screencapture-gemini-*.png) 반영: 머리글 메뉴 표시·테마 카드 글자 대비(데이트/여행 스위치는 2026-12-25 에 없앴다).

화면 규칙은 static/header-mode.js, static/theme-cards.js, static/redesign.css 2)·5)."""
import pytest

from test_functional_audit import audit_page  # noqa: F401  (pytest fixture)


def lum(rgb):
    out = []
    for value in rgb:
        c = value / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def hex_rgb(text):
    text = text.strip().lstrip('#')
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def blend(rgb, alpha):
    """흰색을 alpha 만큼 덮은 색(배지 rgba(255,255,255,.18))."""
    return tuple(v * (1 - alpha) + 255 * alpha for v in rgb)


def test_white_text_stays_readable_on_every_card_tone(audit_page):
    # 카드 글자는 흰색. 그라데이션의 세 색(--tone·--tone-from·--tone-to) 모두에서 4.5:1, 배지(흰 18%)는 시작 색 위에서 4.5:1.
    page, _, _ = audit_page
    tones = page.evaluate("""()=>[...document.querySelectorAll('#curation .curation-card')].map(c=>{const s=getComputedStyle(c);
      return {tone:c.dataset.tone,colors:['--tone','--tone-from','--tone-to'].map(n=>s.getPropertyValue(n))}})""")
    assert len(tones) == 13 and all(t['tone'] for t in tones), tones
    for item in tones:
        for color in item['colors']:
            assert contrast((255, 255, 255), hex_rgb(color)) >= 4.5, item
        assert contrast((255, 255, 255), blend(hex_rgb(item['colors'][1]), .18)) >= 4.5, item


def test_season_card_text_and_tags_match_the_filled_conditions(audit_page):
    page, _, _ = audit_page
    # 태그가 약속한 조건을 실제로 채우는지: 공방 '#예약 가능', 휴식 '#도보 10분 제한', 기념일 '#10만원대'(1인).
    values = page.evaluate("Object.fromEntries(SITUATION_THEMES.map(t=>[t.key,[t.tags,t.values]]))")
    assert values['craft'][1]['reservation'] is True and '#예약 가능' in values['craft'][0]
    # 2026-12-06 활동 테마를 둘로: 공방은 체험·제작, 실내 놀이는 오락·놀이·레저·활동(볼링).
    assert values['craft'][1]['themes'][0] == '체험·제작'
    assert values['play'][1]['themes'][:2] == ['오락·놀이', '레저·활동'] and not values['play'][1].get('reservation')
    assert values['rest'][1]['max_walk'] == 10 and '#도보 10분 제한' in values['rest'][0]
    assert values['anniversary'][1]['budget_per_person'] == 100000 and '#10만원대' in values['anniversary'][0]
    assert values['after-work'][1]['start'] == '18:30' and values['after-work'][1]['end'] == '21:30'


@pytest.mark.parametrize('width', [390, 1440])
def test_one_screen_keeps_the_date_color_copy_chips_and_tab(audit_page, width):
    # 2026-12-25 데이트/여행 스위치를 없앴다(tests/test_one_mode_ui.py). 남은 한 화면은 예전 데이트 화면 그대로다.
    page, base, _ = audit_page
    page.set_viewport_size({'width': width, 'height': 900})
    page.goto(base + '/', wait_until='networkidle')
    assert page.get_by_role('group', name='추천 모드').count() == 0
    # 2026-12-25 색: --hong 은 강조 글자 토큰(--brand-ink)의 별칭(tokens.css #C61B49).
    assert page.evaluate("getComputedStyle(document.body).getPropertyValue('--hong').trim()").upper() == '#C61B49'
    assert page.locator('.hero-copy h1').inner_text().replace('\n', ' ') == '어디서 만날까요?'
    assert page.locator('#hero-quick button').all_inner_texts() == ['비 오는 날 성수 실내', '퇴근 후 한남 3시간', '강릉 커피거리 드라이브', '어색함 없는 서촌 소개팅']
    assert page.get_by_role('tab', name='오늘의 상황으로 고르기').get_attribute('aria-selected') == 'true'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')


def test_menu_follows_the_section_on_screen(audit_page):
    page, _, _ = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    # 현재 위치는 aria-current(2026-11-25 운영 QA-11). 현재가 아니면 속성이 없다.
    state = "[document.querySelector('#nav-home').classList.contains('active'),document.querySelector('#nav-plan').getAttribute('aria-current')]"
    # 2026-12-25 화면 개편: 첫 화면이 곧 코스 만들기 폼이라 처음은 '코스 만들기'. 테마 구역까지 스크롤하면 '테마 추천'으로, 다시 위로 가면 '코스 만들기'로.
    assert page.evaluate(state) == [False, 'true']
    page.evaluate("document.getElementById('curation').scrollIntoView()")
    page.mouse.wheel(0, 10)
    page.wait_for_function(f"{state}[0]===true&&{state}[1]===null")
    page.evaluate("scrollTo(0,0)")
    page.mouse.wheel(0, -10)
    page.wait_for_function(f"{state}[1]==='true'&&{state}[0]===false")
    # 장소 둘러보기는 그 화면에 있는 동안.
    page.click('#nav-explore')
    assert page.evaluate("[document.querySelector('#nav-explore').getAttribute('aria-current'),document.querySelector('#nav-home').classList.contains('active')]") == ['true', False]
