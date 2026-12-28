"""색 '해 질 녘'(2026-12-25, docs/superpowers/specs/2026-12-25-living-ui-design.md '색' 절)의 값 검사. 브라우저 없이 static/tokens.css 를 읽는다.

(가) 글자·바탕 짝 4.5:1, 표시·입력 테두리 3:1(화면은 하나 — 데이트/여행 스위치와 여행 색은 2026-12-25 에 없앴다).
(나) 분류 6색: 정상·적색맹·녹색맹·청색맹 시뮬레이션(Machado 2009, 선형 sRGB 행렬)에서 가장 가까운 두 색의 OKLab 거리 x100 이 11 이상.
(다) tokens.css 밖의 CSS 에 남은 직접 색 값은 흰색·검정(투명도 포함)뿐. 따로 그리는 곳(404 화면·파비콘·지도·공유 이미지)의 값은 토큰과 같다.
"""
import itertools
import math
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / 'static'
HEX = r'#[0-9A-Fa-f]{6}'


def tokens():
    css = (STATIC / 'tokens.css').read_text(encoding='utf-8')
    root = css[css.index(':root {'):]
    root = root[:root.index('\n}')]
    return dict(re.findall(r'--([\w-]+):\s*(' + HEX + r')\s*;', root))


def linear(color):
    def channel(v):
        v = int(v, 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    color = color.lstrip('#')
    return [channel(color[i:i + 2]) for i in (0, 2, 4)]


def contrast(a, b):
    la, lb = (sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), linear(x))) for x in (a, b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def blend_white(color, alpha):
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(v * (1 - alpha) + 255 * alpha):02X}' for v in rgb)


# Machado 2009(심한 정도 1.0). docs 의 계산 코드(scratchpad pal.py)와 같은 행렬.
CVD = {
    'normal': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    'protan': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
    'deutan': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)),
    'tritan': ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900)),
}


def oklab(rgb):
    r, g, b = rgb
    lms = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
           0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
           0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in lms)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def seen(color, kind):
    rgb = linear(color)
    return oklab([min(1, max(0, sum(a * c for a, c in zip(row, rgb)))) for row in CVD[kind]])


TEXT_ON_BACKGROUNDS = ('ink-primary', 'ink-secondary', 'brand-ink', 'night', 'status-safe', 'status-info', 'status-warn', 'status-danger')
CATEGORIES = ('cafe', 'food', 'exhibition', 'walk', 'activity', 'festival')
# 테마 카드 tone(2026-12-28 iOS 느낌 개편): 예전 그라데이션 카드 열두 색(--card-*, 흰 글자)을 지우고 분류별 옅은 바탕(--cat-*-bg) + 진한 분류 글자로 바꿨다.
TONES = ('food', 'exhibition', 'walk', 'activity', 'festival')


def pairs(t):
    """(글자, 바탕, 기준) 목록. 글자는 4.5, 테두리·점은 3."""
    out = [(fg, bg, 4.5) for fg in TEXT_ON_BACKGROUNDS for bg in ('bg-canvas', 'bg-surface', 'bg-subtle')]
    out += [('on-brand', 'brand-primary', 4.5), ('on-brand', 'brand-primary-hover', 4.5)]
    out += [('#FFFFFF', bg, 4.5) for bg in ('brand-ink', 'brand-hover', 'night', 'night-hover', 'status-danger')]
    out += [('brand-ink', 'brand-soft', 4.5), ('night', 'night-soft', 4.5), ('brand-ink', 'bg-hover', 4.5),
            ('ink-secondary', 'bg-hover', 4.5), ('ink-secondary', 'status-warn-bg', 4.5)]
    out += [(f'status-{s}', f'status-{s}-bg', 4.5) for s in ('safe', 'info', 'warn', 'danger')]
    out += [(f'cat-{c}-ink', f'cat-{c}-bg', 4.5) for c in CATEGORIES] + [('#FFFFFF', f'cat-{c}', 3) for c in CATEGORIES]
    out += [('field-line', bg, 3) for bg in ('bg-surface', 'bg-canvas', 'bg-subtle', 'bg-hover')]
    # 테마 카드: 설명 글(--ink-secondary)도 분류 바탕 위 4.5:1. 밤 tone 은 --night 글자 / --night-soft 바탕(위 줄에 있다).
    out += [('ink-secondary', f'cat-{c}-bg', 4.5) for c in CATEGORIES] + [('ink-secondary', 'night-soft', 4.5)]
    return out


def test_text_and_borders_meet_contrast():
    t = tokens()
    assert not any(name.startswith('travel-') for name in t), '여행 색 토큰은 없앴다'
    fails = []
    for fg, bg, need in pairs(t):
        value = contrast(t.get(fg, fg), t.get(bg, bg))
        if value < need:
            fails.append((fg, bg, round(value, 2), need))
    assert not fails, fails


def test_category_colors_stay_apart_for_color_vision_deficiencies():
    t = tokens()
    worst = min((math.dist(seen(t[f'cat-{a}'], kind), seen(t[f'cat-{b}'], kind)) * 100, kind, a, b)
                for a, b in itertools.combinations(CATEGORIES, 2) for kind in CVD)
    assert worst[0] >= 11, worst
    # 강조 글자(--brand-ink)와 고른 상태(--night)도 적록 색각 이상에서 구분된다.
    assert min(math.dist(seen(t['brand-ink'], k), seen(t['night'], k)) * 100 for k in CVD) >= 11


ALLOWED_LITERALS = re.compile(r'#fff(?:fff)?$|#000(?:000)?$|rgba?\((?:255,255,255|0,0,0)(?:,(?:0?\.\d+|0|1))?\)$', re.I)
# 외부 상표 색(네이버·카카오 표시)을 CSS 에 직접 적어야 하면 여기에 이름과 함께 더한다. 지금은 없다.
BRAND_LITERALS = {}


def test_other_css_files_use_tokens_instead_of_color_literals():
    found = []
    for path in sorted(STATIC.glob('*.css')):
        if path.name == 'tokens.css':
            continue
        css = re.sub(r'/\*.*?\*/', '', path.read_text(encoding='utf-8'), flags=re.S)
        for literal in re.findall(r'#[0-9A-Fa-f]{3,8}\b|(?:rgba?|hsla?)\([^)]*\)', css):
            literal = literal.replace(' ', '')
            if not ALLOWED_LITERALS.match(literal) and literal.upper() not in BRAND_LITERALS.get(path.name, ()):
                found.append(f'{path.name}: {literal}')
    assert not found, found


def test_card_tones_and_drawn_colors_come_from_tokens():
    t = tokens()
    values = {v.upper() for v in t.values()}
    css = (STATIC / 'redesign.css').read_text(encoding='utf-8')
    assert '#curation .curation-card { --tone-bg:var(--cat-cafe-bg); --tone-ink:var(--cat-cafe-ink); --tone-line:var(--cat-cafe);' in css
    for tone in TONES:
        assert f'[data-tone={tone}] {{ --tone-bg:var(--cat-{tone}-bg); --tone-ink:var(--cat-{tone}-ink); --tone-line:var(--cat-{tone}); }}' in css, tone
    assert '[data-tone=night] { --tone-bg:var(--night-soft); --tone-ink:var(--night); --tone-line:var(--night); }' in css
    # 지도·개략도·공유 이미지: 토큰을 읽고, 못 읽을 때의 기본색은 그 토큰의 값과 같다. 그 밖의 직접 색은 흰색뿐.
    for name in ('maps.js', 'place-dialog.js', 'location-picker.js', 'share-card.js'):
        js = (STATIC / name).read_text(encoding='utf-8')
        used = re.findall(r"\(\s*'--([\w-]+)'\s*,\s*'(" + HEX + r")'\s*\)", js)
        used += re.findall(r"getPropertyValue\('--([\w-]+)'\)\.trim\(\)\s*\|\|\s*'(" + HEX + r")'", js)
        assert used, name
        assert all(t[token].upper() == value.upper() for token, value in used), (name, used)
        rest = set(re.findall(r"#[0-9A-Fa-f]{3,6}\b", js)) - {value for _, value in used}
        assert rest <= {'#fff'}, (name, rest)
    # 404 화면은 tokens.css 를 읽지 않으므로 같은 값을 적어 둔다.
    page = (STATIC / 'not-found.html').read_text(encoding='utf-8')
    root = dict(re.findall(r'--([\w-]+):(' + HEX + r')', page))
    same = {'ink': 'ink-primary', 'muted': 'ink-secondary', 'hong': 'brand-ink', 'line': 'line', 'platform': 'bg-canvas',
            'brand-primary': 'brand-primary', 'on-brand': 'on-brand', 'night': 'night',
            # 2026-12-28: 404 화면도 낮 하늘 바탕(공유 화면과 같은 위·가운데 색).
            'sky-top': 'sky-day-top', 'sky-mid': 'sky-day-mid'}
    assert {k: root.get(k) for k in same} == {k: t[v] for k, v in same.items()}
    icon = (STATIC / 'favicon.svg').read_text(encoding='utf-8')
    assert set(c.upper() for c in re.findall(HEX, icon)) <= values | {'#FFFFFF'}


# ── 하늘 단계(2026-12-28 iOS 느낌 개편, static/sky.js · home-stage.css 1)) ──
# 첫 화면 글(큰 제목·부제·설명·휴대폰 머리글)은 하늘 위·가운데 띠(top → mid, 아래 low 띠는 도시·길 자리) 위에 놓인다.
# 밝은 단계(아침·한낮·노을 전)는 --sky-ink·--sky-ink-soft, 어두운 단계(해 질 녘·밤)는 흰 글자 --sky-ink-night·--sky-ink-night-soft.
# 바탕은 top 과 mid 사이 어디든 될 수 있어 둘을 10% 간격으로 섞은 색마다 4.5:1 을 본다.
SKY_STAGES = {'morning': 'light', 'day': 'light', 'golden': 'light', 'dusk': 'dark', 'night': 'dark'}


def mix(a, b, f):
    return '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - f) + int(b[i:i + 2], 16) * f):02X}' for i in (1, 3, 5))


def glass_alpha():
    css = (STATIC / 'tokens.css').read_text(encoding='utf-8')
    return float(re.search(r'--glass-fill:\s*rgba\(255,\s*255,\s*255,\s*([\d.]+)\)', css).group(1))


def test_sky_text_meets_contrast_on_every_stage():
    t = tokens()
    fails = []
    for stage, tone in SKY_STAGES.items():
        inks = ('sky-ink', 'sky-ink-soft') if tone == 'light' else ('sky-ink-night', 'sky-ink-night-soft')
        for step in range(11):
            bg = mix(t[f'sky-{stage}-top'], t[f'sky-{stage}-mid'], step / 10)
            fails += [(stage, ink, bg, round(contrast(t[ink], bg), 2)) for ink in inks if contrast(t[ink], bg) < 4.5]
    assert not fails, fails


def test_text_on_glass_over_the_darkest_sky_meets_contrast():
    """유리(머리글·아래 메뉴·추천 줄)는 흰색 --glass-fill 을 하늘 위에 겹친다. 가장 어두운 하늘(밤 위)에서도 그 위 글자(진한·옅은 잉크)는 4.5:1."""
    t, alpha = tokens(), glass_alpha()
    for stage in SKY_STAGES:
        bg = blend_white(t[f'sky-{stage}-top'], alpha)
        for ink in ('ink-primary', 'ink-secondary'):
            assert contrast(t[ink], bg) >= 4.5, (stage, ink, bg, round(contrast(t[ink], bg), 2))
