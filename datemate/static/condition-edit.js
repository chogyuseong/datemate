/* 결과 화면에서 조건 바로 고치기(2026-12-26 사용자 요청 '지역만·시간만·인원수만 하나만 바꿔도 반영되게',
   docs/superpowers/specs/2026-12-26-edit-conditions-on-results-design.md).
   윗줄(#results-bar)의 조건 칩(#results-meta)은 단추다: [지역] [날짜와 시간] [인원] [예산] [도보 제한(정했을 때만)].
   누르면 칩 줄 아래(#condition-editor, #results-bar 의 자식 — 휴대폰의 칩 줄은 옆으로 넘기는 상자라 그 안에 두면 잘린다)에 그 항목만 고치는 작은 창이 열린다.
   한 번에 하나만. [적용]하면 그 항목만 바꾸고 나머지는 보고 있는 코스의 조건(selected.conditions — 서버가 넓혀 찾았어도 사용자가 처음 요청한 조건,
   app/search_relaxation.py adapt) 그대로 숨은 조건 폼을 채운 뒤 기존 제출(form.requestSubmit, app.js)로 다시 찾는다. 검사·진행 표시·축제·이어보기가 그대로 동작한다.
   새로고침(PlanRestore)이나 ?plan= 으로 연 코스는 조건 폼이 기본값이라, 폼이 아니라 코스의 조건에서 나머지를 채운다(fillConditions).
   값이 그대로면 찾지 않는다. 지난 날짜·오늘 지난 시작·종료 ≤ 시작은 창 안에서 막는다(서버 검사 app/service_time.past_visit_message 보다 먼저).
   검색 중에는 칩이 보낸 조건(searchConditions, app.js)으로 보이고 눌리지 않는다. 결과가 없거나 실패해도 그 조건으로 칩이 남는다.
   인쇄에는 단추가 나오지 않으므로(style.css) 같은 글을 .condition-print 한 줄로 둔다. */
const ConditionEdit = (() => {
  const TITLE = {area: '지역', when: '날짜와 시간', people: '인원', budget: '예산', walk: '도보 제한'};
  const HINT = '이 항목만 바꾸고 나머지 조건은 지금 코스 그대로 다시 찾아요.';
  let openKey = null,
    carried = null; // 지난 날짜 때문에 날짜 창으로 넘어오기 전에 고른 값(날짜를 고치면 함께 싣는다)
  const root = () => document.getElementById('condition-editor');
  const won = n => n >= 10000 && n % 10000 === 0 ? `${n / 10000}만원` : Number(n).toLocaleString('ko-KR') + '원';
  const perPerson = (total, people) => won(Math.round(total / Math.max(1, people) / 1000) * 1000);
  const searching = () => Boolean(document.getElementById('submit-plan')?.disabled);
  // 보고 있는 코스의 조건. 결과가 없으면(빈 결과·실패) 마지막으로 보낸 조건.
  const base = () => (selected || plans[0])?.conditions || searchConditions || null;

  // 칩 글자는 예전 칩(plan-results.js resultsConditionChips)과 같다.
  function items(c) {
    const d = c.visit_date ? new Date(c.visit_date + 'T00:00') : null,
      day = d && !Number.isNaN(d.getTime()) ? `${d.getMonth() + 1}.${d.getDate()}(${'일월화수목금토'[d.getDay()]}) ` : '';
    const budget = c.budget_unlimited ? '무관' : won(Number(c.budget) || 0);
    const list = [
      {key: 'area', text: resultsArea(c), cls: 'is-area'},
      {key: 'when', text: `${day}${c.start}~${c.end}`, cls: ''},
      {key: 'people', text: `${c.people || 2}인`, cls: ''},
      {key: 'budget', text: c.budget_unlimited ? '예산 무관' : `예산 ${budget}`, cls: '', value: budget}
    ];
    if (c.max_walk) list.push({key: 'walk', text: `도보 ${c.max_walk}분 제한`, cls: 'is-safe', value: `${c.max_walk}분`});
    return list.filter(item => item.text);
  }

  function chips(c, busy = false) {
    return items(c).map(item => {
      const chip = button(item.text, () => toggle(item.key), 'condition-chip ' + item.cls);
      chip.dataset.condition = item.key;
      chip.setAttribute('aria-haspopup', 'dialog');
      chip.setAttribute('aria-controls', 'condition-editor');
      chip.setAttribute('aria-expanded', String(!busy && openKey === item.key));
      chip.setAttribute('aria-label', `${TITLE[item.key]} ${item.value || item.text} 바꾸기`);
      chip.disabled = busy;
      return chip;
    });
  }

  function sync() {
    const meta = document.getElementById('results-meta');
    if (!meta) return;
    const busy = searching(),
      c = busy && searchConditions ? searchConditions : base();
    if (!c) {
      meta.replaceChildren();
      close(false);
      return;
    }
    const list = items(c),
      printed = node('p', list.map(item => item.text).join(' · '), 'condition-print');
    meta.replaceChildren(...chips(c, busy), printed);
    if (openKey && (busy || !list.some(item => item.key === openKey))) close(false);
    markMore();
  }

  /* 2026-12-29 점검 F7: 칩 줄은 한 줄이라 좁은 화면(390px 에서 499/201px)에서 옆으로 넘치는데 더 있다는 표시가 없었다.
     넘친 쪽을 data-more 에 적고(start·end), CSS(redesign.css 12))가 그쪽 끝을 흐리게 한다. 끝까지 밀면 그쪽 표시는 사라진다.
     칩은 단추라 Tab 으로 하나씩 가면 브라우저가 줄을 넘겨 보여 준다(흐린 자리에 걸리지 않게 scroll-padding-inline). */
  let moreFrame = 0;
  function markMore() {
    cancelAnimationFrame(moreFrame);
    moreFrame = requestAnimationFrame(() => {
      const meta = document.getElementById('results-meta');
      if (!meta) return;
      const left = Math.abs(meta.scrollLeft),
        room = meta.scrollWidth - meta.clientWidth,
        sides = [];
      if (room > 1 && left > 1) sides.push('start');
      if (room > 1 && left < room - 1) sides.push('end');
      if (sides.length) meta.dataset.more = sides.join(' ');
      else delete meta.dataset.more;
    });
  }
  const metaBox = document.getElementById('results-meta');
  metaBox?.addEventListener('scroll', markMore, {passive: true});
  // 브라우저는 반쯤 보이는 칩에 Tab 으로 가면 줄을 넘기지 않는다(2026-12-29 확인 — 칩 끝이 줄 밖·흐린 자리에 남았다). 간 칩을 줄 안에 온전히 보인다.
  metaBox?.addEventListener('focusin', event => {
    const chip = event.target.closest?.('button');
    if (chip) chip.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});
  });
  // 결과 칸이 보이거나 폭이 바뀌면(숨김 → 보임 포함) 다시 잰다.
  if (metaBox && 'ResizeObserver' in window) new ResizeObserver(markMore).observe(metaBox);
  else addEventListener('resize', markMore);

  function toggle(key) {
    if (openKey === key) close(true);
    else open(key);
  }

  // ── 창 안의 칸 ───────────────────────────────────────────────────────────────────────────
  function input(name, type, value, attrs = {}) {
    const el = node('input');
    el.name = name;
    el.type = type;
    el.value = value == null ? '' : String(value);
    for (const [key, v] of Object.entries(attrs)) el.setAttribute(key, v);
    return el;
  }

  function field(label, el, cls = '') {
    const box = node('label', label, 'condition-editor-field' + (cls ? ' ' + cls : ''));
    box.append(el);
    return box;
  }

  function checkbox(name, label, on) {
    const box = node('label', undefined, 'check condition-editor-check'),
      el = input(name, 'checkbox', 'on');
    el.checked = Boolean(on);
    box.append(el, node('span', label));
    return box;
  }
  const whole = (value, min, max) => {
    const n = Number(value);
    return String(value).trim() !== '' && Number.isInteger(n) && n >= min && n <= max ? n : null;
  };
  // 방문 날짜 칸의 가장 이른 날 = 서버의 오늘(app.js applyVisitDateMin). 모르면 이 브라우저의 오늘.
  const firstDay = () => form.elements.visit_date.min || today();

  const passedToday = (day, time) => {
    if (day !== today()) return false;
    const now = new Date(),
      [h, m] = String(time).split(':').map(Number);
    return h * 60 + m <= now.getHours() * 60 + now.getMinutes();
  };
  // 서버가 막는 날짜·시간이면 까닭(사용자용 문장), 괜찮으면 ''. 서버(app/service_time.past_visit_message)와 같은 두 경우만:
  // 날짜가 지남, 오늘인데 종료 시각이 지남. 시작만 지난 오늘은 서버가 남은 시간 안에서 찾으므로 막지 않는다.
  function serverProblem(c) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(c.visit_date || ''))) return '방문 날짜를 골라 주세요.';
    if (c.visit_date < firstDay()) return `방문 날짜(${c.visit_date})가 이미 지났어요. 오늘(${firstDay()}) 이후 날짜를 골라 주세요.`;
    if (passedToday(c.visit_date, c.end)) return `오늘은 종료 시각 ${c.end}이 이미 지났어요. 종료 시각을 늦추거나 다른 날짜를 골라 주세요.`;
    return '';
  }
  // 날짜·시간 창의 검사. 날짜나 시작을 바꿨을 때만 '오늘의 지난 시작'을 막는다(종료만 늦춘 것은 받는다 — 위와 같은 까닭).
  function whenProblem(c, before) {
    if (!c.start || !c.end) return '시작·종료 시간을 골라 주세요.';
    if (c.end <= c.start) return TIME_RANGE_TEXT;
    const moved = c.visit_date !== before.visit_date || c.start !== before.start;
    if (/^\d{4}-\d{2}-\d{2}$/.test(String(c.visit_date || '')) && c.visit_date >= firstDay() && moved && passedToday(c.visit_date, c.start))
      return `오늘은 ${c.start} 시작이 이미 지났어요. 시작 시각을 늦추거나 다른 날짜를 골라 주세요.`;
    return serverProblem(c);
  }

  // 항목별 창 내용: fields(칸), read() → {patch} 또는 {error}.
  const EDITORS = {
    // 지역: 인기 동네 칩(simple-form.js AREA_SPOTS)과 동네·역·주소 검색. 고르기만 하고 [적용]에서 찾는다.
    // 네이버 지역 검색 결과(place_name)는 '네이버 검색결과' 블록 안에 API 값만 받은 순서로 넣는다(조건 화면 simple-form.js showResults 와 같은 규칙) —
    // 우리 안내(상태 줄)는 블록 안이나 바로 위에 보이게 두지 않는다. 시·도를 알 수 없는 결과는 고를 수 없다.
    area(c) {
      let picked = null,
        searching = false;
      const spots = node('div', undefined, 'quick-chips condition-area-spots');
      spots.setAttribute('role', 'group');
      spots.setAttribute('aria-label', '인기 동네');
      const status = node('p', '', 'hint condition-area-status');
      status.id = 'condition-area-status';
      status.setAttribute('role', 'status');
      const pickedLine = node('p', '', 'condition-area-picked');
      pickedLine.setAttribute('aria-live', 'polite');
      const holder = node('div', undefined, 'condition-area-results');
      const query = input('area_query', 'search', '', {maxlength: '200', autocomplete: 'off', placeholder: '동네·역·주소로 검색', enterkeyhint: 'search', 'aria-describedby': status.id});
      const find = button('검색', () => search(), 'secondary condition-area-search');
      const searchRow = node('div', undefined, 'condition-area-search-row');
      searchRow.append(field('동네·역·주소로 찾기', query), find);
      const pressAll = () => holder.querySelectorAll('.condition-area-result').forEach(item => item.setAttribute('aria-pressed', String(item.point === picked?.point)));
      function choose(region, origin, label, point = null) {
        picked = {region, origin, point};
        spots.querySelectorAll('[data-area]').forEach(item => item.setAttribute('aria-pressed', String(item.dataset.area === label)));
        pressAll();
        pickedLine.textContent = '고른 곳: ' + label;
      }
      for (const spot of AREA_SPOTS) {
        const item = button(spot.label, () => choose(spot.state, {name: spot.origin, lat: spot.lat, lon: spot.lon}, spot.label), 'quick-chip');
        item.dataset.area = spot.label;
        item.setAttribute('aria-pressed', String(Boolean(c.origin && c.origin.name === spot.origin)));
        spots.append(item);
      }
      function show(results, message) {
        holder.replaceChildren();
        status.classList.remove('visually-hidden');
        if (!results.length) {
          status.textContent = (message || '찾는 곳이 없어요.') + ' 다른 이름으로 검색해 주세요.';
          return;
        }
        const naver = results.some(point => point.place_name),
          usable = results.filter(pointRegion).length;
        const block = naver ? naverResultBlock('지역 검색', 'https://map.naver.com/p/search/' + encodeURIComponent(query.value.trim()), {tag: 'div', className: 'condition-naver-block'}) : null;
        const list = block ? block.body : holder;
        if (block) holder.append(block);
        for (const point of results) {
          const area = pointRegion(point),
            item = button('', () => {
              if (!area) {
                status.classList.remove('visually-hidden');
                status.textContent = '이 결과는 시·도를 알 수 없어 고를 수 없어요. 다른 결과를 고르거나 시·도 이름을 붙여 다시 검색해 주세요.';
                return;
              }
              const origin = {name: pointOriginName(point, area), lat: Number(point.lat), lon: Number(point.lon)};
              // 네이버 지역 검색 결과는 받은 시각을 붙여 기기 보관을 24시간으로 묶는다(form-state.js NaverDeviceRetention). 서버에는 보내지 않는다(app.js 제출).
              choose(area, point.place_name ? NaverDeviceRetention.mark(origin, 'local', point.received_at) : origin, point.place_name || point.road_address || point.name, point);
            }, 'condition-area-result');
          item.point = point;
          item.setAttribute('aria-pressed', 'false');
          // 블록 안에는 API 가 준 값만: 장소 이름·도로명·지번 주소. 주소 결과(블록 밖)는 예전처럼 '지번:' 꼬리표를 붙인다.
          if (point.place_name) {
            item.append(node('strong', point.place_name));
            if (point.road_address) item.append(node('span', point.road_address, 'condition-area-address'));
            if (point.jibun_address && point.jibun_address !== point.road_address) item.append(node('span', point.jibun_address, 'condition-area-address'));
          } else {
            item.append(node('strong', point.road_address || point.name));
            if (point.jibun_address && point.jibun_address !== point.road_address) item.append(node('span', '지번: ' + point.jibun_address, 'condition-area-address'));
          }
          if (!area) item.setAttribute('aria-disabled', 'true');
          list.append(item);
        }
        status.textContent = usable ? `검색 결과 ${results.length}곳이에요.${usable < results.length ? ` 시·도를 알 수 없는 ${results.length - usable}곳(흐린 항목)은 고를 수 없어요.` : ''} 하나를 고른 뒤 적용을 눌러 주세요.`
          : '시·도를 알 수 없는 결과뿐이에요. 시·도 이름을 붙여(예: 부산 광안리) 다시 검색해 주세요.';
        // 네이버 블록 바로 위에 우리 안내를 보이지 않게 한다(화면 읽기 프로그램은 검색 칸 설명으로 듣는다). 고를 수 있는 결과가 없으면 보인다.
        status.classList.toggle('visually-hidden', naver && usable > 0);
      }
      async function search() {
        const text = query.value.trim();
        if (searching) return;
        if (text.length < 2) {
          status.classList.remove('visually-hidden');
          status.textContent = '동네·역·주소를 두 글자 이상 입력하고 검색해 주세요.';
          query.focus();
          return;
        }
        searching = true;
        find.setAttribute('aria-disabled', 'true');
        holder.replaceChildren();
        status.classList.remove('visually-hidden');
        status.textContent = withObjectParticle(`‘${text}’`) + ' 찾고 있어요…';
        // 새 질의: 앞서 지역 검색으로 고른 출발지를 이 브라우저(지난번처럼 추천)에서 지운다(특약 1.4, form-state.js).
        LastConditions.newQuery('local');
        try {
          const data = await api('/locations/search', {query: text}),
            at = Date.now();
          if (!query.isConnected) return;
          show((data.results || []).map(point => ({...point, received_at: at})), data.message);
        } catch (error) {
          if (query.isConnected) status.textContent = (error.message || '검색하지 못했어요.') + ' 잠시 후 다시 검색해 주세요.';
        } finally {
          searching = false;
          find.removeAttribute('aria-disabled');
        }
      }
      // 검색 칸의 Enter 는 검색(적용이 아니다). 한글 조합 중 Enter 는 글자를 확정하는 키라 넘긴다.
      query.addEventListener('keydown', event => {
        if (event.key !== 'Enter' || event.isComposing || event.keyCode === 229) return;
        event.preventDefault();
        search();
      });
      return {
        fields: [spots, searchRow, status, holder, pickedLine],
        read() {
          if (!picked) return {patch: {}};
          const patch = {region: picked.region, origin: picked.origin};
          // 체험 코스(서울 가상 장소)에서 지역을 고르면 실제 장소로 찾는다(theme-cards.js applyArea 와 같다).
          if (c.mode !== 'real') patch.mode = 'real';
          return {patch};
        }
      };
    },
    when(c) {
      const date = input('visit_date', 'date', c.visit_date, {min: firstDay(), required: ''}),
        start = input('start', 'time', c.start, {required: ''}),
        end = input('end', 'time', c.end, {required: ''});
      const row = node('div', undefined, 'condition-editor-row');
      row.append(field('방문 날짜', date, 'is-date'), field('시작', start), field('종료', end));
      return {
        fields: [row],
        read() {
          const patch = {visit_date: date.value, start: start.value, end: end.value},
            error = whenProblem(patch, c);
          return error ? {error, focus: error === TIME_RANGE_TEXT || error.includes('종료') ? end : error.includes('시작') ? start : date} : {patch};
        }
      };
    },
    people(c) {
      const people = input('people', 'number', c.people || 2, {min: '1', max: '20', step: '1', inputmode: 'numeric'}),
        note = node('p', '', 'hint condition-editor-note');
      note.setAttribute('aria-live', 'polite');
      const show = () => {
        const n = whole(people.value, 1, 20) || c.people || 2;
        note.textContent = c.budget_unlimited ? '예산 무관은 그대로예요.' : `총예산 ${won(Number(c.budget) || 0)}은 그대로예요 · 1인당 약 ${perPerson(Number(c.budget) || 0, n)}`;
      };
      people.addEventListener('input', show);
      show();
      return {
        fields: [field('함께하는 사람 (명)', people), note],
        read() {
          const n = whole(people.value, 1, 20);
          return n ? {patch: {people: n}} : {error: '인원은 1명부터 20명까지 고를 수 있어요.', focus: people};
        }
      };
    },
    budget(c) {
      const budget = input('budget', 'number', c.budget, {min: '0', max: '10000000', step: '1000', inputmode: 'numeric'}),
        free = checkbox('budget_unlimited', '예산 무관', c.budget_unlimited),
        note = node('p', '', 'hint condition-editor-note');
      note.setAttribute('aria-live', 'polite');
      const show = () => {
        const off = free.querySelector('input').checked,
          n = whole(budget.value, 0, 10000000);
        budget.disabled = off;
        note.textContent = off ? '예산 상한 없이 코스를 찾아요.' : n == null ? '일행 합계를 원 단위로 적어 주세요.' : `일행 합계예요 · ${c.people || 2}명 기준 1인당 약 ${perPerson(n, c.people || 2)}`;
      };
      budget.addEventListener('input', show);
      free.addEventListener('change', show);
      show();
      return {
        fields: [field('전체 예산 (원, 일행 합계)', budget), free, note],
        read() {
          if (free.querySelector('input').checked) return {patch: {budget_unlimited: true}};
          const n = whole(budget.value, 0, 10000000);
          if (n == null) return {error: '예산은 0원부터 1,000만원까지 적어 주세요.', focus: budget};
          // 바꾸지 않은 값(코스의 총예산이 1,000원 단위가 아닐 수 있다 — 글 해석의 '1인당 …')은 그대로 받는다 → '바뀐 조건이 없어요.'
          if (n % 1000 && n !== Number(c.budget)) return {error: '예산은 1,000원 단위로 적어 주세요.', focus: budget};
          return {patch: {budget: n, budget_unlimited: false}};
        }
      };
    },
    walk(c) {
      const walk = input('max_walk', 'number', c.max_walk ?? '', {min: '0', max: '600', step: '1', inputmode: 'numeric'}),
        none = checkbox('walk_unlimited', '제한 없음', c.max_walk == null);
      const show = () => {
        walk.disabled = none.querySelector('input').checked;
      };
      none.addEventListener('change', show);
      show();
      return {
        fields: [field('전체 도보 (분 이하)', walk), none],
        read() {
          if (none.querySelector('input').checked) return {patch: {max_walk: null}};
          const n = whole(walk.value, 0, 600);
          return n == null ? {error: '도보 제한은 0분부터 600분까지 적어 주세요.', focus: walk} : {patch: {max_walk: n}};
        }
      };
    }
  };

  function open(key, message = '', carry = null) {
    const c = base(),
      box = root(),
      editor = EDITORS[key];
    if (!c || !box || !editor || searching()) return;
    close(false);
    openKey = key;
    carried = carry;
    const view = editor(c);
    const sheet = node('form', undefined, 'condition-editor-form');
    sheet.noValidate = true;
    const title = node('h3', TITLE[key] + ' 바꾸기', 'condition-editor-title');
    title.id = 'condition-editor-title';
    const alert = node('p', message, 'warning condition-editor-error');
    alert.setAttribute('role', 'alert');
    alert.hidden = !message;
    const actions = node('div', undefined, 'condition-editor-actions'),
      submit = node('button', '적용', 'primary');
    submit.type = 'submit';
    actions.append(button('취소', () => close(true), 'secondary'), submit);
    sheet.append(title, node('p', HINT, 'hint condition-editor-hint'), ...view.fields, alert, actions);
    const fail = (text, focus) => {
      alert.textContent = text;
      alert.hidden = false;
      focus?.focus();
    };
    sheet.addEventListener('submit', event => {
      event.preventDefault();
      const read = view.read();
      if (read.error) return fail(read.error, read.focus);
      apply(read.patch, fail);
    });
    box.replaceChildren(sheet);
    box.hidden = false;
    document.querySelectorAll('#results-meta [data-condition]').forEach(chip => chip.setAttribute('aria-expanded', String(chip.dataset.condition === key)));
    (view.focus || sheet.querySelector('input:not([type=checkbox]):not(:disabled),input,button'))?.focus({preventScroll: true});
    box.scrollIntoView({block: 'nearest'});
  }

  function close(returnFocus = true) {
    const key = openKey,
      box = root();
    openKey = null;
    carried = null;
    if (box && !box.hidden) {
      box.hidden = true;
      box.replaceChildren();
    }
    document.querySelectorAll('#results-meta [data-condition]').forEach(chip => chip.setAttribute('aria-expanded', 'false'));
    if (returnFocus && key) document.querySelector(`#results-meta [data-condition="${key}"]`)?.focus();
  }

  // 같은 값인지. 출발지는 이름·좌표만 본다(네이버 보관 표시 naver_at 은 값이 아니다).
  function same(a, b) {
    if (a && b && typeof a === 'object' && 'lat' in a) return a.name === b.name && Math.abs(a.lat - b.lat) < 1e-9 && Math.abs(a.lon - b.lon) < 1e-9;
    return JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
  }

  // patch 만 바꾸고 나머지는 보고 있는 코스의 조건으로 다시 찾는다. fail(text, focus): 창 안에 까닭을 보인다.
  function apply(patch, fail = text => toast(text)) {
    const c = base();
    if (!c) return;
    const change = {...(carried || {}), ...patch},
      next = {...c, ...change};
    if (!Object.keys(change).some(key => !same(c[key], next[key]))) {
      close(true);
      toast('바뀐 조건이 없어요.');
      return;
    }
    // 지난 날짜(또는 오늘 종료가 지난) 코스에서 다른 항목을 바꾸면 서버가 막는다 — 날짜 창을 열어 까닭을 알리고, 고른 값은 날짜를 고칠 때 함께 싣는다.
    const problem = serverProblem(next);
    if (problem) {
      if (openKey === 'when') return fail(problem);
      open('when', '날짜와 시간을 먼저 바꿔 주세요. ' + problem, change);
      return;
    }
    if (searching()) {
      toast('코스를 찾는 중이에요. 끝난 뒤 다시 눌러 주세요.');
      return;
    }
    // 지역을 바꾸면 고정한 장소와 둘러보기에서 담은 장소(explore.js)를 푼다 — 다른 동네의 장소라 동선 범위를 벗어난다.
    if ('origin' in change) {
      locks.clear();
      includedPlaces = [];
      includedOrigin = null;
      const basket = document.getElementById('preset-tags');
      if (basket?.getAttribute('aria-label') === '포함할 장소') basket.hidden = true;
      // 글(request)·찾을 동네(course_query)에 적은 옛 동네는 서버가 출발지보다 먼저 동네 중심으로 쓴다(app/course_search.py base_course_query,
      // app/quality.py configure) — 새 지역에서 찾도록 빼고 알린다. 다른 칩을 바꿀 때는 글을 그대로 둔다.
      const request = withoutPlaces(next.request),
        query = withoutPlaces(next.course_query);
      const removed = [...new Set([...request.removed, ...query.removed])];
      if (removed.length) {
        next.request = request.text;
        next.course_query = query.text;
        toast(`글에 적은 동네(${removed.join('·')})는 빼고 새 지역에서 찾아요.`);
      }
    }
    fillConditions(next, change);
    close(false);
    form.requestSubmit();
    sync();
  }

  // 글에서 동네 낱말과 붙은 조사를 뺀다. 동네 = '…동'(서버 base_course_query 의 [가-힣]{2,8}동) 또는 서버가 아는 동네 이름(app/quality.py AREAS,
  // '…역'·'…동'이 붙어도). '실내활동'·'운동'·'이동'처럼 '동'으로 끝나는 보통 낱말은 남긴다. {text, removed}.
  const AREA_WORDS = ['종로', '강남', '홍대', '잠실', '혜화', '이태원', '성수', '연남', '익선', '망원'];
  const NOT_PLACE = /(?:활동|운동|이동|행동|감동|노동|진동|충동|소동|출동|작동|협동|율동|생동|파동|난동|발동|가동|변동|자동)$/;
  const PLACE = new RegExp(`(^|[\\s,·])([가-힣]{2,8}동|(?:${AREA_WORDS.join('|')})(?:동|역)?)((?:에서|에선|에|으로|로|의)?(?:\\s*(?:근처|쪽|주변|일대|부근)(?:에서|에|의)?)?)(?=$|[\\s,.!?·])`, 'g');
  function withoutPlaces(text) {
    const removed = [];
    const out = String(text || '').replace(PLACE, (all, lead, word) => {
      if (NOT_PLACE.test(word)) return all;
      removed.push(word);
      return lead;
    });
    return {text: removed.length ? out.replace(/\s{2,}/g, ' ').replace(/^[\s,·]+|[\s,·]+$/g, '').replace(/\s+,/g, ',').trim() : String(text || ''), removed};
  }

  // 숨은 조건 폼(#conditions)을 조건 c 로 채운다. values()·updateExperienceValues()(app.js·experience.js)가 읽는 이름을 모두 채운다.
  // 지역·코스 종류의 change 이벤트는 출발지·결과를 지우므로 보내지 않는다(theme-cards.js applyArea 와 같은 방식).
  function fillConditions(c, change = {}) {
    const f = form.elements;
    const set = (name, value) => {
      if (f[name]) f[name].value = value == null ? '' : String(value);
    };
    const check = (name, on) => {
      if (f[name]) f[name].checked = Boolean(on);
    };
    f.mode.value = c.mode;
    mode = c.mode;
    $('#mode-badge').textContent = c.mode === 'demo' ? '서울 체험 코스' : '실제 장소';
    f.region.value = c.region;
    place('origin', c.origin, c.mode, 'origin' in change);
    place('home', c.return_home ? c.home : null, c.mode, false);
    for (const name of ['visit_date', 'start', 'end', 'people', 'count', 'transport', 'theme_mode', 'setting', 'max_leg', 'stay_minutes',
        'transition_buffer_minutes', 'neighborhood_radius_km', 'mbti', 'request', 'course_query', 'meeting_type', 'priority', 'trust_mode'
      ]) set(name, c[name]);
    set('max_walk', c.max_walk);
    set('avoid', (c.avoid || []).join(', '));
    for (const name of ['reservation', 'return_home', 'use_mbti', 'allow_price_estimates', 'allow_estimates', 'include_meal', 'use_feedback', 'fresh_one']) check(name, c[name]);
    // 분류 고르기(date-categories.js setDateClassification)는 테마 체크를 모두 끄므로 테마보다 먼저 한다.
    set('date_category', c.date_category);
    if (dateCategoryOptions[c.date_category]) setDateClassification(c.date_category, c.date_subcategory || '');
    else form.querySelectorAll('[name=date_subcategory]').forEach(radio => radio.checked = false);
    for (const [name, chosen] of [['themes', c.themes || []], ['hard_constraints', c.hard_constraints || []]])
      form.querySelectorAll(`[name=${name}]`).forEach(box => box.checked = chosen.includes(box.value));
    // 예산: input 을 보내 조건 화면의 1인 상한 칩(simple-form.js tier)을 풀어 둔다 — 인원 change 가 그 상한으로 총예산을 바꾸지 않게.
    set('budget', c.budget);
    f.budget.dispatchEvent(new Event('input', {bubbles: true}));
    check('budget_unlimited', c.budget_unlimited);
    // 칩에서 고른 값과 코스를 만들 때 직접 고른 값은 자유 글의 다시 해석(app.js applyRequest, 서버 request_intent)이 덮지 않는다.
    for (const name of [...(c.explicit_fields || []), 'people', 'budget', 'max_walk'])
      if (FormState.allowed.has(name)) FormState.edited.add(name);
    if (typeof RequestUnderstanding !== 'undefined') RequestUnderstanding.ignore = new Set(c.request_ignore || []);
    // 축제 기준 코스: 출발지가 그대로면 같은 축제를 기준으로 다시 찾는다(FestivalPanel.anchorFor). 지역을 바꾸면 축제는 풀린다.
    if (c.festival && c.mode === 'real' && c.origin && !FestivalPanel.matches(c)) FestivalPanel.chosen = {festival: {...c.festival}, originName: c.origin.name};
    window.PlanSteps?.refresh();
  }

  // 출발지·귀가지. 지금 고른 위치와 이름·좌표가 같으면 그 객체(네이버 보관 표시 포함)를 그대로 둔다.
  // 다르면 어디서 왔는지 모른다(새로고침·?plan=) — 네이버 검색 결과였을 수 있어 받은 시각을 0(기한 지남)으로 표시해
  // ‘지난번처럼 추천’(form-state.js LastConditions)에 남기지 않는다. 체험 코스의 출발점은 네이버 결과가 아니라 표시하지 않는다.
  // fresh: 이 창에서 방금 고른 출발지(지역 창) — 고를 때 붙인 표시를 그대로 쓴다.
  function place(kind, point, courseMode, fresh) {
    const current = locationState[kind];
    if (!point) locationState[kind] = null;
    else if (fresh) locationState[kind] = {...point};
    else if (!(current && same(current, point))) {
      const own = {name: point.name, lat: Number(point.lat), lon: Number(point.lon)};
      locationState[kind] = courseMode === 'demo' ? own : NaverDeviceRetention.mark(own, 'local', 0);
    }
    form.elements[kind + '_name'].value = locationState[kind]?.name || '';
  }

  // 바깥을 누르면 닫는다(포커스는 누른 곳에 둔다). 칩을 누르면 그 칩이 열고 닫는다.
  document.addEventListener('pointerdown', event => {
    if (!openKey) return;
    const target = event.target;
    if (root()?.contains(target) || target.closest?.('#results-meta [data-condition]')) return;
    close(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !openKey) return;
    const target = event.target;
    if (!root()?.contains(target) && !target.closest?.('#results-meta [data-condition]')) return;
    event.preventDefault();
    close(true);
  });
  return {items, chips, open, close, apply, sync, fillConditions};
})();
// 결과 화면 조건 칩 줄 다시 그리기. 첫 묶음(app.js 제출·plan-progress.js 이어보기)은 window.syncConditionChips?.() 로 부른다.
function syncConditionChips() {
  ConditionEdit.sync();
}
