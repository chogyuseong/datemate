from datetime import date

from fastapi.testclient import TestClient

import pytest

from app import festivals
from app.main import app


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    # 조회 가능 기간이 오늘 기준이라, 날짜를 고정하지 않으면 시간이 지나 테스트가 깨진다.
    monkeypatch.setattr(festivals, 'today', lambda: date(2026, 11, 12))


def test_festival_dates_and_regions_are_checked():
    with TestClient(app) as client:
        assert client.get('/api/festivals?start=2026-11-12&end=2026-11-11').status_code == 422
        assert client.get('/api/festivals?start=2026-11-12&end=2027-03-01').status_code == 422
        assert client.get('/api/festivals?start=2026-11-12&end=2026-11-13&region=도쿄').status_code == 422


def test_home_shows_festivals_inside_course_results_without_separate_form():
    with TestClient(app) as client:
        html = client.get('/').text
    assert 'id="festival-search"' not in html
    results_area = html.index('class="results-area"')
    assert results_area < html.index('id="festival-section"') < html.index('id="explore-section"')
    assert html.index('id="results"') < html.index('id="festival-section"')


def test_missing_key_is_clear_without_exposing_secret(monkeypatch):
    monkeypatch.delenv('TOUR_API_KEY', raising=False)
    with TestClient(app) as client:
        result = client.get('/api/festivals?start=2026-11-12&end=2026-11-13').json()
    assert result['status'] == 'key_missing' and result['festivals'] == []


def test_live_data_is_filtered_by_overlap_and_selected_region(monkeypatch):
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    captured = []

    class Response:
        content = b'{}'

        def raise_for_status(self):
            pass

        def json(self):
            return {'response': {'header': {'resultCode': '0000'}, 'body': {'totalCount': 4, 'items': {'item': [
                {'contentid': '1', 'title': '부산 축제', 'addr1': '부산광역시 해운대구', 'eventstartdate': '20261101', 'eventenddate': '20261115'},
                {'contentid': '2', 'title': '서울 축제', 'addr1': '서울특별시 중구', 'eventstartdate': '20261112', 'eventenddate': '20261114'},
                {'contentid': '3', 'title': '끝난 축제', 'addr1': '부산광역시 중구', 'eventstartdate': '20261001', 'eventenddate': '20261002'},
                {'contentid': '4', 'title': '주소 미확인', 'addr1': '', 'eventstartdate': '20261112', 'eventenddate': '20261113'},
            ]}}}}

    def fake_get(fn, url, params):
        captured.append((url, params))
        return Response()

    monkeypatch.setattr(festivals, 'observed_http', fake_get)
    with TestClient(app) as client:
        result = client.get('/api/festivals?start=2026-11-12&end=2026-11-13&region=부산').json()
    assert result['status'] == 'available'
    assert [row['id'] for row in result['festivals']] == ['1']
    assert captured[0][1]['lDongRegnCd'] == '26'
    assert 'test-only-secret' not in str(result)


def test_short_events_come_before_long_running_programs(monkeypatch):
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')

    class Response:
        content = b'{}'

        def raise_for_status(self):
            pass

        def json(self):
            return {'response': {'header': {'resultCode': '0000'}, 'body': {'totalCount': 4, 'items': {'item': [
                {'contentid': '1', 'title': '상설 공연', 'addr1': '서울특별시 중구', 'eventstartdate': '20220101', 'eventenddate': '20271231'},
                {'contentid': '2', 'title': '연중 행사', 'addr1': '서울특별시 중구', 'eventstartdate': '20260101', 'eventenddate': '20261231'},
                {'contentid': '3', 'title': '하루 축제', 'addr1': '서울특별시 종로구', 'eventstartdate': '20261120', 'eventenddate': '20261120'},
                {'contentid': '4', 'title': '사흘 축제', 'addr1': '서울특별시 마포구', 'eventstartdate': '20261119', 'eventenddate': '20261121'},
            ]}}}}

    monkeypatch.setattr(festivals, 'observed_http', lambda fn, url, params: Response())
    with TestClient(app) as client:
        result = client.get('/api/festivals?start=2026-11-20&end=2026-11-20&region=서울').json()
    assert [row['id'] for row in result['festivals']] == ['3', '4', '2', '1']


def image_row(**fields):
    item = dict(contentid='9', title='사진 축제', addr1='서울특별시 중구', eventstartdate='20261112', eventenddate='20261112', **fields)
    return festivals.normalize_item(item, date(2026, 11, 12), date(2026, 11, 12), None)


def test_festival_image_requires_https_provider_host_and_open_license():
    thumb = 'https://tong.visitkorea.or.kr/cms/resource/1/thumb.jpg'
    original = 'https://tong.visitkorea.or.kr/cms/resource/1/original.jpg'
    for license_type in ('Type1', 'Type3'):
        row = image_row(firstimage=original, firstimage2=thumb, cpyrhtDivCd=license_type)
        assert row['image_url'] == original and row['image_license'] == license_type
    row = image_row(firstimage='', firstimage2=thumb, cpyrhtDivCd='Type3')
    assert row['image_url'] == thumb
    rejected = [
        dict(firstimage='http://tong.visitkorea.or.kr/a.jpg', cpyrhtDivCd='Type3'),
        dict(firstimage='https://example.com/a.jpg', cpyrhtDivCd='Type3'),
        dict(firstimage='https://tong.visitkorea.or.kr.evil.com/a.jpg', cpyrhtDivCd='Type3'),
        dict(firstimage='https://evil.com@tong.visitkorea.or.kr/a.jpg', cpyrhtDivCd='Type1'),
        dict(firstimage='https://tong.visitkorea.or.kr:8443/a.jpg', cpyrhtDivCd='Type1'),
        dict(firstimage='javascript:alert(1)', cpyrhtDivCd='Type1'),
        dict(firstimage=original),
        dict(firstimage=original, cpyrhtDivCd=''),
        dict(firstimage=original, cpyrhtDivCd='Type2'),
        dict(firstimage=original, cpyrhtDivCd='Type4'),
        dict(cpyrhtDivCd='Type3'),
    ]
    for fields in rejected:
        row = image_row(**fields)
        assert row['image_url'] is None and row['image_license'] is None, fields
    assert image_row(firstimage2=thumb, cpyrhtDivCd='Type3')['title'] == '사진 축제'


def test_festival_rows_carry_korean_coordinates_only():
    row = image_row(mapx='126.9784', mapy='37.5666')
    assert row['lat'] == 37.5666 and row['lon'] == 126.9784
    for fields in (dict(mapx='-73.98', mapy='40.75'), dict(mapx='', mapy=''), dict(mapx='abc', mapy='37.5'), {}):
        row = image_row(**fields)
        assert row['lat'] is None and row['lon'] is None, fields


class DetailResponse:
    def __init__(self, payload, content=b'{}'):
        self.payload, self.content = payload, content

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


def detail_payload(**item):
    return {'response': {'header': {'resultCode': '0000'}, 'body': {'items': {'item': [item]}}}}


def test_festival_detail_cleans_fee_and_hours_and_caches_for_a_day(monkeypatch):
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    calls = []

    def fake_get(fn, url, params):
        calls.append((url, params))
        return DetailResponse(detail_payload(
            usetimefestival='- 일반 65,000원<br>- 장애인 50% 할인&nbsp;\n\n※ 무료 : 24개월 미만',
            playtime='10:00~18:00<br />(입장 마감 17:00)', eventplace='<b>올림픽공원</b>'))

    monkeypatch.setattr(festivals, 'observed_http', fake_get)
    festivals.mark_seen(['770001'])
    with TestClient(app) as client:
        first = client.get('/api/festivals/770001/detail').json()
        second = client.get('/api/festivals/770001/detail').json()
    assert first == second and len(calls) == 1
    assert calls[0][0].endswith('/detailIntro2')
    assert calls[0][1]['contentId'] == '770001' and calls[0][1]['contentTypeId'] == '15'
    assert first['status'] == 'available'
    assert first['fee'] == '- 일반 65,000원 - 장애인 50% 할인 ※ 무료 : 24개월 미만'
    assert first['hours'] == '10:00~18:00 (입장 마감 17:00)' and first['place'] == '올림픽공원'
    assert 'test-only-secret' not in str(first)


def test_festival_detail_missing_values_are_none_and_long_text_is_cut(monkeypatch):
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    monkeypatch.setattr(festivals, 'observed_http',
                        lambda fn, url, params: DetailResponse(detail_payload(usetimefestival='가' * 500, playtime='  <br> ')))
    festivals.mark_seen(['770002'])
    with TestClient(app) as client:
        result = client.get('/api/festivals/770002/detail').json()
    assert len(result['fee']) == 300 and result['hours'] is None and result['place'] is None


def test_festival_detail_rejects_non_numeric_ids(monkeypatch):
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    monkeypatch.setattr(festivals, 'observed_http', lambda *a, **k: (_ for _ in ()).throw(AssertionError('no call')))
    with TestClient(app) as client:
        for bad in ('abc', '12a', '1' * 13, '%2E%2E'):
            assert client.get(f'/api/festivals/{bad}/detail').status_code in (404, 422), bad


def test_festival_detail_key_missing_and_provider_errors(monkeypatch):
    monkeypatch.delenv('TOUR_API_KEY', raising=False)
    with TestClient(app) as client:
        assert client.get('/api/festivals/770003/detail').json()['status'] == 'key_missing'
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    calls = []

    def failing(fn, url, params):
        calls.append(1)
        return DetailResponse({'response': {'header': {'resultCode': '30', 'resultMsg': 'SERVICE KEY ERROR'}}})

    monkeypatch.setattr(festivals, 'observed_http', failing)
    festivals.mark_seen(['770003', '770004'])
    with TestClient(app) as client:
        result = client.get('/api/festivals/770003/detail').json()
        assert result['status'] == 'unavailable' and result['fee'] is None
        client.get('/api/festivals/770003/detail')
    assert len(calls) == 2  # 오류는 캐시하지 않는다.
    monkeypatch.setattr(festivals, 'observed_http',
                        lambda fn, url, params: DetailResponse(detail_payload(), content=b'x' * 1_000_001))
    with TestClient(app) as client:
        assert client.get('/api/festivals/770004/detail').json()['status'] == 'unavailable'


def test_cached_list_without_markers_still_allows_detail(monkeypatch):
    # 운영에서 실제로 난 문제: 표시 기능이 생기기 전에 캐시된 목록의 축제는 상세 조회가 404였다.
    from app import store
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    day = date(2026, 11, 12)
    store.cache(f'festivals:v5:{day}:{day}:부산',
                dict(status='available', festivals=[dict(id='770099', title='캐시된 축제')], message=''), 3600)
    assert not festivals.seen('770099')
    assert festivals.fetch_festivals(day, day, '부산')['festivals'][0]['id'] == '770099'
    assert festivals.seen('770099')


# ---------------------------------------------------------------- 2027-01-01 점검 QA-46: 200 으로 온 관광공사 오류
# 운영에서 관광공사 요청 26건이 모두 HTTP 200 이었는데 쓸 수 있는 자료가 없었고, 운영 기록(provider_metrics)에는 오류 0건으로 남았다.
# 200 으로 온 오류도 실패로 세고, 서버 로그에는 결과 코드와 정해진 갈래·이름만 남긴다(키·요청 주소·매개변수·응답 원문은 남기지 않는다).
import logging

import httpx

TOUR_URL = 'https://apis.data.go.kr/B551011/KorService2/searchFestival2'
TOUR_PROVIDER = 'apis.data.go.kr/B551011'
SECRET_PARAMS = {'serviceKey': 'SECRET-KEY-123', 'keyword': 'SECRET-WORD', '_type': 'json'}
LEAKS = ('SECRET', 'serviceKey', 'apis.data.go.kr', 'http', 'resultMsg', 'returnAuthMsg', 'errMsg')


def tour_errors():
    from app import store
    with store.connect() as db:
        row = db.execute('SELECT SUM(calls) AS calls,SUM(errors) AS errors FROM provider_metrics WHERE provider=?', (TOUR_PROVIDER,)).fetchone()
    return (row['calls'] or 0, row['errors'] or 0)


def tour_log(caplog):
    return '\n'.join(record.getMessage() for record in caplog.records)


XML_QUOTA = ('<OpenAPI_ServiceResponse><cmmMsgHeader><errMsg>SERVICE ERROR</errMsg><returnAuthMsg>SECRET-MSG '
             'LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS_ERROR</returnAuthMsg><returnReasonCode>22</returnReasonCode>'
             '</cmmMsgHeader></OpenAPI_ServiceResponse>')


@pytest.mark.parametrize('answer, kind, code', [
    # 하루 한도: 본문 맨 위 결과 코드(2026-11-20 실제 응답 모양)와 게이트웨이 XML 두 모양.
    (httpx.Response(200, json={'responseTime': '2027-01-01', 'resultCode': '22', 'resultMsg': 'LIMITED SECRET-MSG'}), 'quota', '22'),
    (httpx.Response(200, text=XML_QUOTA), 'quota', '22'),
    # 키 문제: 머리의 결과 코드, 403 + OpenAPI_ServiceResponse(활용 기간 만료 31).
    (httpx.Response(200, json={'response': {'header': {'resultCode': '30', 'resultMsg': 'SECRET-MSG'}}}), 'key', '30'),
    (httpx.Response(403, json={'OpenAPI_ServiceResponse': {'cmmMsgHeader': {'errMsg': 'SECRET-MSG', 'returnReasonCode': '31'}}}), 'key', '31'),
    # 잠깐 끊김: 관광공사 쪽 HTTP 오류 코드(04)와 게이트웨이 5xx.
    (httpx.Response(200, json={'resultCode': '04', 'resultMsg': 'HTTP ERROR SECRET-MSG'}), 'temporary', '04'),
    (httpx.Response(502, text='SECRET-MSG bad gateway'), 'temporary', '-'),
    # 모르는 모양은 '알 수 없음'. 결과 코드처럼 보이지 않는 값은 로그에 옮기지 않는다.
    (httpx.Response(200, json={'unexpected': 'SECRET-MSG'}), 'unknown', '-'),
    (httpx.Response(200, json={'resultCode': 'SECRET-CODE', 'resultMsg': 'SECRET-MSG'}), 'unknown', '-'),
])
def test_tour_error_in_any_shape_counts_as_failure_and_logs_only_code_and_kind(caplog, answer, kind, code):
    from app.telemetry import observed_http
    before = tour_errors()
    with caplog.at_level(logging.INFO):
        response = observed_http(lambda url, **kw: answer, TOUR_URL, params=SECRET_PARAMS)
    assert response is answer
    after = tour_errors()
    assert after == (before[0] + 1, before[1] + 1)
    text = tour_log(caplog)
    assert f'kind={kind}' in text and f'code={code}' in text and 'op=searchFestival2' in text, text
    for leak in LEAKS:
        assert leak not in text, (leak, text)


def test_tour_connection_error_is_temporary_and_logs_only_the_error_class(caplog):
    from app.telemetry import observed_http

    def broken(url, **kw):
        raise httpx.ConnectTimeout('timed out SECRET-MSG https://apis.data.go.kr/x?serviceKey=SECRET-KEY-123')

    before = tour_errors()
    with caplog.at_level(logging.INFO), pytest.raises(httpx.ConnectTimeout):
        observed_http(broken, TOUR_URL, params=SECRET_PARAMS)
    assert tour_errors() == (before[0] + 1, before[1] + 1)
    text = tour_log(caplog)
    assert 'kind=temporary' in text and 'name=ConnectTimeout' in text, text
    for leak in LEAKS:
        assert leak not in text, (leak, text)


def test_normal_tour_answer_and_rejected_keyword_are_not_outages(caplog):
    from app.telemetry import observed_http
    ok = httpx.Response(200, json={'response': {'header': {'resultCode': '0000'}, 'body': {'totalCount': 0, 'items': ''}}})
    # 검색어만 거절된 답(HTTP 400·사유 10, public_places._rejected_parameter)은 장애가 아니다(2026-11-25 QA-06).
    rejected = httpx.Response(400, json={'OpenAPI_ServiceResponse': {'cmmMsgHeader': {'errMsg': 'INVALID_REQUEST_PARAMETER_ERROR',
                                                                                     'returnReasonCode': '10'}}})
    before = tour_errors()
    with caplog.at_level(logging.INFO):
        observed_http(lambda url, **kw: ok, TOUR_URL, params=SECRET_PARAMS)
        observed_http(lambda url, **kw: rejected, TOUR_URL.replace('searchFestival2', 'searchKeyword2'), params=SECRET_PARAMS)
    assert tour_errors() == (before[0] + 2, before[1])
    assert 'tour_api_failed' not in tour_log(caplog)


def test_tour_body_error_keeps_the_kind_but_not_the_message():
    from app.tour_places import tour_body
    with pytest.raises(ValueError) as failure:
        tour_body(httpx.Response(200, json={'resultCode': '22', 'resultMsg': 'SECRET-MSG'}))
    assert failure.value.kind == 'quota' and failure.value.code == '22'
    assert 'SECRET' not in str(failure.value) and 'SECRET' not in repr(failure.value)


def test_festival_list_tells_failure_apart_from_a_day_without_festivals(monkeypatch):
    """정말 축제가 없는 날(정상 답 0건)은 '없음', 200 으로 온 오류는 '연결하지 못함'. 둘이 섞이지 않는다."""
    monkeypatch.setenv('TOUR_API_KEY', 'test-only-secret')
    day = date(2026, 11, 12)
    answers = {'empty': {'response': {'header': {'resultCode': '0000'}, 'body': {'totalCount': 0, 'items': ''}}},
               'quota': {'resultCode': '22', 'resultMsg': 'LIMITED'}}
    for name, region, status in (('empty', '대구', 'available'), ('quota', '울산', 'unavailable')):
        monkeypatch.setattr(festivals, 'observed_http', lambda fn, url, params, name=name: httpx.Response(200, json=answers[name], request=httpx.Request('GET', url)))
        result = festivals.fetch_festivals(day, day, region)
        assert result['status'] == status and result['festivals'] == [], (name, result)


# ---- 화면: 축제 '다시 불러오기'(사용자가 누를 때만)와 관광공사 자료 없이 짠 코스 안내(결과 위쪽 한 번)
from test_functional_audit import audit_page, generate  # noqa: E402,F401


def test_festival_failure_offers_one_retry_per_press_and_never_repeats_by_itself(audit_page):  # noqa: F811
    page, base, errors = audit_page
    answers = [dict(status='unavailable', festivals=[], message='점검'),
               dict(status='available', festivals=[dict(id='990001', title='다시 받은 축제', start='2026-10-01', end='2026-10-30',
                                                         address='서울특별시 중구', lat=None, lon=None)], total_matches=1, truncated=False, message='점검 자료')]
    hits = []

    def festivals_route(route):
        hits.append(route.request.url)
        route.fulfill(json=answers[min(len(hits), len(answers)) - 1])

    page.route('**/api/festivals?*', festivals_route)
    generate(page)
    page.wait_for_function('document.querySelector("#festival-status").textContent.includes("연결하지 못했어요")')
    retry = page.get_by_role('button', name='축제 다시 불러오기', exact=True)
    assert retry.is_visible() and retry.bounding_box()['height'] >= 44
    page.wait_for_timeout(1500)
    assert len(hits) == 1  # 저절로 되풀이해 부르지 않는다.
    retry.click()
    page.wait_for_function('document.querySelectorAll("#festival-results .festival-card").length===1')
    assert len(hits) == 2 and retry.count() == 0
    # '정말 없음'에는 다시 불러오기를 두지 않는다.
    answers[1] = dict(status='available', festivals=[], total_matches=0, truncated=False, message='')
    page.evaluate('FestivalPanel.load(selected.conditions)')
    page.wait_for_function('document.querySelector("#festival-results").textContent.includes("확인된 축제가 없어요")')
    assert page.get_by_role('button', name='축제 다시 불러오기', exact=True).count() == 0


def test_course_made_without_tour_data_says_so_once_at_the_top(audit_page):  # noqa: F811
    page, base, errors = audit_page
    generate(page)
    text = '오늘은 한국관광공사 관광지 자료를 받지 못해 그 자료 없이 코스를 짰어요.'
    page.evaluate('t=>{plans.forEach(p=>p.source_notice=t);renderResults();renderDetail();}', text)
    notes = page.locator('#results .source-notice')
    assert notes.count() == 1 and notes.inner_text() == text
    # 코스 탭 바로 아래(핵심 수치보다 위)에 한 번.
    assert page.evaluate("(()=>{const n=document.querySelector('#results .source-notice'),k=document.querySelector('#results .results-kpis');"
                         "return !!(n.compareDocumentPosition(k)&Node.DOCUMENT_POSITION_FOLLOWING);})()")
    page.evaluate('plans.forEach(p=>delete p.source_notice);renderResults();renderDetail();')
    assert page.locator('#results .source-notice').count() == 0
