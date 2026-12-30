"""추천 결과 화면 디자인 점검 10건(2026-12-29, datemate/.impeccable/critique/ 의 F1~F10)을 지키는 테스트.

F1 '이 코스로 결정'은 접힘 밖, 일정(귀가 칸 포함) 바로 아래 하나뿐. 공유 링크·카드·취소·인쇄는 접힘 안. 인쇄에는 결정 상자가 나오지 않는다.
F2 넓힌 조건은 항목마다 끝맺은 한 줄(목록). 4개 이상이면 첫째·마지막과 '그 밖에 N가지', 전부는 접힘 안. 예전 문구도 문장으로 보인다.
F3 공유 행동 이름은 '일정·링크 복사'·'공유 티켓' 둘. 산호색은 '일정·링크 복사'와 '이 코스로 결정'에만.
F4 display:flex 인 접힘 제목에도 펼침 화살표(::after)가 있고 열리면 방향이 바뀐다.
F5 1440·1920px 에서 따라다니는 윗줄은 한 줄.
F6 결과 수는 제목 하나, 완료 안내는 눈에서만 숨김(화면 읽기 그대로), 기준 표시 하나, 영업시간 안내 한 번(접히지 않은 곳). 0개·실패 안내는 보인다.
F7 휴대폰 조건 칩 줄이 넘치면 남은 쪽 끝을 흐리게, 끝까지 밀면 사라짐. Tab 으로 모든 칩에 가고 가려지지 않는다.
F8 '혹시 늦어지셨나요?'는 방문일이 오늘(한국 날짜)이거나 이미 켜 둔 경우만 일정 위, 그 밖에는 일정 아래.
F9 지도가 안 뜰 때 개발자용 말은 화면에 없고 console 에만.
F10 1440×900·1366×768 지도 옆 칸에서 공유 두 단추와 예산·도보 숫자가 칸 안 스크롤 없이 보이고 지도는 240px 이상.
그리고 첫 장소가 예전(1440px 1,560px · 390px 1,604px)보다 눈에 띄게 위에서 시작한다."""
import pytest

from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (pytest fixture)

CORAL = 'rgb(252, 101, 109)'  # tokens.css --brand-primary(#FC656D)
VISIBLE = "e=>!!e&&e.checkVisibility({opacityProperty:true,visibilityProperty:true})&&e.getBoundingClientRect().width>2"


def first_visit(page, base, width, height):
    """conftest 의 '미리 펼침'을 끄고 첫 방문처럼(접힘 모두 닫힘) 연 뒤 데모 코스를 만든다."""
    page.evaluate("sessionStorage.setItem('datemate-test-folds','default');localStorage.clear()")
    page.set_viewport_size({'width': width, 'height': height})
    page.goto(base, wait_until='networkidle')
    page.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')&&DatemateLater.loaded")
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_timeout(600)


def test_f1_decision_sits_outside_the_fold_right_under_the_schedule(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 1440, 900)
    info = page.evaluate(f"""()=>{{const vis={VISIBLE},boxes=[...document.querySelectorAll('.planning-decision')],box=boxes[0];
      const prev=box?.previousElementSibling,fold=document.querySelector('#plan-detail .plan-more');
      return {{count:boxes.length,visible:vis(box),inFold:Boolean(box?.closest('details')),prev:prev?.className,
        afterStops:Boolean([...document.querySelectorAll('#plan-detail .stop')].at(-1).compareDocumentPosition(box)&4),
        beforeFold:Boolean(box.compareDocumentPosition(fold)&4),confirm:vis([...box.querySelectorAll('button')].find(b=>b.textContent.trim()==='이 코스로 결정')),
        foldOpen:fold.open,foldButtons:[...fold.querySelectorAll('.plan-share button')].map(b=>b.textContent.trim()),
        hint:fold.querySelector('.plan-more-hint').textContent}}}}""")
    assert info['count'] == 1 and info['visible'] and not info['inFold'], info
    assert info['prev'] == 'return-home-card' and info['afterStops'] and info['beforeFold'], info
    assert info['confirm'], info
    # 나머지 공유 단추는 접힘 안 그대로, 접힘 설명은 실제 내용(공유·인쇄)과 맞는다 — 결정은 더 이상 그 안에 없다.
    assert not info['foldOpen'], info
    assert info['foldButtons'] == ['일정·링크 복사', '공유 링크 복사', '코스 카드 저장', '공유 취소', '인쇄 / PDF'], info
    assert '결정' not in info['hint'] and '공유' in info['hint'] and '인쇄' in info['hint'], info
    page.emulate_media(media='print')
    assert not page.evaluate(f"({VISIBLE})(document.querySelector('.planning-decision'))")
    assert errors == []


OLD_MESSAGES = ['선택한 데이트 분류 외의 활동까지 확대', '예약이 필요한 장소도 방문 전 확인 후보로 포함',
                '식사 코스 필수 구성 대신 별도 주변 식당으로 안내', '자유 입력의 활동 선호를 넓혀 검색 (제외 요청 유지)',
                '구간 이동 제한 30분 → 45분']


def test_f2_widened_conditions_are_finished_lines_with_the_rest_counted(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 390, 844)
    page.evaluate("""m=>{plans[0].search_adjustments={messages:m,attempts:[{step:1}],differences:[]};selected=plans[0];renderResults();renderDetail();}""",
                  OLD_MESSAGES)
    notice = page.locator('#results > .condition-differences')
    shown = notice.locator('.condition-summary li').all_inner_texts()
    # 4개 이상: 첫째·마지막 두 줄과 나머지 수. 줄마다 끝맺은 문장(예전 문구도).
    assert len(shown) == 2, shown
    assert shown == ['선택한 데이트 분류 외의 활동까지 확대했어요.', '구간 이동 제한 30분 → 45분으로 늘렸어요.'], shown
    assert '그 밖에 3가지' in notice.locator('.condition-summary').inner_text()
    # 붙어 읽히던 예전 모양('…후보로 포함 식사 코스…')이 없다.
    assert '포함 식사' not in notice.inner_text()
    notice.locator('details.condition-more > summary').click()
    every = notice.locator('details.condition-more .adjustment-list li').all_inner_texts()
    assert len(every) == 5 and all(line.endswith('.') for line in every), every
    assert '식사 코스 필수 구성 대신 별도 주변 식당으로 안내해요.' in every
    assert '자유 입력의 활동 선호를 넓혀 검색했어요(제외 요청은 지켰어요).' in every
    # 3개 이하는 모두 보이고 '그 밖에' 줄이 없다.
    page.evaluate("""m=>{plans[0].search_adjustments.messages=m;renderResults();}""", OLD_MESSAGES[:3])
    assert notice.locator('.condition-summary li').count() == 3
    assert notice.locator('.adjustment-more').count() == 0
    assert errors == []


def test_f2_server_step_labels_are_finished_sentences():
    from app.models import Conditions
    from app.search_relaxation import relaxation_steps
    c = Conditions(mode='real', region='서울', visit_date='2026-10-24', start='11:00', end='19:00', people=2, budget=50000,
                   transport='walk', count=4, themes=['문화·예술'], setting='indoor', max_walk=20, trust_mode='operating_sources')
    labels = [history[-1] for _, history, _ in relaxation_steps(c)]
    assert len(labels) >= 10, labels
    for label in labels:
        assert label.endswith('.') and ('요.' in label or '요).' in label), label


def test_f3_share_actions_have_two_names_and_coral_only_for_copy_and_decision(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 1440, 900)
    page.wait_for_selector('#plan-map-rail .rail-share button')
    rail = page.evaluate("""()=>[...document.querySelectorAll('#plan-map-rail .rail-share button')].map(b=>[b.textContent.trim(),getComputedStyle(b).backgroundColor,b.title])""")
    assert [r[0] for r in rail] == ['공유 티켓', '일정·링크 복사'], rail
    assert rail[0][1] != CORAL and rail[1][1] == CORAL, rail
    assert '24시간' in rail[1][2], rail  # linkCopyHint 안내는 그대로
    names = page.evaluate("[...document.querySelectorAll('button')].map(b=>b.textContent.trim())")
    assert '카톡용 일정·링크 복사' not in names and '공유 티켓 보기' not in names
    coral = page.evaluate(f"""()=>[...document.querySelectorAll('.results-area button,#plan-map-rail button')].filter({VISIBLE})
      .filter(b=>getComputedStyle(b).backgroundColor==='{CORAL}'&&!b.closest('.map-reconnect')).map(b=>b.textContent.trim())""")
    assert set(coral) <= {'이 코스로 결정', '일정·링크 복사'} and '이 코스로 결정' in coral, coral
    page.set_viewport_size({'width': 390, 'height': 844})
    page.wait_for_selector('#results-actionbar .results-actionbar-copy')
    bar = page.evaluate("""()=>[...document.querySelectorAll('#results-actionbar button')].map(b=>[b.textContent.trim(),getComputedStyle(b).backgroundColor,getComputedStyle(b).color])""")
    assert [b[0] for b in bar] == ['지도 보기', '일정·링크 복사', '공유 티켓'], bar
    assert bar[1][1] == CORAL and bar[2][1] != CORAL and bar[2][1] == bar[0][1], bar
    assert errors == []


def test_f4_flex_summaries_show_the_same_open_arrow(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    # 사진 없는 장소에만 생기는 네이버 이미지 접힘도 같은 규칙을 받는지 빈 칸으로 본다(검색 결과 블록은 넣지 않는다).
    page.evaluate("""()=>{const d=document.createElement('details');d.className='naver-images';d.innerHTML='<summary>네이버 이미지</summary>';
      document.querySelector('#plan-detail .stop .timeline-card').append(d);}""")
    rows = page.evaluate("""()=>[...document.querySelectorAll('.results-area details>summary')].filter(e=>e.checkVisibility()&&getComputedStyle(e).display!=='list-item')
      .map(e=>{const a=getComputedStyle(e,'::after');return {t:e.textContent.trim().slice(0,16),cls:e.parentElement.className,content:a.content,w:a.width,rotate:a.rotate,open:e.parentElement.open}})""")
    kinds = {r['cls'].split()[0] for r in rows}
    for kind in ('condition-more', 'stop-tips', 'stop-more', 'plan-more', 'delay-check', 'order-suggestion', 'naver-images'):
        assert kind in kinds, (kind, kinds)
    for row in rows:
        assert row['content'] == '""' and row['w'] == '8px', row
        assert row['rotate'] == ('225deg' if row['open'] else '45deg'), row
    assert errors == []


@pytest.mark.parametrize('size', [(1440, 900), (1920, 1080)])
def test_f5_sticky_results_bar_is_one_row_on_wide_screens(audit_page, size):
    page, base, errors = audit_page
    page.set_viewport_size({'width': size[0], 'height': size[1]})
    generate(page)
    wait_for_selected_detail(page)
    height = page.evaluate("document.querySelector('#results-bar').getBoundingClientRect().height")
    assert height <= 72, height
    # 칩과 「조건 수정하기」가 같은 줄(세로 가운데가 같다).
    assert page.evaluate("""(()=>{const mid=e=>{const r=e.getBoundingClientRect();return r.top+r.height/2},edit=mid(document.querySelector('#edit-conditions'));
      return [...document.querySelectorAll('#results-meta > button')].every(b=>Math.abs(mid(b)-edit)<=3)})()""")
    assert errors == []


@pytest.mark.parametrize('width', [1440, 390])
def test_f6_top_says_each_thing_once(audit_page, width):
    page, base, errors = audit_page
    first_visit(page, base, width, 900)
    info = page.evaluate(f"""()=>{{const vis={VISIBLE},p=document.querySelector('#progress');
      return {{count:vis(document.querySelector('#result-count')),progress:p.textContent,status:p.getAttribute('role'),live:p.getAttribute('aria-live'),
        progressBox:p.getBoundingClientRect().height,hours:[...document.querySelectorAll('.visit-check-note,.results-checks-note')].filter(vis).filter(e=>!e.closest('details')).length,
        tab:document.querySelector('#results .plan-option-tabs > button').innerText}}}}""")
    assert not info['count'], info
    assert '추천 완료 · 3개의 일정' in info['progress'] and info['status'] == 'status' and info['live'] == 'polite', info
    assert info['progressBox'] <= 1, info
    assert info['hours'] == 1, info
    assert info['tab'].count('기준') == 1, info
    # 0개·실패 안내는 그대로 보인다.
    page.evaluate("""()=>{plans=[];selected=null;renderResults({status:'no_candidates',reasons:['조건에 맞는 장소가 없어요.']});renderDetail();resultsStatus('조건에 맞는 장소가 없어요.');}""")
    assert page.evaluate("document.querySelector('#progress').getBoundingClientRect().height") > 10
    assert page.evaluate(f"({VISIBLE})(document.querySelector('#result-count'))")
    page.evaluate("()=>{document.querySelector('#progress').classList.add('is-quiet');showSearchFailure(Object.assign(new Error('연결이 끊겼어요.'),{searchKind:'network'}));}")
    assert page.evaluate("document.querySelector('#progress').getBoundingClientRect().height") > 10
    assert errors == []


def test_f7_phone_condition_chips_fade_where_more_remains(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 390, 844)
    meta = page.locator('#results-meta')
    page.wait_for_function("document.querySelector('#results-meta').dataset.more==='end'")
    assert page.evaluate("getComputedStyle(document.querySelector('#results-meta')).maskImage") != 'none'
    page.evaluate("()=>{const m=document.querySelector('#results-meta');m.scrollLeft=m.scrollWidth;}")
    page.wait_for_function("document.querySelector('#results-meta').dataset.more==='start'")
    page.evaluate("()=>{document.querySelector('#results-meta').scrollLeft=0}")
    page.wait_for_function("document.querySelector('#results-meta').dataset.more==='end'")
    # 키보드: 「조건 수정하기」 다음부터 Tab 으로 칩마다 가고, 간 칩은 줄 안에서 흐린 자리 밖에 온전히 보인다.
    count = meta.locator('button').count()
    page.emulate_media(reduced_motion='reduce')
    page.locator('#edit-conditions').focus()
    for i in range(count):
        page.keyboard.press('Tab')
        page.wait_for_timeout(250)
        box = page.evaluate("""()=>{const b=document.activeElement,m=document.querySelector('#results-meta'),r=b.getBoundingClientRect(),q=m.getBoundingClientRect();
          return {inMeta:m.contains(b),left:r.left-q.left,right:q.right-r.right}}""")
        assert box['inMeta'] and box['left'] >= -1 and box['right'] >= -1, (i, box)
        assert page.evaluate("getComputedStyle(document.querySelector('#results-meta')).maskImage") == 'none'  # 칩에 가 있는 동안 흐림 없음
    page.wait_for_function("!(document.querySelector('#results-meta').dataset.more||'').includes('end')")
    assert errors == []


def stops_order(page):
    return page.evaluate("""()=>{const bar=document.querySelector('#plan-detail .delay-sim'),stops=[...document.querySelectorAll('#plan-detail .stop')];
      return {before:Boolean(bar.compareDocumentPosition(stops[0])&4),afterLast:Boolean(stops.at(-1).compareDocumentPosition(bar)&4),
        afterDecision:Boolean(document.querySelector('.planning-decision').compareDocumentPosition(bar)&4)}}""")


def test_f8_delay_bar_goes_on_top_only_on_the_day_or_when_on(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    # 데모 코스 방문일(2026-10-24)은 오늘이 아니다 → 일정·결정 아래.
    order = stops_order(page)
    assert not order['before'] and order['afterLast'] and order['afterDecision'], order
    # 방문일이 오늘(한국 날짜)이면 일정 위.
    page.evaluate("()=>{selected.conditions.visit_date=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul'}).format(new Date());renderDetail();}")
    assert stops_order(page)['before']
    # 다른 날이어도 이미 늦어짐을 골라 두었으면 일정 위(고른 값은 그대로).
    page.evaluate("()=>{selected.conditions.visit_date='2099-01-01';renderDetail();}")
    assert not stops_order(page)['before']
    page.locator('#plan-detail .delay-sim-pill[data-minutes="15"]').click()
    page.evaluate("renderDetail()")
    assert stops_order(page)['before']
    assert page.locator('#plan-detail .delay-sim-pill[aria-pressed="true"]').inner_text() == '+15분'
    assert errors == []


def test_f9_map_failure_speaks_plainly_and_logs_the_cause(audit_page):
    page, base, errors = audit_page
    logs = []
    page.on('console', lambda m: logs.append(m.text))
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_selector('#plan-map-rail .map-reconnect')
    page.evaluate("document.querySelectorAll('.plan-map').forEach(w=>w.showMapFallback())")
    page.wait_for_timeout(300)
    text = page.locator('#plan-map-rail .map-reconnect').inner_text()
    for word in ('Dynamic Map', '클라이언트 ID', '등록 웹 주소', '설정되지', '인증'):
        assert word not in text, (word, text)
    assert '네이버 지도 보기' in text
    joined = '\n'.join(logs)
    assert '클라이언트 ID' in joined and 'Dynamic Map' in joined, logs
    assert errors == []


@pytest.mark.parametrize('size', [(1440, 900), (1366, 768)])
def test_f10_rail_shows_share_and_budget_without_inner_scroll(audit_page, size):
    page, base, errors = audit_page
    first_visit(page, base, *size)
    page.wait_for_selector('#plan-map-rail .rail-bar strong')
    page.wait_for_timeout(500)
    info = page.evaluate("""()=>{const c=document.querySelector('#plan-map-rail .plan-map-card'),r=c.getBoundingClientRect();
      const inside=e=>{const b=e.getBoundingClientRect();return b.width>0&&b.top>=r.top-1&&b.bottom<=Math.min(r.bottom,innerHeight)+1};
      return {scrollTop:c.scrollTop,map:c.querySelector('.naver-plan-map').getBoundingClientRect().height,
        share:[...c.querySelectorAll('.rail-share button')].map(e=>[e.textContent.trim(),inside(e)]),
        numbers:[...c.querySelectorAll('.rail-bar strong')].map(e=>[e.textContent.trim(),inside(e)])}}""")
    assert info['scrollTop'] == 0 and info['map'] >= 240, info
    assert [s[0] for s in info['share']] == ['공유 티켓', '일정·링크 복사'] and all(s[1] for s in info['share']), info
    assert info['numbers'] and all(n[1] for n in info['numbers']), info
    assert errors == []


@pytest.mark.parametrize('size,before', [((1440, 900), 1560), ((390, 844), 1604)])
def test_first_stop_starts_clearly_higher_than_before(audit_page, size, before):
    page, base, errors = audit_page
    first_visit(page, base, *size)
    top = page.evaluate("Math.round(document.querySelector('#plan-detail .stop .timeline-card>h3').getBoundingClientRect().top+scrollY)")
    assert top <= before - 120, (top, before)
    assert errors == []
