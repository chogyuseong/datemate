"""Venue map links keep the business name, branch and correct location."""
from test_functional_audit import audit_page,generate


def test_map_query_order_name_integrity_and_legacy_links(audit_page):
    page,base,errors=audit_page
    cases=[
        ({'name':'박흥권 탁구 클럽','address':'서울특별시 강남구 선릉로 664 건설빌딩 지하1층'},'서울 강남구 박흥권 탁구 클럽'),
        ({'name':'클라이밍파크 종로3가점','address':'서울 종로구 종로3가 119 4층'},'서울 종로구 클라이밍파크 종로3가점'),
        ({'name':'종로3가 카페','address':None},'서울 종로3가 카페'),
        ({'name':'SAAN 2','address':'서울 중구 충무로4길 3 1층'},'서울 중구 SAAN 2')]
    for place,query in cases:
        result=page.evaluate("p=>({query:placeMapQuery(p),href:placeMapLink('지도',p).href})",place)
        assert result['query']==query
        assert page.evaluate('href=>decodeURIComponent(new URL(href).pathname.split("/p/search/")[1])',result['href'])==query
    assert page.evaluate("searchQueryAddressOnly('클라이밍파크 종로3가점 서울 종로구 종로3가 119 4층')")=='클라이밍파크 종로3가점 서울 종로구 종로3가 119'
    assert page.evaluate("searchQueryAddressOnly('서울 강남구 박흥권 탁구 클럽')")=='서울 강남구 박흥권 탁구 클럽'
    assert page.evaluate("placeSearchQuery({name:'종로3가 카페',address:'서울 종로구 돈화문로 11 3층'})")=='종로3가 카페 서울 종로구 돈화문로 11'
    href=page.evaluate("normalizeLink('https://map.naver.com/p/search/'+encodeURIComponent('박흥권 탁구 클럽 서울특별시 강남구 선릉로 664 건설빌딩 지하1층'))")
    assert page.evaluate('u=>decodeURIComponent(new URL(u).pathname.split("/p/search/")[1])',href)=='서울 강남구 박흥권 탁구 클럽'


def test_verified_business_id_upgrades_map_links_without_accepting_unverified_ids(audit_page):
    page,base,errors=audit_page
    page.evaluate("document.querySelector('main').append(placeMapLink('테스트 지도',{id:'map-id-check',name:'검증 업체 종로점',address:'서울 종로구 종로 1'}))")
    anchor=page.get_by_role('link',name='테스트 지도',exact=True)
    assert '/p/search/' in anchor.get_attribute('href')
    page.evaluate("rememberVerifiedMapTarget({id:'map-id-check'},{naver_place_id:'123'})")
    assert '/p/search/' in anchor.get_attribute('href')
    page.evaluate("rememberVerifiedMapTarget({id:'map-id-check'},{naver_place_id:'123',naver_place_id_verified:true})")
    assert anchor.get_attribute('href')=='https://map.naver.com/p/entry/place/123'
    assert anchor.get_attribute('target')=='_blank'
    assert page.evaluate("placeMapUrl({id:'other',name:'검증 업체',naver_place_id:'https://evil.example',naver_place_id_verified:true})").startswith('https://map.naver.com/p/search/')


def test_result_and_map_rail_use_shared_queries(audit_page):
    page,base,errors=audit_page
    generate(page)
    anchors=page.locator('#plan-detail .map-link-list a, .map-place-list a')
    assert anchors.count()>0
    assert anchors.evaluate_all("els=>els.every(el=>el.dataset.mapPlaceId&&decodeURIComponent(el.href).includes('서울'))")


def test_media_identity_updates_real_leisure_map_button_and_popup(audit_page):
    from test_leisure_photos_ui import setup_photos
    page,base,errors=audit_page
    panel=setup_photos(page,base,[True],[])
    def media(route):
        route.fulfill(json={'place_id':'photo-sport','naver_place_id':'12345','naver_place_id_verified':True,'photos':[{'kind':'place_public','title':'업체 사진','image_url':base+'/leisure-first.png','source':base}]})
    page.route('**/api/places/photo-sport/media?*',media)
    panel.locator('summary').click()
    panel.locator('.leisure-photo-panel').scroll_into_view_if_needed()
    target=panel.get_by_role('link',name='지도에서 확인 ↗',exact=True)
    page.wait_for_function("document.querySelector('a[data-map-place-id=\"photo-sport\"]')?.href==='https://map.naver.com/p/entry/place/12345'")
    page.context.route('https://map.naver.com/**',lambda route:route.fulfill(content_type='text/html',body='<title>Map destination test</title>'))
    with page.expect_popup() as popup:
        target.click()
    opened=popup.value;opened.wait_for_load_state('domcontentloaded')
    assert opened.url=='https://map.naver.com/p/entry/place/12345'
    opened.close()


# 2027-01-01 점검 QA-47: 해운대 가게의 '네이버 지도 보기'가 '서울 해운대구 부산'을 찾았다. 서울이 아닌 시·도의 주소를 주소 시작으로 알아보지 못해
# 바른 검색어('부산 해운대구 가게')를 '이름 + 주소'로 잘못 읽고, 지역을 모르니 서울을 붙였다. 17개 시·도 모두 '지역 + (시·군) + 구 + 가게 이름'이다.
# 구가 없는 시·군은 시·군 이름을 넣고('경북 경주'), 구가 있는 시는 시와 구를 함께 넣는다(경북 포항 남구·북구처럼 같은 도 안에 같은 구 이름이 있다).
REGION_CASES = [
    ('서울', '서울특별시 성동구 성수동 1', '서울 성동구 가게이름'),
    ('부산', '부산광역시 해운대구 우동 1', '부산 해운대구 가게이름'),
    ('대구', '대구광역시 중구 동성로 1', '대구 중구 가게이름'),
    ('인천', '인천광역시 중구 개항로 1', '인천 중구 가게이름'),
    ('광주', '광주광역시 동구 충장로 1', '광주 동구 가게이름'),
    ('대전', '대전광역시 중구 은행동 1', '대전 중구 가게이름'),
    ('울산', '울산광역시 남구 삼산로 1', '울산 남구 가게이름'),
    ('세종', '세종특별자치시 한누리대로 1', '세종 가게이름'),
    ('경기', '경기도 수원시 팔달구 행궁로 1', '경기 수원 팔달구 가게이름'),
    ('강원', '강원특별자치도 강릉시 창해로 1', '강원 강릉 가게이름'),
    ('충북', '충청북도 청주시 상당구 성안로 1', '충북 청주 상당구 가게이름'),
    ('충남', '충청남도 천안시 동남구 만남로 1', '충남 천안 동남구 가게이름'),
    ('전북', '전북특별자치도 전주시 완산구 태조로 1', '전북 전주 완산구 가게이름'),
    ('전남', '전라남도 여수시 중앙로 1', '전남 여수 가게이름'),
    ('경북', '경상북도 경주시 포석로 1', '경북 경주 가게이름'),
    ('경남', '경상남도 창원시 성산구 용지로 1', '경남 창원 성산구 가게이름'),
    ('제주', '제주특별자치도 제주시 연동 1', '제주 제주시 가게이름'),
]
SEARCH_PATH = 'u=>decodeURIComponent(new URL(u).pathname.split("/p/search/")[1])'


def test_map_links_keep_region_district_and_name_in_all_17_regions(audit_page):
    page, base, errors = audit_page
    assert len({region for region, _, _ in REGION_CASES}) == 17
    for region, address, query in REGION_CASES:
        place = {'id': 'map-' + region, 'name': '가게이름', 'region': region, 'address': address}
        result = page.evaluate("p=>({query:placeMapQuery(p),url:placeMapUrl(p),href:placeMapLink('지도',p).href})", place)
        assert result['query'] == query, region
        # 이미 바른 검색어는 링크를 만들 때(normalizeLink) 다시 바꾸지 않는다.
        assert page.evaluate(SEARCH_PATH, result['href']) == query, region
        assert result['href'] == result['url'], region
        # 지역 칸 없이 주소만 있어도 같다.
        assert page.evaluate('p=>placeMapQuery(p)', {'name': '가게이름', 'address': address}) == query, region
        # 서버가 만든 '이름 + 주소' 링크(app/menus.py map_menu_link, app/search_address_text.py place_query)도 같은 검색어로 고친다.
        legacy = page.evaluate("t=>normalizeLink('https://map.naver.com/p/search/'+encodeURIComponent(t))", '가게이름 ' + address)
        assert page.evaluate(SEARCH_PATH, legacy) == query, region


def test_map_links_outside_seoul_edge_cases(audit_page):
    page, base, errors = audit_page
    cases = [
        # 메뉴 링크(점검에서 본 것): '서울 남구 맘스터치삼산현대점 울산광역시'가 되던 것.
        ('맘스터치삼산현대점 울산광역시 남구 삼산로 123', '울산 남구 맘스터치삼산현대점'),
        # 이름에 시·도와 비슷한 낱말('대구탕')이 있어도 주소의 시·도를 찾는다.
        ('대구탕 명가 부산광역시 해운대구 우동 1', '부산 해운대구 대구탕 명가'),
        # 같은 도 안에 같은 구 이름: 시를 함께 넣는다. 군은 '군'을 뗀다.
        ('바다식당 경상북도 포항시 남구 해도동 1', '경북 포항 남구 바다식당'),
        ('서피비치 강원특별자치도 양양군 현남면 1', '강원 양양 서피비치'),
    ]
    for raw, query in cases:
        href = page.evaluate("t=>normalizeLink('https://map.naver.com/p/search/'+encodeURIComponent(t))", raw)
        assert page.evaluate(SEARCH_PATH, href) == query, raw
    # 시·도로 시작하는 바른 검색어와 주소가 아닌 검색어는 그대로 둔다.
    for kept in ('부산 해운대구 대구탕 명가', '경북 경주 리밋', '부산 데이트 장소', '성수 카페'):
        href = page.evaluate("t=>normalizeLink('https://map.naver.com/p/search/'+encodeURIComponent(t))", kept)
        assert page.evaluate(SEARCH_PATH, href) == kept
