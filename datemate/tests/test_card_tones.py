"""테마 카드 색(tone)은 한 탭에 함께 보이는 여섯 장끼리 서로 달라야 한다(2026-12-07 규칙). 2026-12-25 두 탭 열두 장은 모두 다른 색을 쓴다
(계절 카드는 없앴다). 2026-12-28 부터는 분류 색 일곱 가지라 한 탭 안에서만 다르다. 글자 대비는 tests/test_redesign_mockup_ui.py."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / 'static'


def tones():
    js = (STATIC / 'theme-cards.js').read_text(encoding='utf-8')
    do = js[js.index('const DO_THEMES'):js.index('const MEET_THEMES')]
    meet = js[js.index('const MEET_THEMES'):js.index('const ALL_THEMES')]
    return re.findall(r"tone:'([a-z]+)'", do), re.findall(r"tone:'([a-z]+)'", meet)


def test_cards_shown_together_never_share_a_tone():
    do, meet = tones()
    assert len(do) == 6 and len(meet) == 6
    for shown in (do, meet):
        assert len(set(shown)) == len(shown), shown
    # 2026-12-28 iOS 느낌 개편: tone 이 그라데이션 열두 가지에서 분류 색 일곱 가지(cafe·food·exhibition·walk·activity·festival·night)로 바뀌어
    # 두 탭 사이에는 같은 분류 색이 다시 나온다(한 탭 여섯 장끼리는 여전히 모두 다르다). 일곱 색을 모두 쓴다.
    assert set(do + meet) == {'cafe', 'food', 'exhibition', 'walk', 'activity', 'festival', 'night'}, (do, meet)


def test_every_card_tone_has_colors():
    css = (STATIC / 'redesign.css').read_text(encoding='utf-8')
    do, meet = tones()
    for tone in set(do) | set(meet):
        # cafe 는 카드 기본 색(#curation .curation-card 의 --cat-cafe-*)이라 따로 [data-tone=cafe] 규칙이 없다(2026-12-28).
        assert f'[data-tone={tone}]' in css or (tone == 'cafe' and '--tone-bg:var(--cat-cafe-bg)' in css), tone
