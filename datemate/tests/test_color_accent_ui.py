"""고른 상태는 한 색. 2026-12-06 색감 피드백(시안 A)은 포인트 색 하나(--hong)였고, 2026-12-25 색 '해 질 녘'에서 그 한 색이 --night(밤하늘)로 바뀌었다.

테마 카드 그라데이션은 그대로 두고, 조건 칩·테마 탭·머리글 메뉴 표시·데이트/여행 손잡이는 --night 바탕에 흰 글자(또는 --night 글자),
이동 수단은 --night 글자와 밑줄. --night 는 여행 모드에서도 같다. 채운 주 행동 단추(추천 단추)는 --brand-primary 바탕에 --on-brand 글자로
고른 상태와 다른 색이다(여행 모드는 바다색). 대비는 흰 글자·--on-brand 모두 4.5:1 이상. 값 검사는 tests/test_palette.py."""

from test_functional_audit import audit_page  # noqa: F401  (pytest fixture)

STYLE = """sel=>{const e=document.querySelector(sel),s=getComputedStyle(e),r=getComputedStyle(document.documentElement);
  return {bg:s.backgroundColor,color:s.color,shadow:s.boxShadow,night:r.getPropertyValue('--night').trim(),
    brand:r.getPropertyValue('--brand-primary').trim(),onBrand:r.getPropertyValue('--on-brand').trim()}}"""


def rgb(value):
    return tuple(int(v) for v in value[value.index('(') + 1 : value.index(')')].split(',')[:3])


def hex_rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def luminance(color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = map(channel, color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_selected_states_use_the_one_night_color(audit_page):
    page, base, errors = audit_page
    nights, brands = set(), set()
    for travel in (False, True):
        if travel:
            page.get_by_role('group', name='추천 모드').get_by_role('button', name='여행').click()
        chip = page.evaluate(STYLE, '#conditions .quick-chip[aria-pressed=true]')
        night = hex_rgb(chip['night'])
        nights.add(night)
        assert rgb(chip['bg']) == night and rgb(chip['color']) == (255, 255, 255), chip
        assert contrast((255, 255, 255), night) >= 4.5
        tab = page.evaluate(STYLE, '.curation-tabs [role=tab][aria-selected=true]')
        assert rgb(tab['bg']) == night and rgb(tab['color']) == (255, 255, 255), tab
        walk = page.evaluate(STYLE, '#conditions .transport-group .quick-chip[aria-pressed=true]')
        assert rgb(walk['color']) == night and 'inset' in walk['shadow'], walk
        nav = page.evaluate(STYLE, 'body > header nav [aria-current=true]')
        assert rgb(nav['color']) == night, nav
        thumb = page.evaluate(STYLE, '.mode-switch .mode-thumb')
        assert rgb(thumb['bg']) == night, thumb
        # 주 행동 단추는 고른 상태와 다른 색(산호·바다색) 위에 --on-brand 글자.
        submit = page.evaluate(STYLE, '#submit-plan')
        brand, on_brand = hex_rgb(submit['brand']), hex_rgb(submit['onBrand'])
        brands.add(brand)
        assert rgb(submit['bg']) == brand and rgb(submit['color']) == on_brand and brand != night, submit
        assert contrast(on_brand, brand) >= 4.5
    assert len(nights) == 1 and len(brands) == 2, (nights, brands)
    page.get_by_role('group', name='추천 모드').get_by_role('button', name='데이트').click()
    assert not errors
