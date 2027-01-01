/* 머리글(2026-11-25 사용자 시안 Downloads/screencapture-gemini-*.png, 가이드 datemate_2026.md §2.1).
   1) 메뉴 표시: '홈 · 테마'·'코스 만들기'·'장소 둘러보기' 가운데 지금 보는 곳 하나만 진한 알약으로.
      - 장소 둘러보기: body.show-explore(app.js setTab).
      - 2026-12-25 화면 개편: 첫 화면이 곧 코스 만들기 폼(.home-stage)이고 테마 구역(#curation)이 그 아래로 내려갔다.
        테마 추천: 테마 구역 위쪽이 화면 가운데보다 위로 올라왔을 때(그 아래 안내·바닥글도). 나머지(첫 화면·폼·결과 화면)는 코스 만들기.
      화면 읽기 프로그램에는 링크·단추 모두 aria-current="true" 로 알린다(QA-11). app.js setTab 이 끝에 syncHeaderNav() 를 부른다.
   2) 예전 데이트/여행 스위치는 2026-12-25 사용자 요청('필요성이 안 느껴져 하나로 합쳐')으로 없앴다. 서버 추천은 원래 같았고 차이는 화면(색·문구·칩·기본값)뿐이었다.
      그때 여행을 고른 브라우저에 남은 localStorage 'datemate-mode' 는 이 파일 끝에서 한 번 지운다(화면은 처음부터 하나라 읽지 않는다).
   3) 스크롤 상태(2026-12-28, 모양은 redesign.css 2-1)·3), home-stage.css): is-scrolled(내렸다), title-tucked(큰 제목이 머리글 뒤로),
      plan-bar-stuck(추천 줄이 아래에 붙음), dock-mini(720px 이하, 줄이 붙어 있을 때 손가락·휠로 내리면 메뉴가 지금 칸 동그라미로 준다 —
      올리거나 줄이 제자리면 편다. 동그라미를 누르면 펼치기만. 스크립트 스크롤로는 줄이지 않는다).
   바꿀 때 함께 볼 곳: index.html 머리글, redesign.css 2), tests/test_redesign_mockup_ui.py·test_one_mode_ui.py. */
(() => {
  const body = document.body;
  const home = document.getElementById('nav-home'), plan = document.getElementById('nav-plan'), explore = document.getElementById('nav-explore');
  const curation = document.getElementById('curation');

  // 메뉴를 눌러 옮겨 가는 중에는 누른 메뉴를 바로 표시한다(스크롤은 다음 그림 때 일어나 위치로 판단하면 한 박자 늦다).
  // 사용자가 직접 스크롤하면(휠·터치·키) 다시 위치로 판단한다.
  let intent = null;
  home?.addEventListener('click', () => { intent = 'home'; window.syncHeaderNav(); });
  plan?.addEventListener('click', () => { intent = 'plan'; window.syncHeaderNav(); });
  for (const type of ['wheel', 'touchmove', 'keydown']) addEventListener(type, () => { intent = null; }, { passive: true });
  // 뒤로·앞으로 가기(주소 # 이동)는 누른 메뉴가 아니라 옮겨 간 자리로 판단한다(2026-12-25 — 메뉴로 옮긴 뒤 뒤로 가면 예전 메뉴 표시가 남았다).
  for (const type of ['popstate', 'hashchange']) addEventListener(type, () => { intent = null; });
  function current() {
    if (body.classList.contains('show-explore')) return 'explore';
    if (body.classList.contains('show-date-plan')) return 'plan';
    if (intent) return intent;
    if (curation && curation.getClientRects().length && curation.getBoundingClientRect().top < innerHeight * 0.5) return 'home';
    return 'plan';
  }
  let last = '';
  // '추천 결과' 탭(2026-11-26 요구 문서 Phase 1): 만든 코스가 있으면 데스크톱 메뉴에도 보이고 코스 개수 배지를 단다(redesign.css 19)).
  // plans 는 app.js 의 전역 목록. 결과 화면을 오갈 때 body 클래스가 바뀌며 syncHeaderNav 가 불리므로 여기서 함께 맞춘다.
  function syncResultsTab() {
    const tab = document.getElementById('nav-results');
    if (!tab) return;
    const count = typeof plans !== 'undefined' && Array.isArray(plans) ? plans.length : 0;
    // 탭을 닫았다 연 뒤에도 기억한 코스가 있으면(plan-progress.js PlanMemory, 2027-01-01 QA-49) 넓은 화면에서 메뉴를 보인다. 숫자 배지는 지금 받은 코스만.
    const remembered = !count && typeof PlanMemory !== 'undefined' && Boolean(PlanMemory.saved());
    tab.classList.toggle('has-plans', count > 0 || remembered);
    const badge = tab.querySelector('.nav-count');
    // 0 이면 숫자를 비운다 — 숨겨도 textContent 에 '0'이 남아 메뉴 이름을 읽는 곳(화면 읽기 대체 글·테스트)에 섞였다.
    if (badge) { badge.textContent = count ? String(count) : ''; badge.hidden = count === 0; }
    tab.setAttribute('aria-label', count ? `추천 결과 · 코스 ${count}개` : '추천 결과');
    placeNavIndicator(); // 탭이 생기거나 사라지면 메뉴 폭이 바뀌어 미끄럼 표시 자리를 다시 잰다.
  }
  window.syncResultsTab = syncResultsTab;
  function syncHeaderNav() {
    syncResultsTab();
    const now = current();
    if (now === last) return;
    last = now;
    // '추천 결과'(휴대폰 하단 바 · 코스가 있으면 데스크톱 메뉴)는 결과 화면(body.show-date-plan)에 있는 동안 현재 위치.
    const results = document.getElementById('nav-results');
    // 결과 화면에서는 '추천 결과'만 현재 위치다(2026-11-26 — 예전에는 결과 화면도 '코스 만들기'가 함께 켜졌다. 결과 탭이 데스크톱에도 생겨 하나로).
    const onResults = body.classList.contains('show-date-plan');
    for (const [item, on] of [[home, now === 'home'], [plan, now === 'plan' && !onResults], [explore, now === 'explore'], [results, onResults]]) {
      if (!item) continue;
      item.classList.toggle('active', on);
      // 현재 위치는 링크·단추 모두 aria-current 하나로 알린다(2026-11-25 운영 QA-11 — 예전에는 단추만 aria-pressed 였다).
      if (on) item.setAttribute('aria-current', 'true'); else item.removeAttribute('aria-current');
      item.removeAttribute('aria-pressed');
    }
    placeNavIndicator();
  }
  // 메뉴 미끄럼 표시(2026-11-26 시안 '상단 내비게이션의 활성 탭 필이 부드럽게 슬라이딩'). 데스크톱 메뉴에서 고른 칸 뒤에 흰 알약 하나를 두고
  // 고른 칸이 바뀌면 그 자리로 옮긴다(redesign.css 17) 의 transition). 표시는 메뉴(nav) 밖, 머리글의 자식으로 둔다 — 메뉴 안 항목 수를
  // 세는 테스트·화면 읽기 순서를 바꾸지 않으려고. 위치 = 메뉴의 위치(offsetLeft/Top, 머리글 기준) + 고른 칸의 위치(메뉴 기준).
  // 휴대폰 하단 바(720px 이하)의 표시는 메뉴의 ::after(유리 메뉴는 isolation 이라 .nav-indicator 는 글자 위로 올라온다). 자리는 메뉴의 인라인 변수 --mark-*.
  // 2026-12-29 유리 이동 표시(docs/superpowers/specs/2026-12-29-glass-slide-marks-design.md): 고른 칸이 바뀔 때만 미끄러지고 살짝 늘어난다
  // (그동안 is-gliding·mark-glide, redesign.css 17)·3)). 첫 배치·크기 변화는 바로. 위치는 translate 속성 — scale 이 이동 거리까지 늘리지 않게.
  let markOn = null, glideTimer = 0, glideAgain = false;
  // 메뉴가 동그라미로 줄었다 펴지면(html.dock-mini) 다시 잰다. ResizeObserver 는 쓰지 않는다 — 전체 화면 사진·창 크기 변화 때마다 불려 다시 그렸다(창 크기는 resize 가 맡는다).
  let mini = null;
  const dockWatch = new MutationObserver(() => { const now = document.documentElement.classList.contains('dock-mini'); if (now !== mini) { mini = now; placeNavIndicator(); } });
  function setVar(element, name, value) { if (element.style.getPropertyValue(name) !== value) element.style.setProperty(name, value); }
  // 보이던 표시만 미끄러진다(숨어 있던 표시가 옛 자리에서 날아오지 않게). mark-again: 이름만 다른 같은 움직임 — 늘어남을 다시 시작한다.
  // 칸 글자색도 표시가 반쯤 왔을 때 바뀐다 — 새 칸이 표시보다 먼저 진해지지 않게(전환은 색을 바꾸기 전에 스타일을 읽는 길이 있어 Web Animations 로).
  let inks = [];
  function glideInk(from, to, time) {
    for (const ink of inks) ink.cancel();
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { inks = []; return; }
    const on = getComputedStyle(to).color, off = getComputedStyle(from).color;
    const swap = (a, b) => [{ color: a }, { color: a, offset: 0.3 }, { color: b, offset: 0.5 }, { color: b }];
    inks = [to.animate(swap(off, on), time), from.animate(swap(on, off), time)];
  }
  function glide(nav, phoneShown, mark, deskShown, on) {
    glideAgain = !glideAgain;
    for (const [element, shown, name] of [[nav, phoneShown, 'mark-glide'], [mark, deskShown, 'is-gliding']]) {
      if (!shown) continue;
      element.classList.add(name);
      element.classList.toggle('mark-again', glideAgain);
    }
    clearTimeout(glideTimer);
    const time = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--slide-time')) || 420;
    if ((phoneShown || deskShown) && markOn && on) glideInk(markOn, on, time);
    glideTimer = setTimeout(() => { nav.classList.remove('mark-glide', 'mark-again'); mark.classList.remove('is-gliding', 'mark-again'); }, time + 60);
  }
  function placeNavIndicator() {
    const nav = document.querySelector('body > header nav');
    if (!nav) return;
    let mark = document.querySelector('body > header > .nav-indicator');
    if (!mark) {
      mark = document.createElement('span');
      mark.className = 'nav-indicator';
      mark.setAttribute('aria-hidden', 'true');
      nav.after(mark); // 메뉴 뒤에 둬야 메뉴 바탕(회색) 위, 글자(z-index 1) 아래에 그려진다.
      nav.classList.add('has-indicator');
      mini = document.documentElement.classList.contains('dock-mini');
      dockWatch.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    }
    const on = nav.querySelector(':scope > .active');
    const shown = !!on && on.offsetWidth > 0;
    if (shown && markOn && markOn !== on && markOn.isConnected) glide(nav, nav.style.getPropertyValue('--mark-on') === '1', mark, mark.style.opacity === '1', on);
    if (shown) markOn = on;
    setVar(nav, '--mark-on', shown ? '1' : '0');
    if (shown) {
      setVar(nav, '--mark-x', on.offsetLeft + 'px'); setVar(nav, '--mark-y', on.offsetTop + 'px');
      setVar(nav, '--mark-w', on.offsetWidth + 'px'); setVar(nav, '--mark-h', on.offsetHeight + 'px');
    }
    // 숨길 때는 위치도 지운다 — 넓은 화면에서 잰 위치(가운데 둔 메뉴는 오른쪽으로 700px 넘게)가 남아 있으면 휴대폰 폭에서 다시 넓힐 때
    // resize 처리 전 한 순간 화면 밖으로 나가 가로 스크롤이 생긴다(2026-12-25 tests/test_functional_audit.py 둘러보기 768px).
    if (!shown || getComputedStyle(mark).display === 'none') { mark.style.opacity = '0'; mark.style.translate = ''; mark.style.width = '0'; return; }
    mark.style.opacity = '1';
    mark.style.width = on.offsetWidth + 'px';
    mark.style.height = on.offsetHeight + 'px';
    mark.style.translate = `${nav.offsetLeft + on.offsetLeft}px ${nav.offsetTop + on.offsetTop}px`;
  }
  addEventListener('resize', placeNavIndicator);
  document.fonts?.ready?.then(placeNavIndicator);
  // 휴대폰 하단 고정 막대(하단 메뉴 · 결과 행동 막대 · 장소 둘러보기의 코스 바구니)가 화면 아래에서 차지하는 높이를 --bottom-stack 으로 둔다
  // (2026-11-27 아이폰 캡처 — 막대가 마지막 내용·'…로 이동'한 칸을 가렸다). 바구니는 하단 메뉴 위에 겹쳐 뜨고 높이가 담은 수·폭에 따라
  // 바뀌어 CSS 상수(--bottom-bar)로는 못 맞춘다. 재는 값은 막대 띄움·safe-area 를 이미 포함한다. 쓰는 곳: redesign.css 3) body 아래 여백·scroll-padding-bottom.
  // 고정(fixed)이 아닌 넓은 화면에서는 값을 지워 CSS 기본값으로 돌아간다.
  const BOTTOM_BARS = 'body > header nav, .results-actionbar, #basket-dock';
  function syncBottomStack() {
    const root = document.documentElement;
    let top = innerHeight;
    for (const bar of document.querySelectorAll(BOTTOM_BARS)) {
      if (!bar.getClientRects().length || getComputedStyle(bar).position !== 'fixed') continue;
      top = Math.min(top, bar.getBoundingClientRect().top);
    }
    if (top >= innerHeight) root.style.removeProperty('--bottom-stack');
    else root.style.setProperty('--bottom-stack', Math.ceil(innerHeight - top) + 'px');
  }
  const barSizes = typeof ResizeObserver === 'function' ? new ResizeObserver(syncBottomStack) : null;
  function watchBottomBars() { for (const bar of document.querySelectorAll(BOTTOM_BARS)) barSizes?.observe(bar); syncBottomStack(); }
  addEventListener('resize', syncBottomStack);
  // 바구니 도크는 처음 담을 때 body 끝에 생긴다(explore.js Basket.render). 숨김(hidden)·화면 바꾸기(body class)는 크기 변화로 ResizeObserver 가 잡는다.
  new MutationObserver(watchBottomBars).observe(body, { childList: true });
  watchBottomBars();
  // 강제로 다시 맞춘다(app.js setTab 이 클래스를 바꾼 뒤 부른다 — 같은 상태라도 단추 클래스를 되돌려 놓는다).
  window.syncHeaderNav = () => { last = ''; syncHeaderNav(); };
  let frame = 0;
  addEventListener('scroll', () => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; syncHeaderNav(); }); }, { passive: true });
  addEventListener('resize', () => syncHeaderNav());
  addEventListener('hashchange', () => requestAnimationFrame(window.syncHeaderNav));
  new MutationObserver(() => syncHeaderNav()).observe(body, { attributes: true, attributeFilter: ['class'] });
  window.syncHeaderNav();
  // '코스 결과'(휴대폰 하단 바): 만든 코스가 있으면 결과 화면으로, 없으면 조건 화면으로 옮기고 알린다. plans 는 app.js 의 전역 목록.
  // 탭을 닫았다 열어 지금 코스가 없어도 기억한 코스가 있으면 그것을 다시 받는다(plan-progress.js reopenLastPlans, 2027-01-01 QA-49).
  // 받지 못한 까닭이 통신 실패면 '없음' 문구 대신 따로 알린다(기록은 남는다).
  document.getElementById('nav-results')?.addEventListener('click', async () => {
    if (typeof plans !== 'undefined' && plans.length) { setTab(false); showPlannerPage(true); return; }
    const result = typeof reopenLastPlans === 'function' ? await reopenLastPlans() : 'none';
    syncResultsTab();
    if (result === 'shown' || result === 'busy') return;
    if (result === 'failed') { if (typeof toast === 'function') toast('지난 코스를 불러오지 못했어요. 연결을 확인하고 잠시 후 다시 눌러 주세요.'); return; }
    navigateHomeSection('#planner-section'); if (typeof toast === 'function') toast('아직 만든 코스가 없어요. 조건을 고르고 3가지 코스를 비교해 보세요.');
  });

  // 3) 스크롤 상태(머리말 3)). 사용자가 직접 움직인 때(휠·터치 뒤 0.4초 안)만 아래 메뉴를 줄인다.
  const root = document.documentElement, phone = matchMedia('(max-width:720px)');
  let gesture = 0, lastY = scrollY, scrollFrame = 0;
  for (const type of ['wheel', 'touchmove']) addEventListener(type, () => { gesture = performance.now(); }, { passive: true });
  function setMini(on) { if (root.classList.contains('dock-mini') !== on) root.classList.toggle('dock-mini', on); }
  function syncScroll() {
    scrollFrame = 0;
    const y = scrollY, down = y > lastY + 2, up = y < lastY - 2;
    root.classList.toggle('is-scrolled', y > 4);
    if (down || up) lastY = y;
    const bar = document.querySelector('#conditions .plan-submit-bar');
    const barShown = !!bar && bar.getClientRects().length > 0 && !body.classList.contains('show-date-plan') && !body.classList.contains('show-explore');
    // 붙어 있으면(sticky) 줄이 바로 뒤 글보다 위에 떠 있다.
    let stuck = false;
    if (barShown) {
      let next = bar.nextElementSibling;
      while (next && !next.getClientRects().length) next = next.nextElementSibling;
      const end = next ? next.getBoundingClientRect().top : bar.parentElement.getBoundingClientRect().bottom - 12;
      stuck = end - bar.getBoundingClientRect().bottom > 2;
    }
    if (root.classList.contains('plan-bar-stuck') !== stuck) root.classList.toggle('plan-bar-stuck', stuck);
    // 메뉴는 줄이 붙어 있는 동안에만 줄인다(제자리면 편다).
    if (!phone.matches || !barShown || !stuck || y < 60) setMini(false);
    else if (down && performance.now() - gesture < 400) setMini(true);
    else if (up) setMini(false);
  }
  const later = () => { if (!scrollFrame) scrollFrame = requestAnimationFrame(syncScroll); };
  addEventListener('scroll', later, { passive: true });
  // 폼 높이가 바뀌어도('언제' 펼침) 줄이 붙었는지 다시 본다(줄 아래 바탕, home-stage.css).
  if (typeof ResizeObserver === 'function') new ResizeObserver(later).observe(document.getElementById('conditions') || body);
  phone.addEventListener?.('change', () => setMini(false));
  // 줄어든 메뉴의 동그라미(지금 칸)를 누르면 펼치기만 한다.
  document.querySelector('body > header nav')?.addEventListener('click', event => {
    if (!root.classList.contains('dock-mini')) return;
    event.preventDefault(); event.stopImmediatePropagation(); setMini(false);
  }, true);
  const bigTitle = document.querySelector('.romance-hero h1');
  if (bigTitle && typeof IntersectionObserver === 'function') {
    new IntersectionObserver(([entry]) => root.classList.toggle('title-tucked', !entry.isIntersecting && entry.boundingClientRect.top < 80),
      { rootMargin: '-72px 0px 0px 0px' }).observe(bigTitle);
  }
  syncScroll();

  // 예전 스위치가 남긴 값(2026-12-25 스위치 삭제). 저장소를 못 쓰는 브라우저(접근만 해도 오류)에서는 그냥 넘어간다.
  try { if (localStorage.getItem('datemate-mode') !== null) localStorage.removeItem('datemate-mode'); } catch { /* 저장소 없음 */ }
})();
