"""결과 화면 iOS 느낌 개편(2026-12-28): 코스 하늘·하늘 색 레일·떠 있는 유리 막대·큰 지도와 번호 이름표.

- 하늘: 고른 코스 첫 장소 도착 시각의 단계(#planner-section[data-sky], sky.js DatemateSky.stageAt)가 제목 뒤에 깔리고,
  코스를 바꾸면 그 코스의 단계로 바뀐다. 하늘 위 글자(제목·결과 수·완료 한 줄)는 그 단계의 위·가운데 색 모두와 4.5:1 이상.
- 레일: 장소 칸마다 --rail-from 이 그 도착 시각 단계의 레일 색.
- 넘침 0·페이지 오류 0(audit_page 가 끝에 확인)·누르는 단추 44px 이상.
- 지도 이름표: 공개 지도(Leaflet)는 번호만 보이고(이름은 화면 읽기용), 고른 장소만 이름, 보이는 이름표끼리 겹치지 않는다.
  네이버 지도(가짜 SDK)도 고른 장소만 이름 알약, 출발·귀가 표시는 장소 번호와 겹치면 접는다."""
import pytest

from map_stubs import NAVER_STUB
from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (pytest fixture)

CONTRAST = """(fg,bg)=>{const lum=c=>{const v=c.match(/[\\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});
  return .2126*v[0]+.7152*v[1]+.0722*v[2]};const a=lum(fg),b=lum(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}"""
# 하늘 위 글자의 대비: 단계의 위(top)·가운데(mid) 색 두 끝 모두와 잰다(글자는 그 띠 안에 놓인다 — 아래 단언).
SKY_TEXT = """(()=>{const contrast=%s,stage=document.querySelector('#planner-section').dataset.sky,root=getComputedStyle(document.documentElement);
  const probe=v=>{const i=document.createElement('i');i.style.color=v;document.body.append(i);const c=getComputedStyle(i).color;i.remove();return c};
  const sky=['top','mid'].map(k=>probe(root.getPropertyValue('--sky-'+stage+'-'+k).trim()));
  const els=[...document.querySelectorAll('.results-heading h2, .results-heading #result-count, #progress')].filter(e=>e.getClientRects().length&&e.textContent.trim()&&!e.children.length||e.matches('h2'));
  return {stage,rows:els.map(e=>({text:e.textContent.trim().slice(0,20),min:Math.min(...sky.map(s=>contrast(getComputedStyle(e).color,s)))}))}})()""" % CONTRAST


def full_motion(page):
    """이 컴퓨터(Windows '애니메이션 효과' 끔)의 헤드리스 브라우저는 '움직임 줄이기'·'투명도 줄이기'를 켠 채로 알린다.
    그때는 하늘을 그리지 않고(redesign.css 12-1)) 고른 탭도 뜨지 않으므로, 기본 화면을 보려면 둘 다 '선호 없음'으로 둔다."""
    page.emulate_media(reduced_motion='no-preference')
    page.context.new_cdp_session(page).send('Emulation.setEmulatedMedia', {'features': [{'name': 'prefers-reduced-transparency', 'value': 'no-preference'}, {'name': 'prefers-reduced-motion', 'value': 'no-preference'}]})


def generate_at(page, start, end):
    full_motion(page)
    page.evaluate("""([start,end])=>{form.elements.mode.value='demo';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));
      form.elements.visit_date.value='2026-10-24';form.elements.start.value=start;form.elements.end.value=end;form.elements.max_leg.value=180;form.elements.budget.value=1000000;}""", [start, end])
    page.locator('#submit-plan').click()
    page.wait_for_function('selected?.id&&!document.querySelector("#submit-plan").disabled', timeout=45000)
    wait_for_selected_detail(page)


def expected_stage(page):
    return page.evaluate("DatemateSky.stageAt(selected.conditions.visit_date,selected.timeline[0].arrival)")


@pytest.mark.parametrize('width,start,end', [(390, '11:00', '19:00'), (1440, '11:00', '19:00'), (390, '17:30', '22:00'), (1440, '17:30', '22:00')])
def test_sky_is_the_first_arrival_stage_and_text_on_it_reads(audit_page, width, start, end):
    page, _, _ = audit_page
    page.set_viewport_size({'width': width, 'height': 900})
    generate_at(page, start, end)
    stage = expected_stage(page)
    assert page.get_attribute('#planner-section', 'data-sky') == stage
    # 그 단계의 층만 보인다(투명도 전환이 끝난 뒤).
    page.wait_for_function("[...document.querySelectorAll('.results-sky > i')].every(i=>getComputedStyle(i).opacity===(i.dataset.stage===document.querySelector('#planner-section').dataset.sky?'1':'0'))")
    result = page.evaluate(SKY_TEXT)
    assert result['rows'] and all(row['min'] >= 4.5 for row in result['rows']), result
    # 글자는 하늘이 바탕으로 녹기 전(맨 아래 240px 위)에 놓인다.
    assert page.evaluate("""(()=>{const sky=document.querySelector('.results-sky').getBoundingClientRect();
      return [...document.querySelectorAll('.results-heading h2, #progress')].every(e=>e.getBoundingClientRect().bottom<=sky.bottom-200)})()""")
    # 레일: 장소 칸의 시작 색은 그 장소 도착 시각 단계의 레일 색.
    rails = page.evaluate("""[...document.querySelectorAll('#plan-detail .detail > .stop')].map((s,i)=>[s.style.getPropertyValue('--rail-from'),
      'var(--sky-'+DatemateSky.stageAt(selected.conditions.visit_date,selected.timeline[i].arrival)+'-rail)'])""")
    assert rails and all(have == want for have, want in rails), rails


def test_switching_course_switches_the_sky_with_a_shape_difference(audit_page):
    page, _, _ = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate_at(page, '16:30', '22:00')
    tabs = page.locator('#results .plan-option-tabs > button')
    tabs.nth(1).click()
    wait_for_selected_detail(page)
    assert page.get_attribute('#planner-section', 'data-sky') == expected_stage(page)
    # 2026-12-29 유리 이동 표시: 고른 카드의 고리는 이동하는 동안(약 0.4초) 떠다니는 고리(.slide-mark)가 대신 그린다 — 멈춘 뒤의 모양을 본다.
    page.wait_for_function("!document.querySelector('.slide-mark')")
    # 고른 코스는 색만이 아니라 모양으로도 다르다: 테두리 고리 두께·위로 뜬 자리·'선택됨' 알약.
    shapes = page.evaluate("""[...document.querySelectorAll('#results .plan-option-tabs > button')].map(b=>{const s=getComputedStyle(b);
      return {pressed:b.getAttribute('aria-pressed'),ring:s.borderTopColor,transform:s.translate,pill:!!b.querySelector('.selection-indicator')}})""")
    chosen = [s for s in shapes if s['pressed'] == 'true']
    others = [s for s in shapes if s['pressed'] != 'true']
    assert len(chosen) == 1 and chosen[0]['pill'] and chosen[0]['transform'] != 'none', shapes
    assert all(o['ring'] != chosen[0]['ring'] and not o['pill'] for o in others), shapes


TARGETS = """(()=>{const seen=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'};
  return [...document.querySelectorAll('.results-area button, #plan-map-rail button, .results-area .stop-actions a, .results-area summary')]
    .filter(e=>seen(e)&&!e.closest('.leaflet-container,.visually-hidden,[hidden],dialog'))
    .map(e=>({t:(e.getAttribute('aria-label')||e.textContent).trim().slice(0,24),w:Math.round(e.getBoundingClientRect().width),h:Math.round(e.getBoundingClientRect().height)}))
    .filter(x=>x.h<44||x.w<44)})()"""


@pytest.mark.parametrize('width,height', [(360, 740), (390, 844), (768, 1024), (1280, 800), (1440, 900)])
def test_no_overflow_and_touch_targets_at_every_width(audit_page, width, height):
    page, _, _ = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_timeout(400)
    for where in ('0', 'document.querySelector("#plan-detail .stop:last-of-type").getBoundingClientRect().top+scrollY-200', 'document.documentElement.scrollHeight'):
        page.evaluate(f'scrollTo(0,{where})')
        page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth-innerWidth') == 0
    small = page.evaluate(TARGETS)
    assert not small, small
    # 휴대폰 아래 막대 단추 글자: 단추 바탕과 4.5:1 이상(유리 위가 아니라 단추 자신의 바탕 위).
    if width <= 720:
        ratios = page.evaluate(f"""[...document.querySelectorAll('#results-actionbar button')].map(b=>({CONTRAST})(getComputedStyle(b).color,getComputedStyle(b).backgroundColor))""")
        assert ratios and min(ratios) >= 4.5, ratios


LEAFLET_LABELS = """(()=>{const tips=[...document.querySelectorAll('#plan-map-rail .leaflet-tooltip')].filter(t=>getComputedStyle(t).visibility!=='hidden');
  const boxes=tips.map(t=>{const r=t.getBoundingClientRect();const seen=[...t.querySelectorAll('*')].filter(e=>e.classList.contains('visually-hidden')).reduce((s,e)=>s.replace(e.textContent,''),t.textContent);
    return {x:r.left,y:r.top,r:r.right,b:r.bottom,text:t.textContent,seen,cls:t.className}});
  const hits=[];for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){const a=boxes[i],c=boxes[j];
    if(a.x<c.r-1&&c.x<a.r-1&&a.y<c.b-1&&c.y<a.b-1)hits.push([a.text,c.text])}
  return {boxes,hits}})()"""


def test_leaflet_shows_numbers_and_only_the_picked_name_without_overlap(audit_page):
    page, _, _ = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_function("document.querySelector('#plan-map-rail .plan-map')?.dataset.mapState==='leaflet'", timeout=20000)
    page.wait_for_timeout(600)
    labels = page.evaluate(LEAFLET_LABELS)
    stops = [b for b in labels['boxes'] if 'route-stop-num' in b['cls']]
    assert stops and all(b['seen'].replace('·', '').isdigit() and ' · ' in b['text'] for b in stops), labels
    assert not labels['hits'], labels
    # 일정 카드에서 장소를 고르면 그 장소만 '번호 · 이름' 이 보인다.
    page.locator('#plan-detail .stop').nth(1).locator('.stop-map-focus').click()
    page.wait_for_function("document.querySelector('#plan-map-rail .leaflet-tooltip.route-stop-tooltip-focused')")
    labels = page.evaluate(LEAFLET_LABELS)
    focused = [b for b in labels['boxes'] if 'route-stop-tooltip-focused' in b['cls']]
    name = page.evaluate('selected.places[1].name')
    assert len(focused) == 1 and name in focused[0]['seen'], labels
    assert all(b['seen'].replace('·', '').isdigit() for b in labels['boxes'] if 'route-stop-num' in b['cls']), labels


# 가짜 네이버 SDK(map_stubs.NAVER_STUB)에 화면 좌표(getProjection — window.__scale 배로 넓힌 경위도)·setIcon·getElement 를 더한다.
NAVER_STUB_WITH_SCREEN = NAVER_STUB.rstrip('}') + """
  const Marker=naver.maps.Marker;naver.maps.Marker=function(options){Marker.call(this,options);
    this.setIcon=icon=>{this.options.icon=icon;this.el=null;};
    this.getElement=()=>{if(!this.el){this.el=document.createElement('div');this.el.innerHTML=this.options.icon.content;}return this.el;};};
  const Map=naver.maps.Map;naver.maps.Map=function(...a){Map.apply(this,a);
    this.getProjection=()=>({fromCoordToOffset:c=>({x:c.lng()*window.__scale,y:-c.lat()*window.__scale})});};
}"""


@pytest.mark.parametrize('scale,tucked', [(1, True), (10 ** 7, False)])
def test_naver_marks_the_picked_name_and_tucks_start_and_home(audit_page, scale, tucked):
    page, _, _ = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.evaluate(NAVER_STUB_WITH_SCREEN)
    page.evaluate(f'window.__scale={scale}')
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_function("document.querySelector('#plan-map-rail .plan-map')?.dataset.mapState==='naver'", timeout=20000)
    live = "window.__naverMarkers.filter(m=>!m.removed)"
    ends = page.evaluate(f"{live}.filter(m=>/^(출발|귀가) · /.test(m.options.title)).map(m=>m.options.icon.content)")
    assert ends, '출발·귀가 표시가 없다'
    assert all(('route-tucked' in html) == tucked for html in ends), ends
    # 고르기 전에는 이름 알약이 없고, 고르면 그 장소 하나에만(이름은 글자로, HTML 에 이어 붙이지 않는다).
    assert page.evaluate(f"{live}.filter(m=>m.options.icon.content.includes('route-stop-name-tag')).length") == 0
    page.locator('#plan-detail .stop').nth(1).locator('.stop-map-focus').click()
    page.wait_for_function(f"{live}.some(m=>m.options.icon.content.includes('route-stop-name-tag'))")
    tags = page.evaluate(f"{live}.filter(m=>m.options.icon.content.includes('route-stop-name-tag')).map(m=>[m.options.icon.content,m.getElement().textContent])")
    names = page.evaluate("selected.places.map(p=>p.name)")
    assert len(tags) == 1 and tags[0][1] and all(n not in tags[0][0] for n in names), tags
    assert tags[0][1] in (' / '.join(names[i:j]) for i in range(len(names)) for j in range(i + 1, len(names) + 1)), (tags, names)


def test_phone_opens_on_the_title_and_the_chosen_course(audit_page):
    """휴대폰: 추천이 끝나면 결과 화면 맨 위(하늘·제목)에서 시작하고 고른 코스 카드까지 첫 화면에 보인다(예전에는 346px 내려가 제목이 가려졌다)."""
    page, _, _ = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    generate_at(page, '11:00', '19:00')
    page.wait_for_timeout(900)
    seen = page.evaluate("""(()=>{const r=s=>document.querySelector(s).getBoundingClientRect();
      return {title:r('#results-title').top,header:r('body>header').bottom,card:r('#results .plan-option-tabs > button[aria-pressed=true]').bottom,bar:r('#results-actionbar').top}})()""")
    assert seen['title'] >= seen['header'] and seen['card'] <= seen['bar'], seen
