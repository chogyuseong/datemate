"""결과 화면의 '…로 이동'이 늦게 길어지는 칸을 지나도 목적지에 닿는다(2026-12-29, 133번째 배포 운영 확인 문제 1).

운영 성수 코스(390×844)에서 아래 막대 [지도 보기]가 지도까지 가지 않고 마지막 장소의 '주변 식당' 카드 중간에서 멈췄다.
부드럽게 내려가는 동안 화면 근처에 온 주변 식당 메뉴·사진·블로그 칸이 그때 자료를 받아 길어져 지도가 아래로 밀리는데,
브라우저는 처음 계산한 자리에서 스크롤을 끝냈다. 로컬 데모 코스에는 그 자료가 없어 드러나지 않았다.
여기서는 데모 코스를 실제 장소 코스처럼 다시 그리고, 메뉴·사진·블로그 응답을 늦춰 운영 상황을 만든다
(static/festivals.js scrollIntoViewSettled)."""
import pytest

from test_functional_audit import audit_page, wait_for_selected_detail  # noqa: F401  (audit_page 는 fixture)
from test_results_extras_ui import POSTS, mount_photo_routes, real_results

MENU = {'status': 'not_found', 'items': [], 'reason': 'not_collected', 'source_kind': 'map_link', 'source_url': 'https://map.naver.com/p/search/x',
        'tour_menu': {'first': '에비가츠동', 'treat': '에비에비가츠동 / 대창 소고기 카레 누들 / 모듬 카레 누들 등',
                      'source_url': 'https://korean.visitkorea.or.kr/'}}
# 외부 자료가 늦게 오는 운영 상황: 메뉴·사진·블로그 응답을 0.7초 늦춘다(화면 근처에 와서 받기 시작한 뒤 길어진다).
SLOW_FETCH = """ms=>{const f=window.fetch;window.fetch=async(...a)=>{const u=String(a[0]?.url||a[0]);
  if(/\\/api\\/places\\/[^/]+\\/(menu|media|blogs)/.test(u))await new Promise(r=>setTimeout(r,ms));return f(...a);};}"""
# 목적지가 block:'start' 자리(scroll-padding-top + scroll-margin-top)에 있는지. 문서 끝이라 더 못 내려가면 그 아래여도 된다.
AT_START = """s=>{const t=document.querySelector(s);if(!t)return false;const r=t.getBoundingClientRect(),root=document.documentElement,
  want=(parseFloat(getComputedStyle(root).scrollPaddingTop)||0)+(parseFloat(getComputedStyle(t).scrollMarginTop)||0);
  return Math.abs(r.top-want)<=3||(r.top>want&&scrollY>=root.scrollHeight-root.clientHeight-1)}"""
GAP = """s=>{const t=document.querySelector(s),root=document.documentElement;
  return Math.round(t.getBoundingClientRect().top-(parseFloat(getComputedStyle(root).scrollPaddingTop)||0)-(parseFloat(getComputedStyle(t).scrollMarginTop)||0))}"""


def slow_real_results(page, base, width, height):
    page.set_viewport_size({'width': width, 'height': height})
    mount_photo_routes(page, base, count=3)
    page.route('**/api/places/*/blogs?*', lambda route: route.fulfill(json={'posts': POSTS, 'search_url': 'https://search.naver.com/x', 'message': ''}))
    page.route('**/api/places/*/menu?*', lambda route: route.fulfill(json=MENU))

    def matches(route):
        count = page.evaluate('selected.places.length')
        route.fulfill(json={'groups': [{'after_index': i, 'restaurants': [
            {'id': f'tour-food-{i}-{j}', 'name': f'식당 {i}-{j}', 'cuisine': '일식', 'address': '서울특별시 성동구 연무장5가길 26',
             'distance_m': 200 + j, 'search_radius_m': 500, 'lat': 37.544 + i * .001, 'lon': 127.05 + j * .0002} for j in range(3)]}
            for i in range(count)]})
    page.route('**/api/plans/*/restaurant-matches', matches)
    page.route('**/api/plans/*/meal-rescue', lambda route: route.fulfill(json={'restaurants': [], 'message': ''}))
    page.evaluate(SLOW_FETCH, 700)
    page.emulate_media(reduced_motion='reduce')
    real_results(page, base)
    wait_for_selected_detail(page)
    page.wait_for_selector('#plan-detail .meal-suggestions .meal-card')
    page.evaluate("scrollTo({top:0,behavior:'instant'})")


@pytest.mark.parametrize('motion', ['no-preference', 'reduce'])
def test_phone_map_button_reaches_the_map_past_late_growing_panels(audit_page, motion):
    page, base, errors = audit_page
    slow_real_results(page, base, 390, 844)
    page.emulate_media(reduced_motion=motion)
    page.locator('.results-actionbar-map').click()
    # 운영에서 잰 3.5초 안에 지도 자리에 닿고, 단추가 '일정 보기'로 바뀐다.
    try:
        page.wait_for_function(f"({AT_START})('#plan-map-slot')&&document.querySelector('.results-actionbar-map').innerText.trim()==='일정 보기'",
                               timeout=3500)
    except Exception:
        raise AssertionError(('지도에 닿지 못함', page.evaluate(GAP, '#plan-map-slot'),
                              page.locator('.results-actionbar-map').inner_text()))
    # 다시 누르면 첫 장소로 돌아간다.
    page.locator('.results-actionbar-map').click()
    page.wait_for_function(f"({AT_START})('#plan-detail .stop')", timeout=3500)
    assert errors == []


@pytest.mark.parametrize('width,height', [(390, 844), (1440, 900)])
def test_festival_jump_reaches_the_festival_section(audit_page, width, height):
    page, base, errors = audit_page
    slow_real_results(page, base, width, height)
    page.emulate_media(reduced_motion='no-preference')
    page.wait_for_selector('#festival-jump:not([hidden])')
    page.locator('#festival-jump').click()
    try:
        page.wait_for_function(f"({AT_START})('#festival-section')", timeout=3500)
    except Exception:
        raise AssertionError(('축제 구역에 닿지 못함', page.evaluate(GAP, '#festival-section')))
    assert errors == []


def test_phone_stop_card_map_link_reaches_the_map(audit_page):
    page, base, errors = audit_page
    slow_real_results(page, base, 390, 844)
    page.emulate_media(reduced_motion='no-preference')
    page.evaluate("document.querySelectorAll('#plan-detail details.stop-more').forEach(d=>d.open=true)")
    page.evaluate("scrollTo({top:0,behavior:'instant'})")
    page.locator('#plan-detail .stop .stop-map-focus').first.click()
    try:
        page.wait_for_function(f"({AT_START})('#plan-map-slot .map-focus-status')", timeout=3500)
    except Exception:
        raise AssertionError(('지도 안내 줄에 닿지 못함', page.evaluate(GAP, '#plan-map-slot .map-focus-status')))
    assert errors == []
