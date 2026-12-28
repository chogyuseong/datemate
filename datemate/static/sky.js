/* 하늘 단계(2026-12-28 iOS 느낌 개편 1차). 전역 DatemateSky.
   방문일과 만나는 시각으로 하늘 단계(morning 아침 · day 한낮 · golden 해가 기울 때 · dusk 노을 · night 밤)를 고른다.
   해 뜨고 지는 시각은 외부 API 없이 서울 위도·경도로 계산한 어림값이다(태양 적위와 균시차, 시안의 sun() 과 같은 식). 몇 분 어긋날 수 있어
   화면에는 숫자로 보이지 않고 단계 이름으로만 쓴다. 하늘은 시각만 나타낸다 — 날씨(비·구름)는 그리지 않는다.
   1) 순수 함수(DOM 없음, tests/test_sky.py 가 node 로 부른다): sunTimes(date) · stageAt(date, minutes) · meetLine(date, minutes) · railStops(date, from, to, step).
      date 는 'YYYY-MM-DD', minutes 는 0~1439. 잘못된 값이면 오늘·11:00 으로 본다.
   2) 화면: simple-form.js 가 보내는 'datemate:plan-draft'(date·start)를 듣고
      - html[data-sky] 를 바꾼다. 색은 CSS(home-stage.css 의 하늘 층 투명도만 바뀜, tokens.css --sky-*)가 맡는다.
      - 첫 화면 부제(#hero-when: '12월 29일 화요일, 한낮에 만나요'), 해·달 자리(.home-sky 의 --sun-x·--sun-y·--moon-y), 예시 일정 줄의 단계(data-sky),
      - 브라우저 위 막대 색(meta theme-color, tokens.css 의 그 단계 --sky-*-top).
   이 파일은 첫 묶음(bundles/index.js)에 든다. simple-form.js 보다 먼저 읽혀 첫 초안 이벤트를 놓치지 않는다. */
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
  // 단계 경계: 해 뜨기 30분 전까지 밤, 뜬 뒤 75분까지 아침, 지기 95분 전까지 한낮, 지기 15분 전까지 해가 기울 때, 진 뒤 45분까지 노을, 그 뒤 밤.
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
    if (line && line.textContent !== text) line.textContent = text;
    // 해: 뜬 때 왼쪽 → 진 때 오른쪽, 한낮에 가장 높다. 달: 해 진 뒤 떠오른다. 값은 하늘 상자 대비 비율(home-stage.css 가 cqw·cqh 로 옮긴다).
    const sky = document.querySelector('.home-sky');
    if (sky) {
      const [up, down] = sunTimes(date), f = (m - up) / (down - up), clamp = v => Math.max(0, Math.min(1, v));
      sky.style.setProperty('--sun-x', (0.08 + clamp(f) * 0.84).toFixed(3));
      sky.style.setProperty('--sun-y', (0.62 - Math.sin(clamp(f) * Math.PI) * 0.42 + (f > 1 ? 0.5 : 0)).toFixed(3));
      sky.style.setProperty('--moon-y', (0.5 - clamp((m - down - 20) / 200) * 0.3).toFixed(3));
    }
    // 예시 일정 줄: 그 줄 시각의 단계(레일 색). route-scene.js 가 같은 이벤트에서 시각을 다시 쓴 뒤에 읽는다.
    requestAnimationFrame(() => {
      for (const row of document.querySelectorAll('.hero-preview-stop')) {
        const clock = row.querySelector('.hero-preview-clock')?.textContent;
        if (clock) row.dataset.sky = stageAt(date, minutesOf(clock));
      }
    });
    const meta = document.querySelector('meta[name=theme-color]');
    const color = getComputedStyle(root).getPropertyValue(`--sky-${stage}-top`).trim();
    if (meta && color && !document.body?.classList.contains('show-date-plan')) meta.content = color;
  }
  if (typeof document !== 'undefined') {
    document.addEventListener('datemate:plan-draft', event => {
      const detail = event.detail || {};
      paint(detail.date, detail.start);
    });
  }
  return { sunTimes, stageAt, meetLine, railStops, railGradient, minutesOf, NAMES };
})();
