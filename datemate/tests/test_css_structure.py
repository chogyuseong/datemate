"""CSS 파일 구성이 다시 덧칠 구조로 돌아가지 않게 막는 검사 (CSS 정리 5-7, docs/css-consolidation-plan-2026-11-18.md).

브라우저 없이 static/*.css 와 html 의 <link> 만 읽는다. 무엇을 막는지:
1. 화면마다 읽는 CSS 파일과 순서가 정해진 목록과 같다. 순서가 바뀌면 같은 명시도의 규칙끼리 이기는 쪽이 바뀌므로,
   파일을 더하거나 옮길 때는 css_snapshot 비교로 계산값을 확인한 뒤 이 목록을 함께 고친다.
2. 부품 파일(results·home·place-photos·plan-map)에 있는 선택자를 공통 테마 파일(style·shell·readability·line)에 다시 쓰지 않는다.
   예외는 style.css 인쇄 구역의 '#results 의 다른 자식 숨김' 같은 화면 전체 목록뿐이다(ALLOWED_PRINT_SHARED).
3. !important 개수가 파일마다 지금보다 늘지 않는다(IMPORTANT_LIMITS). 줄었으면 그 숫자로 낮춘다(상한을 내리는 쪽으로만 고친다).
4. 새로 만든 파일은 맨 앞 주석에 맡는 범위를 적어 둔다.
고칠 때: 목록·숫자를 바꾸는 커밋에는 이유를 적는다. 상한을 올려야 한다면 왜 !important 가 필요한지 그 규칙 옆 주석에 남긴다.
"""
import re
from collections import Counter

from app.config import ROOT

STATIC = ROOT / 'static'

# 화면별 CSS 순서(5-5 기준). 홈·피드백은 shell.css(예전 selle·calm·editorial·clarity)를 읽고, 공유·관리 화면은 읽지 않는다.
# 2026-11-26: tokens.css(디자인 토큰, 변수만)를 style.css 바로 뒤에 모든 화면이 읽는다.
PAGE_STYLESHEETS = {
    # 2026-12-28 iOS 느낌 개편 1차: material.css(유리·묶음 목록·세그먼트·겹쳐 올라오는 판, 토큰 바로 뒤 — 부품보다 먼저 읽어 부품이 덮는다).
    'index.html': ['style.css', 'tokens.css', 'material.css', 'location-picker.css', 'shell.css', 'readability.css', 'line.css',
                   'home.css', 'results.css', 'place-photos.css', 'plan-map.css', 'server-wake.css', 'redesign.css',
                   # 2026-12-25 화면 개편 Task 3: 결과 흐름 층(코스 탭 줄·장소 카드 '더보기'·등장 효과·기다리는 장면). redesign.css 뒤에 읽어 덮는다.
                   'results-flow.css',
                   'home-stage.css', 'motion.css'],
    # 2026-12-28 iOS 느낌 개편(창·피드백 머리글): 피드백 화면 머리글도 첫 화면과 같은 유리(header.glass)라 material.css 를 tokens.css 바로 뒤에 읽는다.
    'feedback.html': ['style.css', 'tokens.css', 'material.css', 'shell.css', 'readability.css', 'feedback.css', 'line.css', 'redesign.css'],
    'feedback-admin.html': ['style.css', 'tokens.css', 'readability.css', 'feedback.css', 'line.css'],
    # 2026-12-28 iOS 느낌 개편(공유 화면): material.css(진행 고리·안내 말풍선의 유리)를 첫 화면처럼 tokens.css 바로 뒤에 읽는다.
    'shared.html': ['style.css', 'tokens.css', 'material.css', 'readability.css', 'line.css', 'shared.css', 'server-wake.css'],
}
COMPONENT_FILES = ('results.css', 'home.css', 'place-photos.css', 'plan-map.css')
THEME_FILES = ('style.css', 'shell.css', 'readability.css', 'line.css')
# style.css 인쇄 구역의 화면 전체 숨김·쪼개짐 방지 목록에 남겨 둔 부품 선택자(부품 파일과 겹쳐도 된다).
ALLOWED_PRINT_SHARED = {'#festival-origin-note', '#festival-section', '#plan-detail', '.meal-suggestions', '.more-restaurants',
                        '.parking-panel', '.plan-card .stats'}
# 2026-11-19 5-7 기준 파일별 !important 개수 상한(주석 안 글자는 세지 않음). 합계 318, 정리 전 326. 늘리지 말 것.
IMPORTANT_LIMITS = {
    # 2026-12-28 iOS 느낌 개편 1차: 어느 JS·HTML 에도 없는 클래스(.hero-photo·.quick-summary*·.photo-choices·.leisure-choices·.option-heading 등)의
    # 죽은 규칙을 지워 shell 32 → 31, home 76 → 49(2차 보완에서 상세 조건 흰 상자 규칙 9개를 지워 → 40), results 112 → 101, place-photos 27 → 22.
    # 2026-12-28 iOS 느낌 개편(창·알림): 대화상자 닫기 단추의 흰 사각 규칙(!important 3개)을 지우고 shell.css 대화상자 규칙으로 모아 line 36 → 33.
    'style.css': 4, 'shell.css': 31, 'readability.css': 1, 'line.css': 33, 'home.css': 40, 'results.css': 101,
    'place-photos.css': 22, 'plan-map.css': 9, 'shared.css': 1, 'location-picker.css': 0, 'feedback.css': 0,
    'server-wake.css': 0,
    # 2026-12-28 공유 화면 iOS 느낌 개편: 공유 화면에 없는 #festival-origin-note(축제 기준 안내) 규칙의 !important 2개를 지워 shared 3 → 1.
    # 리디자인 층(2026-11-24): !important 없이 뒤에 읽어 덮는다. line.css 는 휴대폰 메뉴 규칙 3개를 지워 39 → 36.
    # 2026-11-25 시안 결과 화면: results.css 장소 번호 동그라미의 !important 2개를 빼 112(색은 redesign.css 10)).
    # 2026-11-25 시안 코스 만들기 폼: home.css 의 빠른 칩(.quick-chip) 규칙 12개를 !important 없이 고쳐(칩 색은 redesign.css 9) 88 → 76.
    'redesign.css': 0,
    'results-flow.css': 0,
    # 2026-12-25 화면 개편(첫 화면 무대·3단계 폼 home-stage.css, 움직임 motion.css): redesign.css 뒤에 읽어 !important 없이 덮는다.
    'home-stage.css': 0, 'motion.css': 0,
    # 2026-12-28 iOS 느낌 개편 1차(유리·묶음 목록 등 재료 material.css): !important 없음.
    'material.css': 0,
}
NEW_FILES = ('results.css', 'home.css', 'place-photos.css', 'plan-map.css', 'shell.css', 'shared.css', 'redesign.css',
             'results-flow.css', 'home-stage.css', 'motion.css', 'material.css')


def _without_comments(text):
    return re.sub(r'/\*.*?\*/', '', text, flags=re.S)


def _rules(text, context=()):
    """(@media 문맥, 선택자) 를 차례로 낸다. @media·@supports 안은 들어가서 읽고, @keyframes 등은 건너뛴다."""
    index = 0
    while True:
        start = text.find('{', index)
        if start < 0:
            return
        depth, end = 1, start + 1
        while depth:
            depth += {'{': 1, '}': -1}.get(text[end], 0)
            end += 1
        head = text[index:start].strip()
        while head.startswith('@import'):
            head = head.split(';', 1)[1].strip()
        if head.startswith(('@media', '@supports')):
            yield from _rules(text[start + 1:end - 1], context + (head,))
        elif not head.startswith('@'):
            yield context, head
        index = end


def _selectors(head):
    parts, depth, current = [], 0, ''
    for char in head:
        depth += {'(': 1, ')': -1, '[': 1, ']': -1}.get(char, 0)
        if char == ',' and depth == 0:
            parts.append(current)
            current = ''
        else:
            current += char
    parts.append(current)
    return [re.sub(r'\s*([>+~])\s*', r'\1', ' '.join(part.split())) for part in parts if part.strip()]


def _linked_stylesheets(page):
    html = (STATIC / page).read_text(encoding='utf-8')
    return re.findall(r'<link rel="?stylesheet"? href="?/static/([\w.-]+\.css)', html)


def test_each_page_loads_the_expected_stylesheets_in_order():
    for page, expected in PAGE_STYLESHEETS.items():
        assert _linked_stylesheets(page) == expected, page


def test_component_selectors_are_not_written_again_in_theme_files():
    component = set()
    for name in COMPONENT_FILES:
        for _, head in _rules(_without_comments((STATIC / name).read_text(encoding='utf-8'))):
            component.update(_selectors(head))
    clashes = []
    for name in THEME_FILES:
        for context, head in _rules(_without_comments((STATIC / name).read_text(encoding='utf-8'))):
            in_print = any('print' in item for item in context)
            for selector in _selectors(head):
                if selector in component and not (name == 'style.css' and in_print and selector in ALLOWED_PRINT_SHARED):
                    clashes.append(f'{name}: {selector}')
    assert not clashes, '부품 파일의 선택자가 공통 테마 파일에 다시 있음 (부품 파일에서 고칠 것): ' + ', '.join(clashes)


def test_important_count_does_not_grow():
    counts = Counter()
    for path in STATIC.glob('*.css'):
        counts[path.name] = len(re.findall(r'!\s*important', _without_comments(path.read_text(encoding='utf-8'))))
    over = {name: count for name, count in counts.items() if count > IMPORTANT_LIMITS.get(name, 0)}
    assert not over, f'!important 가 상한보다 많음(상한은 IMPORTANT_LIMITS): {over}'


def test_new_files_explain_their_scope_at_the_top():
    for name in NEW_FILES:
        text = (STATIC / name).read_text(encoding='utf-8').lstrip()
        assert text.startswith('/*'), name
        header = text[:text.index('*/')]
        assert len(header) > 200 and '정리' in header, name
