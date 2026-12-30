/* 고른 자리로 미끄러지는 유리 표시(2026-12-29, docs/superpowers/specs/2026-12-29-glass-slide-marks-design.md).
   하나만 고르는 묶음(GROUPS)에서 고른 것(aria-pressed·aria-selected, 라디오는 change)이 바뀌면 이동하는 동안만 표시(.slide-mark)를 그려
   전 자리에서 새 자리로 미끄러지게 한다. 머리글 메뉴는 header-mode.js. 표시는 새 자리의 고른 모양을 따라 그리고 유리 빛(material.css 5)을 얹는다.
   층: 표시(z 1) 위로 새 자리 글자(z 2), 바탕이 빈 칸의 글자도 위로. 바탕이 칠해진 칩은 전 자리 글자도 올리고 두 자리 아래(z 0)에 고르지 않은 모양(.slide-bed).
   글자색은 표시가 칸을 반쯤 덮을(벗어날) 때 바꾼다. 코스 카드(RINGS)는 고리만. 이동 중 또 누르면 떠 있는 자리에서 이어 간다.
   묶음을 다시 그리는 곳은 resume(plan-results.js)·move(maps.js)로 지난 시간만큼 이어 간다. 테스트 tests/test_slide_marks_ui.py. */
const SlideMark = (() => {
  // 여러 개 고르는 묶음(선호 활동 등)은 넣지 않는다.
  const GROUPS = [
    '#conditions .transport-group .quick-chips', '#conditions .budget-group .quick-chips', '#conditions .detail-setting .quick-chips',
    '#conditions .area-group .quick-chips', '.weather-chips', '#curation .curation-tabs', // 첫 화면
    '#results .plan-option-tabs', '.plan-map-card .map-option-tabs', '.delay-sim-pills', '.leisure-filter', '.condition-area-spots', // 결과·창
    '.feedback-chip-row', '.shared-vote' // 의견·공유 화면
  ];
  const RINGS = '#results .plan-option-tabs';
  const SELECTOR = GROUPS.join(',');
  const DURATION = 420;
  const still = matchMedia('(prefers-reduced-motion: reduce), (forced-colors: active)');
  const running = new Map(); // group → 지금 도는 이동
  const recent = new Map(); // key → {from, start, ink}
  let easing = '', slideTime = 0;

  // 바뀌지 않는 값은 쉬는 때 한 번 읽는다(누르는 순간 문서 전체 스타일 계산을 앞당기지 않게).
  function duration() { return slideTime || (slideTime = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--slide-time')) || DURATION); }
  (window.requestIdleCallback || setTimeout)(() => { duration(); spring(); });
  function spring() {
    if (easing) return easing;
    const value = getComputedStyle(document.documentElement).getPropertyValue('--spring').trim();
    let ok = false;
    try { ok = !!value && CSS.supports('transition-timing-function', value); } catch { ok = false; }
    return (easing = ok ? value : 'cubic-bezier(.22,.8,.24,1)');
  }
  // group 기준 자리. 크기는 레이아웃 크기(누름의 scale 은 뺀다).
  function box(group, element) {
    const g = group.getBoundingClientRect(), r = element.getBoundingClientRect();
    const width = element.offsetWidth || r.width, height = element.offsetHeight || r.height;
    return { x: r.left + r.width / 2 - g.left - width / 2, y: r.top + r.height / 2 - g.top - height / 2, width, height };
  }
  function shown(element) { return !!element && element.isConnected && element.getClientRects().length > 0; }
  function keyOf(group) { return GROUPS.find(selector => group.matches(selector)) || ''; }
  function dark(color) {
    const m = color.match(/[\d.]+/g);
    if (!m || (m[3] !== undefined && +m[3] < 0.5)) return false;
    return 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2] < 128;
  }
  const clear = color => /^transparent$|^rgba\(.*,\s*0\)$/.test(color);
  // 잠깐 바꾼 인라인 모양: 끝날 때 그대로 되돌린다.
  function hold(list, element, name, value, priority = '') {
    list.push([element, name, element.style.getPropertyValue(name), element.style.getPropertyPriority(name)]);
    element.style.setProperty(name, value, priority);
  }
  function finish(group) {
    const run = running.get(group);
    if (!run) return;
    running.delete(group);
    run.animation.cancel();
    for (const ink of run.inks) ink.cancel();
    run.mark.remove();
    for (const bed of run.beds) bed.remove();
    // 칩 자신의 전환이 다시 돌지 않게, 모양을 되돌려 한 번 계산한 뒤 전환을 되돌린다.
    const later = run.held.filter(([, name]) => name === 'transition');
    for (const [element, name, value, priority] of run.held) {
      if (name === 'transition') continue;
      if (value) element.style.setProperty(name, value, priority); else element.style.removeProperty(name);
    }
    if (later.length) void getComputedStyle(run.target).backgroundColor;
    for (const [element, name, value, priority] of later) { if (value) element.style.setProperty(name, value, priority); else element.style.removeProperty(name); }
    run.target.classList.remove('is-slide-target');
  }
  // 지금 떠 있는 표시의 자리.
  function current(group) {
    const run = running.get(group);
    if (!run || !run.mark.isConnected) return null;
    const g = group.getBoundingClientRect(), r = run.mark.getBoundingClientRect();
    return { x: r.left - g.left, y: r.top - g.top, width: r.width, height: r.height };
  }
  // 묶음을 잰다. 누르기 직전(pointerdown·keydown)에 재어 두면 누른 뒤에는 쓰기만 해 INP 를 늘리지 않는다. 없으면 그때 잰다.
  const ITEMS = '[aria-pressed],[aria-selected],label';
  const on = element => value(element) === 'true' || !!element.querySelector?.(':scope > input:checked');
  function measure(group, settle = false) {
    if (!shown(group)) return null;
    const items = [...group.querySelectorAll(ITEMS)].filter(item => { const owner = item.closest(SELECTOR); return !owner || owner === group; });
    // 고르지 않은 모양은 hover 가 아닌 칸에서 읽는다.
    const pressedItem = items.find(on), offs = items.filter(item => !on(item));
    const plain = offs.find(item => !item.matches(':hover,:active,:focus-visible')) || offs[0];
    if (!pressedItem) return null;
    // 누른 뒤에 잴 때: 막 시작된 칩의 색 전환(의견 칩)은 끝낸 값을 읽는다.
    if (settle) for (const item of items) for (const a of item.getAnimations()) if (/color|shadow|background|border/.test(a.transitionProperty || '')) a.finish();
    const g = getComputedStyle(group);
    const styles = new Map(items.map(item => [item, getComputedStyle(item)]));
    const shape = s => ({ background: s.backgroundColor, image: s.backgroundImage, color: s.color, shadow: s.boxShadow,
      border: [s.borderTopStyle, s.borderTopWidth, s.borderTopColor], radius: s.borderTopLeftRadius });
    const clearGroup = !!plain && clear(styles.get(plain).backgroundColor);
    return {
      at: performance.now(), time: duration(), position: g.position, ring: group.matches(RINGS),
      look: shape(styles.get(pressedItem)),
      bed: plain && !clearGroup ? shape(styles.get(plain)) : null,
      ink: plain ? styles.get(plain).color : '',
      boxes: new Map(items.map(item => [item, box(group, item)])),
      positions: new Map(items.map(item => [item, styles.get(item).position])),
      lift: items.filter(item => clearGroup && (item === pressedItem || clear(styles.get(item).backgroundColor))),
      base: { x: group.clientLeft - group.scrollLeft, y: group.clientTop - group.scrollTop }
    };
  }
  const ready = new WeakMap();
  for (const type of ['pointerdown', 'keydown']) {
    document.addEventListener(type, event => {
      const group = event.target?.closest?.(SELECTOR);
      if (group && !still.matches && !running.has(group)) ready.set(group, measure(group));
    }, { capture: true, passive: true });
  }
  function move(group, fromBox, target, { key = '', elapsed = 0, ink = '', fromElement = null } = {}) {
    if (!group) return null;
    let snap = ready.get(group);
    ready.delete(group);
    if (snap && (performance.now() - snap.at > 2000 || !snap.boxes.has(target) || (fromElement && !snap.boxes.has(fromElement)) || elapsed)) snap = null;
    const time = snap ? snap.time : duration();
    if (still.matches || !(fromBox || fromElement) || elapsed >= time) { finish(group); return null; }
    const floating = current(group);
    finish(group);
    if (!snap) {
      if (!shown(target)) return null;
      snap = measure(group, true);
      if (!snap) return null;
    }
    const ring = snap.ring, pressed = snap.look;
    if (!ink) ink = snap.ink;
    const lift = snap.lift.filter(item => item !== target);
    const from = floating || fromBox || snap.boxes.get(fromElement);
    const to = snap.boxes.get(target);
    if (!from || !to || !from.width || !to.width || !to.height) return null;
    // 표시의 기준은 묶음 자신(잠깐 position:relative): 가로로 넘기는 줄과 함께 넘어간다.
    const base = snap.base, held = [];
    if (snap.position === 'static') hold(held, group, 'position', 'relative');
    const draw = (name, b, look, fill) => {
      const element = document.createElement('span');
      element.className = name;
      element.setAttribute('aria-hidden', 'true');
      const es = element.style;
      es.width = b.width + 'px'; es.height = b.height + 'px'; es.borderRadius = look.radius;
      [es.borderStyle, es.borderWidth, es.borderColor] = look.border;
      if (fill) { es.backgroundColor = look.background; es.backgroundImage = look.image; es.boxShadow = look.shadow; }
      return element;
    };
    const mark = draw('slide-mark' + (ring ? ' is-ring' : dark(pressed.background) ? ' is-dark' : ''), to, pressed, !ring);
    const leaving = !ring && snap.bed && fromElement?.isConnected && fromElement !== target && snap.boxes.has(fromElement) ? fromElement : null;
    const beds = ring || !snap.bed ? [] : [target, leaving].filter(Boolean).map(item => {
      const b = snap.boxes.get(item), bed = draw('slide-bed', b, snap.bed, true);
      bed.style.transform = `translate(${b.x - base.x}px, ${b.y - base.y}px)`;
      return bed;
    });
    group.append(...beds, mark);
    if (ring) {
      hold(held, target, '--tab-ring', 'transparent');
    } else {
      // !important 로 칠한 단추(.primary)도 있어 이동 중에만 인라인 important 로 비운다.
      for (const item of [target, leaving].filter(Boolean)) {
        hold(held, item, 'transition', 'none');
        for (const [name, value] of [['background-color', 'transparent'], ['background-image', 'none'], ['border-color', 'transparent'], ['box-shadow', 'none']]) hold(held, item, name, value, 'important');
      }
      for (const item of new Set([target, leaving, ...lift].filter(Boolean))) {
        if (snap.positions.get(item) === 'static') hold(held, item, 'position', 'relative');
        hold(held, item, 'z-index', '2');
      }
    }
    target.classList.add('is-slide-target');
    const frame = (b, stretch = [1, 1]) => {
      const sx = (b.width / to.width) * stretch[0], sy = (b.height / to.height) * stretch[1];
      return `translate(${b.x + b.width / 2 - to.width / 2 - base.x}px, ${b.y + b.height / 2 - to.height / 2 - base.y}px) scale(${sx}, ${sy})`;
    };
    // 35% 지점에서 1.12 × .95 로 늘어났다 80% 에 도착.
    const mid = 0.35, at = (a, b) => a + (b - a) * mid;
    const between = { x: at(from.x, to.x), y: at(from.y, to.y), width: at(from.width, to.width), height: at(from.height, to.height) };
    const timing = { duration: time, easing: spring(), delay: -elapsed, fill: 'both' };
    const animation = mark.animate([
      { transform: frame(from), offset: 0 }, { transform: frame(between, [1.12, 0.95]), offset: mid },
      { transform: frame(to), offset: 0.8 }, { transform: frame(to), offset: 1 }
    ], timing);
    // 이동 거리 중 q 만큼 온 표시가 칸 b 를 덮는 넓이 비율(늘어남은 뺀다).
    const cover = (q, b) => {
      const x = from.x + (to.x - from.x) * q, y = from.y + (to.y - from.y) * q, w = from.width + (to.width - from.width) * q, h = from.height + (to.height - from.height) * q;
      return Math.max(0, Math.min(x + w, b.x + b.width) - Math.max(x, b.x)) * Math.max(0, Math.min(y + h, b.y + b.height) - Math.max(y, b.y)) / (b.width * b.height);
    };
    const half = (b, entering) => { for (let q = 0; q <= 1; q += 0.02) if (entering ? cover(q, b) >= 0.5 : cover(q, b) <= 0.5) return q; return entering ? 1 : 0; };
    // 이동 거리 q 의 진행률(마디 35%·80%).
    const progress = q => Math.min(0.75, Math.max(0.06, q <= mid ? q : mid + (q - mid) * (0.8 - mid) / (1 - mid)));
    const swap = (element, before, after, q) => element.animate([{ color: before, offset: 0 }, { color: before, offset: progress(q) - 0.02 },
      { color: after, offset: progress(q) + 0.02 }, { color: after, offset: 1 }], timing);
    const inks = [];
    if (!ring && ink && ink !== pressed.color) {
      inks.push(swap(target, ink, pressed.color, half(to, true)));
      const left = snap.boxes.get(fromElement) || from;
      if (fromElement?.isConnected && fromElement !== target) inks.push(swap(fromElement, pressed.color, ink, half(left, false)));
    }
    const run = { mark, beds, target, animation, inks, held };
    running.set(group, run);
    if (key) recent.set(key, { from, start: performance.now() - elapsed, ink });
    animation.finished.then(() => { if (running.get(group) === run) finish(group); }, () => {});
    return run;
  }
  // 다시 그린 묶음(같은 key)에서 지난 시간만큼 이어 간다.
  function resume(key, group, target) {
    const last = recent.get(key);
    if (!last || !group) return null;
    const elapsed = performance.now() - last.start;
    for (const [other] of [...running]) if (!other.isConnected || other === group) finish(other);
    if (elapsed >= duration()) { recent.delete(key); return null; }
    return move(group, last.from, target, { key, elapsed, ink: last.ink });
  }

  const value = element => element.getAttribute('aria-pressed') ?? element.getAttribute('aria-selected');
  new MutationObserver(records => {
    const changes = new Map();
    for (const record of records) {
      const element = record.target, now = element.getAttribute(record.attributeName);
      if (now === record.oldValue) continue;
      const group = element.closest?.(SELECTOR);
      if (!group) continue;
      const change = changes.get(group) || {};
      if (now === 'true') change.to = element;
      else if (record.oldValue === 'true') change.from = element;
      changes.set(group, change);
    }
    for (const [group, { from, to }] of changes) {
      if (!from || !to || from === to || value(from) === 'true' || value(to) !== 'true') continue;
      move(group, null, to, { key: keyOf(group), fromElement: from });
    }
  }).observe(document.documentElement, { subtree: true, attributes: true, attributeOldValue: true, attributeFilter: ['aria-pressed', 'aria-selected'] });
  // 라디오(의견 화면)는 change 로 본다. 고른 모양은 label 이 그린다.
  const lastRadio = new WeakMap();
  const radioLabel = input => input?.closest('label');
  const remember = root => { for (const group of root.querySelectorAll(SELECTOR)) { const checked = group.querySelector('input[type=radio]:checked'); if (checked) lastRadio.set(group, radioLabel(checked)); else lastRadio.delete(group); } };
  remember(document);
  // form.reset() 은 change 없이 되돌아가므로 다시 적는다.
  document.addEventListener('reset', event => { const form = event.target; if (form instanceof HTMLFormElement) setTimeout(() => remember(form)); });
  document.addEventListener('change', event => {
    const input = event.target;
    if (!(input instanceof HTMLInputElement) || input.type !== 'radio' || !input.checked) return;
    const group = input.closest(SELECTOR), to = radioLabel(input);
    if (!group || !to) return;
    const from = lastRadio.get(group);
    lastRadio.set(group, to);
    if (from && from !== to) move(group, null, to, { key: keyOf(group), fromElement: from });
  });
  return { GROUPS, move, box, resume };
})();
