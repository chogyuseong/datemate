"""네이버 지도의 합쳐진 주변 식당 표시(2026-12-29, 133번째 배포 운영 확인 문제 3, static/maps.js drawPlanMap).

같은 식당이 여러 장소의 주변 식당에 들면 표시 하나로 합친다. 운영 성수 코스에서 '1-3 / 2-2', '2-2 / 2-1 / 3-3' 글자가
지름 38px 동그라미 밖으로 나와 옆 표시와 겹쳤다. 이제 합친 표시는 장소 번호의 합침 표시(.route-stop-merged)처럼 알약 모양이고
'1-3 외 1'처럼 짧게 보인다. 전체 번호는 title·정보창·화면 읽기 글에 그대로 남고, 누르면 전처럼 정보창이 열린다.
네이버 지도는 가짜 SDK(map_stubs.NAVER_STUB)라 표시 HTML 을 네이버처럼(왼쪽 위 = 좌표 - anchor) 지도 칸에 놓고 잰다."""
from map_stubs import NAVER_STUB
from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401  (audit_page 는 fixture)

# 1-3 과 2-2 는 같은 식당, 2-1·3-3 과 3-1 도 같은 식당(좌표가 같으면 합친다). 나머지는 혼자.
SHARED_A = dict(id='food-a', name='합친 식당 가', lat=37.5441, lon=127.0561)
SHARED_B = dict(id='food-b', name='합친 식당 나', lat=37.5452, lon=127.0572)


def food(i, j):
    if (i, j) in ((0, 2), (1, 1)):
        return dict(SHARED_A)
    if (i, j) in ((1, 0), (2, 2), (2, 0)):
        return dict(SHARED_B)
    return dict(id=f'food-{i}-{j}', name=f'식당 {i}-{j}', lat=37.540 + i * .002 + j * .0005, lon=127.050 + j * .0005)


MARKERS = """()=>window.__naverMarkers.filter(m=>!m.removed&&/restaurant-marker/.test(m.options.icon.content)).map(m=>m.options)"""
LAYOUT = """list=>{const host=document.querySelector('.plan-map .naver-plan-map');host.replaceChildren();
  host.scrollIntoView({block:'center',behavior:'instant'});const box=host.getBoundingClientRect();
  return list.map((o,i)=>{const x=60+(i%4)*90,y=50+Math.floor(i/4)*80,el=document.createElement('div');
    el.style.cssText=`position:absolute;left:${x-o.icon.anchor.x}px;top:${y-o.icon.anchor.y}px`;el.innerHTML=o.icon.content;host.append(el);
    const mark=el.firstElementChild,r=mark.getBoundingClientRect();
    // 보이는 글자 상자만(화면 읽기용 .visually-hidden 글은 1px 칸에 잘려 보이지 않는다).
    const text=[...mark.childNodes].filter(n=>n.nodeType===3||!n.matches('.visually-hidden')).flatMap(n=>{const range=document.createRange();range.selectNodeContents(n);
      return [...range.getClientRects()];}).filter(t=>t.width>2&&t.height>2);
    return {title:o.title,shown:[...mark.childNodes].filter(n=>n.nodeType===3||!n.matches('.visually-hidden')).map(n=>n.textContent).join('').trim(),
      spoken:mark.textContent.trim(),w:Math.round(r.width),h:Math.round(r.height),
      dx:Math.round(r.left+r.width/2-box.left-x),dy:Math.round(r.top+r.height/2-box.top-y),
      inside:text.every(t=>t.left>=r.left-.5&&t.right<=r.right+.5&&t.top>=r.top-.5&&t.bottom<=r.bottom+.5)};});}"""


def test_merged_restaurant_markers_fit_their_text_inside_a_pill(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.evaluate(NAVER_STUB)

    def matches(route):
        count = page.evaluate('selected.places.length')
        route.fulfill(json={'groups': [{'after_index': i, 'restaurants': [dict(food(i, j), cuisine='일식', address='서울 성동구', distance_m=200,
                                                                                 search_radius_m=500) for j in range(3)]} for i in range(count)]})
    page.route('**/api/plans/*/restaurant-matches', matches)
    page.route('**/api/plans/*/meal-rescue', lambda route: route.fulfill(json={'restaurants': [], 'message': ''}))
    generate(page)
    wait_for_selected_detail(page)
    assert page.evaluate('selected.places.length') >= 3
    page.evaluate("plans.forEach(p=>{p.conditions.mode='real';p.places.forEach(x=>x.demo=false)});renderResults();renderDetail()")
    wait_for_selected_detail(page)
    page.wait_for_function(f"({MARKERS})().length>=6", timeout=20000)
    options = page.evaluate(MARKERS)
    titles = sorted(o['title'] for o in options)
    # 전체 번호와 식당 이름은 title 에 그대로(합친 순서: 장소 순 → 식당 순).
    assert '1-3 / 2-2 · 합친 식당 가' in titles and '2-1 / 3-1 / 3-3 · 합친 식당 나' in titles, titles
    rows = page.evaluate(LAYOUT, options)
    by_title = {r['title']: r for r in rows}
    two, three = by_title['1-3 / 2-2 · 합친 식당 가'], by_title['2-1 / 3-1 / 3-3 · 합친 식당 나']
    # 보이는 글은 짧게, 화면 읽기 글은 전체 번호.
    assert (two['shown'], three['shown']) == ('1-3 외 1', '2-1 외 2'), (two, three)
    assert (two['spoken'].replace('1-3 외 1', '', 1).strip(), three['spoken'].replace('2-1 외 2', '', 1).strip()) == ('1-3 / 2-2', '2-1 / 3-1 / 3-3')
    for row in rows:
        # 글자는 표시 안에, 표시 가운데는 좌표 점에 그대로.
        # (scrollWidth 는 휴대폰 누름 여백 ::after 44px 때문에 늘 넓어 쓰지 않는다 — 글자 상자로 잰다.)
        assert row['inside'], row
        assert abs(row['dx']) <= 1 and abs(row['dy']) <= 1, row
        assert row['h'] == 38, row
    # 한 식당 표시는 지름 38px 동그라미 그대로, 합친 표시는 더 넓은 알약.
    single = [r for r in rows if '/' not in r['title']]
    assert single and all(r['w'] == 38 and r['shown'] == r['spoken'] for r in single), single
    assert two['w'] > 38 and three['w'] > 38, (two, three)
    # 가장 긴 경우(한 식당이 다섯 장소 × 세 식당 모두에 든 경우 '1-1 외 14')도 알약 안에 들어간다.
    longest = dict(two, title='x', icon=dict(anchor=dict(x=28, y=19), content=next(o for o in options if o['title'].startswith('1-3 / 2-2'))['icon']['content']
                                                 .replace('1-3 외 1', '1-1 외 14')))
    assert page.evaluate(LAYOUT, [longest])[0]['inside']
    # 누르면 전처럼 그 식당 정보창이 열리고 제목에 전체 번호가 있다.
    page.evaluate("""()=>{const l=window.__naverListeners.find(l=>!l.removed&&l.name==='click'&&/1-3 \\/ 2-2/.test(l.target.options?.title||''));l.fn();}""")
    opened = page.evaluate("window.__opened.at(-1)?.querySelector?.('strong')?.textContent")
    assert opened == '1-3 / 2-2 · 합친 식당 가', opened
    assert errors == []
