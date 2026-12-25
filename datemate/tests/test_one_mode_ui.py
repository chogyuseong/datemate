"""데이트/여행 스위치를 없애고 화면 하나로 합쳤다(2026-12-25 사용자 요청 '데이트/여행 버튼 필요성이 안 느껴져 하나로 합쳐').

- 머리글 오른쪽 스위치(#mode-switch)가 없다. 서버 추천은 원래 두 모드가 같았고, 모드는 화면(색·문구·칩·기본값)에만 있었다.
- 예전에 여행을 골라 localStorage 'datemate-mode'='travel' 이 남은 브라우저도 데이트 화면·기본값으로 열리고, 남은 키는 지운다.
  저장소를 못 쓰는 브라우저(접근하면 오류)에서도 오류 없이 연다(static/header-mode.js 끝).
- 머리글: 빠른 검색 단추가 오른쪽 끝, 가운데 메뉴는 가운데. 320~1920px 에서 가로 넘침·겹침 없고 누르는 높이 44px 이상."""
import re
from pathlib import Path

import pytest

from test_functional_audit import DATE_SHIFT, audit_page, fixed_morning  # noqa: F401  (pytest fixture)

STATIC = Path(__file__).resolve().parents[1] / 'static'
DATE_CHIPS = ['비 오는 날 성수 실내', '퇴근 후 한남 3시간', '강릉 커피거리 드라이브', '어색함 없는 서촌 소개팅']
DATE_PLACEHOLDER = '예: 비 오는 날 성수에서 덜 걷고 분위기 좋은 저녁 코스'
FIELDS = "['start','end','count','max_leg','stay_minutes'].map(n=>form.elements[n].value).concat([form.elements.include_meal.checked])"
SCREEN = """()=>({switches:document.querySelectorAll('#mode-switch,.mode-switch,header [data-mode]').length,
  travel:document.body.classList.contains('mode-travel'),mode:document.documentElement.dataset.mode??null,
  h1:document.querySelector('.hero-copy h1').textContent,description:document.querySelector('.hero-copy .hero-description').textContent,
  chips:[...document.querySelectorAll('#hero-quick button')].map(b=>b.textContent),
  placeholder:form.elements.request.placeholder,
  brand:getComputedStyle(document.documentElement).getPropertyValue('--brand-primary').trim().toUpperCase(),
  tab:document.querySelector('.curation-tabs [role=tab][aria-selected=true]')?.id})"""


def date_screen(page):
    screen = page.evaluate(SCREEN)
    assert screen == {'switches': 0, 'travel': False, 'mode': None, 'h1': '어디서 만날까요?',
                      'description': '지역·시간·예산만 정하면, 동선과 비용까지 계산된 하루 코스 3개를 비교해요.',
                      'chips': DATE_CHIPS, 'placeholder': DATE_PLACEHOLDER, 'brand': '#FC656D',
                      'tab': 'curation-tab-situation'}, screen


def test_there_is_no_mode_switch_and_the_date_screen_is_the_only_screen(audit_page):
    page, _, errors = audit_page
    date_screen(page)
    assert page.get_by_role('group', name='추천 모드').count() == 0
    assert not errors


def test_a_saved_travel_choice_opens_the_date_screen_and_is_forgotten(audit_page):
    page, base, errors = audit_page
    page.evaluate("localStorage.clear()")
    page.reload(wait_until='networkidle')
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')")
    clean = page.evaluate(FIELDS)
    page.evaluate("localStorage.setItem('datemate-mode','travel');localStorage.setItem('datemate-other','keep')")
    page.reload(wait_until='networkidle')
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')")
    date_screen(page)
    # 하루 여행 기본값(10:00~20:00 · 5곳 · 60분 · 75분)이 아니라 데이트 기본값 그대로.
    assert page.evaluate(FIELDS) == clean
    assert page.evaluate("localStorage.getItem('datemate-mode')") is None
    assert page.evaluate("localStorage.getItem('datemate-other')") == 'keep', '다른 키는 건드리지 않는다'
    page.evaluate("localStorage.removeItem('datemate-other')")
    assert not errors


def test_a_browser_without_storage_opens_without_errors(audit_page):
    page, base, _ = audit_page
    other = page.context.browser.new_page(viewport={'width': 390, 'height': 844}, bypass_csp=True, timezone_id='Asia/Seoul')
    errors = []
    other.on('pageerror', lambda error: errors.append(str(error)))
    other.add_init_script(DATE_SHIFT % round(1000 * (fixed_morning().timestamp() - __import__('time').time())))
    other.add_init_script("Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('blocked','SecurityError')}})")
    other.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
    other.goto(base + '/', wait_until='networkidle')
    other.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')")
    date_screen(other)
    other.close()
    assert not [e for e in errors if 'header-mode' in e or 'datemate-mode' in e or 'SecurityError' in e], errors


def test_no_travel_mode_code_is_left():
    # 없앤 기능의 이름이 화면 코드에 남지 않는다(죽은 코드·틀린 주석). 없앤 까닭과 예전 키 지우기를 적은 한 곳(header-mode.js)만
    # 'datemate-mode' 와 '데이트/여행' 낱말을 쓴다.
    names = re.compile(r"mode-switch|mode-travel|mode-thumb|data-mode=\"?(?:date|travel)|--travel-|accent-travel|TRIP_DEFAULTS|HERO_QUICK_STARTS_TRAVEL|syncRequestPlaceholder|renderHeroQuick\(mode")
    words = re.compile(r"datemate-mode|데이트/여행|데이트 / 여행|여행 모드")
    found = []
    for path in sorted(STATIC.glob('*')):
        if path.suffix not in ('.js', '.css', '.html'):
            continue
        text = path.read_text(encoding='utf-8')
        found += [f'{path.name}: {m}' for m in names.findall(text)]
        if path.name != 'header-mode.js':
            found += [f'{path.name}: {m}' for m in words.findall(text)]
    assert not found, found


@pytest.mark.parametrize('width,height', [(320, 700), (390, 844), (768, 1024), (1024, 768), (1366, 768), (1920, 1080)])
def test_header_keeps_search_at_the_right_end_and_the_menu_centered(audit_page, width, height):
    page, _, _ = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    page.wait_for_timeout(300)
    info = page.evaluate("""()=>{const h=document.querySelector('body > header'),hb=h.getBoundingClientRect(),cs=getComputedStyle(h);
      const shown=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
      const nav=h.querySelector('nav'),fixed=getComputedStyle(nav).position==='fixed';
      const items=[...h.children].filter(e=>shown(e)&&!e.classList.contains('nav-indicator')&&!(e===nav&&fixed)).map(e=>{const b=e.getBoundingClientRect();return {id:e.id||e.className,l:b.left,r:b.right,t:b.top,b:b.bottom}});
      let overlap=[];for(let i=0;i<items.length;i++)for(let j=i+1;j<items.length;j++){const a=items[i],b=items[j];if(a.l<b.r-.5&&b.l<a.r-.5&&a.t<b.b-.5&&b.t<a.b-.5)overlap.push([a.id,b.id]);}
      const q=document.getElementById('quick-search-open').getBoundingClientRect(),n=nav.getBoundingClientRect();
      const rightmost=Math.max(...items.map(i=>i.r));
      const touch=[...h.querySelectorAll('a,button')].filter(shown).map(e=>[e.id||e.className,e.getBoundingClientRect().height]).filter(x=>x[1]<44);
      return {overflow:document.documentElement.scrollWidth-innerWidth,overlap,touch,fixed,
        searchIsRightmost:Math.abs(q.right-rightmost)<1,searchToEdge:hb.right-parseFloat(cs.paddingRight)-q.right,
        navOffset:(n.left+n.right)/2-innerWidth/2,inside:items.every(i=>i.l>=0&&i.r<=innerWidth)}}""")
    assert info['overflow'] <= 0 and info['inside'] and not info['overlap'], info
    assert not info['touch'], info
    assert info['searchIsRightmost'] and abs(info['searchToEdge']) <= 1, info
    if not info['fixed']:
        # 넓은 화면: 메뉴가 화면 가운데(로고와 검색 단추 폭 차이의 절반 안쪽).
        assert abs(info['navOffset']) <= 24, info
