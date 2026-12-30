"""추천 결과 화면 다듬기 8건(2026-12-29, datemate/.impeccable/critique/ 의 F11~F16 과 지도·식당 카드 두 건)을 지키는 테스트.

1 지도: 주변 식당을 받아도 장소 번호 묶음이 코스만 맞췄을 때보다 더 합쳐지면 코스 범위를 지킨다(아니면 식당까지 보인다).
  식당이 지도 밖이면 설명 줄에 알린다. 기다리는 사이 사용자가 지도를 움직였으면 화면을 빼앗지 않는다. 코스에 넣은 축제는 범위에 남는다.
  가짜 네이버 SDK 는 확대 수준(2배씩)·투영·fitBounds 를 흉내 낸다(실제 SDK 와 같은 메르카토르 좌표, 지도 칸 크기는 실제 CSS).
2 식당 카드: 사진 없는 식당의 '네이버 이미지 검색 결과' 접힘은 카드 전체 폭의 자기 줄이다. 펼쳐도 [정보 | 사진] 줄 높이·접힘 제목 자리가 그대로.
3 안내 상자 모서리는 토큰(12px·16px), 한쪽 굵은 띠가 없다(F11).  4 결과 맨 위 안내 상자 제목은 본문 이상(F12).
5 결과 화면 제목 단계가 건너뛰지 않는다. 장소 이름은 h3 이고 모양은 예전 h4 와 같다(F13).  6 산책 그림은 나무(F14).
7 '표는 좌우로 넘길 수 있어요'는 표가 넘칠 때만(넘치지 않으면 Tab 멈춤도 없음), 마우스 휠 안내는 마우스가 있는 기기에서만(F15).
8 휴대폰 결과 화면의 「메뉴」 단추가 원래 메뉴 바를 아래 막대 자리에 보였다 숨긴다(F16)."""
import time

import pytest

from map_stubs import NAVER_STUB
from test_functional_audit import DATE_SHIFT, audit_page, fixed_morning, generate, wait_for_selected_detail  # noqa: F401
from test_results_critique_ui import OLD_MESSAGES, VISIBLE, first_visit

# ---------------------------------------------------------------- 1 지도
# 공용 가짜 SDK 의 Map·LatLngBounds 를 확대 수준을 아는 것으로 바꾼다(줄이 바뀌면 assert 가 먼저 알린다).
STUB_MAP = "Map:function(){this.fitBounds=()=>{window.__fits++;};this.destroy=()=>{};},"
STUB_BOUNDS = "LatLngBounds:function(){this.extend=()=>{};this.hasLatLng=()=>true;},"
assert STUB_MAP in NAVER_STUB and STUB_BOUNDS in NAVER_STUB
# 화면 좌표 = 메르카토르 세계 좌표(256·2^확대). fitBounds 는 범위가 여백을 뺀 지도 칸에 들어가는 가장 큰 정수 단계를 고르고,
# 단계가 바뀌면 그 지도의 zoom_changed 를 부른다(실제 SDK 처럼). getBounds 는 지금 보이는 범위.
ZOOM_STUB = NAVER_STUB.replace(STUB_BOUNDS, """LatLngBounds:function(){const b=this;b.s=90;b.n=-90;b.w=180;b.e=-180;
      b.extend=c=>{b.s=Math.min(b.s,c.lat());b.n=Math.max(b.n,c.lat());b.w=Math.min(b.w,c.lng());b.e=Math.max(b.e,c.lng());return b;};
      b.hasLatLng=c=>c.lat()>=b.s-1e-12&&c.lat()<=b.n+1e-12&&c.lng()>=b.w-1e-12&&c.lng()<=b.e+1e-12;},""").replace(STUB_MAP, """Map:function(el,o){
      const map=this,px=(lat,lng,z)=>{const s=Math.sin(lat*Math.PI/180),k=256*2**z;return {x:(lng+180)/360*k,y:(.5-Math.log((1+s)/(1-s))/(4*Math.PI))*k};};
      const back=(x,y,z)=>{const k=256*2**z,n=Math.PI-2*Math.PI*y/k;return new naver.maps.LatLng(180/Math.PI*Math.atan(.5*(Math.exp(n)-Math.exp(-n))),x/k*360-180);};
      (window.__maps=window.__maps||[]).push(map);map.zoom=o.zoom;map.center=o.center;map.el=el;
      const fire=()=>window.__naverListeners.filter(l=>l.target===map&&l.name==='zoom_changed'&&!l.removed).forEach(l=>l.fn());
      map.getZoom=()=>map.zoom;map.getCenter=()=>map.center;
      map.setZoom=z=>{if(z!==map.zoom){map.zoom=z;fire();}};map.setCenter=c=>{map.center=c;};map.panTo=map.setCenter;map.morph=(c,z)=>{map.center=c;map.setZoom(z);};
      map.fitBounds=(b,m)=>{window.__fits++;const a=px(b.n,b.w,0),c=px(b.s,b.e,0),w=Math.abs(c.x-a.x),h=Math.abs(c.y-a.y);
        const room=[el.clientWidth-m.left-m.right,el.clientHeight-m.top-m.bottom],s=Math.min(w?room[0]/w:Infinity,h?room[1]/h:Infinity);
        const z=Number.isFinite(s)?Math.max(0,Math.min(21,Math.floor(Math.log2(s)))):21;
        map.center=back((a.x+c.x)/2*2**z,(a.y+c.y)/2*2**z,z);map.setZoom(z);};
      map.getBounds=()=>{const c=px(map.center.lat(),map.center.lng(),map.zoom),w=el.clientWidth/2,h=el.clientHeight/2,
        nw=back(c.x-w,c.y-h,map.zoom),se=back(c.x+w,c.y+h,map.zoom),b=new naver.maps.LatLngBounds();b.extend(nw);b.extend(se);return b;};
      map.getProjection=()=>({fromCoordToOffset:c=>{const p=px(c.lat(),c.lng(),map.zoom);return new naver.maps.Point(p.x,p.y);}});
      this.destroy=()=>{};},""")
# 코스: 출발과 장소 셋이 가깝다. 확대 16 에서 2·3번이 약 48px(번호 지름 38px 보다 멀다) → 한 단계 축소하면 약 24px 로 '2·3' 합쳐짐.
COURSE = {'origin': (37.5440, 127.0500), 'places': [(37.5450, 127.0530), (37.5452, 127.0540), (37.5465, 127.0560)]}
FAR_FOOD = [(37.5600, 127.0800), (37.5300, 127.0300)]   # 넣으면 여러 단계 축소된다 → 번호가 합쳐진다
NEAR_FOOD = [(37.5446, 127.0520), (37.5458, 127.0550)]  # 코스 범위 안 → 같은 확대 수준
STOPS = "window.__naverMarkers.filter(m=>!m.removed&&m.options.icon.content.includes('route-stop-marker'))"
MAP_STATE = f"""()=>{{const m=window.__maps.at(-1),v=m.getBounds();return {{zoom:m.zoom,fits:window.__fits,
  stops:{STOPS}.length,merged:{STOPS}.filter(x=>x.options.icon.content.includes('route-stop-merged')).length,
  caption:document.querySelector('#plan-map-rail .map-caption').textContent,
  foods:window.__naverMarkers.filter(x=>!x.removed&&x.options.icon.content.includes('restaurant-marker')).length,
  foodsInView:window.__naverMarkers.filter(x=>!x.removed&&x.options.icon.content.includes('restaurant-marker')).filter(x=>v.hasLatLng(x.options.position)).length}}}}"""


def course_map(page, festival=None):
    """데모 코스를 실제 장소 코스처럼 바꿔(정한 좌표, 귀가 없음) 오른쪽 지도만 다시 그린다. 주변 식당은 테스트가 window.__food(data) 로 준다."""
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.evaluate(ZOOM_STUB)
    generate(page)
    wait_for_selected_detail(page)
    page.evaluate("""([course,festival])=>{const p=selected;p.conditions.mode='real';p.conditions.return_home=false;
      p.conditions.origin={...p.conditions.origin,lat:course.origin[0],lon:course.origin[1]};
      p.places.forEach((x,i)=>{x.demo=false;x.lat=course.places[i][0];x.lon=course.places[i][1];});
      if(festival){p.conditions.festival={id:'f-1',title:'가을 축제',lat:festival[0],lon:festival[1]};
        p.festival_visit={position:'last',arrival:'18:00',departure:'19:00',leg:{mode:'walk',minutes:5}};}
      const wait=new Promise(r=>{window.__food=r;});fetchRestaurantMatches=()=>wait;
      window.__maps=[];window.__naverMarkers=[];window.__fits=0;renderPlanMapCard();}""",
                  [COURSE, festival])
    page.wait_for_function("document.querySelector('#plan-map-rail .plan-map')?.dataset.mapState==='naver'", timeout=20000)
    assert len(page.evaluate('selected.places')) == 3


def give_food(page, spots):
    page.evaluate("""spots=>window.__food({groups:[{after_index:0,restaurants:spots.map(([lat,lon],j)=>({id:'food-'+j,name:'식당 '+j,lat,lon,address:'서울'}))}]})""", spots)
    page.wait_for_function("document.querySelector('#plan-map-rail .map-caption').textContent.includes('주황색 번호')")


def test_map_keeps_the_course_view_when_restaurants_would_merge_stop_numbers(audit_page):
    page, base, errors = audit_page
    course_map(page)
    before = page.evaluate(MAP_STATE)
    # 코스만 맞춘 모습: 번호 셋이 따로(합침 없음).
    assert before['stops'] == 3 and before['merged'] == 0 and before['fits'] == 1, before
    give_food(page, FAR_FOOD)
    after = page.evaluate(MAP_STATE)
    # 식당까지 맞추면 '2·3'이 합쳐지므로 코스 범위 그대로(지도를 다시 맞추지도 않는다 — 화면이 튀지 않는다).
    assert after['zoom'] == before['zoom'] and after['fits'] == 1 and after['merged'] == 0 and after['stops'] == 3, after
    # 식당 표시는 그대로 그리고, 지도 밖에 있다는 것과 보는 방법을 알린다.
    assert after['foods'] == 2 and after['foodsInView'] == 0, after
    assert '식당 일부는 지도 밖에 있어요. 지도를 줄이거나 옮기면 보여요.' in after['caption'], after
    assert errors == []


def test_map_still_shows_restaurants_when_they_do_not_merge_numbers(audit_page):
    page, base, errors = audit_page
    course_map(page)
    before = page.evaluate(MAP_STATE)
    give_food(page, NEAR_FOOD)
    after = page.evaluate(MAP_STATE)
    # 합쳐지지 않으면 예전처럼 식당까지 넣어 맞춘다(fitBounds 한 번 더), 모두 보이고 '지도 밖' 안내는 없다.
    assert after['fits'] == 2 and after['merged'] == 0 and after['foodsInView'] == 2, after
    assert after['zoom'] == before['zoom'] and '지도 밖' not in after['caption'], after
    assert errors == []


def test_map_does_not_take_the_view_back_after_the_user_zoomed(audit_page):
    page, base, errors = audit_page
    course_map(page)
    before = page.evaluate(MAP_STATE)
    # 식당을 기다리는 사이 사용자가 한 단계 확대했다(확대 단추·휠 = SDK 의 setZoom → zoom_changed).
    page.evaluate("window.__maps.at(-1).setZoom(window.__maps.at(-1).zoom+3)")
    give_food(page, NEAR_FOOD)
    after = page.evaluate(MAP_STATE)
    assert after['fits'] == before['fits'] and after['zoom'] == before['zoom'] + 3, after
    assert after['foodsInView'] < 2 and '지도를 줄이거나 옮기면 보여요' in after['caption'], after
    assert errors == []


@pytest.mark.parametrize('festival_first', [True, False], ids=['festival-first', 'restaurants-first'])
def test_course_festival_stays_in_view_whichever_answer_comes_first(audit_page, festival_first):
    page, base, errors = audit_page
    festival = (37.5470, 127.0575)  # 코스 범위 밖이지만 가깝다
    course_map(page, festival if festival_first else None)
    if not festival_first:
        give_food(page, FAR_FOOD)
        page.evaluate("""f=>{const p=selected;p.conditions.festival={id:'f-1',title:'가을 축제',lat:f[0],lon:f[1]};
          p.festival_visit={position:'last',arrival:'18:00',departure:'19:00',leg:{mode:'walk',minutes:5}};
          document.querySelector('#plan-map-rail .plan-map').updateFestivals();}""", festival)
    else:
        give_food(page, FAR_FOOD)
    state = page.evaluate(MAP_STATE)
    in_view = page.evaluate("f=>window.__maps.at(-1).getBounds().hasLatLng(new naver.maps.LatLng(f[0],f[1]))", festival)
    assert in_view and state['merged'] == 0 and state['foodsInView'] == 0, state
    assert errors == []


# ---------------------------------------------------------------- 2 식당 카드
MEAL_ROW = """()=>{const card=document.querySelector('#plan-detail .meal-card'),fold=card.querySelector('details.naver-images'),
  r=e=>e.getBoundingClientRect(),info=card.querySelector('.meal-info'),photo=card.querySelector('.meal-photo'),pad=parseFloat(getComputedStyle(card).paddingLeft);
  return {inPhoto:Boolean(fold.closest('.meal-photo')),row:fold.parentElement.className,foldLeft:r(fold).left-r(card).left,foldWidth:r(fold).width,
    inner:r(card).width-2*pad-2,summaryTop:r(fold.querySelector('summary')).top-r(card).top,gap:r(fold).top-Math.max(r(info).bottom,r(photo).bottom),
    infoH:r(info).height,photoH:r(photo).height,cols:getComputedStyle(card).gridTemplateColumns.split(' ').length,
    empty:[...document.querySelectorAll('#plan-detail .meal-card>.meal-images')].filter(e=>!e.children.length).map(e=>getComputedStyle(e).display)}}"""


def real_results(page, photo_error_ids=()):
    """실제 장소 코스처럼 다시 그린다. 사진 자료는 없음(실패로 줄 곳은 photo_error_ids), 이미지·블로그 검색은 가짜 응답, 주변 식당은 장소마다 둘."""
    def media(route):
        pid = route.request.url.split('/api/places/')[1].split('/media')[0]
        if pid in photo_error_ids:
            return route.fulfill(status=500, json={'detail': 'x'})
        return route.fulfill(json={'status': 'not_found', 'photos': [], 'message': '사진이 없어요.', 'photo_retry': False})

    def matches(route):
        count = page.evaluate('selected.places.length')
        route.fulfill(json={'groups': [{'after_index': i, 'restaurants': [
            dict(id=f'food-{i}-{j}', name=f'식당 {i}-{j}', lat=37.54 + i * .002, lon=127.05 + j * .001, cuisine='한식', address='서울 성동구',
                 distance_m=200, search_radius_m=500) for j in range(2)]} for i in range(count)]})
    page.route('**/api/places/*/media?*', media)
    page.route('**/api/plans/*/restaurant-matches', matches)
    page.route('**/api/places/*/images?*', lambda route: route.fulfill(json={
        'query': '검색어', 'search_url': 'https://search.naver.com/search.naver?where=image&query=x',
        'images': [{'title': f'그림 {i}', 'thumbnail': '', 'link': ''} for i in range(6)]}))
    page.route('**/api/places/*/blogs?*', lambda route: route.fulfill(json={
        'query': '검색어', 'search_url': 'https://search.naver.com/search.naver?where=blog&query=x',
        'posts': [{'title': f'글 {i}', 'url': f'https://blog.naver.com/x/{i}', 'blogger': '작성자', 'posted_at': '2026-12-01', 'description': '요약'} for i in range(2)]}))
    page.evaluate("plans.forEach(p=>{p.conditions.mode='real';p.places.forEach(x=>x.demo=false)});renderResults();renderDetail()")
    wait_for_selected_detail(page)


def settled(page, script):
    """카드 안 메뉴 상자 등은 화면 근처에서 늦게 채워진다. 잰 값이 0.3초 사이 그대로일 때의 값."""
    last = page.evaluate(script)
    for _ in range(30):
        page.wait_for_timeout(300)
        now = page.evaluate(script)
        if now == last:
            return now
        last = now
    return last


def show_meal_cards(page):
    """식당 카드 사진은 화면 근처에 올 때 불러온다(place-photos.js) — 첫 카드로 내려 접힘이 생길 때까지 기다린다."""
    page.wait_for_function("document.querySelectorAll('#plan-detail .meal-card').length>=2", timeout=20000)
    page.locator('#plan-detail .meal-card').first.scroll_into_view_if_needed()
    page.wait_for_function("document.querySelector('#plan-detail .meal-card details.naver-images')", timeout=20000)


@pytest.mark.parametrize('width', [1440, 390])
def test_meal_card_image_results_open_in_their_own_full_width_row(audit_page, width):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    real_results(page, photo_error_ids=('food-1-0',))
    show_meal_cards(page)
    closed = settled(page, MEAL_ROW)
    # 카드 전체 폭의 자기 줄(사진 칸 안이 아니다). 761px 이상은 [정보 | 사진] 두 칸 그대로.
    assert not closed['inPhoto'] and closed['row'] == 'meal-images', closed
    assert closed['foldLeft'] <= 16 and closed['foldWidth'] >= closed['inner'] - 2, closed
    assert closed['cols'] == (2 if width > 760 else 1), closed
    # 사진을 못 불러온 식당(접힘 없음)은 빈 줄을 두지 않는다.
    assert closed['empty'] and set(closed['empty']) == {'none'}, closed
    page.locator('#plan-detail .meal-card details.naver-images > summary').first.click()
    page.wait_for_function("document.querySelector('#plan-detail .meal-card .naver-image-list li')")
    opened = page.evaluate(MEAL_ROW)
    # 펼쳐도 제목 줄 자리·[정보 | 사진] 줄의 높이·줄 사이 간격이 그대로(옆 칸에 빈칸이 생기지 않는다).
    assert abs(opened['summaryTop'] - closed['summaryTop']) < 1, (closed, opened)
    assert abs(opened['gap'] - closed['gap']) < 1 and closed['gap'] <= 16, (closed, opened)
    assert abs(opened['infoH'] - closed['infoH']) < 1 and abs(opened['photoH'] - closed['photoH']) < 1, (closed, opened)
    # 네이버 검색 결과 블록은 받은 순서·건수 그대로.
    assert page.evaluate("[...document.querySelector('#plan-detail .meal-card .naver-image-list').children].map(li=>li.textContent)") == [f'그림 {i}' for i in range(6)]
    # 장소 카드의 같은 접힘은 예전처럼 사진 칸 안이다.
    assert page.evaluate("Boolean(document.querySelector('#plan-detail .timeline-card .place-photo-panel > details.naver-images'))")
    assert errors == []


# ---------------------------------------------------------------- 3·4 안내 상자
BOXES = """()=>{const host=document.querySelector('#plan-detail .detail'),out={};
  const make=(parent,tag,cls,text)=>{const e=document.createElement(tag);e.className=cls;e.textContent=text;parent.append(e);return e;};
  const note=document.querySelector('.choice-note');note.textContent='오늘은 시간대를 맞췄어요.';note.classList.add('is-adjusted');
  const list=make(host,'div','evidence-list','');
  const rec=make(host,'div','delay-recovery','');
  const boxes={warning:make(host,'p','warning','경고'),notice:make(host,'div','notice','안내'),choice:note,
    differences:document.querySelector('#results > .condition-differences'),decision:document.querySelector('.planning-decision'),
    evidence:make(list,'div','evidence-item evidence-check','확인 필요'),also:make(rec,'span','delay-recovery-also','뒤 장소도 바꿔요'),
    applied:make(rec,'div','delay-recovery-notice','바꿨어요')};
  for(const [k,e] of Object.entries(boxes)){const s=getComputedStyle(e);
    out[k]={radius:s.borderTopLeftRadius,left:s.borderLeftWidth,right:s.borderRightWidth,top:s.borderTopWidth,text:e.textContent.trim().length};}
  return out;}"""


def test_notice_boxes_are_rounded_with_no_one_sided_stripe(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 1440, 900)
    page.evaluate("""m=>{plans[0].search_adjustments={messages:m,attempts:[{step:1}],differences:[]};selected=plans[0];renderResults();renderDetail();}""", OLD_MESSAGES)
    boxes = page.evaluate(BOXES)
    small, large = '12px', '16px'  # tokens.css --radius-md · --radius-lg
    expected = {'warning': small, 'notice': small, 'choice': small, 'evidence': small, 'also': small, 'applied': small,
                'differences': large, 'decision': large}
    for name, radius in expected.items():
        box = boxes[name]
        assert box['radius'] == radius, (name, box)
        # 한쪽만 두꺼운 띠가 없다: 왼쪽 선은 다른 쪽과 같고 1px 이하.
        assert box['left'] == box['right'] == box['top'] and float(box['left'][:-2]) <= 1, (name, box)
        assert box['text'] > 0, (name, box)  # 뜻은 글로 전한다
    assert errors == []


def test_notice_title_is_not_smaller_than_its_body(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 1440, 900)
    page.evaluate("""m=>{plans[0].search_adjustments={messages:m,attempts:[{step:1}],differences:[]};selected=plans[0];renderResults();renderDetail();}""", OLD_MESSAGES)
    sizes = page.evaluate("""()=>{const b=document.querySelector('#results > .condition-differences'),px=e=>parseFloat(getComputedStyle(e).fontSize);
      return {title:px(b.querySelector(':scope>strong')),body:Math.max(...[...b.querySelectorAll('.condition-summary :is(p,li)')].filter(e=>e.checkVisibility()).map(px))}}""")
    assert sizes['body'] >= 15 and sizes['title'] >= sizes['body'], sizes
    assert errors == []


# ---------------------------------------------------------------- 5 제목 단계
HEADINGS = """()=>[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(e=>e.checkVisibility()&&!e.closest('dialog,[aria-hidden=true],[hidden]'))
  .filter(e=>e.closest('main,#plan-map-rail')).map(e=>({level:+e.tagName[1],text:e.textContent.trim().slice(0,30),where:e.parentElement.className}))"""
# 2026-12-29 바꾸기 전(h4)과 같아야 하는 장소 이름 모양(1440·390 모두 같았다).
NAME_STYLE = {'fontSize': '20px', 'fontWeight': '800', 'lineHeight': '28px', 'letterSpacing': '-0.7px', 'marginTop': '0px', 'marginBottom': '2px',
              'color': 'rgb(23, 25, 40)', 'gridColumn': '2', 'gridRow': '2'}


def skips(rows):
    return [(a, b) for a, b in zip(rows, rows[1:]) if b['level'] > a['level'] + 1]


@pytest.mark.parametrize('width', [1440, 390])
def test_result_headings_never_skip_a_level(audit_page, width):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    names = page.evaluate("[...document.querySelectorAll('#plan-detail .stop .timeline-card>h3')].map(h=>h.textContent)")
    assert names == page.evaluate('selected.places.map(p=>p.name)')
    style = page.evaluate("""keys=>{const s=getComputedStyle(document.querySelector('#plan-detail .timeline-card>h3'));return Object.fromEntries(keys.map(k=>[k,s[k]]))}""",
                          list(NAME_STYLE))
    assert style == NAME_STYLE, style
    real_results(page)
    show_meal_cards(page)
    page.wait_for_function("document.querySelector('#plan-detail .timeline-card details.naver-images')", timeout=20000)
    rows = page.evaluate(HEADINGS)
    assert rows[0]['level'] <= 2 and not skips(rows), skips(rows) or rows
    # 접힌 칸을 모두 펴고 네이버 이미지·블로그 결과(장소 카드·식당 카드)까지 불러온 뒤에도 건너뛰지 않는다.
    page.evaluate("document.querySelectorAll('.results-area details,#plan-map-rail details').forEach(d=>d.open=true)")
    page.wait_for_function("document.querySelector('#plan-detail .timeline-card .naver-image-block .naver-result-title')&&document.querySelector('#plan-detail .timeline-card .place-blogs .naver-result-title')"
                           "&&document.querySelector('#plan-detail .meal-card .naver-image-block')", timeout=20000)
    rows = page.evaluate(HEADINGS)
    assert not skips(rows), skips(rows)
    # 장소 카드 안 결과 제목은 h4(장소 이름 h3 아래), 모양은 예전 h5 와 같은 규칙.
    tags = page.evaluate("""()=>[...document.querySelectorAll('#plan-detail .timeline-card .naver-result-title')].map(h=>[h.tagName,getComputedStyle(h).fontSize])""")
    assert tags and all(t == 'H4' for t, _ in tags), tags
    assert errors == []


def test_map_pin_focus_ring_stays_on_the_h3_place_name(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    assert page.evaluate("focusPlanStop(1)")
    ring = page.evaluate("()=>{const h=document.activeElement;return [h.tagName,h.matches('.timeline-card>h3'),getComputedStyle(h).outlineStyle,getComputedStyle(h).outlineWidth]}")
    assert ring == ['H3', True, 'solid', '3px'], ring
    assert errors == []


# ---------------------------------------------------------------- 6 산책 그림
def test_walk_stops_show_a_tree_not_a_moon(audit_page):
    page, base, errors = audit_page
    svg = page.evaluate("()=>{const box=stopKindIcon({category:'산책·풍경'});document.body.append(box);const s=box.querySelector('svg'),r=s.getBoundingClientRect(),b=s.getBBox();box.remove();"
                        "return {html:s.innerHTML,stroke:s.getAttribute('stroke-width'),view:s.getAttribute('viewBox'),w:r.width,box:[b.x,b.y,b.width,b.height]}}")
    assert 'M12 3a6 6 0 0 0 9 9' not in svg['html'], svg  # 달
    assert 'M12 19v3' in svg['html'] and svg['html'].count('<path') == 2, svg  # 나무 줄기 + 잎
    assert svg['view'] == '0 0 24 24' and svg['stroke'] == '2' and svg['w'] == 20, svg
    # 잎이 위, 줄기가 아래 끝까지(세로로 긴 모양 — 20px 에서 나무로 읽힌다).
    assert svg['box'][3] >= 18 and svg['box'][1] + svg['box'][3] >= 21.9, svg
    assert errors == []


# ---------------------------------------------------------------- 7 화면에 맞는 조작 안내
TABLE = """()=>{const t=document.querySelector('#plan-detail .option-comparison .table-scroll'),hint=t.closest('.option-comparison').querySelector('.table-swipe-hint');
  return {over:t.scrollWidth>t.clientWidth+1,tab:t.getAttribute('tabindex'),label:t.getAttribute('aria-label'),hint:hint.checkVisibility()}}"""


def test_swipe_hint_and_tab_stop_only_when_the_table_overflows(audit_page):
    page, base, errors = audit_page
    first_visit(page, base, 1440, 900)
    page.evaluate("document.querySelector('#plan-detail .option-comparison').closest('details').open=true")
    page.wait_for_timeout(200)
    wide = page.evaluate(TABLE)
    assert not wide['over'] and wide['tab'] is None and not wide['hint'] and wide['label'] == '코스 비교 표', wide
    page.set_viewport_size({'width': 390, 'height': 844})
    page.wait_for_function(f"({TABLE})().tab==='0'")
    narrow = page.evaluate(TABLE)
    assert narrow['over'] and narrow['hint'] and narrow['label'] == '코스 비교 표 · 가로로 넘겨 확인', narrow
    # 접어 둔 채 폭이 바뀌어도 펼칠 때 다시 잰다.
    page.evaluate("document.querySelector('#plan-detail .option-comparison').closest('details').open=false")
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.evaluate("document.querySelector('#plan-detail .option-comparison').closest('details').open=true")
    page.wait_for_function(f"({TABLE})().tab===null")
    assert not page.evaluate(TABLE)['hint']
    assert errors == []


def test_wheel_zoom_hint_only_with_a_mouse(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_selector('#plan-map-rail .map-zoom-hint', state='attached')
    assert page.evaluate("matchMedia('(hover:hover) and (pointer:fine)').matches")
    assert page.evaluate(f"({VISIBLE})(document.querySelector('#plan-map-rail .map-zoom-hint'))")
    # 손가락 화면(휴대폰): 같은 코스를 만들어도 안내가 없다.
    context = page.context.browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, timezone_id='Asia/Seoul', bypass_csp=True)
    try:
        phone = context.new_page()
        phone.add_init_script(DATE_SHIFT % round(1000 * (fixed_morning().timestamp() - time.time())))
        phone.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        phone.goto(base, wait_until='networkidle')
        phone.wait_for_function("typeof statusData!=='undefined'&&!!statusData&&document.querySelector('.simple-plan-form')&&DatemateLater.loaded")
        assert not phone.evaluate("matchMedia('(hover:hover) and (pointer:fine)').matches")
        generate(phone)
        wait_for_selected_detail(phone)
        phone.wait_for_selector('#plan-map-slot .map-zoom-hint', state='attached')
        assert not phone.evaluate(f"({VISIBLE})(document.querySelector('#plan-map-slot .map-zoom-hint'))")
    finally:
        context.close()
    assert errors == []


# ---------------------------------------------------------------- 8 휴대폰 메뉴
MENU = f"""()=>{{const t=document.querySelector('#results-menu-toggle'),nav=document.querySelector('body > header nav'),bar=document.querySelector('#results-actionbar'),vis={VISIBLE};
  const r=t?.getBoundingClientRect(),on=nav.querySelector(':scope > .active');
  return {{toggle:vis(t),w:r?.width,h:r?.height,name:t?.textContent.trim(),expanded:t?.getAttribute('aria-expanded'),controls:t?.getAttribute('aria-controls'),navId:nav.id,
    nav:vis(nav),bar:vis(bar),focus:document.activeElement===on?'current':document.activeElement===t?'toggle':document.activeElement?.id||document.activeElement?.tagName,
    markOn:nav.style.getPropertyValue('--mark-on'),markX:nav.style.getPropertyValue('--mark-x'),markW:nav.style.getPropertyValue('--mark-w'),
    onX:on?on.offsetLeft+'px':'',onW:on?on.offsetWidth+'px':'',current:on?.id,navTop:nav.getBoundingClientRect().top,anim:getComputedStyle(nav).animationName,
    headerOver:document.querySelector('body > header').scrollWidth>document.querySelector('body > header').clientWidth+1,pageOver:document.documentElement.scrollWidth>innerWidth}}}}"""


# 단추의 바탕·글자색과 여백, 열렸을 때 써야 할 토큰 색(--night-soft·--night).
MENU_LOOK = """()=>{const t=document.querySelector('#results-menu-toggle'),s=getComputedStyle(t),p=document.createElement('i');
  p.style.cssText='background:var(--night-soft);color:var(--night);transition:none';document.body.append(p);const w=getComputedStyle(p),want=[w.backgroundColor,w.color];p.remove();
  return {look:[s.backgroundColor,s.color],want,pad:s.paddingLeft}}"""


def test_phone_menu_button_swaps_the_bar_for_the_menu(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    # 첫 화면에는 단추가 없다(메뉴 바가 그대로 있다).
    home = page.evaluate(MENU)
    assert not home['toggle'] and home['nav'], home
    generate(page)
    wait_for_selected_detail(page)
    page.wait_for_selector('#results-actionbar button')
    closed = page.evaluate(MENU)
    assert closed['toggle'] and closed['w'] >= 44 and closed['h'] >= 44 and closed['name'] == '메뉴', closed
    assert closed['expanded'] == 'false' and closed['controls'] == closed['navId'] and closed['navId'], closed
    assert not closed['nav'] and closed['bar'], closed
    page.locator('#results-menu-toggle').click()
    page.wait_for_function(f"({MENU})().nav")
    page.wait_for_timeout(300)
    opened = page.evaluate(MENU)
    assert opened['expanded'] == 'true' and opened['nav'] and not opened['bar'], opened
    # 열린 동안은 단추가 남색으로 바뀐다(보임 규칙이 열림 규칙을 이기면 흰색 그대로 남는다).
    look = page.evaluate(MENU_LOOK)
    assert look['look'] == look['want'], look
    # 지금 항목('추천 결과')에 포커스, 고른 표시는 그 칸 자리.
    assert opened['focus'] == 'current' and opened['current'] == 'nav-results', opened
    assert opened['markOn'] == '1' and opened['markX'] == opened['onX'] and opened['markW'] == opened['onW'], opened
    assert opened['anim'] == 'results-menu-in', opened
    # 메뉴 바는 막대 자리(화면 아래)에 나온다.
    assert opened['navTop'] > 844 - 120, opened
    # Esc 로 닫고 단추로 돌아온다.
    page.keyboard.press('Escape')
    back = page.evaluate(MENU)
    page.wait_for_function(f"(()=>{{const l=({MENU_LOOK})();return l.look[0]!==l.want[0]}})()")
    assert back['expanded'] == 'false' and not back['nav'] and back['bar'] and back['focus'] == 'toggle', back
    # '추천 결과'를 다시 골라도 닫힌다.
    page.locator('#results-menu-toggle').click()
    page.wait_for_function(f"({MENU})().nav")
    page.locator('#nav-results').click()
    page.wait_for_function(f"!({MENU})().nav")
    again = page.evaluate(MENU)
    # 포커스는 숨은 메뉴 항목에 남지 않는다(결과 화면이 제목으로 옮기거나, 아니면 단추로).
    assert again['bar'] and again['expanded'] == 'false' and again['focus'] in ('toggle', 'results-title'), again
    # 다른 메뉴로 가면 그 화면의 메뉴 바가 보이고 단추는 없다.
    page.locator('#results-menu-toggle').click()
    page.wait_for_function(f"({MENU})().nav")
    page.locator('#nav-explore').click()
    page.wait_for_function("document.body.classList.contains('show-explore')")
    explore = page.evaluate(MENU)
    assert not explore['toggle'] and explore['nav'] and explore['expanded'] == 'false', explore
    # 담은 장소 막대는 결과 화면에 없다(메뉴 바와 겹치지 않는다).
    assert page.evaluate("[...document.querySelectorAll('#basket-dock,.basket-dock')].every(d=>!d.closest('body:not(.show-explore)')||getComputedStyle(d).display==='none')")
    assert errors == []


def test_phone_menu_button_is_only_where_the_bar_replaces_the_menu(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 1440, 'height': 900})
    generate(page)
    wait_for_selected_detail(page)
    assert not page.evaluate(MENU)['toggle']
    for width, height in ((320, 640), (390, 844)):
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_function(f"({MENU})().toggle")
        state = page.evaluate(MENU)
        assert not state['headerOver'] and not state['pageOver'], (width, state)
        assert page.evaluate(MENU_LOOK)['pad'] == ('10px' if width <= 360 else '12px'), width
        # 머리글 안에 다 들어간다(로고·빠른 검색·메뉴가 겹치지 않는다).
        boxes = page.evaluate("""()=>[...document.querySelectorAll('body > header > :is(.brand,#quick-search-open,#results-menu-toggle)')].map(e=>{const r=e.getBoundingClientRect();return [r.left,r.right]})""")
        assert all(a[1] <= b[0] + 0.5 for a, b in zip(boxes, boxes[1:])) and boxes[-1][1] <= width, (width, boxes)
    # 움직임 줄이기: 메뉴가 나타날 때 움직이지 않는다.
    page.emulate_media(reduced_motion='reduce')
    page.locator('#results-menu-toggle').click()
    page.wait_for_function(f"({MENU})().nav")
    assert page.evaluate(MENU)['anim'] == 'none'
    # 넓은 화면으로 바뀌면 열린 상태를 지운다.
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.wait_for_function("!document.body.classList.contains('results-menu-open')")
    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.evaluate(MENU)['bar']
    # 인쇄에는 없다.
    page.emulate_media(media='print')
    assert not page.evaluate(f"({VISIBLE})(document.querySelector('#results-menu-toggle'))")
    assert errors == []

