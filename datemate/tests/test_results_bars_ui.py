"""결과 화면 고정 윗줄·휴대폰 아래 막대(2026-11-25 Gemini Canvas 시안, static/plan-results.js syncResultsBars · redesign.css 12)).

- 데스크톱: 윗줄(#results-bar)에 조건 수정하기·조건 칩이 한 줄로 있고(공유 두 단추는 2026-12-29 점검 F5 부터 지도 옆 칸에만), 내려 읽어도 머리글 바로 아래에 붙어 있다.
- 휴대폰: 코스가 있으면 메뉴 바 대신 '지도 보기 / 일정·링크 복사 / 공유 티켓'. 지도 보기 → 지도로 가고 '일정 보기'로 바뀐다. 처음 화면에서는 메뉴 바 그대로.
- 인쇄에는 두 막대의 단추가 나오지 않는다."""
import pytest

from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (pytest fixture)

SHOWN = "s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length>0).length"


def test_desktop_bar_sticks_under_the_header_with_share_and_copy(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    bar = page.locator('#results-bar')
    assert bar.locator('#edit-conditions').is_visible()
    assert bar.locator('#results-meta > *').count() >= 3
    # 2026-12-29 점검 F5: 1400px 이상에서도 윗줄은 한 줄 — 공유 두 단추는 윗줄에서 빼고 지도 옆 칸에만(예전: 윗줄에도).
    assert page.evaluate(SHOWN, '#results-bar-actions button') == 0
    assert [b.inner_text() for b in page.locator('#plan-map-rail .rail-share button').all()] == ['공유 티켓', '일정·링크 복사']
    # 내려 읽어도 머리글 바로 아래(같은 자리)에 붙어 있다.
    # 2026-12-28 iOS 느낌 개편: 윗줄은 머리글에 맞붙은 띠가 아니라 8px 아래 떠 있는 유리 막대다(redesign.css 12)). 같은 자리에 머무는지는 그대로 본다.
    page.locator('#plan-detail .stop').nth(2).evaluate("e=>e.scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    top, header = page.evaluate("[document.querySelector('#results-bar').getBoundingClientRect().top,"
                                "document.querySelector('body>header').getBoundingClientRect().bottom]")
    assert abs(top - header - 8) <= 2, (top, header)
    # 공유 티켓은 오른쪽 패널과 같은 대화상자를 연다.
    page.locator('#plan-map-rail .rail-ticket').click()
    page.wait_for_function("document.querySelector('#dialog')?.open")
    # 휴대폰 아래 막대는 데스크톱에서 보이지 않는다.
    assert page.evaluate(SHOWN, '#results-actionbar') == 0


def test_middle_widths_keep_the_bar_to_one_row_and_the_chips_beside_the_editor(audit_page):
    """801~1399px: 윗줄은 한 줄이고 공유 두 단추는 지도 아래에만 있다. 조건 고치기를 열면 창은 칩 아래 줄에 놓이고 칩은 그대로 보인다(칩 폭이 0 이 되던 문제)."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1280, 'height': 800})
    generate(page)
    wait_for_selected_detail(page)
    box = "s=>{const r=document.querySelector(s).getBoundingClientRect();return {top:r.top,bottom:r.bottom,width:r.width,height:r.height}}"
    for width in (1280, 1024, 820):
        page.set_viewport_size({'width': width, 'height': 800})
        page.wait_for_timeout(200)
        assert page.evaluate(box, '#results-bar')['height'] <= 72, width
        assert page.evaluate(SHOWN, '#results-bar-actions button') == 0
        assert page.evaluate(SHOWN, '.rail-share button') == 2, width
        page.locator('#results-meta button').nth(1).click()
        page.wait_for_selector('#condition-editor:not([hidden])')
        chips, editor = page.evaluate(box, '#results-meta'), page.evaluate(box, '#condition-editor')
        assert chips['width'] > 120, (width, chips)
        assert editor['top'] >= chips['bottom'], (width, chips, editor)
        page.keyboard.press('Escape')
        page.wait_for_selector('#condition-editor', state='hidden')


@pytest.mark.parametrize('width', [390, 320])
def test_phone_shows_map_copy_ticket_bar_instead_of_the_menu_on_results(audit_page, width):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 800})
    # 처음 화면: 메뉴 바, 결과 막대 없음.
    assert page.evaluate("getComputedStyle(document.querySelector('body>header nav')).display") != 'none'
    assert page.evaluate(SHOWN, '#results-actionbar') == 0
    generate(page)
    wait_for_selected_detail(page)
    bar = page.locator('#results-actionbar')
    assert bar.is_visible()
    assert page.evaluate("getComputedStyle(document.querySelector('body>header nav')).display") == 'none'
    assert [b.inner_text() for b in bar.locator('button').all()] == ['지도 보기', '일정·링크 복사', '공유 티켓']
    boxes = [b.bounding_box() for b in bar.locator('button').all()]
    assert len({round(b['y']) for b in boxes}) == 1 and all(b['height'] >= 44 for b in boxes)
    # 윗줄의 공유·복사는 휴대폰에서 숨긴다(아래 막대와 겹치지 않게).
    assert page.evaluate(SHOWN, '#results-bar .results-bar-actions button') == 0
    # 지도 보기 → 지도가 화면에 오고 단추가 '일정 보기'로 바뀐다. 다시 누르면 첫 장소로.
    page.emulate_media(reduced_motion='reduce')
    bar.locator('.results-actionbar-map').click()
    page.wait_for_function("document.querySelector('.results-actionbar-map').innerText.trim()==='일정 보기'")
    bar.locator('.results-actionbar-map').click()
    page.wait_for_function("(()=>{const r=document.querySelector('#plan-detail .stop').getBoundingClientRect();return r.top<innerHeight&&r.bottom>0})()")
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    # 조건 수정하기로 돌아가면(결과가 숨으면) 메뉴 바가 다시 보인다.
    page.locator('#edit-conditions').click()
    page.wait_for_function("getComputedStyle(document.querySelector('body>header nav')).display!=='none'")


def test_print_hides_the_bar_buttons(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 800})
    generate(page)
    wait_for_selected_detail(page)
    page.emulate_media(media='print')
    assert page.evaluate(SHOWN, '#results-actionbar') == 0
    assert page.evaluate(SHOWN, '#results-bar button') == 0


def test_jumping_to_a_section_is_not_hidden_under_the_desktop_bar(audit_page):
    # 고정 윗줄 밑으로 내용이 숨지 않는다(scroll-padding-top 을 윗줄만큼 늘림, redesign.css 12)).
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    page.locator('#plan-detail .stop').nth(2).evaluate("e=>e.scrollIntoView({block:'start'})")
    page.wait_for_timeout(300)
    bar = page.evaluate("document.querySelector('#results-bar').getBoundingClientRect().bottom")
    top = page.locator('#plan-detail .stop').nth(2).bounding_box()['y']
    assert top >= bar - 1, (top, bar)


def test_rail_budget_card_sits_right_under_the_map(audit_page):
    # 오른쪽 패널의 '실시간 예산 · 도보 피로도' 카드는 지도 그림 바로 다음(지도 설명·축제 안내보다 위) — maps.js drawPlanMap(afterCanvas).
    # 테스트 서버에는 네이버 지도 키가 없어 공개 지도(Leaflet)로 바뀌는데, 그때도 같은 자리를 지킨다.
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_function("document.querySelector('#plan-map-rail .plan-map .fallback-plan-map, #plan-map-rail .plan-map .naver-plan-map')")
    page.wait_for_function("""(()=>{const s=document.querySelector('#plan-map-rail .plan-rail-summary');
      return s&&s.previousElementSibling?.matches('.naver-plan-map')})()""")
    assert page.locator('#plan-map-rail .plan-rail-summary').count() == 1
