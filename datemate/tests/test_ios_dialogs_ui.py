"""2026-12-28 iOS 느낌 개편 — 창(대화상자)·알림. 실제 브라우저, 사진 응답은 가짜.

- 장소 상세(place-dialog.js showPlace): 1000px 이상은 오른쪽 판, 그보다 좁으면 아래 시트(손잡이). 장소 사진 칸이 그린 사진(figure)은
  출처 줄과 함께 맨 위(.place-hero)로 옮겨 온다. 사진이 없으면 맨 위에 빈 자리가 없고, 네이버 이미지 검색 결과 접기는 '사진 · 영상' 아래 제자리·순서 그대로.
  이름(h2)이 대화상자 이름(#dialog-title)이다. Esc 로 닫으면 연 단추로 포커스가 돌아간다.
- 모든 openDialog 창: 휴대폰은 손잡이가 있는 아래 시트, 손잡이를 끌어 내리면 닫힌다.
- 알림(app.js toast): 화면 위 머리글 아래 흰 알약. 머리글·아래 메뉴·추천 줄과 겹치지 않고, 짧은 글은 한 줄. 열린 창 안에서는 닫기 단추와 겹치지 않는다.
"""
import pytest

from test_functional_audit import audit_page, generate, wait_for_selected_detail  # noqa: F401
from test_results_extras_ui import wide_png

REAL_ID = 'test-real-1'
# 장소 상세 응답도 가짜(실제 장소 메타데이터 모양) — 사진·지도·블로그 외부 조회 없이 화면만 본다.
PLACE = dict(id=REAL_ID, name='점검 미술관', region='서울', category='문화·예술', address='서울특별시 중구 덕수궁길 61', description=None, demo=False,
             price=None, hours=None, closed_days=None, stay=None, stay_basis=None, reservation=None, checked_at='2026-10-21T02:53:12+00:00',
             source_type='Wikidata CC0 (공동 편집, 운영기관 공식 정보 아님)', rating=None, license='CC0', source='https://www.wikidata.org/',
             lat=37.5641, lon=126.9738, photos=[], videos=[])


def fake_media(page, base, photos=True):
    png = wide_png()
    items = [{'kind': 'place_public', 'source_label': '업체 등록 사진', 'title': f'사진 {i + 1}', 'source': base,
              'image_url': f'{base}/original-{i}.png', 'url': f'{base}/original-{i}.png', 'search_url': base,
              'thumb_url': f'/photo-thumb?u=original-{i}&w=960', 'checked_at': '2026-11-18'} for i in range(2)] if photos else []
    page.route('**/original-*.png', lambda route: route.fulfill(body=png, content_type='image/png'))
    page.route('**/photo-thumb?*', lambda route: route.fulfill(body=png, content_type='image/png'))
    page.route('**/api/places/*/media?*', lambda route: route.fulfill(json={'status': 'available' if photos else 'not_found', 'photos': items}))
    page.route(f'**/api/places/{REAL_ID}?*', lambda route: route.fulfill(json=PLACE))
    page.route(f'**/api/chat/place/{REAL_ID}?*', lambda route: route.fulfill(json={'messages': []}))


def open_place(page):
    page.evaluate(f"DatemateLater.need().then(()=>showPlace('{REAL_ID}','real'))")
    page.wait_for_function("document.getElementById('dialog').open&&document.getElementById('dialog-title')?.closest('.place-head')")


@pytest.mark.parametrize('width', [390, 1280])
def test_place_photo_moves_to_the_top_with_its_credit(audit_page, width):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 844})
    fake_media(page, base)
    open_place(page)
    page.wait_for_function("!!document.querySelector('#dialog .place-hero > figure.place-photo img:not([hidden])')")
    state = page.evaluate("""()=>{const c=document.getElementById('dialog-content'),hero=c.querySelector('.place-hero'),fig=hero.querySelector('figure');
      const img=fig.querySelector('img').getBoundingClientRect(),cap=fig.querySelector('figcaption'),head=c.querySelector('.place-head').getBoundingClientRect();
      const d=document.getElementById('dialog').getBoundingClientRect();
      return {first:c.firstElementChild===hero,hidden:hero.hidden,credit:cap.textContent,capBelow:cap.getBoundingClientRect().top>=img.bottom-1,
        headBelow:head.top>=img.bottom,imgTop:Math.round(img.top-d.top),panelFigures:c.querySelectorAll('.place-photo-panel > figure.place-photo').length,
        copy:!!c.querySelector('.place-photo-panel > .place-photo-copy, .place-photo-panel > details'),
        name:document.getElementById('dialog-title').textContent,label:document.getElementById('dialog').getAttribute('aria-labelledby')};}""")
    assert state['first'] and not state['hidden'], state
    assert '네이버 공개 사진' in state['credit'] and state['capBelow'] and state['headBelow'], state
    assert state['imgTop'] <= 2 and state['panelFigures'] == 0 and state['copy'], state
    assert state['label'] == 'dialog-title' and state['name'], state
    assert page.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth') == 0
    assert not errors, errors


def test_place_without_photo_leaves_no_gap_and_keeps_the_naver_image_fold(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    fake_media(page, base, photos=False)
    open_place(page)
    page.wait_for_function("!!document.querySelector('#dialog .place-photo-panel .naver-images')")
    state = page.evaluate("""()=>{const c=document.getElementById('dialog-content'),hero=c.querySelector('.place-hero');
      const head=c.querySelector('.place-head').getBoundingClientRect(),top=c.getBoundingClientRect().top;
      const panel=c.querySelector('.place-photo-panel'),kids=[...panel.children].map(e=>e.className);
      const h3=[...c.querySelectorAll(':scope > h3')].find(h=>h.textContent==='사진 · 영상');
      return {hidden:hero.hidden,height:hero.getBoundingClientRect().height,gap:Math.round(head.top-top),kids,
        after:!!(h3.compareDocumentPosition(panel)&Node.DOCUMENT_POSITION_FOLLOWING),foldLast:panel.lastElementChild.classList.contains('naver-images')};}""")
    assert state['hidden'] and state['height'] == 0 and state['gap'] <= 30, state
    assert state['after'] and state['foldLast'], state
    assert state['kids'][-2:] == ['photo-empty-body', 'naver-images'], state


@pytest.mark.parametrize('width,sheet', [(390, True), (768, True), (1280, False)])
def test_place_detail_is_a_sheet_or_a_side_panel_and_esc_returns_focus(audit_page, width, sheet):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': 844})
    fake_media(page, base, photos=False)
    generate(page)
    wait_for_selected_detail(page)
    opener = page.locator('#plan-detail .stop button', has_text='장소 정보').first
    opener.focus()
    page.keyboard.press('Enter')
    page.wait_for_function("document.getElementById('dialog').open&&document.getElementById('dialog-title')?.closest('.place-head')")
    page.wait_for_timeout(700)
    box = page.evaluate("""()=>{const d=document.getElementById('dialog'),r=d.getBoundingClientRect(),g=d.querySelector(':scope > .sheet-grab');
      const c=document.getElementById('dialog-content');
      return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,vw:document.documentElement.clientWidth,vh:innerHeight,
        grab:!!g&&getComputedStyle(g).display!=='none',scrolls:getComputedStyle(c).overflowY,dialogScroll:getComputedStyle(d).overflowY,
        close:document.getElementById('close-dialog').getBoundingClientRect().height};}""")
    if sheet:
        assert abs(box['bottom'] - box['vh']) <= 1 and box['left'] <= 1 and abs(box['right'] - box['vw']) <= 1 and box['grab'], box
    else:
        assert box['top'] >= 8 and box['right'] <= box['vw'] - 8 and box['left'] > box['vw'] / 2 and not box['grab'], box
    assert box['scrolls'] == 'auto' and box['dialogScroll'] == 'hidden' and box['close'] >= 44, box
    # 키보드: Tab 이 창 밖으로 나가지 않고, Esc 로 닫으면 연 단추로 돌아간다.
    for _ in range(4):
        page.keyboard.press('Tab')
        assert page.evaluate("document.getElementById('dialog').contains(document.activeElement)")
    page.keyboard.press('Escape')
    page.wait_for_function("!document.getElementById('dialog').open&&!document.getElementById('dialog').classList.contains('place-drawer')")
    page.wait_for_timeout(100)
    assert page.evaluate("document.activeElement.textContent").startswith('장소 정보')
    assert not errors, errors


def test_any_dialog_on_a_phone_is_a_sheet_closed_by_dragging_its_grab(audit_page):
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.evaluate("DatemateLater.need().then(()=>{const r=openDialog('시험 창');r.append(node('p','내용'));})")
    page.wait_for_function("document.getElementById('dialog').open")
    page.wait_for_timeout(700)
    grab = page.locator('#dialog > .sheet-grab')
    b = grab.bounding_box()
    assert b and b['height'] >= 20
    r = page.evaluate("document.getElementById('dialog').getBoundingClientRect().bottom")
    assert abs(r - 844) <= 1
    page.mouse.move(b['x'] + b['width'] / 2, b['y'] + 10)
    page.mouse.down()
    page.mouse.move(b['x'] + b['width'] / 2, b['y'] + 200, steps=6)
    page.mouse.up()
    page.wait_for_function("!document.getElementById('dialog').open")
    assert not errors, errors


TOAST = """()=>{const t=document.querySelector('#toast'),r=t.getBoundingClientRect(),inDialog=t.parentElement.tagName==='DIALOG';
  // 열린 창 안에서는 창 뒤(비활성)의 머리글·추천 줄이 아니라 창의 닫기 단추·손잡이와 겹치지 않는지 본다.
  const boxes=[...document.querySelectorAll(inDialog?'#close-dialog, #dialog > .sheet-grab':'#conditions .plan-submit-bar, body > header, body > header nav')].filter(e=>e.getClientRects().length)
    .map(e=>e.getBoundingClientRect()).filter(b=>b.bottom>0&&b.top<innerHeight);
  const hit=b=>Math.max(0,Math.min(r.right,b.right)-Math.max(r.left,b.left))*Math.max(0,Math.min(r.bottom,b.bottom)-Math.max(r.top,b.top));
  const cs=getComputedStyle(t);
  return {shown:cs.display!=='none',overlap:Math.round(Math.max(0,...boxes.map(hit))),top:r.top,bottom:r.bottom,height:r.height,width:r.width,
    inView:r.top>=0&&r.bottom<=innerHeight,radius:parseFloat(cs.borderTopLeftRadius),host:t.parentElement.tagName};}"""


@pytest.mark.parametrize('width,height', [(360, 740), (390, 844), (768, 1024), (1280, 800)])
def test_toast_is_a_wide_pill_at_the_top_clear_of_bars_and_dialogs(audit_page, width, height):
    page, base, errors = audit_page
    page.set_viewport_size({'width': width, 'height': height})
    page.evaluate("toast('테마를 골랐어요.')")
    box = page.evaluate(TOAST)
    assert box['shown'] and box['inView'] and box['overlap'] == 0, box
    assert box['top'] < height / 3 and box['height'] < 60 and box['radius'] >= 20, box
    page.evaluate("toast('테스트 안내예요.',{action:{label:'되돌리기',run(){}}})")
    box = page.evaluate(TOAST)
    assert box['shown'] and box['inView'] and box['overlap'] == 0, box
    # 열린 창 안: 아래쪽에 떠서 닫기 단추·손잡이와 겹치지 않는다.
    page.evaluate("DatemateLater.need().then(()=>openDialog('시험 창'))")
    page.wait_for_function("document.getElementById('dialog').open")
    page.wait_for_timeout(600)
    page.evaluate("toast('창 안 안내예요.')")
    box = page.evaluate(TOAST)
    assert box['host'] == 'DIALOG' and box['shown'] and box['inView'] and box['overlap'] == 0, box
    assert box['bottom'] > height * 0.6, box
    assert not errors, errors


def test_toast_in_a_dialog_rises_above_the_on_screen_keyboard(audit_page):
    """창 안 알림은 아래쪽에 뜬다 — 화면 키보드가 올라와 보이는 영역(visualViewport)이 줄면 그 위에 뜬다(app.js toast)."""
    page, base, errors = audit_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.evaluate("DatemateLater.need().then(()=>{const r=openDialog('시험 창');const i=document.createElement('input');i.setAttribute('aria-label','시험 칸');r.append(i);})")
    page.wait_for_function("document.getElementById('dialog').open")
    page.wait_for_timeout(600)
    # 키보드 300px 흉내: 보이는 영역 높이만 줄인다(헤드리스 브라우저에는 화면 키보드가 없다).
    page.evaluate("Object.defineProperty(window,'visualViewport',{configurable:true,value:{height:innerHeight-300,offsetTop:0,width:innerWidth}})")
    page.evaluate("toast('창 안 안내예요.')")
    box = page.evaluate(TOAST)
    assert box['host'] == 'DIALOG' and box['shown'] and box['overlap'] == 0, box
    assert box['bottom'] <= 844 - 300 - 8, box
    assert not errors, errors


def test_place_dialog_and_applied_conditions_use_plain_words(audit_page):
    """2027-01-01 점검 QA-56: 장소 정보 창 맨 위의 '실제 장소 메타데이터 · 운영정보 확인 필요'·'메타데이터 원문'을 쉬운 말로,
    찾는 중 화면의 '적용 조건'(FormState.summary)에서 빠진 띄어쓰기('120,000원 ·3곳')를 고친다."""
    page, base, errors = audit_page
    fake_media(page, base, photos=False)
    open_place(page)
    text = page.locator('#dialog-content').inner_text()
    assert '메타데이터' not in text and '운영정보' not in text, text
    assert page.locator('#dialog .place-head .tag').first.inner_text() == '실제 장소 · 영업 정보는 확인이 필요해요'
    source = page.locator('#dialog-content').get_by_role('link', name='자료 출처 보기', exact=False)
    assert source.count() == 1 and source.get_attribute('href') == PLACE['source']
    summary = page.evaluate("FormState.summary({visit_date:'2027-01-02',start:'11:00',end:'19:00',people:2,budget:120000,count:3,transport:'transit'})")
    assert summary == '2027-01-02 · 11:00–19:00 · 2명 · 120,000원 · 3곳 · 대중교통', summary
    assert not errors, errors
