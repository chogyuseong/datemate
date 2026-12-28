"""2026-11-25 사용자 시안(Downloads/screencapture-gemini-*.png) 반영: 머리글 메뉴 표시·테마 카드 글자 대비(데이트/여행 스위치는 2026-12-25 에 없앴다,
카드 색은 2026-12-28 iOS 느낌 개편에서 옅은 분류 바탕 + 진한 글자로 바꿨다).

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


def test_card_text_stays_readable_on_every_card_tone(audit_page):
    # 2026-12-28 iOS 느낌 개편: 흰 글자 그라데이션 카드 → 분류별 옅은 바탕(--tone-bg) 위 진한 분류 글자(제목·배지·태그)와 설명(--ink-secondary).
    # 배지·태그는 흰 알약 위 분류 글자. 화면에 그려진 색으로 4.5:1 을 본다(예전: 흰 글자가 그라데이션 세 색과 배지 위 4.5:1).
    page, _, _ = audit_page
    cards = page.evaluate("""()=>[...document.querySelectorAll('#curation .curation-card')].map(c=>{const st=e=>e&&getComputedStyle(e);
      const s=st(c),mood=st(c.querySelector('.curation-mood')),copy=st(c.querySelector('.curation-copy')),badge=st(c.querySelector('.curation-badge'));
      return {tone:c.dataset.tone,bg:s.backgroundColor,mood:mood&&mood.color,copy:copy&&copy.color,badge:badge&&[badge.color,badge.backgroundColor]}})""")
    # 2026-12-25: 두 탭 열두 장(동네 카드 다섯 장은 없앴다).
    assert len(cards) == 12 and all(c['tone'] for c in cards), cards

    def rgb(text):
        return tuple(int(float(v)) for v in text[text.index('(') + 1:text.index(')')].split(',')[:3])

    for card in cards:
        assert rgb(card['bg']) != (255, 255, 255), card
        for fg in (card['mood'], card['copy']):
            assert fg and contrast(rgb(fg), rgb(card['bg'])) >= 4.5, card
        if card['badge']:
            assert contrast(rgb(card['badge'][0]), rgb(card['badge'][1])) >= 4.5, card


# 태그 → 그 태그가 약속하는 값(theme-cards.js values). 태그를 더하면 여기에도 더한다.
TAG_VALUES = {
    '#식사 포함': lambda v: v.get('include_meal') is True,
    '#음식 우선': lambda v: v.get('priority') == 'food',
    '#문화·예술': lambda v: '문화·예술' in v.get('themes', []),
    '#카페·휴식': lambda v: {'카페·미식', '휴식·힐링'} <= set(v.get('themes', [])),
    '#체험·제작': lambda v: '체험·제작' in v.get('themes', []),
    '#오락·놀이': lambda v: '오락·놀이' in v.get('themes', []),
    '#레저·활동': lambda v: '레저·활동' in v.get('themes', []),
    '#산책·풍경': lambda v: '산책·풍경' in v.get('themes', []),
    '#예약 필요한 곳 포함': lambda v: v.get('reservation') is True,
    '#장소당 120분': lambda v: v.get('stay_minutes') == 120,
    '#14:00~17:00': lambda v: (v.get('start'), v.get('end')) == ('14:00', '17:00'),
    '#18:30~21:30': lambda v: (v.get('start'), v.get('end')) == ('18:30', '21:30'),
    '#2곳': lambda v: v.get('count') == 2,
    '#도보 15분 이하': lambda v: v.get('max_walk') == 15,
    '#도보 10분 이하': lambda v: v.get('max_walk') == 10,
    '#구간 이동 10분까지': lambda v: v.get('max_leg') == 10,
    '#실내만': lambda v: v.get('setting') == 'indoor',
    '#1인 10만 원까지': lambda v: v.get('budget_per_person') == 100000,
    '#1인 3만 원까지': lambda v: v.get('budget_per_person') == 30000,
}


def test_card_tags_match_the_filled_conditions(audit_page):
    page, _, _ = audit_page
    # 태그가 약속한 조건을 실제로 채우는지(카드 열두 장 모두). 1인 예산은 simple-form.js BUDGET_TIERS 의 값만 쓴다.
    themes = page.evaluate("ALL_THEMES.map(t=>({key:t.key,tags:t.tags,values:t.values}))")
    assert len(themes) == 12
    for theme in themes:
        for tag in theme['tags']:
            assert tag in TAG_VALUES and TAG_VALUES[tag](theme['values']), (theme['key'], tag, theme['values'])
        if 'budget_per_person' in theme['values']:
            assert theme['values']['budget_per_person'] in (30000, 60000, 100000, 150000), theme
    values = {t['key']: t['values'] for t in themes}
    # 2026-12-06 활동 테마를 둘로: 공방은 체험·제작, 놀이는 오락·놀이·레저·활동(볼링).
    assert values['craft']['themes'][0] == '체험·제작'
    assert values['play']['themes'][:2] == ['오락·놀이', '레저·활동'] and not values['play'].get('reservation')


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
    assert page.get_by_role('tab', name='하고 싶은 것').get_attribute('aria-selected') == 'true'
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
