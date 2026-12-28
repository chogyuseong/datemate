// 홈 테마 카드·조건 화면의 지역 칩·현재 위치가 함께 쓰는 지역 채우기. 분위기·분류 설정은 건드리지 않는다.
// 출발지 이름이 시·도 이름으로 시작해야 서버의 지역 일치 검증을 통과한다.
function applyArea(region,origin){
  if(form.elements.mode.value!=='real'){form.elements.mode.value='real';form.elements.mode.dispatchEvent(new Event('change',{bubbles:true}));}
  // 지역 change 이벤트를 보내지 않는다. 보내면 방금 넣은 출발지가 지워진다.
  form.elements.region.value=region;
  locationState.origin={name:origin.name,lat:Number(origin.lat),lon:Number(origin.lon)};form.elements.origin_name.value=origin.name;
  // 네이버 검색에서 온 출발지는 받은 시각·검색 종류를 그대로 들고 간다(form-state.js NaverDeviceRetention, 기기 보관 24시간).
  if(NaverDeviceRetention.isNaver(origin))Object.assign(locationState.origin,{naver_at:Number(origin.naver_at),naver_query:String(origin.naver_query||'local')});
}
// 이름 있는 출발지(2026-12-25 '주말 떠나기 좋은 동네' 카드를 없애며 index.html data-preset 에서 옮겼다). 조건 화면 지역 칩(simple-form.js
// HOTSPOTS 의 preset)과 바로 시작 칩 '강릉 커피거리 드라이브'(HERO_QUICK_STARTS)가 쓴다. 이름을 바꾸면 그 두 곳의 preset 도 고친다.
const AREA_PRESETS={
  '서울 성수':{state:'서울',origin:'서울 성수역 지역 중심',lat:37.5446,lon:127.0559},
  '부산 해운대':{state:'부산',origin:'부산 해운대역 지역 중심',lat:35.1631,lon:129.1636},
  '강릉 안목해변':{state:'강원',origin:'강원 강릉 안목해변 지역 중심',lat:37.7716,lon:128.9477},
  '경주 황리단길':{state:'경북',origin:'경북 경주 황리단길 지역 중심',lat:35.8375,lon:129.2097},
  '제주 애월':{state:'제주',origin:'제주 애월 한담해변 지역 중심',lat:33.4621,lon:126.3104}
};
function applyPresetArea(name){
  const spot=AREA_PRESETS[name];
  applyArea(spot.state,{name:spot.origin,lat:spot.lat,lon:spot.lon});
}

/* '테마로 고르는 하루'(2026-12-25 사용자 요청 '계절·지역·유행 타는 주제 말고 365일 유행을 타지 않는 항목으로').
   탭 둘, 여섯 장씩. 날짜와 상관없이 언제나 같은 항목·순서다(달·계절·날씨·유행 낱말을 쓰지 않는다).
   · 하고 싶은 것(#curation-do, DO_THEMES)  · 만나는 상황(#curation-meet, MEET_THEMES)
   테마는 지역을 정하지 않고 조건만 채운다 — 지역은 조건 화면에서 고른다.
   테마 값(values)의 열쇠는 조건 폼 입력 이름 그대로다(app/models.py Conditions). themes 는 서버가 강하게 거르는 큰 분류 7개
   (app/models.py THEMES) 중에서만 고른다. 1인 예산(budget_per_person)은 simple-form.js BUDGET_TIERS 의 값만 쓴다.
   잔여 조건 막기: 처음 테마를 고를 때 THEME_FIELDS 의 값을 저장(baseline)해 두고, 다른 테마로 바꾸거나 [테마 해제]를 누르면
   저장한 값으로 되돌린 뒤 새 테마를 덮는다. 새 테마가 새 입력 이름을 쓰면 THEME_FIELDS 에도 더한다(안 더하면 다음 테마에 남는다). */
const THEME_FIELDS=['budget','budget_unlimited','setting','max_walk','max_leg','start','end','count','stay_minutes','reservation','theme_mode','meeting_type','priority','include_meal','transport'];
/* 카드 모양(2026-12-28 iOS 느낌 개편): 분류별 옅은 바탕 카드. badge = 왼쪽 위 알약, icon = 오른쪽 아래로 크게 잘린 선 그림(THEME_ICONS),
   tone = 분류 색 이름(cafe·food·exhibition·walk·activity·festival·night, redesign.css 5) [data-tone] — 예전 그라데이션 이름은 2026-12-28 에 바꿨다). 배지·제목·문구·태그는 같은 말을 되풀이하지 않는다.
   태그(#…)는 홍보 문구가 아니라 values 가 실제로 채우는 조건과 맞아야 한다 — 태그를 바꾸면 values 도 같이 본다
   (예: '#도보 10분 이하' ↔ max_walk:10, '#1인 3만 원까지' ↔ budget_per_person:30000, '#예약 필요한 곳 포함' ↔ reservation:true).
   서버가 보장하지 못하는 것(실제 예약 가능 여부, 특정 가게)은 적지 않는다.
   주제가 하나인 테마(전시·산책·기념일·평일 저녁)는 그 분류만 넣고 식사는 include_meal 로 더한다 — themes 는 '이 가운데 아무거나'라서
   카페·미식을 함께 넣으면 카페·음식점만 있는 코스가 나온다(2026-12-25 운영 자료 성수: 산책 테마 3안 모두 카페·음식점 3곳).
   key 가운데 indoor·after-work·first-date 는 바로 시작 칩(HERO_QUICK_STARTS)이 쓴다. */
const DO_THEMES=[
  {key:'meal-cafe',badge:'먹고 마시기',icon:'cup',tone:'cafe',title:'맛있는 한 끼와 카페',copy:'든든하게 먹고 디저트까지 천천히',tags:['#식사 포함','#음식 우선'],
    values:{include_meal:true,priority:'food',themes:['카페·미식']}},
  {key:'culture',badge:'보고 이야기하기',icon:'ticket',tone:'exhibition',title:'전시·공연 보기',copy:'함께 본 것을 두고 나누는 대화',tags:['#문화·예술','#식사 포함'],
    values:{include_meal:true,themes:['문화·예술']}},
  {key:'craft',badge:'공방',icon:'brush',tone:'activity',title:'함께 만들기',copy:'둘이 하나씩 손으로 만들어 가져가는 시간',tags:['#체험·제작','#예약 필요한 곳 포함'],
    values:{theme_mode:'mix',priority:'activity',include_meal:true,reservation:true,themes:['체험·제작','카페·미식']}},
  {key:'play',badge:'보드게임·볼링',icon:'dice',tone:'festival',title:'함께 놀기',copy:'웃고 떠들며 겨루는 놀이',tags:['#오락·놀이','#레저·활동'],
    values:{theme_mode:'mix',priority:'activity',include_meal:true,themes:['오락·놀이','레저·활동','카페·미식']}},
  {key:'walk',badge:'걷기',icon:'leaf',tone:'walk',title:'천천히 산책하기',copy:'공원과 거리를 걸으며 이야기하는 코스',tags:['#산책·풍경','#식사 포함'],
    values:{include_meal:true,themes:['산책·풍경']}},
  {key:'rest',badge:'쉬기',icon:'clock',tone:'night',title:'푹 쉬기',copy:'한곳에 오래 머무르며 느긋하게',tags:['#장소당 120분','#카페·휴식'],
    values:{stay_minutes:120,count:2,themes:['휴식·힐링','카페·미식']}}
];
const MEET_THEMES=[
  {key:'first-date',badge:'첫 만남',icon:'heart',tone:'food',title:'처음 만나는 날',copy:'어색하지 않게 대화하기 편한 곳으로',tags:['#14:00~17:00','#도보 15분 이하'],
    values:{start:'14:00',end:'17:00',count:2,max_walk:15,meeting_type:'first',priority:'talk',themes:['문화·예술','카페·미식']}},
  {key:'anniversary',badge:'특별한 날',icon:'star',tone:'festival',title:'기념일',copy:'식사와 전시로 근사하게 채우는 하루',tags:['#1인 10만 원까지','#예약 필요한 곳 포함'],
    values:{reservation:true,count:3,meeting_type:'anniversary',budget_per_person:100000,include_meal:true,themes:['문화·예술']}},
  {key:'after-work',badge:'퇴근 후',icon:'moon',tone:'night',title:'평일 저녁 3시간',copy:'저녁을 먹고 가볍게 걷는 짧은 코스',tags:['#18:30~21:30','#2곳'],
    values:{start:'18:30',end:'21:30',count:2,include_meal:true,themes:['산책·풍경']}},
  {key:'indoor',badge:'바깥 걱정 없이',icon:'home',tone:'exhibition',title:'실내에서만',copy:'전시·공방·카페를 안에서만 이어요',tags:['#실내만','#도보 15분 이하'],
    values:{setting:'indoor',max_walk:15,max_leg:15,themes:['문화·예술','체험·제작','카페·미식']}},
  {key:'short-walk',badge:'편한 동선',icon:'steps',tone:'walk',title:'적게 걷기',copy:'구두를 신어도 괜찮은 짧은 이동',tags:['#도보 10분 이하','#구간 이동 10분까지'],
    values:{max_walk:10,max_leg:10}},
  {key:'light-budget',badge:'알뜰하게',icon:'wallet',tone:'cafe',title:'예산 가볍게',copy:'부담 없이 즐기는 실속 코스',tags:['#1인 3만 원까지'],
    values:{budget_per_person:30000}}
];
const ALL_THEMES=[...DO_THEMES,...MEET_THEMES];
// 카드 오른쪽 위 그림(24×24, 선 2px). 직접 그린 단순한 모양이라 외부 아이콘 묶음·라이선스가 없다. 새 열쇠를 쓰면 여기에 더한다.
const THEME_ICONS={
  cup:'<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5z"/><path d="M16 10h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M9 3.5v2M12.5 3.5v2"/>',
  ticket:'<path d="M4 8a2 2 0 0 0 2-2h12a2 2 0 0 0 2 2v8a2 2 0 0 0-2 2H6a2 2 0 0 0-2-2z"/><path d="M10 7v2M10 11v2M10 15v2"/>',
  brush:'<path d="M14.5 4.5l5 5-8 8a3 3 0 0 1-4.2 0l-.8-.8a3 3 0 0 1 0-4.2z"/><path d="M4 20l3-3"/>',
  dice:'<rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="9" cy="9" r="1"/><circle cx="15" cy="15" r="1"/><circle cx="15" cy="9" r="1"/><circle cx="9" cy="15" r="1"/>',
  leaf:'<path d="M5 19c0-8 5-14 15-14 0 10-6 15-14 15"/><path d="M5 19l8-8"/>',
  clock:'<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>',
  heart:'<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
  star:'<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
  moon:'<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
  home:'<path d="M4 11l8-6.5 8 6.5"/><path d="M6 10v9h12v-9"/>',
  steps:'<path d="M8 15c-1.6 0-2.5-1.6-2.5-4S6.4 6 8 6s2.5 1.6 2.5 5-.9 4-2.5 4z"/><path d="M16 18c-1.6 0-2.5-1.3-2.5-3.5S14.4 10 16 10s2.5 2 2.5 4.5-.9 3.5-2.5 3.5z"/>',
  wallet:'<rect x="3.5" y="6.5" width="17" height="12" rx="2.5"/><path d="M15 12.5h5.5"/>'
};
function themeIcon(name){
  const box=node('span',undefined,'curation-icon');box.setAttribute('aria-hidden','true');
  box.innerHTML=`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${THEME_ICONS[name]}</svg>`;
  return box;
}
// 히어로 '바로 시작' 칩(2026-11-24 리디자인 1단계, 가이드 2.2). 테마(situation = ALL_THEMES 의 key) + 동네를 한 번에 채운다.
// preset 칩은 이름 있는 출발지(AREA_PRESETS)에 그 칩의 분위기(mood → 데이트 분류)·이동 수단(transport)을 함께 넣는다(2026-11-24 동네 카드 값 그대로).
// area 출발지 이름은 시·도 이름으로 시작해야 서버의 지역 일치 검증을 통과한다. 한남·서촌은 AREA_PRESETS 에 없어 기준 역 좌표를 여기 둔다
// (한남 = 6호선 한강진역, 서촌 = 3호선 경복궁역). 칩을 바꾸면 tests/test_redesign_shell_ui.py 의 기대값도 함께 고친다.
const HERO_QUICK_STARTS=[
  {label:'비 오는 날 성수 실내',icon:'rain',situation:'indoor',area:{region:'서울',name:'서울 성수역 지역 중심',lat:37.5446,lon:127.0559,label:'서울 성수'}},
  {label:'퇴근 후 한남 3시간',icon:'moon',situation:'after-work',area:{region:'서울',name:'서울 한남 한강진역 지역 중심',lat:37.5396,lon:127.0017,label:'서울 한남'}},
  {label:'강릉 커피거리 드라이브',icon:'waves',preset:'강릉 안목해변',mood:'사교적인',transport:'car'},
  {label:'어색함 없는 서촌 소개팅',icon:'heart',situation:'first-date',area:{region:'서울',name:'서울 서촌 경복궁역 지역 중심',lat:37.5757,lon:126.9735,label:'서울 서촌'}}
];
// 바로 시작 칩 앞 작은 그림(2026-11-26 시안: 칩마다 선 아이콘). Lucide 아이콘(ISC 라이선스)의 경로를 그대로 옮겼다 — 글자를 대신하지 않는 장식이라 aria-hidden.
// 새 칩을 더하면 icon 에 아래 이름 중 하나를 적는다(없으면 그림 없이 글자만).
const HERO_CHIP_ICONS={
  rain:['M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242','M16 14v6','M8 14v6','M12 16v6'],
  moon:['M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z'],
  waves:['M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1','M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1','M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1'],
  heart:['M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z'],
  pin:['M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0','M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0']
};
function heroChipIcon(name){
  const paths=HERO_CHIP_ICONS[name];if(!paths)return null;
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  for(const [k,v] of Object.entries({viewBox:'0 0 24 24',width:'16',height:'16',fill:'none',stroke:'currentColor','stroke-width':'2','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true',class:'hero-chip-icon'}))svg.setAttribute(k,v);
  for(const d of paths){const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d',d);svg.append(path);}
  return svg;
}

// 배너에 보여 줄 '실제로 채운 조건' 문장(카드의 # 태그는 홍보 문구라 따로 둔다).
function themeConditionText(values){
  const out=[];
  if(values.setting==='indoor')out.push('실내만');
  if(values.max_walk)out.push(`전체 도보 ${values.max_walk}분 이하`);
  if(values.max_leg)out.push(`구간 이동 ${values.max_leg}분까지`);
  if(values.start)out.push(`${values.start}~${values.end}`);
  if(values.count)out.push(`${values.count}곳`);
  if(values.stay_minutes)out.push(`장소당 ${values.stay_minutes}분`);
  if(values.reservation)out.push('예약 필요한 곳 포함');
  if(values.meeting_type==='first')out.push('첫 만남');
  if(values.meeting_type==='anniversary')out.push('기념일');
  if(values.include_meal)out.push('식사 포함');
  if(values.transport)out.push({walk:'도보',transit:'대중교통',car:'자가용',bicycle:'자전거'}[values.transport]);
  if(values.budget_per_person)out.push(`1인 예산 ${values.budget_per_person/10000}만 원까지`);
  if(values.themes?.length)out.push('분류 '+values.themes.join(', '));
  return out;
}

const ThemePresets=(()=>{
  let baseline=null,active=null;
  const fields=()=>THEME_FIELDS.map(name=>form.elements[name]).filter(Boolean);
  function setField(name,value){
    const input=form.elements[name];if(!input)return;
    if(input.type==='checkbox')input.checked=Boolean(value);else input.value=value==null?'':String(value);
    // 요약 줄·상세 조건 배지·칩 눌림이 따라오도록 사용자가 고친 것과 같은 이벤트를 보낸다(simple-form.js refresh·detailSummary).
    for(const type of ['input','change'])input.dispatchEvent(new Event(type,{bubbles:true}));
  }
  function setThemes(list){document.querySelectorAll('[name=themes]').forEach(input=>input.checked=list.includes(input.value));}
  function capture(){
    const values={};
    for(const input of fields())values[input.name]=input.type==='checkbox'?input.checked:input.value;
    return {values,themes:[...document.querySelectorAll('[name=themes]:checked')].map(i=>i.value),
      category:form.elements.date_category.value,subcategory:form.querySelector('[name=date_subcategory]:checked')?.value||'',
      region:form.elements.region.value,origin:locationState.origin};
  }
  function restore(saved){
    for(const [name,value] of Object.entries(saved.values))setField(name,value);
    // setDateClassification 은 분류 체크를 지우므로 먼저 부르고 체크를 되살린다.
    setDateClassification(saved.category||'콘셉트별',saved.subcategory);
    setThemes(saved.themes);
  }
  function begin(){if(baseline)restore(baseline);else baseline=capture();}
  function applyValues(values){
    if(values.themes)setThemes(values.themes);
    for(const [name,value] of Object.entries(values))if(THEME_FIELDS.includes(name))setField(name,value);
    // 1인 예산(기념일·예산 가볍게): 예산 칸은 일행 합계라 지금 인원을 곱해 넣는다. budget 은 THEME_FIELDS 에 있어 테마를 바꾸면 되돌아간다.
    if(values.budget_per_person){setField('budget_unlimited',false);setField('budget',values.budget_per_person*Math.max(1,Number(form.elements.people?.value)||2));}
  }
  return {
    // area: 히어로 칩처럼 동네까지 함께 정할 때(없으면 지금 고른 지역을 그대로 둔다).
    situation(theme,area){
      begin();applyValues(theme.values);
      if(area)applyArea(area.region,{name:area.name,lat:area.lat,lon:area.lon});
      active={kind:'situation',theme,area:area||null};return active;
    },
    // start: 바로 시작 칩 가운데 preset 이 있는 것(이름 있는 출발지 + 분위기 + 이동 수단).
    area(start){
      begin();
      applyPresetArea(start.preset);
      setDateClassification(['사교적인','활동적인'].includes(start.mood)?'타입별':'콘셉트별',start.mood);
      if(start.transport)setField('transport',start.transport);
      active={kind:'area',start};return active;
    },
    // [테마 해제]: 테마를 고르기 전 값으로 되돌린다. 동네 칩이 넣은 지역·출발지도 고르기 전으로(없었으면 비운다).
    clear(){
      if(!baseline)return;
      const saved=baseline;restore(saved);
      if(active?.kind==='area'||active?.area){
        locationState.origin=saved.origin;form.elements.region.value=saved.region;form.elements.origin_name.value=saved.origin?.name||'';
      }
      baseline=null;active=null;
    },
    // 동네 칩(preset)을 고른 뒤 다른 지역을 고르면 그 테마는 끝난 것으로 본다(값은 그대로 두고 되돌릴 기준만 버린다).
    forget(){baseline=null;active=null;},
    get active(){return active;}
  };
})();

(()=>{
  // 카드 안 순서: 배지 → 제목 → 문구 → 태그 → 그림(오른쪽 위에 겹쳐 놓는다 — 화면 읽기 순서는 글이 먼저).
  function themeCard(theme){
    const card=node('button',undefined,'curation-card');card.type='button';card.dataset.themeKey=theme.key;card.dataset.tone=theme.tone;
    const tags=node('span',undefined,'curation-tags');for(const tag of theme.tags)tags.append(node('span',tag));
    card.append(node('span',theme.badge,'curation-badge'),node('span',theme.title,'curation-mood'),node('span',theme.copy,'curation-copy'),tags,themeIcon(theme.icon));
    card.addEventListener('click',()=>pickSituation(theme));
    return card;
  }
  document.getElementById('curation-do')?.append(...DO_THEMES.map(themeCard));
  document.getElementById('curation-meet')?.append(...MEET_THEMES.map(themeCard));

  // 탭: 화살표·Home·End 로 옮겨 다닌다(WAI-ARIA 탭 패턴).
  const tabs=[...document.querySelectorAll('#curation [role=tab]')];
  function selectTab(tab,focus){
    for(const item of tabs){
      const on=item===tab;item.setAttribute('aria-selected',String(on));item.tabIndex=on?0:-1;
      document.getElementById(item.getAttribute('aria-controls')).hidden=!on;
    }
    if(focus)tab.focus();
  }
  tabs.forEach((tab,i)=>{
    tab.addEventListener('click',()=>selectTab(tab,false));
    tab.addEventListener('keydown',event=>{
      const next={ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[event.key];
      if(next===undefined)return;
      event.preventDefault();selectTab(tabs[(next+tabs.length)%tabs.length],true);
    });
  });

  function ready(){if(document.querySelector('[name=themes]'))return true;toast('장소 정보를 준비 중이에요. 잠시 후 다시 눌러 주세요.');return false;}
  function markPressed(card){document.querySelectorAll('#curation .curation-card').forEach(item=>item.setAttribute('aria-pressed',String(item===card)));}
  // 조건 화면 맨 위 안내(#preset-tags). 테마: 지역·날짜를 고르라고, 동네까지 채운 바로 시작 칩: 날짜·시간만 확인하고 바로 추천받으라고.
  function banner(){
    let box=document.getElementById('preset-tags');
    if(!box){box=node('div',undefined,'preset-tags');box.id='preset-tags';box.setAttribute('role','group');box.setAttribute('aria-label','고른 테마로 채운 조건');form.prepend(box);}
    // '1. 어디에서 만날까요?' 바로 위에 둔다. 폼 맨 위에 두면 자유 입력 칸이 사이에 끼어 안내와 지역 칸이 한 화면에 들어오지 않았다(375px).
    // 2026-12-25: 지역 묶음이 '어디서' 단계(simple-form.js .plan-step) 안으로 들어가 단계 바로 위에 둔다(단계가 접혀도 안내는 보인다).
    const group=areaGroup(),anchor=group?.closest('.plan-step')||group;if(anchor&&box.nextElementSibling!==anchor)anchor.before(box);
    return box;
  }
  function showBanner(state){
    const box=banner(),name=state.kind==='area'?state.start.preset:state.theme.title;
    const message=state.kind==='area'
      ?`‘${name}’ 추천 조건을 채웠어요. 날짜와 시간만 확인하고 바로 추천받아 보세요.`
      :state.area?`‘${name}’ 조건과 ${state.area.label} 지역을 채웠어요. 날짜와 시간만 확인하고 바로 추천받아 보세요.`
      :`‘${name}’ 조건을 채웠어요. 데이트할 지역과 날짜만 골라 주세요.`;
    const values=state.kind==='area'?{transport:state.start.transport}:state.theme.values;
    const conditions=themeConditionText(values);
    if(state.kind==='area')conditions.unshift(state.start.preset,state.start.mood);
    const tags=node('div',undefined,'preset-tag-list');
    for(const text of conditions)if(text)tags.append(node('span',text,'tag'));
    const actions=node('div',undefined,'preset-actions');
    const go=button('이 조건으로 바로 추천받기',()=>form.requestSubmit(),'primary preset-go');
    go.hidden=!locationState.origin;
    actions.append(go,button('테마 해제',clearTheme,'secondary preset-clear'));
    box.replaceChildren(node('p',message,'hint'),tags,actions);
    box.hidden=false;
    return go;
  }
  function areaGroup(){return document.getElementById('origin-location')?.closest('.simple-form-group');}
  function pickSituation(theme,area){
    if(!ready())return;
    const state=ThemePresets.situation(theme,area);
    markPressed(document.querySelector(`#curation [data-theme-key="${theme.key}"]`));
    document.getElementById('nav-plan').click();
    const go=showBanner(state);
    document.querySelector('#parse-notice').textContent=theme.title+' 조건을 채웠어요.';
    toast(theme.title+' 테마를 골랐어요.');
    // 지역까지 채웠으면 다음 단계(언제)를, 아니면 '어디서'를 펼친다(simple-form.js PlanSteps).
    if(locationState.origin)window.PlanSteps?.advance('where');else window.PlanSteps?.open('where');
    requestAnimationFrame(()=>{
      if(locationState.origin){go.focus({preventScroll:true});go.scrollIntoView({block:'center',behavior:'instant'});return;}
      // 지역을 아직 안 골랐으면 '어디에서 만날까요?'를 강조하고 그리로 옮긴다. 지역을 고르면 강조를 끈다(syncBanner).
      // 화면은 안내(#preset-tags)가 맨 위에 오게 옮긴다 — 강조한 지역 묶음은 바로 아래에 이어서 보인다(지역 묶음으로 옮기면 안내가 밀려 올라갔다).
      const group=areaGroup();if(!group)return;
      group.classList.add('needs-area');group.tabIndex=-1;
      document.getElementById('preset-tags').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
      group.focus({preventScroll:true});
    });
  }
  function pickArea(start){
    if(!ready())return;
    const state=ThemePresets.area(start);
    markPressed(null);
    document.getElementById('nav-plan').click();
    const go=showBanner(state);
    document.querySelector('#parse-notice').textContent=start.preset+' 지역과 데이트 분위기를 입력했어요. 날짜·시간·예산을 확인하고 추천받아 주세요.';
    toast(start.preset+'에서 시작하는 테마를 골랐어요.');
    window.PlanSteps?.advance('where');
    requestAnimationFrame(()=>{go.focus({preventScroll:true});go.scrollIntoView({block:'center',behavior:'instant'});});
  }
  function clearTheme(){
    ThemePresets.clear();
    const box=document.getElementById('preset-tags');if(box)box.hidden=true;
    areaGroup()?.classList.remove('needs-area');
    markPressed(null);
    document.querySelector('#parse-notice').textContent='테마를 해제하고 고르기 전 조건으로 되돌렸어요.';
    toast('테마를 해제했어요.');
  }
  // 지역을 고르면 강조를 끄고 '바로 추천받기'를 보인다. 동네까지 채운 바로 시작 칩 뒤 다른 지역을 고르면 그 동네 안내는 맞지 않으니 접는다.
  function syncBanner(){
    const state=ThemePresets.active,box=document.getElementById('preset-tags');
    if(locationState.origin)areaGroup()?.classList.remove('needs-area');
    if(!state||!box||box.hidden)return;
    if(state.kind==='area'&&locationState.origin?.name!==AREA_PRESETS[state.start.preset].origin){box.hidden=true;ThemePresets.forget();markPressed(null);return;}
    const go=box.querySelector('.preset-go');if(go)go.hidden=!locationState.origin;
  }
  document.addEventListener('click',()=>setTimeout(syncBanner));
  form.addEventListener('change',()=>setTimeout(syncBanner));

  // 히어로(index.html .hero-start): 바로 시작 칩(아이콘 + 글).
  const quick=document.getElementById('hero-quick');
  function renderHeroQuick(){
    if(!quick)return;
    quick.replaceChildren();
    // index.html 이 자리만 잡아 둔 보이지 않는 칩(data-placeholder·inert)을 실제 칩으로 바꾼다.
    quick.removeAttribute('data-placeholder');quick.inert=false;
    for(const start of HERO_QUICK_STARTS){
      const chip=button(start.label,()=>{
        if(start.preset){pickArea(start);return;}
        const theme=ALL_THEMES.find(item=>item.key===start.situation);
        if(theme)pickSituation(theme,start.area);
      });
      chip.type='button';chip.dataset.quick=start.label;
      const icon=heroChipIcon(start.icon);if(icon)chip.prepend(icon);
      quick.append(chip);
    }
  }
  renderHeroQuick();
  // 예전 히어로 한 줄 입력(#hero-command) 처리는 2026-11-26 시안에서 입력이 코스 만들기 카드 맨 위로 옮겨 가 뺐다(simple-form.js .simple-dream).
})();
