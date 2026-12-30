"""지도에서 고르기 창의 「내 위치 찾기」(2026-12-26 사용자 요청 '지도에서 고르기 누르면 나타나는 지도에 내 위치 찾기 버튼 추가해',
docs/superpowers/specs/2026-12-26-edit-conditions-on-results-design.md '추가 요청').

창(static/location-picker.js openLocationPicker)의 지도 오른쪽 아래에 동그란 단추가 있다(2026-12-28 전에는 오른쪽 위). 누르면 지도가 내 위치로 옮겨 가고 그곳이 선택된다(확정은 아래 단추).
오차 1km 이내는 바로 선택, 1–20km 는 선택하되 오차를 알림, 20km 초과·정확도 모름은 지도만 옮긴다. 권한 거부·시간 초과·미지원은 창 안에서
알리고 앞서 고른 위치는 그대로다. 찾는 동안 다른 곳을 고르거나 창을 닫으면 늦게 온 위치는 버린다.
위치는 가짜(getCurrentPosition 바꿔치기), 시·도 확인(/api/locations/region)도 가짜 응답이다. 네이버 지도는 tests/map_stubs.py 가짜 SDK."""
import pytest

from map_stubs import NAVER_STUB
from test_condition_search_ui import fake_geolocation
from test_quick_conditions_ui import opened, region_reply, server  # noqa: F401  (server 는 fixture)

GWANGAN = {'status': 'ok', 'region': '부산', 'label': '부산광역시 수영구 광안동', 'message': ''}
SEONGSU = {'status': 'ok', 'region': '서울', 'label': '서울특별시 성동구 성수동1가', 'message': ''}
PICKED = "document.querySelector('.location-picked').textContent"
LOCATE_STATUS = "document.querySelector('.location-locate-status').textContent"
# 네이버 지도 가짜에 이 창이 쓰는 지도 중심·표시 옮기기를 더한다.
NAVER_PICKER = """()=>{const M=naver.maps.Map,K=naver.maps.Marker;
  naver.maps.Map=function(el,opts){M.call(this,el,opts);this.center=opts.center;this.zoom=opts.zoom;
    this.setCenter=c=>{this.center=c;};this.getCenter=()=>this.center;this.setZoom=z=>{this.zoom=z;};window.__pickerMap=this;};
  naver.maps.Marker=function(o){K.call(this,o);this.setPosition=p=>{this.options.position=p;};};}"""
HOLD_GEO = """pos=>{window.__geoRelease=null;navigator.geolocation.getCurrentPosition=(ok)=>{
  window.__geoRelease=()=>ok({coords:{latitude:pos.lat,longitude:pos.lon,accuracy:pos.accuracy}});};}"""


# 2026-12-28 iOS 느낌 개편: '지도에서 고르기'는 '어디서' 맨 위 두 단추 줄(.locate-row, '내 위치 찾기'와 나란히)로 옮겼다.
def open_picker(page, naver=False):
    if naver:
        page.evaluate(NAVER_STUB)
        page.evaluate(NAVER_PICKER)
    page.locator('#conditions .locate-row').get_by_role('button', name='지도에서 고르기', exact=True).click()
    if naver:
        page.wait_for_function('!!window.__pickerMap')
    else:
        page.wait_for_function('!!locationMap', timeout=25000)
    dialog = page.locator('#dialog')
    return dialog, dialog.get_by_role('button', name='내 위치 찾기', exact=True)


def center(page, naver=False):
    if naver:
        return page.evaluate('[__pickerMap.center.lat(),__pickerMap.center.lng()]')
    return page.evaluate('[locationMap.getCenter().lat,locationMap.getCenter().lng]')


@pytest.mark.parametrize('naver', [False, True], ids=['leaflet', 'naver'])
def test_my_location_moves_the_map_and_selects_it(server, naver):
    with opened(server, permissions=['geolocation']) as (page, errors):
        page.set_viewport_size({'width': 1280, 'height': 900})
        seen = region_reply(page, GWANGAN)
        dialog, locate = open_picker(page, naver)
        assert locate.is_visible()
        fake_geolocation(page, [{'lat': 35.153, 'lon': 129.118, 'accuracy': 30}])
        locate.click()
        page.wait_for_function(f"{PICKED}.includes('부산광역시 수영구 광안동 · 현재 위치')")
        lat, lon = center(page, naver)
        assert abs(lat - 35.153) < 1e-6 and abs(lon - 129.118) < 1e-6
        # 단추를 누른 것이 지도 누름(지도에서 선택)으로 함께 처리되지 않는다 — 시·도 확인은 내 위치 한 번뿐.
        assert seen == [{'lat': 35.153, 'lon': 129.118}]
        # 정확한 위치를 먼저 새로 요청한다(조건 화면의 현재 위치 칩과 같은 읽기).
        calls = page.evaluate('__geoCalls')
        assert calls[0]['enableHighAccuracy'] is True and calls[0]['maximumAge'] == 0
        # 바로 적용하지 않는다: 확정은 아래 단추.
        assert page.locator('[name=origin_name]').input_value() == ''
        dialog.get_by_role('button', name='이 지역에서 데이트하기', exact=True).click()
        page.wait_for_function("!document.querySelector('#dialog').open")
        assert page.locator('[name=origin_name]').input_value() == '부산광역시 수영구 광안동 · 현재 위치'
        assert page.locator('[name=region]').input_value() == '부산'
        assert page.evaluate('[locationState.origin.lat,locationState.origin.lon]') == [35.153, 129.118]


def test_denied_timeout_and_unsupported_keep_the_previous_choice(server):
    with opened(server, permissions=['geolocation']) as (page, errors):
        page.set_viewport_size({'width': 1280, 'height': 900})
        region_reply(page, SEONGSU)
        dialog, locate = open_picker(page)
        page.evaluate('locationMap.setView([37.5446,127.0559],15,{animate:false})')
        dialog.get_by_role('button', name='지도 중심을 선택', exact=True).click()
        page.wait_for_function(f"{PICKED}.includes('성수동1가 · 지도에서 선택')")
        before = page.evaluate(PICKED)
        confirm = dialog.get_by_role('button', name='이 지역에서 데이트하기', exact=True)
        for outcomes, text in (([{'error': 1}], '위치 권한이 허용되지 않았어요'),
                               ([{'error': 3}, {'error': 3}], '시간이 너무 오래 걸렸어요')):
            fake_geolocation(page, outcomes)
            locate.click()
            page.wait_for_function(f"{LOCATE_STATUS}.includes({text!r})")
            assert page.evaluate(PICKED) == before
            assert confirm.is_enabled() and locate.is_enabled()
        page.evaluate("Object.defineProperty(navigator,'geolocation',{value:undefined,configurable:true})")
        locate.click()
        page.wait_for_function(f"{LOCATE_STATUS}.includes('현재 위치를 쓸 수 없어요')")
        assert page.evaluate(PICKED) == before
        confirm.click()
        assert page.locator('[name=origin_name]').input_value() == '서울특별시 성동구 성수동1가 · 지도에서 선택'


def test_rough_position_is_selected_with_a_note(server):
    with opened(server, permissions=['geolocation']) as (page, errors):
        region_reply(page, GWANGAN)
        dialog, locate = open_picker(page)
        fake_geolocation(page, [{'lat': 35.153, 'lon': 129.118, 'accuracy': 5000}])
        locate.click()
        page.wait_for_function(f"{PICKED}.includes('광안동 · 현재 위치')")
        assert '오차 약 5km' in page.evaluate(LOCATE_STATUS)
        assert dialog.get_by_role('button', name='이 지역에서 데이트하기', exact=True).is_enabled()


@pytest.mark.parametrize('accuracy', [30000, None], ids=['far', 'unknown'])
def test_too_rough_position_only_moves_the_map(server, accuracy):
    with opened(server, permissions=['geolocation']) as (page, errors):
        seen = region_reply(page, GWANGAN)
        dialog, locate = open_picker(page)
        before = page.evaluate(PICKED)
        # 정확도를 모름 = coords.accuracy 가 없음.
        fake_geolocation(page, [{'lat': 35.153, 'lon': 129.118, **({'accuracy': accuracy} if accuracy else {})}])
        locate.click()
        page.wait_for_function(f"{LOCATE_STATUS}.includes('지도를 눌러')")
        lat, lon = center(page)
        assert abs(lat - 35.153) < 1e-6 and abs(lon - 129.118) < 1e-6
        assert page.evaluate(PICKED) == before
        assert dialog.get_by_role('button', name='이 지역에서 데이트하기', exact=True).is_disabled()
        assert seen == []
        assert ('오차가 너무 커서' if accuracy else '정확도를 알 수 없어') in page.evaluate(LOCATE_STATUS)


def test_late_position_is_ignored_after_another_choice_or_closing(server):
    with opened(server, permissions=['geolocation']) as (page, errors):
        page.set_viewport_size({'width': 1280, 'height': 900})
        seen = region_reply(page, SEONGSU)
        dialog, locate = open_picker(page)
        # 찾는 동안 단추를 잠그고 알린다.
        page.evaluate(HOLD_GEO, {'lat': 35.153, 'lon': 129.118, 'accuracy': 30})
        locate.click()
        page.wait_for_function('!!window.__geoRelease')
        assert locate.is_disabled()
        assert page.locator('.location-locate-status').get_attribute('role') == 'status'
        assert '찾고 있어요' in page.evaluate(LOCATE_STATUS)
        # 그사이 지도에서 다른 곳을 고른다 → 늦게 온 내 위치는 버린다.
        page.evaluate('locationMap.setView([37.5446,127.0559],15,{animate:false})')
        dialog.get_by_role('button', name='지도 중심을 선택', exact=True).click()
        page.wait_for_function(f"{PICKED}.includes('성수동1가 · 지도에서 선택')")
        page.evaluate('__geoRelease()')
        page.wait_for_timeout(400)
        assert '지도에서 선택' in page.evaluate(PICKED)
        assert len(seen) == 1
        lat, lon = center(page)
        assert abs(lat - 37.5446) < 1e-3
        assert locate.is_enabled()
        # 창을 닫은 뒤 온 위치도 버린다(오류 없이, 출발지도 그대로).
        page.evaluate(HOLD_GEO, {'lat': 35.153, 'lon': 129.118, 'accuracy': 30})
        locate.click()
        page.wait_for_function('!!window.__geoRelease')
        page.evaluate("document.querySelector('#dialog').close()")
        page.evaluate('__geoRelease()')
        page.wait_for_timeout(400)
        assert len(seen) == 1
        assert page.locator('[name=origin_name]').input_value() == ''


def test_phone_button_size_place_and_no_overflow(server):
    with opened(server, permissions=['geolocation']) as (page, errors):
        dialog, locate = open_picker(page)
        box = locate.bounding_box()
        assert box['height'] >= 44
        canvas = page.locator('#location-map').bounding_box()
        # 지도 영역 안 오른쪽 아래(엄지 자리). 2026-12-28 iOS 느낌 개편 지시로 오른쪽 위 글자 단추 → 오른쪽 아래 동그라미로 옮겼다.
        # 확대 단추(왼쪽 위)·저작권 표시(오른쪽 아래)와 겹치지 않는 것은 그대로 본다. 단추 이름(글)은 그대로 '내 위치 찾기'(open_picker 가 이름으로 찾는다).
        assert canvas['x'] + canvas['width'] / 2 <= box['x'] and box['x'] + box['width'] <= canvas['x'] + canvas['width'] + 1
        assert canvas['y'] + canvas['height'] / 2 <= box['y'] and box['y'] + box['height'] <= canvas['y'] + canvas['height']
        for control in ('.leaflet-control-zoom', '.leaflet-control-attribution'):
            other = page.locator(f'#location-map {control}').bounding_box()
            assert (box['x'] >= other['x'] + other['width'] or other['x'] >= box['x'] + box['width']
                    or box['y'] >= other['y'] + other['height'] or other['y'] >= box['y'] + box['height']), control
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.evaluate("document.querySelector('#dialog').scrollWidth<=document.querySelector('#dialog').clientWidth")


def test_button_stays_usable_when_the_map_cannot_be_drawn(server):
    with opened(server, permissions=['geolocation']) as (page, errors):
        region_reply(page, GWANGAN)
        page.evaluate("()=>{loadLeaflet=()=>Promise.reject(Error('공개 지도 로딩 실패'));}")
        page.locator('#conditions .locate-row').get_by_role('button', name='지도에서 고르기', exact=True).click()
        # 지도 자리 대신 '지도 중심을 선택' 바로 위 줄로 내려온다.
        page.wait_for_function("document.querySelector('#dialog .location-locate.is-inline')?.nextElementSibling?.textContent==='지도 중심을 선택'")
        dialog = page.locator('#dialog')
        locate = dialog.get_by_role('button', name='내 위치 찾기', exact=True)
        assert locate.is_visible()
        assert page.evaluate('locationMap') is None
        fake_geolocation(page, [{'lat': 35.153, 'lon': 129.118, 'accuracy': 30}])
        locate.click()
        page.wait_for_function(f"{PICKED}.includes('광안동 · 현재 위치')")


# ── QA-43(docs/QA_REPORT-2026-12-26-6th.ko.md): 휴대폰에서 '내 위치 찾기' 안내가 창 아래에 가려졌다(390×844 14%만, 375×667·360×740 0%).
# 안내(찾는 중·거부·시간 초과·오차 큼·성공)는 어떤 크기에서도 스크롤하지 않고 전부 보여야 한다 — 안내 글 전체가 화면·창·스크롤 상자 안에 있고
# 그 위를 다른 것(고정 단추 줄 등)이 덮지 않는다(글 네 귀퉁이와 가운데를 elementFromPoint 로 확인).
FULLY_SHOWN = """(()=>{const s=document.querySelector('.location-locate-status'),r=s.getBoundingClientRect();
  const out={top:Math.round(r.top),bottom:Math.round(r.bottom),height:Math.round(r.height),inner:innerHeight,clipped:[],covered:[]};
  if(!r.height){out.ok=false;return out;}
  for(let e=s.parentElement;e;e=e.parentElement){const st=getComputedStyle(e);
    if(/(auto|scroll|hidden|clip)/.test(st.overflow+st.overflowY)){const b=e.getBoundingClientRect();
      if(r.top<b.top-0.5||r.bottom>b.bottom+0.5)out.clipped.push(e.className||e.id||e.tagName);}}
  const pts=[[r.left+4,r.top+3],[r.right-4,r.top+3],[r.left+4,r.bottom-3],[r.right-4,r.bottom-3],[(r.left+r.right)/2,(r.top+r.bottom)/2]];
  for(const [x,y] of pts){const hit=document.elementFromPoint(x,y);if(!hit||!(hit===s||s.contains(hit)))out.covered.push([Math.round(x),Math.round(y),hit&&(hit.className||hit.tagName)]);}
  out.ok=r.top>=0&&r.bottom<=innerHeight&&!out.clipped.length&&!out.covered.length;return out;})()"""


@pytest.mark.parametrize('width,height', [(390, 844), (375, 667), (360, 740), (320, 568)], ids=['390x844', '375x667', '360x740', '320x568'])
def test_qa43_locate_messages_are_fully_visible_without_scrolling(server, width, height):
    with opened(server, permissions=['geolocation']) as (page, errors):
        page.set_viewport_size({'width': width, 'height': height})
        region_reply(page, GWANGAN)
        dialog, locate = open_picker(page)
        for outcomes, text in (([{'error': 1}], '위치 권한이 허용되지 않았어요'),
                               ([{'lat': 35.153, 'lon': 129.118, 'accuracy': 30000}], '오차가 너무 커서')):
            fake_geolocation(page, outcomes)
            locate.click()
            page.wait_for_function(f"{LOCATE_STATUS}.includes({text!r})")
            page.wait_for_timeout(150)
            shown = page.evaluate(FULLY_SHOWN)
            assert shown['ok'], (width, height, text, shown)
