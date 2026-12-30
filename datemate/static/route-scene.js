/* 첫 화면 예시 그림과 스크롤 등장(2026-12-25 화면 개편 Task 2, docs/superpowers/plans/2026-12-25-living-ui.md).
   1) 예시 그림(index.html .hero-preview svg.route-scene): 고르면 코스가 그려진다는 이야기. 핀 셋이 차례로 떨어지고 → 길이 이어지고 →
      점이 길을 따라 걸으며 → 아래 목록의 그 줄이 함께 밝아진다(.hero-preview-stop.is-active). 상태는 svg·카드의 data-state
      (drawing 그리는 중 · idle 걷는 중 · paused 멈춤). 홈에서 끝없이 도는 것은 이 걷는 점 하나뿐이고, 그림이 화면 밖이거나 탭이 가려지면 멈춘다.
      simple-form.js 가 보내는 'datemate:plan-draft' 를 듣는다: 지역이 바뀌면 그 지역 이름으로 길 네 모양 중 하나를 골라 다시 그리고,
      시작 시각이 바뀌면 목록의 시각만 바꾼다. 가게 이름은 일반 명칭만(고른 지역에 없는 가게 이름을 적지 않는다), 머리에는 늘 '예시'.
   2) 스크롤 등장: 테마 구역 제목과 카드 묶음이 화면에 들어올 때 한 번 떠오른다(motion.css). 숨기는 규칙은 이 파일이
      html 에 붙이는 motion-reveal 이 있을 때만 걸린다 — 스크립트가 없거나 늦어도 내용은 보인다.
   움직임 줄이기(prefers-reduced-motion: reduce)에서는 아무것도 움직이지 않고 완성된 모습만 보인다.
   움직이는 속성은 transform·opacity·stroke-dashoffset 뿐(배치 이동 없음). 색은 motion.css 가 tokens.css 변수로 칠한다.
   끝없이 도는 걷는 점은 transform·opacity 만 바꾼다(2026-12-25 측정: offset-path/offset-distance 로 걸리던 때는 매 프레임 메인 스레드에서
   다시 그려 CPU 6배 느린 조건에서 가만히 둬도 27~43% — 길 위 자리를 getPointAtLength 로 미리 뽑아 translate 키프레임으로 바꾼 뒤 3% 안팎).
   tests/test_living_motion_ui.py 가 끝없는 애니메이션의 키프레임 속성과 점이 세 핀 위를 지나는지 본다.
   2026-12-28: 그림은 하늘 장면(.home-sky)의 지면 위 길. viewBox 높이 120, 폭은 상자 비율에 맞춘다(fitWidth). 걷는 점은 translate 키프레임. */
(() => {
  const preview = document.querySelector('.hero-preview');
  const scene = preview && document.querySelector('.home-sky .route-scene');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const EASE = 'cubic-bezier(.22,.8,.24,1)', WALK_EASE = 'cubic-bezier(.45,0,.25,1)';

  // ---------- 2) 스크롤 등장 ----------
  if (!reduce.matches && 'IntersectionObserver' in window) {
    document.documentElement.classList.add('motion-reveal');
    const reveal = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) { entry.target.classList.add('is-in'); reveal.unobserve(entry.target); }
    }, { rootMargin: '0px 0px -8% 0px' });
    for (const item of document.querySelectorAll('#curation .curation-heading, #curation .curation-grid, #curation .data-banner')) reveal.observe(item);
  }

  if (!scene) return;
  // ---------- 1) 예시 그림 ----------
  // 길 네 모양(핀 위치, 기준 폭 320 × 높이 120 — 지면은 y 40 아래. 가로 자리는 fitWidth 가 그림 폭에 맞춰 늘린다)과 그 길의 예시 장소(일반 명칭). legs 는 구간 이동 시간.
  const VARIANTS = [
    { pins: [[52, 86], [150, 66], [262, 82]], stops: [['cafe', '카페', '골목 카페', '14,000원'], ['art', '전시', '작은 전시실', '24,000원'], ['walk', '산책', '공원 산책', '무료']], legs: ['도보 8분', '도보 12분'], total: '도보 20분' },
    { pins: [[58, 63], [160, 88], [266, 62]], stops: [['meal', '식사', '동네 밥집', '32,000원'], ['cafe', '카페', '디저트 카페', '16,000원'], ['walk', '산책', '강변 산책', '무료']], legs: ['도보 10분', '도보 9분'], total: '도보 19분' },
    { pins: [[46, 79], [142, 58], [256, 91]], stops: [['make', '체험', '작은 공방', '40,000원'], ['meal', '식사', '골목 식당', '28,000원'], ['art', '전시', '동네 서점', '무료']], legs: ['도보 7분', '도보 13분'], total: '도보 20분' },
    { pins: [[70, 92], [118, 62], [258, 73]], stops: [['walk', '산책', '공원 산책', '무료'], ['cafe', '카페', '창가 카페', '13,000원'], ['meal', '식사', '저녁 식당', '46,000원']], legs: ['도보 11분', '도보 6분'], total: '도보 17분' }
  ];
  const DURATION = 9000;
  // 걷는 점의 한 바퀴: 핀마다 잠시 멈춘다. [시작 비율, 끝 비율, 밝힐 줄]
  const LIT = [[0, 0.16, 0], [0.38, 0.56, 1], [0.8, 0.96, 2]];
  const ns = 'http://www.w3.org/2000/svg';
  const route = scene.querySelector('.scene-route'), walker = scene.querySelector('.scene-walker');
  const pinsAt = [...scene.querySelectorAll('.scene-pin-at')], pins = [...scene.querySelectorAll('.scene-pin')];
  const rows = [...preview.querySelectorAll('.hero-preview-stop')], legs = [...preview.querySelectorAll('.hero-preview-leg')];
  const pill = preview.querySelector('.hero-preview-pill');
  let variant = 0, region = '', start = '11:00';
  let phase = 'idle', paused = false, visible = true, drawAnims = [], walkAnim = null, litTimer = 0, drawToken = 0;

  // cubic-bezier(x1,y1,x2,y2) 의 진행 비율(걷는 점 키프레임을 뽑을 때 WALK_EASE 를 그대로 따르려고).
  function bezier(x1, y1, x2, y2) {
    const at = (a, b, t) => ((1 - 3 * b + 3 * a) * t + (3 * b - 6 * a)) * t * t + 3 * a * t;
    return x => {
      let lo = 0, hi = 1, t = x;
      for (let i = 0; i < 24; i++) { if (at(x1, x2, t) < x) lo = t; else hi = t; t = (lo + hi) / 2; }
      return at(y1, y2, t);
    };
  }
  const walkEase = bezier(0.45, 0, 0.25, 1);
  // 그림 폭(viewBox 단위). 상자 비율이 320:120 보다 넓으면 그만큼 넓힌다. 핀의 가로 자리는 이 폭에 비례한다.
  // 넓은 화면에서 예시 카드가 그림 오른쪽 위에 있으면(폼 판이 왼쪽을 덮는다) 핀은 카드 아래 구간(lane)에만 둔다.
  let width = 320, lane = [0, 320];
  const at = ([x, y]) => [Math.round(lane[0] + x / 320 * (lane[1] - lane[0])), y];
  function fitWidth() {
    const box = scene.getBoundingClientRect();
    const next = box.width && box.height ? Math.max(320, Math.round(120 * box.width / box.height)) : 320;
    const card = preview.getBoundingClientRect(), unit = box.width ? next / box.width : 1;
    const wide = card.width > 0 && card.left > box.left + box.width * 0.4;
    const nextLane = wide ? [Math.round((card.left - box.left) * unit), Math.round((card.right - box.left) * unit)] : [0, next];
    if (Math.abs(next - width) < 2 && nextLane[0] === lane[0] && nextLane[1] === lane[1] && scene.getAttribute('viewBox') === `0 0 ${width} 120`) return false;
    width = next; lane = nextLane;
    scene.setAttribute('viewBox', `0 0 ${width} 120`);
    return true;
  }
  const curve = (a, b) => { const mid = Math.round((a[0] + b[0]) / 2); return `C${mid} ${a[1]} ${mid} ${b[1]} ${b[0]} ${b[1]}`; };
  const pathOf = p => `M${p[0][0]} ${p[0][1]}${curve(p[0], p[1])}${curve(p[1], p[2])}`;
  function lengthOf(d) {
    const probe = document.createElementNS(ns, 'path');
    probe.setAttribute('d', d);
    probe.setAttribute('fill', 'none');
    scene.append(probe);
    try { return probe.getTotalLength(); } catch { return 1; } finally { probe.remove(); }
  }
  function setState(state) { scene.dataset.state = state; preview.dataset.state = state; }
  function clock(base, plusHours) {
    const [h, m] = String(base || '11:00').split(':').map(Number);
    const total = Math.min(23 * 60 + 59, (Number.isFinite(h) ? h : 11) * 60 + (Number.isFinite(m) ? m : 0) + plusHours * 60);
    return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
  }
  function writeList() {
    const v = VARIANTS[variant];
    rows.forEach((row, i) => {
      const [kind, tag, name, price] = v.stops[i];
      row.dataset.kind = kind;
      row.querySelector('.hero-preview-clock').textContent = clock(start, i * 2);
      row.querySelector('.hero-preview-tag').textContent = tag;
      row.querySelector('strong').textContent = name;
      const cost = row.querySelector('.hero-preview-price');
      cost.textContent = price;
      cost.classList.toggle('is-free', price === '무료');
      pins[i].dataset.kind = kind;
    });
    legs.forEach((leg, i) => { leg.textContent = v.legs[i]; });
    pill.textContent = region ? `${region} · 예시 동선` : `예시 동선 · ${v.total}`;
  }
  function placeShape() {
    const v = VARIANTS[variant], pts = v.pins.map(at), d = pathOf(pts);
    pts.forEach(([x, y], i) => pinsAt[i].setAttribute('transform', `translate(${x} ${y})`));
    route.setAttribute('d', d);
    // 점은 첫 핀 자리에 둔다(스크립트 없음·움직임 줄이기의 완성 그림과 같다). 걷기는 이 자리에서의 translate 로 움직인다.
    walker.setAttribute('cx', String(pts[0][0]));
    walker.setAttribute('cy', String(pts[0][1]));
    const first = lengthOf(`M${pts[0][0]} ${pts[0][1]}${curve(pts[0], pts[1])}`);
    return first / lengthOf(d);
  }
  function stopAll() {
    drawToken++;
    for (const a of drawAnims) a.cancel();
    drawAnims = [];
    walkAnim?.cancel();
    walkAnim = null;
    clearTimeout(litTimer);
    litTimer = 0;
    rows.forEach(row => row.classList.remove('is-active'));
  }
  // 줄 밝힘: 100ms 마다 묻지 않고, 다음 경계(LIT 의 시작·끝 비율)까지 기다렸다가 한 번 바꾼다.
  const EDGES = [...new Set(LIT.flatMap(([a, b]) => [a, b]))].sort((a, b) => a - b);
  function lightLater() {
    clearTimeout(litTimer);
    litTimer = 0;
    if (!walkAnim || paused) return;
    lightRows();
    const now = (walkAnim.currentTime || 0) % DURATION;
    const next = EDGES.map(edge => edge * DURATION).find(at => at > now + 1) ?? DURATION + EDGES[0] * DURATION;
    litTimer = setTimeout(lightLater, next - now + 16);
  }
  function lightRows() {
    if (!walkAnim) return;
    const t = ((walkAnim.currentTime || 0) % DURATION) / DURATION;
    const on = LIT.find(([a, b]) => t >= a && t < b)?.[2] ?? -1;
    rows.forEach((row, i) => {
      const was = row.classList.contains('is-active');
      row.classList.toggle('is-active', i === on);
      if (i === on && !was) pins[i].animate([{ transform: 'scale(1)' }, { transform: 'scale(1.14)' }, { transform: 'scale(1)' }], { duration: 420, easing: EASE });
    });
  }
  // 걷는 점 키프레임: 핀에서 멈춤 → 다음 핀까지 WALK_EASE 로 걷기. 걷는 구간은 길 위 자리를 STEPS 개 뽑아 직선으로 잇는다(합성 단계에서만 움직인다).
  // 자리는 viewBox 단위라 그림 크기(창 크기·회전)가 바뀌어도 그대로 맞는다.
  const STEPS = 24;
  function walkFrames(firstStop) {
    const total = route.getTotalLength(), [x0, y0] = at(VARIANTS[variant].pins[0]);
    const spot = share => { const p = route.getPointAtLength(total * share); return `translate(${(p.x - x0).toFixed(2)}px, ${(p.y - y0).toFixed(2)}px)`; };
    const frames = [];
    const hold = (offset, share, opacity, easing = WALK_EASE) => frames.push({ offset, transform: spot(share), opacity, easing });
    const go = (from, to, a, b) => {
      for (let i = 1; i < STEPS; i++) frames.push({ offset: from + (to - from) * i / STEPS, transform: spot(a + (b - a) * walkEase(i / STEPS)), opacity: 1, easing: 'linear' });
    };
    hold(0, 0, 0); hold(0.04, 0, 1); hold(0.16, 0, 1, 'linear');
    go(0.16, 0.38, 0, firstStop);
    hold(0.38, firstStop, 1); hold(0.56, firstStop, 1, 'linear');
    go(0.56, 0.8, firstStop, 1);
    hold(0.8, 1, 1); hold(0.92, 1, 1); hold(0.97, 1, 0); hold(1, 1, 0);
    return frames;
  }
  function walk(firstStop) {
    walkAnim = walker.animate(walkFrames(firstStop), { duration: DURATION, iterations: Infinity });
    phase = 'idle';
    if (paused) { walkAnim.pause(); return; }
    setState('idle');
    lightLater();
  }
  // 다시 그리기: 핀이 60~120ms 간격으로 떨어지고, 길이 이어지고, 목록 줄이 핀과 같은 박자로 들어온 뒤 걷기 시작한다.
  function draw() {
    stopAll();
    fitWidth();
    const firstStop = placeShape();
    writeList();
    if (reduce.matches) { phase = 'idle'; setState('idle'); return; }
    const token = drawToken;
    phase = 'drawing';
    setState('drawing');
    const timing = (delay, duration) => ({ delay, duration, easing: EASE, fill: 'backwards' });
    pins.forEach((pin, i) => drawAnims.push(pin.animate([{ transform: 'translateY(-16px)', opacity: 0 }, { transform: 'none', opacity: 1 }], timing(i * 110, 520))));
    rows.forEach((row, i) => drawAnims.push(row.animate([{ transform: 'translateY(6px)', opacity: 0 }, { transform: 'none', opacity: 1 }], timing(60 + i * 110, 460))));
    drawAnims.push(route.animate([{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], { delay: 300, duration: 900, easing: 'cubic-bezier(.33,0,.2,1)', fill: 'backwards' }));
    drawAnims.push(walker.animate([{ opacity: 0 }, { opacity: 0 }], { duration: 1200, fill: 'backwards' }));
    if (paused) drawAnims.forEach(a => a.pause());
    Promise.all(drawAnims.map(a => a.finished)).then(() => {
      if (token !== drawToken) return;
      drawAnims = [];
      walk(firstStop);
    }, () => {});
  }
  function pause() {
    if (paused || reduce.matches) return;
    paused = true;
    drawAnims.forEach(a => a.pause());
    walkAnim?.pause();
    clearTimeout(litTimer);
    litTimer = 0;
    setState('paused');
  }
  function resume() {
    if (!paused || !visible || document.hidden) return;
    paused = false;
    drawAnims.forEach(a => a.play());
    walkAnim?.play();
    setState(phase);
    if (phase === 'idle' && walkAnim && !litTimer) lightLater();
  }
  const variantOf = name => [...name].reduce((sum, ch) => sum + ch.charCodeAt(0), 0) % VARIANTS.length;
  document.addEventListener('datemate:plan-draft', event => {
    const detail = event.detail || {};
    const nextRegion = detail.region || '';
    if (detail.start && detail.start !== start) { start = detail.start; if (nextRegion === region) writeList(); }
    if (nextRegion === region) return;
    region = nextRegion;
    variant = region ? variantOf(region) : 0;
    // 재는 그리기는 누른 칩이 그려진 뒤로(칩 반응 속도).
    if (!drawLater) drawLater = requestAnimationFrame(() => setTimeout(() => { drawLater = 0; draw(); }));
  });
  let drawLater = 0;
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(entries => {
      visible = entries[entries.length - 1].isIntersecting;
      if (visible) resume(); else pause();
    }).observe(scene);
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); else resume(); });
  reduce.addEventListener?.('change', () => { paused = false; draw(); });
  // 창 폭이 바뀌면(회전·창 크기) 그림 폭을 다시 맞추고 핀을 옮긴다. 떨어지는 효과 없이 걷기만 다시 시작한다.
  if (typeof ResizeObserver === 'function') {
    let wait = 0;
    new ResizeObserver(() => {
      clearTimeout(wait);
      wait = setTimeout(() => {
        if (!fitWidth()) return;
        // 그리는 중이면 새 자리에서 처음부터 다시 그린다. 그냥 넘기면 폭은 이미 저장돼 길이 옛 자리에 남는다.
        if (phase === 'drawing') { draw(); return; }
        stopAll();
        const firstStop = placeShape();
        writeList();
        if (reduce.matches) return;
        walk(firstStop);
      }, 150);
    }).observe(scene);
  }
  draw();
})();
