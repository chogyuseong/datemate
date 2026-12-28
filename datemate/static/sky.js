/* 하늘 단계(2026-12-28). 전역 DatemateSky. 방문일·시각으로 단계(morning·day·golden·dusk·night)를 고른다. 해 뜨고 지는 시각은 서울 기준 어림값(외부 API 없음).
   1) 순수 함수(tests/test_sky.py). 잘못된 값은 오늘·11:00.
   2) 'datemate:plan-draft' 로 html[data-sky], #hero-when, 해·달·별 자리(tests/test_sky_scene_ui.py), 예시 줄 단계, theme-color 를 바꾼다.
      색은 home-stage.css 1)·tokens.css --sky-*. 첫 묶음, simple-form.js 보다 먼저. */
const DatemateSky = (() => {
  const LAT = 37.55, LON = 127.0, MERIDIAN = 135; // 서울, 한국 표준시 기준 경도
  const RAD = Math.PI / 180;
  const NAMES = { morning: '아침에', day: '한낮에', golden: '해가 기울 때', dusk: '노을 질 때', night: '밤에' };
  const pad = n => String(n).padStart(2, '0');
  function today() { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }
  function parseDate(date) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(date || ''));
    const d = m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : null;
    return d && !Number.isNaN(d.getTime()) ? d : parseDate(today());
  }
  function minutesOf(value) {
    if (typeof value === 'number' && Number.isFinite(value)) return Math.max(0, Math.min(1439, Math.round(value)));
    const m = /^(\d{1,2}):(\d{2})$/.exec(String(value || ''));
    return m && Number(m[1]) < 24 && Number(m[2]) < 60 ? Number(m[1]) * 60 + Number(m[2]) : 660;
  }
  // [해 뜨는 시각, 해 지는 시각](자정부터 분). 대기 보정(-0.833°)을 넣은 일출·일몰 어림값.
  function sunTimes(date) {
    const d = parseDate(date);
    const n = Math.round((d - new Date(d.getFullYear(), 0, 0)) / 864e5);
    const dec = 23.44 * Math.sin(RAD * 360 / 365 * (n - 81));
    const cosH = (Math.sin(-0.833 * RAD) - Math.sin(LAT * RAD) * Math.sin(dec * RAD)) / (Math.cos(LAT * RAD) * Math.cos(dec * RAD));
    const half = Math.acos(Math.max(-1, Math.min(1, cosH))) / RAD * 4;
    const B = RAD * 360 / 364 * (n - 81);
    const eq = 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
    const noon = 720 + (MERIDIAN - LON) * 4 - eq;
    return [Math.round(noon - half), Math.round(noon + half)];
  }
  // 단계 경계(분): 일출 -30 밤, +75 아침, 일몰 -95 한낮, -15 기울 때, +45 노을, 그 뒤 밤.
  function stageAt(date, minutes) {
    const m = minutesOf(minutes), [up, down] = sunTimes(date);
    if (m < up - 30) return 'night';
    if (m < up + 75) return 'morning';
    if (m < down - 95) return 'day';
    if (m < down - 15) return 'golden';
    if (m < down + 45) return 'dusk';
    return 'night';
  }
  function meetLine(date, minutes) {
    const d = parseDate(date);
    return `${d.getMonth() + 1}월 ${d.getDate()}일 ${'일월화수목금토'[d.getDay()]}요일, ${NAMES[stageAt(date, minutes)]} 만나요`;
  }
  // 시각 막대의 단계 띠: [[비율 0~1, 단계], …] — 단계가 바뀌는 곳마다 한 점.
  function railStops(date, from = 480, to = 1320, step = 15) {
    const out = [];
    for (let m = from; m <= to; m += step) {
      const stage = stageAt(date, m);
      if (!out.length || out[out.length - 1][1] !== stage) out.push([(m - from) / (to - from), stage]);
    }
    return out;
  }
  function railGradient(date, from, to) {
    const stops = railStops(date, from, to);
    return 'linear-gradient(90deg,' + stops.map(([at, stage], i) => {
      const next = stops[i + 1]?.[0] ?? 1;
      return `var(--sky-${stage}-rail) ${(at * 100).toFixed(1)}% ${(next * 100).toFixed(1)}%`;
    }).join(',') + ')';
  }

  // ---------- 화면 ----------
  function paint(date, start) {
    const root = document.documentElement, m = minutesOf(start), stage = stageAt(date, m);
    if (root.dataset.sky !== stage) root.dataset.sky = stage;
    const line = document.getElementById('hero-when'), text = meetLine(date, m);
    // 부제 길이가 바뀌면 빈 칸·별 자리를 다시 잰다.
    const changed = !!line && line.textContent !== text;
    if (changed) line.textContent = text;
    last = { date, m };
    // 재는 일은 누른 칩이 그려진 뒤로 미루고 모은다(칩 반응 속도).
    full ||= changed;
    if (!pending) pending = requestAnimationFrame(() => setTimeout(remeasure));
  }
  let pending = 0, full = false;
  function remeasure() {
    const date = last.date, stage = document.documentElement.dataset.sky, root = document.documentElement;
    pending = 0;
    if (full) relayout(); else placeOrbs();
    full = false;
    // 예시 일정 줄의 단계(레일 색): route-scene.js 가 미뤄 그린 시각을 읽으려고 한 번 더 뒤에.
    setTimeout(() => {
      for (const row of document.querySelectorAll('.hero-preview-stop')) {
        const clock = row.querySelector('.hero-preview-clock')?.textContent;
        if (clock) row.dataset.sky = stageAt(date, minutesOf(clock));
      }
    });
    const meta = document.querySelector('meta[name=theme-color]');
    const color = getComputedStyle(root).getPropertyValue(`--sky-${stage}-top`).trim();
    if (meta && color && !document.body?.classList.contains('show-date-plan')) meta.content = color;
  }
  // 해·달 빈 칸: 휴대폰은 제목 오른쪽, 넓은 화면은 제목 글자와 예시 카드 사이(칩 위). 좁으면 작게, 너무 좁으면 숨김. 별은 글자 상자 8px 밖에만.
  let last = null, zone = null;
  const boxOf = el => {
    if (!el || !el.getClientRects().length) return null;
    if (el.matches('h1,p')) { const range = document.createRange(); range.selectNodeContents(el); return range.getBoundingClientRect(); }
    return el.getBoundingClientRect();
  };
  function obstacles() {
    const list = [];
    for (const el of document.querySelectorAll('body > header, .home-stage .romance-hero h1, #hero-when, .home-stage .hero-description, .home-stage .hero-quick button, .home-stage .hero-preview-head, .home-stage .hero-preview, #planner-section')) {
      const box = boxOf(el);
      if (box && box.width && box.height) list.push(box);
    }
    return list;
  }
  function measure() {
    const sky = document.querySelector('.home-sky');
    if (!sky || !sky.getClientRects().length) return null;
    const at = sky.getBoundingClientRect(), wide = innerWidth >= 1000;
    const head = boxOf(document.querySelector('body > header')), title = boxOf(document.querySelector('.home-stage .romance-hero h1'));
    if (!title) return null;
    const texts = ['.home-stage .romance-hero h1', '#hero-when', '.home-stage .hero-description'].map(q => boxOf(document.querySelector(q))).filter(Boolean);
    const top = Math.max(head && head.bottom < title.top ? head.bottom : 0, 0) + 10;
    let left, right, bottom;
    if (wide) {
      const card = boxOf(document.querySelector('.home-stage .hero-preview')), chips = boxOf(document.querySelector('.home-stage .hero-quick'));
      left = Math.max(...texts.map(b => b.right)) + 24;
      right = (card ? card.left : at.right) - 24;
      bottom = (chips ? chips.top : title.bottom + 160) - 14;
    } else {
      left = title.right + 14; right = Math.min(at.right, innerWidth) - 10; bottom = title.bottom - 2;
    }
    return { sky, at, left, right, top, bottom, list: obstacles(), wide };
  }
  function placeOrbs() {
    if (!last) return;
    zone = zone || measure();
    if (!zone) return;
    const { sky, at, left, right, top, bottom } = zone, w = right - left, h = bottom - top;
    const size = Math.min(72, w, h);
    sky.dataset.orb = size < 30 ? 'none' : 'shown';
    if (size < 30) { for (const name of ['--sun-l', '--moon-l']) sky.style.removeProperty(name); return; }
    const r = size / 2, [up, down] = sunTimes(last.date), clamp = v => Math.max(0, Math.min(1, v));
    const f = clamp((last.m - up) / (down - up)), g = clamp((last.m - down - 20) / 200);
    const x = t => (left - at.left + r + t * (w - size)).toFixed(1) + 'px';
    const y = t => (top - at.top + r + (1 - t) * (h - size)).toFixed(1) + 'px';
    sky.style.setProperty('--orb', size.toFixed(1) + 'px');
    sky.style.setProperty('--sun-l', x(f)); sky.style.setProperty('--sun-t', y(Math.sin(f * Math.PI)));
    sky.style.setProperty('--moon-l', x(0.35 + g * 0.5)); sky.style.setProperty('--moon-t', y(0.4 + g * 0.6));
  }
  function drawStars() {
    const box = measure(), svg = document.querySelector('.home-sky .sky-stars');
    if (!box || !svg) return;
    const { at, list } = box, city = document.querySelector('.home-sky .sky-city');
    const floor = Math.min(at.height, (city ? city.getBoundingClientRect().top : at.bottom) - at.top - 10);
    let seed = 7, dots = '';
    const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const count = Math.round(at.width * Math.max(0, floor) / 9000);
    for (let i = 0; i < count; i++) {
      const cx = rand() * at.width, cy = rand() * floor, rr = 0.7 + rand() * 1.1, X = cx + at.left, Y = cy + at.top;
      if (list.some(b => X > b.left - 8 && X < b.right + 8 && Y > b.top - 8 && Y < b.bottom + 8)) continue;
      dots += `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rr.toFixed(2)}"/>`;
    }
    svg.innerHTML = dots;
  }
  function relayout() { zone = null; placeOrbs(); drawStars(); }
  if (typeof document !== 'undefined') {
    document.addEventListener('datemate:plan-draft', event => {
      const detail = event.detail || {};
      paint(detail.date, detail.start);
    });
    // 자리가 바뀌면(창 크기·글꼴·칩) 다시 잰다. 별·해·달은 무대와 함께 움직여 스크롤에는 재지 않는다.
    let frame = 0;
    const later = () => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; relayout(); }); };
    const start = () => {
      const stage = document.querySelector('.home-stage');
      if (stage && typeof ResizeObserver === 'function') {
        const watch = new ResizeObserver(later);
        for (const el of document.querySelectorAll('.home-stage .hero-copy, .home-stage .hero-preview')) watch.observe(el);
      }
      addEventListener('resize', later);
      document.fonts?.ready?.then(later);
      later();
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true }); else start();
  }
  return { sunTimes, stageAt, meetLine, railStops, railGradient, minutesOf, NAMES };
})();
