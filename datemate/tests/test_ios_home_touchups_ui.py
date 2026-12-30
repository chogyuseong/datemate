"""2026-12-28 iOS 느낌 개편 — 첫 화면 잔손질. 실제 브라우저.

- 휴대폰: 추천 줄(.plan-submit-bar)이 아래에 붙어 있으면 줄 위부터 화면 아래까지 바탕색 그라데이션(줄의 ::after)이 깔려 뒤 글자가 비치지 않는다.
  처음 연 상태·'언제'를 펼친 상태처럼 스크롤 없이 폼 높이가 바뀌어도 붙음(html.plan-bar-stuck)을 다시 잰다(header-mode.js 3)).
- 360px 에서도 '지도에서 고르기'·'내 위치 찾기' 단추 글은 한 줄.
- 바로 시작 칩을 누른 뒤의 안내(#preset-tags)는 코스 만들기 흰 묶음 안의 한 줄(회색 상자·왼쪽 막대 없음). 같은 뜻의 #parse-notice 는 화면 읽기용으로만.
"""
import pytest

from test_functional_audit import audit_page  # noqa: F401

STUCK = """()=>{const bar=document.querySelector('#conditions .plan-submit-bar'),after=getComputedStyle(bar,'::after'),b=bar.getBoundingClientRect();
  return {stuck:document.documentElement.classList.contains('plan-bar-stuck'),content:after.content,image:after.backgroundImage,
    reach:b.bottom+parseFloat(after.bottom)*-1>=innerHeight-1,barBottom:b.bottom,vh:innerHeight};}"""


@pytest.mark.parametrize('width,height', [(360, 740), (390, 844)])
def test_phone_bar_has_a_solid_backdrop_down_to_the_screen_bottom(audit_page, width, height):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    page.goto(base, wait_until='networkidle')
    page.wait_for_function("document.documentElement.classList.contains('plan-bar-stuck')")
    first = page.evaluate(STUCK)
    assert first['stuck'] and first['content'] != 'none' and 'gradient' in first['image'] and first['reach'], first
    page.locator('.plan-step[data-step="when"] .plan-step-head').click()
    page.wait_for_timeout(700)
    opened = page.evaluate(STUCK)
    assert opened['stuck'] and opened['content'] != 'none' and opened['reach'], opened
    assert page.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth') == 0
    assert not errors, errors


def test_locate_buttons_stay_on_one_line_at_360(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 360, 'height': 740})
    page.goto(base, wait_until='networkidle')
    lines = page.evaluate("""()=>[...document.querySelectorAll('#conditions .locate-button')].map(b=>{
      const r=document.createRange();r.selectNodeContents(b);const tops=new Set([...r.getClientRects()].filter(x=>x.width>1).map(x=>Math.round(x.top/4)));
      const box=b.getBoundingClientRect();return {text:b.textContent.trim(),lines:tops.size,h:box.height,w:box.width,over:b.scrollWidth>b.clientWidth+1};})""")
    assert len(lines) == 2 and any('지도에서 고르기' in item['text'] for item in lines), lines
    for item in lines:
        assert item['lines'] == 1 and not item['over'] and item['h'] >= 44, lines


def test_theme_notice_is_one_group_inside_the_white_card(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(base, wait_until='networkidle')
    page.locator('#hero-quick button').nth(1).click()
    page.wait_for_function("!document.getElementById('preset-tags')?.hidden&&document.getElementById('parse-notice').textContent.trim()")
    state = page.evaluate("""()=>{const tags=document.getElementById('preset-tags'),note=document.getElementById('parse-notice'),
      card=document.getElementById('conditions').getBoundingClientRect(),t=tags.getBoundingClientRect(),cs=getComputedStyle(tags),ns=getComputedStyle(note);
      return {inside:t.left>=card.left-1&&t.right<=card.right+1,bg:cs.backgroundColor,left:cs.borderLeftWidth,radius:cs.borderTopLeftRadius,
        noteW:note.getBoundingClientRect().width,noteLeft:ns.borderLeftWidth,noteText:note.textContent.trim().length};}""")
    assert state['inside'] and state['bg'] in ('rgba(0, 0, 0, 0)', 'transparent') and state['left'] == '0px' and state['radius'] == '0px', state
    # 해석 안내는 지우지 않고 화면 읽기용으로 남는다(보이는 막대 띠만 없앤다).
    assert state['noteText'] > 0 and state['noteW'] <= 1 and state['noteLeft'] == '0px', state
    assert not errors, errors
