/* 코스 만들기 폼(2026-11-25 사용자 시안 Downloads/screencapture-gemini-*-09_04_12.png, 가이드 datemate_2026.md §2.4).
   한 장의 카드 안에 위에서부터: 어디로 갈까요?(인기 동네 칩 + 전국 17 시·도) → 방문 날짜·시작·종료 → 예산(1인 기준 칩)·이동 수단 →
   원하는 활동 칩 → 상세 조건(접힘) → [3개 코스 비교하기]. 꼭 정할 것은 지역뿐이고 나머지는 기본값으로 채워 둔다.
   예전의 '기본 조건 · 바꾸기' 요약 패널(날짜·시간대·전체 예산 칩)은 시안에 맞춰 없앴다 — 날짜·시간은 칸을 바로 보이고, 전체 예산(원)·인원·장소 수는
   상세 조건 안에 있다. 한 줄 요청(자연어)은 카드 맨 위 접힘(.simple-dream)으로, 히어로 한 줄 입력(theme-cards.js)이 쓰면 펼친다.
   기존 API 와 다른 화면(테마 카드·축제·지난번처럼)이 쓰는 입력 이름(form.elements.*)은 그대로다.
   2026-12-25 화면 개편(docs/superpowers/plans/2026-12-25-living-ui.md Task 1): 폼이 첫 화면으로 올라오며 세 단계로 묶였다 —
   어디서(지역) → 언제(날짜·시간·날씨) → 어떻게(예산·이동 수단·활동). 단계마다 머리(button.plan-step-head)에 고른 값을 적고, 기본은 지금 단계 하나만 펼친다.
   '모두 펼치기'는 이 브라우저에 기억한다(localStorage datemate:form-steps='all'). 추천 단추는 아래 고정 줄(.plan-submit-bar)에서 늘 보인다.
   고른 값이 바뀌면 document 에 'datemate:plan-draft'(region·date·start·end·budget)를 보낸다 — 첫 화면 예시 그림(route-scene.js)·하늘(sky.js)이 듣는다.
   2026-12-28 iOS 느낌 개편 1차: 세 단계를 한 덩어리 묶음 목록(div.plan-steps.group)에 넣고 머리에 그림(핀·시계·조절)을 단다. '어디서' 맨 위에
   '내 위치 찾기'·'지도에서 고르기' 큰 단추 두 개(.locate-row), '언제'에 시작 시각 막대(input.start-range — start·end 칸과 같은 값·같은 이벤트)를 더했다. */
// 현재 위치 읽기. 조건 화면의 '내 위치 찾기' 단추(아래 useCurrentLocation)와 지도에서 고르기 창의 '내 위치 찾기'(location-picker.js)가 함께 쓴다.
// 코스 장소는 출발지 반경 2.5km(기본) 안에서 찾으므로 오차 1km 이내(PRECISE_METERS)면 같은 동네로 보고 바로 쓴다.
// 20km(ROUGH_LIMIT_METERS)를 넘으면 IP·통신사 기준 위치라 다른 시·군·시·도일 수 있어 그 위치로 정하지 않는다.
const PRECISE_METERS=1000,ROUGH_LIMIT_METERS=20000;
const LOCATION_HELP={
  1:'위치 권한이 허용되지 않았어요. 브라우저 주소창 왼쪽의 사이트 정보(자물쇠) 아이콘에서 위치를 ‘허용’으로 바꾼 뒤 다시 눌러 주세요.',
  2:'기기가 현재 위치를 알아내지 못했어요. 기기의 위치 서비스를 켜고(Windows: 설정 › 개인 정보 및 보안 › 위치) 와이파이를 켠 뒤 다시 눌러 주세요.',
  3:'현재 위치를 확인하는 데 시간이 너무 오래 걸렸어요. 잠시 뒤 다시 눌러 주세요.'
};
const LOCATION_RETRY='정확한 위치를 받지 못해 대략적인 위치로 한 번 더 확인하고 있어요…';
function readPosition(options){return new Promise((resolve,reject)=>navigator.geolocation.getCurrentPosition(resolve,reject,options));}
function distanceText(meters){if(meters<1000)return '약 '+Math.max(100,Math.round(meters/100)*100)+'m';const km=meters/1000;return '약 '+(km<10?Math.round(km*10)/10:Math.round(km))+'km';}
// 정확한 위치(GPS·와이파이)를 먼저 새로 요청하고, 시간 초과일 때만 낮은 정확도로 한 번 더 시도한다(onRetry: 다시 시도하기 직전에 부른다).
// 실패하면 Error(사용자용 안내 글, code = 위치 오류 번호).
async function readCurrentPosition(onRetry){
  try{return await readPosition({enableHighAccuracy:true,timeout:15000,maximumAge:0});}
  catch(error){
    if(error?.code!==3)throw Object.assign(Error(LOCATION_HELP[error?.code]||'현재 위치를 확인하지 못했어요.'),{code:error?.code});
    onRetry?.();
    try{return await readPosition({enableHighAccuracy:false,timeout:20000,maximumAge:60000});}
    catch(again){throw Object.assign(Error(LOCATION_HELP[again?.code]||LOCATION_HELP[3]),{code:again?.code});}
  }
}
// 인기 동네 칩과 지역 검색 결과 다루기. 조건 화면(아래)과 결과 화면의 지역 칩 창(condition-edit.js, 2026-12-26)이 함께 쓴다.
// 칩 가운데 preset 이 있는 것은 이름 있는 출발지(theme-cards.js AREA_PRESETS)를 그대로 쓴다(값을 한 곳에서 관리).
// 연남·서촌은 AREA_PRESETS 에 없어 기준 역 좌표를 여기 둔다(연남 = 2호선 홍대입구역, 서촌 = 3호선 경복궁역 — 서촌은 theme-cards.js
// HERO_QUICK_STARTS 와 같은 값). 출발지 이름은 시·도로 시작해야 서버의 지역 일치 검증을 통과한다. 칩마다 {label,state,origin,lat,lon}.
const AREA_SPOTS=[
  {label:'서울 성수',preset:'서울 성수'},
  {label:'서울 연남·홍대',state:'서울',origin:'서울 연남 홍대입구역 지역 중심',lat:37.5572,lon:126.9245},
  {label:'서울 서촌·안국',state:'서울',origin:'서울 서촌 경복궁역 지역 중심',lat:37.5757,lon:126.9735},
  {label:'부산 해운대',preset:'부산 해운대'},
  {label:'강릉 안목',preset:'강릉 안목해변'},
  {label:'경주 황리단길',preset:'경주 황리단길'},
  {label:'제주 애월',preset:'제주 애월'}
].map(spot=>spot.preset?{...spot,...AREA_PRESETS[spot.preset]}:spot);
// 지역 검색(/locations/search) 결과의 시·도. 모르면 ''(그 결과는 고를 수 없다).
function pointRegion(point){return regionFromAddress(point.road_address)||regionFromAddress(point.jibun_address)||regionFromAddress(point.name);}
// 출발지 이름은 시·도로 시작해야 서버의 시·도·주소 일치 검증을 통과한다.
function pointOriginName(point,area){const address=String(point.road_address||point.jibun_address||point.name||'').trim();return regionFromAddress(address)===area?address:area+' '+address;}
document.addEventListener('DOMContentLoaded',()=>{
  const form=document.getElementById('conditions');
  const retained=document.createElement('div');retained.hidden=true;retained.id='automatic-plan-settings';
  while(form.firstChild)retained.append(form.firstChild);
  form.append(retained);form.classList.add('simple-plan-form');
  const again=node('div',undefined,'last-conditions');again.hidden=true;
  form.append(again);
  function group(title,required=false,note=''){const section=node('fieldset',undefined,'simple-form-group'),legend=node('legend',title);if(note)legend.append(node('small',note,'legend-note'));if(required)legend.append(node('span','필수','field-requirement'));section.append(legend);form.append(section);return section;}
  function take(name){return form.elements[name]?.closest('label');}
  // 단추·단계 머리의 선 그림(장식, 화면 읽기는 건너뛴다). 색은 글자색(currentColor).
  function icon(paths){const box=document.createElement('span');box.className='ui-icon';box.setAttribute('aria-hidden','true');
    box.innerHTML=`<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${paths}</svg>`;return box;}
  function chip(text,action){const item=button(text,action,'quick-chip');item.setAttribute('aria-pressed','false');return item;}
  function chipRow(label){const row=node('div',undefined,'quick-chips');row.setAttribute('role','group');row.setAttribute('aria-label',label);return row;}
  const pad=n=>String(n).padStart(2,'0');
  function dayAfter(days){const d=new Date();d.setDate(d.getDate()+days);return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;}
  const minutes=value=>{const [h,m]=String(value).split(':').map(Number);return h*60+m;};
  // 방문일이 오늘이면 이미 시작 시각이 지난 시간대는 고를 수 없다.
  function startPassed(start){const now=new Date();return form.elements.visit_date.value===today()&&minutes(start)<=now.getHours()*60+now.getMinutes();}
  function setValue(name,value){const input=form.elements[name];if(input.value===String(value))return;input.value=String(value);for(const type of ['input','change'])input.dispatchEvent(new Event(type,{bubbles:true}));}
  // 예산 무관은 숨긴 체크박스(budget_unlimited)에 둔다. 켜져 있으면 추천 요청에 budget_unlimited:true 를 싣는다.
  const unlimited=form.elements.budget_unlimited;
  function setUnlimited(on){if(!unlimited||unlimited.checked===on)return;unlimited.checked=on;unlimited.dispatchEvent(new Event('change',{bubbles:true}));}

  // 1. 어디로 갈까요?: 인기 동네 칩(AREA_SPOTS, 이 파일 맨 위) + 오른쪽 '전국 17 시·도' 고르기 + 현재 위치·지역 칸 검색·지도에서 고르기.
  // '시·도 직접 선택'은 좌표를 지어내지 않는다: 고른 시·도의 중심가 이름으로 위치 검색(/locations/search)을 돌려 결과에서 고르게 한다.
  // 검색어를 바꾸려면 여기만 고친다(첫 결과가 엉뚱하면 사용자가 칸에 다시 검색할 수 있다).
  const REGION_HUBS={서울:'시청역',부산:'서면역',대구:'동성로',인천:'송도 센트럴파크',광주:'충장로',대전:'은행동',울산:'삼산동',세종:'나성동',경기:'수원역',
    강원:'춘천역',충북:'청주 성안길',충남:'천안역',전북:'전주 한옥마을',전남:'여수 이순신광장',경북:'경주 황리단길',경남:'창원 상남동',제주:'제주시청'};
  const region=group('지역 선택',true);region.classList.add('area-group');
  const regionPick=node('label',undefined,'region-pick'),regionSelect=node('select');
  regionPick.append(node('span','전국 17 시·도','region-pick-label'),regionSelect);regionSelect.setAttribute('aria-label','시·도 직접 선택');
  regionSelect.append(Object.assign(node('option','시·도 직접 선택'),{value:''}),...Object.keys(REGION_HUBS).map(name=>Object.assign(node('option',name),{value:name})));
  region.querySelector('legend').after(regionPick);
  const areaRow=chipRow('인기 동네'),areaStatus=node('p','','hint area-status');areaStatus.setAttribute('role','status');
  function ready(){if(statusData)return true;toast('장소 정보를 준비 중이에요. 잠시 후 다시 눌러 주세요.');return false;}
  // 화면이 뜬 직후 서버 상태를 받기 전에 누른 동네는 버리지 않고, 서버가 준비되는 대로(server-wake.js) 마지막으로 누른 것을 적용한다.
  let pendingArea=null,pendingWait=null;
  function whenReady(action){
    if(statusData){action();return;}
    pendingArea=action;areaStatus.textContent='장소 정보를 준비하고 있어요. 곧 적용할게요…';
    if(pendingWait)return;
    pendingWait=ServerWake.ready().then(()=>{
      pendingWait=null;
      const run=pendingArea;pendingArea=null;
      if(statusData)run();else areaStatus.textContent='장소 정보를 불러오지 못했어요. 새로고침한 뒤 다시 눌러 주세요.';
    });
  }
  const areaChips=AREA_SPOTS.map(spot=>{
    const item=chip(spot.label,()=>whenReady(()=>{
      applyArea(spot.state,{name:spot.origin,lat:spot.lat,lon:spot.lon});
      areaStatus.textContent=withObjectParticle(spot.label)+' 데이트할 지역으로 골랐어요.';refresh();advance('where');
    }));
    item.dataset.area=spot.label;item.spot=spot;return item;
  });
  // 내 위치 찾기(누를 때만 위치 권한을 묻는다). 지도에서 고르기 단추와 나란히 '어디서' 맨 위(.locate-row)에 둔다 — 아래 1-1 에서 옮긴다.
  const here=button('',useCurrentLocation,'locate-button current-location');
  here.append(icon('<path d="M12 2v3M12 19v3M2 12h3M19 12h3"/><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5" fill="currentColor"/>'),node('span','내 위치 찾기'));
  const locateRow=node('div',undefined,'locate-row');locateRow.append(here);
  areaRow.append(...areaChips);
  const locationChoice=node('div',undefined,'location-choice');locationChoice.hidden=true;
  region.append(locateRow,areaRow,areaStatus,locationChoice,document.getElementById('origin-location'),node('p','목록에 없는 곳은 위 칸에 동네·역·주소를 입력해 검색하거나 ‘지도에서 고르기’로 골라 주세요. 고른 위치가 코스의 시작 기준이 돼요.','hint'));
  // 고른 시·도의 중심가로 찾는다(시·도 직접 선택, 글의 시·도로 찾기 chooseRequestRegion).
  function findInRegion(name){
    whenReady(()=>{
      originInput.value=`${name} ${REGION_HUBS[name]}`;
      const finding=`${name}에서 시작할 곳을 찾고 있어요.`;
      areaStatus.textContent=finding;
      // 결과가 나오면 '골라 주세요'로 바꾼다(2027-01-01 QA-54 — '찾고 있어요'가 남았다). 그사이 다른 안내로 바뀌었으면 두고, 결과가 없으면 검색 줄의 안내를 따른다.
      searchOrigin().then(()=>{if(areaStatus.textContent===finding)areaStatus.textContent=searchResults.length?`${name}에서 시작할 곳을 골라 주세요. 아래 결과에서 하나를 고르거나, 칸에 동네·역을 다시 검색해 주세요.`:'';});
    });
  }
  regionSelect.addEventListener('change',()=>{const name=regionSelect.value;if(name)findInRegion(name);});

  // 1-1. ‘데이트할 지역’ 칸에서 바로 검색한다. 입력 중 자동 호출은 하지 않는다(서버가 사용자별로 1초에 한 번만 받는다).
  const originInput=form.elements.origin_name,originHost=document.getElementById('origin-location');
  const originLabel=originInput.closest('label'),mapButton=originHost.querySelector('button');
  originInput.readOnly=false;originInput.maxLength=200;originInput.autocomplete='off';originInput.spellcheck=false;
  originInput.placeholder='동네·역·주소로 검색';originInput.enterKeyHint='search';
  const searchRow=node('div',undefined,'origin-search');
  const searchButton=button('검색',()=>searchOrigin(),'secondary origin-search-button');
  originLabel.before(searchRow);searchRow.append(originLabel,searchButton);
  mapButton.classList.remove('secondary','full');mapButton.classList.add('locate-button');mapButton.prepend(icon('<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>'));
  const searchStatus=node('p','','hint origin-search-status');searchStatus.id='origin-search-status';searchStatus.setAttribute('role','status');
  const resultList=node('ul',undefined,'origin-search-results');resultList.id='origin-search-results';resultList.setAttribute('role','listbox');resultList.setAttribute('aria-label','지역 검색 결과');resultList.hidden=true;
  originInput.setAttribute('role','combobox');originInput.setAttribute('aria-autocomplete','list');originInput.setAttribute('aria-expanded','false');
  originInput.setAttribute('aria-controls',resultList.id);originInput.setAttribute('aria-describedby',searchStatus.id);
  // 장소 이름으로 찾은 결과(네이버 지역 검색)는 '네이버 검색결과' 블록 안에 목록을 둔다(naver-attribution.js naverResultBlock).
  // 주소 검색(지오코딩) 결과와 접힌 상태에서는 목록을 블록 없이 이 자리에 둔다.
  const resultHolder=node('div',undefined,'origin-search-holder');resultHolder.append(resultList);
  mapButton.before(searchStatus,resultHolder);locateRow.append(mapButton);
  // 목록을 누르는 동안 입력칸의 포커스를 잃지 않게 한다(잃으면 입력 중인 글이 원래 지역으로 되돌아간다).
  resultList.addEventListener('mousedown',event=>event.preventDefault());
  let searchResults=[],activeIndex=-1,searching=false,appliedOrigin=locationState.origin;
  const selectedName=()=>locationState.origin?.name||'';
  const regionOf=pointRegion,originNameOf=pointOriginName;
  function closeResults(){searchStatus.classList.remove('visually-hidden');resultHolder.replaceChildren(resultList);resultList.hidden=true;resultList.replaceChildren();searchResults=[];activeIndex=-1;originInput.setAttribute('aria-expanded','false');originInput.removeAttribute('aria-activedescendant');}
  function setActive(index){
    activeIndex=index;
    [...resultList.children].forEach((item,i)=>item.setAttribute('aria-selected',String(i===index)));
    const item=resultList.children[index];
    if(item){originInput.setAttribute('aria-activedescendant',item.id);item.scrollIntoView({block:'nearest'});}else originInput.removeAttribute('aria-activedescendant');
  }
  function showResults(results,message){
    closeResults();
    if(!results.length){searchStatus.textContent=(message||'찾는 곳이 없어요.')+' 다른 이름으로 검색하거나 ‘지도에서 고르기’를 이용해 주세요.';return;}
    searchResults=results;
    results.forEach((point,i)=>{
      const known=Boolean(regionOf(point)),item=node('li',undefined,'origin-search-option');
      item.id='origin-search-option-'+i;item.setAttribute('role','option');item.setAttribute('aria-selected','false');
      // 역·가게·명소 이름으로 찾은 결과(place_name)는 이름과 주소를 함께 보인다. 모두 텍스트로만 넣는다.
      if(point.place_name){
        // 네이버 블록 안이라 API 가 준 값만 — 주소가 없으면 우리 글('주소 정보 없음')을 넣지 않는다(네이버 답 2-1 중간 삽입, 2026-11-26).
        item.append(node('strong',point.place_name));
        const address=point.road_address||point.jibun_address;if(address)item.append(node('span',address,'hint origin-search-address'));
      }else{
        item.append(node('strong',point.road_address||point.name));
        if(point.jibun_address&&point.jibun_address!==point.road_address)item.append(node('span','지번: '+point.jibun_address,'hint'));
      }
      // 시·도를 알 수 없는 결과: 고를 수 없게만 하고(흐리게, home.css .origin-search-option[aria-disabled=true]), 까닭은 블록 밖 상태 줄에 쓴다.
      // 예전처럼 항목 안에 '시·도를 알 수 없어 고를 수 없어요'를 넣으면 네이버 결과 중간에 우리 글을 넣는 것(네이버 답 2-1).
      if(!known)item.setAttribute('aria-disabled','true');
      item.addEventListener('click',()=>chooseResult(i));
      resultList.append(item);
    });
    if(results.some(point=>point.place_name)){
      const block=naverResultBlock('지역 검색','https://map.naver.com/p/search/'+encodeURIComponent(originInput.value.trim()),{tag:'div',className:'origin-naver-block'});
      block.body.append(resultList);resultHolder.replaceChildren(block);
      // 블록 머리글의 링크를 누르는 동안에도 입력칸의 포커스를 지킨다(목록과 같은 이유). 링크의 새 창 열기는 click 이라 그대로 된다.
      block.addEventListener('mousedown',event=>event.preventDefault());
    }
    resultList.hidden=false;originInput.setAttribute('aria-expanded','true');
    const usable=results.filter(regionOf).length,naver=results.some(point=>point.place_name);
    searchStatus.textContent=usable?`검색 결과 ${results.length}곳이에요.${usable<results.length?` 시·도를 알 수 없는 ${results.length-usable}곳(흐린 항목)은 고를 수 없어요.`:''} 하나를 누르거나 위아래 화살표로 고른 뒤 Enter 를 눌러 주세요.`:'시·도를 알 수 없는 결과뿐이에요. 시·도 이름을 붙여(예: 부산 광안리) 다시 검색하거나 ‘지도에서 고르기’를 이용해 주세요.';
    // 네이버 블록 바로 위에 우리 안내를 보이지 않게 한다(네이버 답 2-2 앞 삽입). 화면 읽기 프로그램은 입력칸 설명(aria-describedby)으로 그대로 듣는다.
    // 고를 수 있는 결과가 하나도 없으면(사용자가 다음에 할 일을 알아야 함) 보이게 둔다.
    searchStatus.classList.toggle('visually-hidden',naver&&usable>0);
  }
  async function searchOrigin(){
    if(searching)return;
    const query=originInput.value.trim();
    if(query.length<2){closeResults();searchStatus.textContent='동네·역·주소를 두 글자 이상 입력하고 검색해 주세요.';originInput.focus();return;}
    // disabled 로 바꾸면 버튼에 있던 포커스가 사라져 입력한 검색어가 되돌려지므로 aria-disabled 만 쓴다.
    searching=true;searchButton.setAttribute('aria-disabled','true');closeResults();searchStatus.textContent=withObjectParticle(`‘${query}’`)+' 찾고 있어요…';
    // 새 질의: 앞서 지역 검색으로 고른 출발지를 이 브라우저(지난번처럼 추천)에서 지운다(특약 1.4, form-state.js).
    LastConditions.newQuery('local');
    try{const data=await api('/locations/search',{query}),at=Date.now();showResults((data.results||[]).map(point=>({...point,received_at:at})),data.message);}
    catch(error){searchStatus.textContent=(error.message||'검색하지 못했어요.')+' 잠시 후 다시 검색하거나 ‘지도에서 고르기’를 이용해 주세요.';}
    finally{searching=false;searchButton.removeAttribute('aria-disabled');}
  }
  function chooseResult(index){
    const point=searchResults[index];if(!point)return;
    const area=regionOf(point);
    if(!area){setActive(index);searchStatus.textContent='이 결과는 시·도를 알 수 없어 고를 수 없어요. 다른 결과를 고르거나 시·도 이름을 붙여 다시 검색해 주세요.';return;}
    // 역·가게·명소 이름으로 찾은 결과(place_name)는 네이버 지역 검색 결과다. 받은 시각을 붙여 기기 보관을 24시간으로 묶는다.
    const origin={name:originNameOf(point,area),lat:point.lat,lon:point.lon};
    applyArea(area,point.place_name?NaverDeviceRetention.mark(origin,'local',point.received_at):origin);
    appliedOrigin=locationState.origin;closeResults();searchStatus.textContent='';closeLocationChoice();
    areaStatus.textContent=withObjectParticle(point.place_name?point.place_name+'('+originInput.value+')':originInput.value)+' 데이트할 지역으로 골랐어요.';
    refresh();advance('where');
  }
  originInput.addEventListener('keydown',event=>{
    const count=searchResults.length;
    if(event.key==='Enter'){event.preventDefault();if(!resultList.hidden&&activeIndex>=0)chooseResult(activeIndex);else searchOrigin();}
    else if((event.key==='ArrowDown'||event.key==='ArrowUp')&&count){
      event.preventDefault();
      if(resultList.hidden){resultList.hidden=false;originInput.setAttribute('aria-expanded','true');}
      setActive(event.key==='ArrowDown'?(activeIndex+1)%count:(activeIndex<=0?count-1:activeIndex-1));
    }else if(event.key==='Escape'){
      if(!resultList.hidden){event.preventDefault();closeResults();searchStatus.textContent='검색 결과를 닫았어요.';}
      else if(originInput.value!==selectedName()){event.preventDefault();originInput.value=selectedName();searchStatus.textContent='입력을 지우고 지금 고른 지역으로 되돌렸어요.';}
    }
  });
  originInput.addEventListener('input',()=>{
    if(!resultList.hidden)closeResults();
    const hint=originInput.value.trim()&&originInput.value!==selectedName()?'Enter 또는 ‘검색’을 누르면 찾아요.':'';
    if(searchStatus.textContent!==hint)searchStatus.textContent=hint;
  });
  // 칸을 벗어나면(검색 결과를 보고 있지 않을 때) 고르지 않은 검색어는 지금 고른 지역 이름으로 되돌린다.
  originHost.addEventListener('focusout',()=>setTimeout(()=>{
    if(searching||originHost.contains(document.activeElement)||!resultList.hidden||originInput.value===selectedName())return;
    const typed=originInput.value.trim();originInput.value=selectedName();
    if(typed)searchStatus.textContent='검색한 곳을 고르지 않아 지금 고른 지역을 그대로 둬요.';
  }));
  // 칩·현재 위치·지도 창·축제·지난번처럼 추천이 출발지를 바꾸면 칸 표시와 검색 결과를 맞춘다.
  function syncOrigin(){
    if(locationState.origin!==appliedOrigin){
      appliedOrigin=locationState.origin;closeResults();searchStatus.textContent='';closeLocationChoice();
      originInput.value=selectedName();return;
    }
    if(!searching&&!originHost.contains(document.activeElement)&&resultList.hidden&&originInput.value!==selectedName())originInput.value=selectedName();
  }

  // 1-2. 현재 위치(읽기·안내 글·기준값은 이 파일 맨 위 readCurrentPosition). 오차(coords.accuracy)를 보고, 정확하지 않으면 조용히 적용하지 않고 고르게 한다.
  function closeLocationChoice(){locationChoice.hidden=true;locationChoice.replaceChildren();}
  function toSearch(text){areaStatus.textContent=text+' 아래 ‘데이트할 지역’ 칸에 동네·역·주소를 입력해 검색할 수도 있어요.';originInput.focus();}
  function applyHere(area,origin,meters){
    closeLocationChoice();applyArea(area,origin);appliedOrigin=locationState.origin;
    const place=origin.name.replace(/ · 현재 위치$/,'');
    areaStatus.textContent=`현재 위치(${place})를 데이트할 지역으로 골랐어요.`+(meters==null?'':` 대략적인 위치(오차 ${distanceText(meters)})라 실제와 다를 수 있어요. 다르면 아래 칸에서 동네를 검색해 주세요.`);
    refresh();advance('where');
  }
  function offerRough(area,origin,meters,place){
    closeLocationChoice();
    const known=Number.isFinite(meters),tooFar=known&&meters>ROUGH_LIMIT_METERS;
    const text=!known?`위치의 정확도를 알 수 없어요. ${place} 근처로 나왔어요.`:tooFar?`대략적인 위치예요(오차 ${distanceText(meters)}). ${place} 근처로 나왔지만 오차가 너무 커서 이 위치로는 정하지 않을게요. 동네를 직접 검색해 주세요.`:`대략적인 위치예요(오차 ${distanceText(meters)}). ${place} 근처로 나왔어요. 맞으면 이 위치로 정하고, 아니면 동네를 직접 검색해 주세요.`;
    areaStatus.textContent=text;
    const actions=node('div',undefined,'location-choice-actions');
    if(!tooFar)actions.append(button('이 위치로 정하기',()=>applyHere(area,origin,known?meters:null),'secondary'));
    actions.append(button('동네 직접 검색하기',()=>{closeLocationChoice();areaStatus.textContent='동네·역·주소를 입력하고 검색해 주세요.';originInput.focus();originInput.select();},'secondary'));
    locationChoice.append(actions);locationChoice.hidden=false;
  }
  async function useCurrentLocation(){
    if(!ready()||here.disabled)return;
    closeLocationChoice();
    if(!navigator.geolocation){toSearch('이 브라우저에서는 현재 위치를 쓸 수 없어요.');return;}
    here.disabled=true;areaStatus.textContent='현재 위치를 확인하고 있어요…';
    try{
      let position;
      try{position=await readCurrentPosition(()=>{areaStatus.textContent=LOCATION_RETRY;});}
      catch(error){toSearch(error.message);return;}
      const lat=position.coords.latitude,lon=position.coords.longitude,meters=Number(position.coords.accuracy);
      let data=null;
      try{data=await api('/locations/region',{lat,lon});}catch{}
      if(data?.status!=='ok'||!data.region){toSearch(data?.status==='outside'?'현재 위치가 국내가 아니에요.':'현재 위치의 시·도를 확인하지 못했어요.');return;}
      // 출발지 이름은 시·도로 시작한다(서버의 시·도·주소 일치 검증).
      const label=String(data.label||'').trim(),place=regionFromAddress(label)===data.region?label:data.region;
      const origin={name:place+' · 현재 위치',lat,lon};
      if(Number.isFinite(meters)&&meters<=PRECISE_METERS)applyHere(data.region,origin,null);
      else offerRough(data.region,origin,meters,place);
    }finally{here.disabled=false;refresh();}
  }

  // 2. 언제: 방문 날짜·시작·종료 칸을 바로 보인다(시안). 오늘인데 시작 시각이 지났으면 다음 시간대(없으면 내일)로 맞추고 아래 줄에 알린다.
  const when=node('div',undefined,'field-grid when-grid');
  when.append(take('visit_date'),take('start'),take('end'));
  const whenNote=node('p','','hint choice-note date-note');whenNote.setAttribute('role','status');
  // 2-0. 시작 시각 막대(08:00~22:00, 30분 단위). 정확한 시각 칸(start·end)은 아래에 그대로 두고, 막대는 같은 값을 쓴다 —
  // 밀면 start 와 end 칸에 값을 넣고 칸과 똑같이 input·change 를 보낸다(setValue). 끝 시각은 길이를 그대로 두고 함께 옮기되
  // 검증 범위(끝 ≤ 23:59, 끝 > 시작)를 넘으면 23:59 로 줄인다. 바뀐 시작–끝은 막대 옆 글(.start-range-text)에 늘 적는다.
  // 막대 바탕은 그날 하늘 단계 띠(sky.js railGradient — 고른 날의 해 뜨고 지는 시각을 따른다).
  const RANGE_FROM=480,RANGE_TO=1320,hhmm=m=>`${pad(Math.floor(m/60))}:${pad(m%60)}`;
  const spoken=m=>{const h=Math.floor(m/60),mm=m%60;return `${h<12?'오전':'오후'} ${h%12||12}시${mm?` ${mm}분`:''}`;};
  const rangeBox=node('div',undefined,'start-range-box');
  const rangeHead=node('div',undefined,'start-range-head'),rangeText=node('output','','start-range-text');
  const range=Object.assign(document.createElement('input'),{type:'range',min:RANGE_FROM,max:RANGE_TO,step:30,className:'start-range',id:'start-range'});
  rangeText.htmlFor=range.id;
  rangeHead.append(Object.assign(node('label','만나는 시각','start-range-label'),{htmlFor:range.id}),rangeText);
  rangeBox.append(rangeHead,range);
  function syncRange(){
    const {start,end,visit_date:date}=form.elements,from=minutes(start.value||'11:00'),to=minutes(end.value||'19:00');
    const at=Math.max(RANGE_FROM,Math.min(RANGE_TO,from));
    if(Number(range.value)!==at)range.value=String(at);
    const text=`${start.value}–${end.value}`;
    if(rangeText.textContent!==text)rangeText.textContent=text;
    range.setAttribute('aria-valuetext',`${spoken(from)} 시작, ${spoken(Math.max(from,to))} 끝`);
    const rail=typeof DatemateSky==='object'?DatemateSky.railGradient(date.value,RANGE_FROM,RANGE_TO):'';
    if(rail&&range.style.getPropertyValue('--rail')!==rail)range.style.setProperty('--rail',rail);
  }
  range.addEventListener('input',()=>{
    const {start,end}=form.elements,from=minutes(start.value),length=Math.max(30,minutes(end.value)-from),next=Number(range.value);
    setValue('start',hhmm(next));setValue('end',hhmm(Math.min(1439,next+length)));syncRange();
  });
  form.append(rangeBox,when,whenNote);
  for(const name of ['start','end','visit_date'])form.elements[name].addEventListener('input',syncRange);
  // 방문일 날씨(선택, weather.js): 날짜 줄 바로 아래. 비·눈이면 실내 위주 제안.
  window.mountWeatherChoice?.(whenNote);
  // 지난 시작 시각을 맞출 때 고르는 다음 시간대(예전 시간대 칩과 같은 값).
  const timeWindows=[['11:00','19:00'],['11:00','17:00'],['13:00','19:00'],['17:00','22:00']];
  function fitTimeToToday(){
    const from=form.elements.start.value;
    if(!startPassed(from))return null;
    const next=timeWindows.find(([start])=>!startPassed(start));
    if(next){setValue('start',next[0]);setValue('end',next[1]);return {from,time:next.join('–')};}
    setValue('visit_date',dayAfter(1));return {date:true};
  }
  function announceFit(adjustment){
    if(!adjustment)return;
    whenNote.textContent=adjustment.date?`오늘은 고를 수 있는 시간대가 모두 지나 ${dateText(form.elements.visit_date.value)}로 맞췄어요.`
      :`오늘은 ${adjustment.from} 시작이 이미 지나 시간대를 ${adjustment.time}에 맞췄어요.`;
    whenNote.classList.add('is-adjusted');
  }
  // 처음 열 때: 기본값(오늘 11:00–19:00)이 이미 지났으면 조용히 맞춘다(알림 없이 — 사용자가 고른 값이 아니다).
  if(form.elements.visit_date.value===today()&&form.elements.start.value==='11:00'&&form.elements.end.value==='19:00'){
    const next=timeWindows.find(([start])=>!startPassed(start));
    if(startPassed('11:00')){if(next){form.elements.start.value=next[0];form.elements.end.value=next[1];}else form.elements.visit_date.value=dayAfter(1);}
  }
  form.elements.visit_date.addEventListener('change',()=>{whenNote.textContent='';whenNote.classList.remove('is-adjusted');announceFit(fitTimeToToday());});
  function dateText(value){
    if(!value)return '날짜를 정해 주세요';
    const d=new Date(value+'T00:00');if(Number.isNaN(d.getTime()))return value;
    const relative=value===today()?'오늘 ':value===dayAfter(1)?'내일 ':'';
    return `${relative}${d.getMonth()+1}월 ${d.getDate()}일 (${'일월화수목금토'[d.getDay()]})`;
  }

  // 3. 예산(1인 기준)과 이동 수단(시안: 한 줄에 나란히, 휴대폰은 위아래).
  // 예산 칸(budget)은 일행 합계(원)라 칩은 '1인 상한 × 인원'을 넣는다(1인 3만·6만·10만·15만 원까지 — HTML 시안의 네 칸).
  // 시안의 '15만원+'는 상한이 없는 것처럼 읽혀 '15만원'으로 적었다 — 상한 없이 찾으려면 오른쪽 '예산 무관'을 켠다.
  // 인원을 바꾸면 고른 칩의 1인 상한으로 합계를 다시 맞춘다. 정확한 합계는 상세 조건의 '전체 예산 (원)'에 직접 넣는다
  // — 그때는 어느 칩도 눌리지 않고 아래 줄에 합계·1인 금액을 보인다. 칩·상한을 바꾸면 theme-cards.js(기념일 budget_per_person)도 본다.
  const BUDGET_TIERS=[['3만원',30000],['6만원',60000],['10만원',100000],['15만원',150000]];
  const people=()=>Math.max(1,Number(form.elements.people.value)||2);
  const won=n=>n>=10000&&n%10000===0?n/10000+'만 원':Number(n).toLocaleString('ko-KR')+'원';
  const budgetTransport=node('div',undefined,'budget-transport');
  const budgetGroup=node('fieldset',undefined,'simple-form-group budget-group'),budgetLegend=node('legend','1인 예상 예산');
  budgetGroup.append(budgetLegend);
  // '예산 무관'은 숨긴 체크박스(budget_unlimited)를 그대로 보이는 체크로 꺼낸다(제목 줄 오른쪽).
  const freeLabel=take('budget_unlimited');if(freeLabel){freeLabel.hidden=false;freeLabel.classList.add('budget-free');budgetGroup.append(freeLabel);}
  const budgetRow=chipRow('1인 예상 예산');budgetRow.classList.add('segmented');
  let tier=null;  // 마지막으로 누른 1인 상한(인원이 바뀌면 이 값으로 합계를 다시 맞춘다). 직접 입력하면 null.
  const budgetChips=BUDGET_TIERS.map(([label,per])=>{const item=chip(label,()=>{tier=per;setUnlimited(false);setValue('budget',per*people());refresh();});item.per=per;return item;});
  budgetRow.append(...budgetChips);
  unlimited?.addEventListener('change',()=>{if(unlimited.checked)tier=null;setTimeout(refresh);});
  const budgetNote=node('p','','hint choice-note budget-note');budgetNote.setAttribute('role','status');
  budgetGroup.append(budgetRow,budgetNote);
  form.elements.people.addEventListener('change',()=>{if(tier&&!unlimited?.checked)setValue('budget',tier*people());});
  form.elements.budget.addEventListener('input',()=>{tier=null;setUnlimited(false);});
  // 이동 수단: 숨긴 select(transport)를 네 칸 선택 막대로.
  const transportGroup=node('fieldset',undefined,'simple-form-group transport-group');transportGroup.append(node('legend','이동 수단'));
  const transportRow=chipRow('이동 수단');transportRow.classList.add('segmented');
  const transportChips=[...form.elements.transport.options].map(option=>{const item=chip(option.textContent,()=>{setValue('transport',option.value);refresh();});item.dataset.transport=option.value;return item;});
  transportRow.append(...transportChips);transportGroup.append(transportRow);
  budgetTransport.append(budgetGroup,transportGroup);form.append(budgetTransport);

  // 4. 원하는 활동(여러 개, 가이드 2.4 '원하는 활동 대분류 복수 선택 칩').
  // 숨긴 분류 체크박스(name=themes, app.js 가 서버 /status 의 themes 로 만든다)를 누르기 쉬운 칩으로 꺼낸다. 값은 서버 분류 이름 그대로
  // (app/models.py THEMES), 칩 글자만 쉬운 말로. 고르면 그 분류의 장소로만 코스를 짜고(app/planner.py — 식사 시간대 식당은 예외),
  // 안 고르면 예전처럼 골고루. 테마 카드·자연어 해석이 체크박스를 바꿔도 refresh 가 칩 눌림을 맞춘다. 분류가 늘면 ACTIVITY_CHIPS 에 더한다.
  const ACTIVITY_CHIPS=[['카페·미식','카페·맛집'],['산책·풍경','산책·풍경'],['문화·예술','전시·문화'],['체험·제작','공방·체험'],['오락·놀이','놀거리'],['레저·활동','레저·스포츠'],['휴식·힐링','휴식·힐링']];
  const activity=group('선호 활동',false,'(복수 선택 가능)');activity.classList.add('activity-group');
  const activityRow=chipRow('원하는 활동');
  const activityChips=ACTIVITY_CHIPS.map(([value,label])=>{
    const item=chip(label,()=>{
      const input=form.querySelector(`[name=themes][value="${value}"]`);
      if(!input){toast('장소 정보를 준비 중이에요. 잠시 후 다시 눌러 주세요.');return;}
      input.checked=!input.checked;input.dispatchEvent(new Event('change',{bubbles:true}));
      item.setAttribute('aria-pressed',String(input.checked));
    });
    item.dataset.theme=value;return item;
  });
  activityRow.append(...activityChips);
  activity.append(activityRow,node('p','고른 종류의 장소로만 코스를 짜요(식사 시간대 식당은 따로 넣어요). 고르지 않으면 골고루 섞어요.','hint'));

  // 5. 한 줄 요청(자연어, 선택): 카드 맨 위에 접어 둔다(2026-12-25 화면 개편 — 첫 화면에서 지역 칩이 보이도록. 예전에는 펼쳐 두었다).
  // 칸에 글이 이미 있으면(되돌아온 화면) 펼친다. 예시 문구는 index.html 의 textarea placeholder 그대로다.
  // 겹치던 예시 칩 줄(.simple-dream-examples)은 첫 화면의 바로 시작 칩과 같은 일을 해서 뺐다 — 자주 쓰는 조건 칩(request-understanding.js)은 그대로.
  const preference=node('details',undefined,'simple-dream');
  preference.append(node('summary','한 줄로 적어서 조건 채우기 (선택)','simple-dream-summary'));
  form.insertBefore(preference,region);
  const request=take('request');request.firstChild.textContent='어떤 데이트를 꿈꾸나요?';
  preference.open=Boolean(form.elements.request.value.trim());
  // 자주 쓰는 조건 칩은 입력칸 바로 위, ‘이렇게 이해했어요’는 해석 버튼 아래에 둔다(request-understanding.js).
  preference.append(request);
  const understanding=typeof RequestUnderstanding==='undefined'?[]:RequestUnderstanding.mount(preference,request);
  const parse=document.getElementById('parse');parse.textContent='이 마음으로 조건 채우기';
  preference.append(parse,...understanding);
  // 해석 결과 안내(#parse-notice)는 접힘 밖에 둔다 — 테마 카드·지난번처럼도 이 줄에 쓰므로 접혀 있어도 보여야 한다.
  form.insertBefore(document.getElementById('parse-notice'),region);

  // 5-1. 세 단계(2026-12-25 화면 개편 Task 1). 위에서 만든 묶음을 그대로 옮겨 담는다 — 입력 이름·이벤트는 그대로다.
  // 단계 머리를 누르면 그 단계만 펼치거나 접는다. 지역을 고르면(칩·검색 결과·현재 위치·테마) '어디서'를 접고 '언제'를 펼친다.
  // '모두 펼치기'를 켜 두면 아무것도 저절로 접지 않는다. 접힌 단계 안의 칸이 잘못되면(빈 날짜·지난 날짜·종료가 시작보다 이름) 그 단계를 펼친다.
  const STEP_KEY='datemate:form-steps';
  const storedAll=()=>{try{return localStorage.getItem(STEP_KEY)==='all';}catch{return false;}};
  let showAll=storedAll();
  const whenParts=[];for(let item=rangeBox;item&&item!==budgetTransport;item=item.nextElementSibling)whenParts.push(item);
  const steps={};
  const STEP_ICONS={where:'<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
    when:'<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',how:'<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>'};
  function makeStep(key,number,title,parts){
    const section=node('section',undefined,'plan-step');section.dataset.step=key;
    const head=button('',()=>setStep(key,!isOpen(key),true),'plan-step-head');
    const body=node('div',undefined,'plan-step-body');body.id='plan-step-'+key;
    head.setAttribute('aria-controls',body.id);
    // 번호 자리(.plan-step-num)에 단계 그림. 단계 순서는 화면 읽기에서 머리 글('어디서'·'언제'·'어떻게')로 알 수 있다.
    const num=icon(STEP_ICONS[key]);num.classList.add('plan-step-num');num.dataset.number=String(number);
    const text=node('span',undefined,'plan-step-text'),value=node('span','','plan-step-value');
    text.append(node('span',title,'plan-step-title'),value);
    const mark=node('span',undefined,'plan-step-mark');mark.setAttribute('aria-hidden','true');
    head.append(num,text,mark);
    body.append(...parts);section.append(head,body);
    steps[key]={section,head,body,value};
    return section;
  }
  const stepWhere=makeStep('where',1,'어디서',[]),stepWhen=makeStep('when',2,'언제',[]),stepHow=makeStep('how',3,'어떻게',[]);
  // 세 단계는 한 덩어리 묶음 목록(iOS 설정 앱처럼 흰 바탕 하나, 줄 사이 얇은 선 — material.css .group).
  const stepGroup=node('div',undefined,'plan-steps group');stepGroup.append(stepWhere,stepWhen,stepHow);
  region.before(stepGroup);
  steps.where.body.append(region);steps.when.body.append(...whenParts);steps.how.body.append(budgetTransport,activity);
  const nextHow=button('다음: 예산 · 이동 수단',()=>{setStep('when',false);setStep('how',true,true);steps.how.head.focus({preventScroll:true});},'secondary plan-step-next');
  steps.when.body.append(nextHow);
  const stepsToggle=button('모두 펼치기',()=>setAll(!showAll),'plan-steps-toggle');
  const stepsBar=node('div',undefined,'plan-steps-bar');stepsBar.append(stepsToggle);
  stepGroup.after(stepsBar);
  function isOpen(key){return !steps[key].body.hidden;}
  function setStep(key,open,animate=false){
    const step=steps[key];if(!step)return;
    step.body.hidden=!open;step.head.setAttribute('aria-expanded',String(open));step.section.classList.toggle('is-open',open);
    step.body.classList.remove('is-opening');
    if(open&&animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches){void step.body.offsetWidth;step.body.classList.add('is-opening');}
  }
  function syncToggle(){stepsToggle.setAttribute('aria-pressed',String(showAll));nextHow.hidden=showAll;}
  function setAll(on){
    showAll=on;
    try{if(on)localStorage.setItem(STEP_KEY,'all');else localStorage.removeItem(STEP_KEY);}catch{}
    // 모두 펼치기는 맨 위 한 줄 입력(.simple-dream)도 펼친다(접는 것은 사용자가 직접).
    if(on){for(const key in steps)setStep(key,true);preference.open=true;}
    else{const first=locationState.origin?'when':'where';for(const key in steps)setStep(key,key===first);}
    syncToggle();
  }
  // 다음 단계로: 지금 단계를 접고 다음 단계를 펼친다(모두 펼침이면 그대로).
  // 포커스가 접히는 단계 안(칩·검색 결과·현재 위치)에 있었으면 다음 단계 머리로 옮긴다 — 전에는 BODY 로 빠졌다(2026-12-25 4차 QA-30).
  // 화면은 그대로 두고(preventScroll) 머리가 고정 줄·머리글 뒤에 숨을 때만 옮긴다. 단계 밖(테마 카드)에서 부르면 부른 쪽이 정한다.
  function advance(from){
    if(showAll)return;
    const order=['where','when','how'],next=order[order.indexOf(from)+1];
    const active=document.activeElement,lost=!active||active===document.body;
    const inside=steps[from].body.contains(active)||(lost&&(steps[from].body.contains(lastFocus)||pointerStep===from));
    setStep(from,false);if(next)setStep(next,true,true);
    if(next&&inside){steps[next].head.focus({preventScroll:true});revealAboveBar(steps[next].head);}
  }
  let lastFocus=null;document.addEventListener('focusin',event=>{lastFocus=event.target;});
  // 포커스가 없는 채(BODY) 단계 안을 눌러 고른 경우(시·도 선택 뒤 검색 결과 누르기 — 고른 상자가 포커스를 놓았다)도 단계 안에서 고른 것으로 본다.
  // 전에는 다음 단계 머리로 옮기지 않아, 접힌 '어디서' 높이만큼 '언제' 제목과 날짜가 화면 위로 밀려났다(2027-01-01 점검 QA-54).
  // 누른 항목은 고른 뒤 목록에서 지워지므로(closeResults) 누를 때 어느 단계였는지만 적어 둔다.
  let pointerStep='';document.addEventListener('pointerdown',event=>{pointerStep=event.target.closest?.('.plan-step-body')?.parentElement?.dataset.step||'';},true);
  // nearest 는 scroll-padding(고정 줄 높이 포함, home-stage.css 4))을 지켜 줄 위에 멈춘다.
  function revealAboveBar(target){
    const box=target.getBoundingClientRect(),header=document.querySelector('body > header');
    const top=header&&['fixed','sticky'].includes(getComputedStyle(header).position)?header.getBoundingClientRect().bottom:0;
    const bottom=submitBar.getClientRects().length?Math.min(innerHeight,submitBar.getBoundingClientRect().top):innerHeight;
    if(box.top<top||box.bottom>bottom)target.scrollIntoView({block:'nearest'});
  }
  // 테마 카드·바로 시작 칩(theme-cards.js)도 같은 동작을 쓴다. refresh: 값만 넣는 자유 입력 해석(app.js)이 화면을 맞출 때.
  window.PlanSteps={advance,open:key=>setStep(key,true,true),refresh:()=>{detailSummary();refresh();},areaPending:()=>Boolean(pendingArea)};
  if(showAll)setAll(true);else{for(const key in steps)setStep(key,key===(locationState.origin?'when':'where'));syncToggle();}
  // 접힌 단계 안의 칸이 잘못되면(브라우저 검사: 빈 날짜·지난 날짜 등) 그 단계를 펼친다. 브라우저가 그 칸으로 포커스를 옮긴다 —
  // 못 옮겼으면(펼치기 전에 시도한 경우) 다음 그림에서 옮긴다.
  let invalidFirst=null;
  form.addEventListener('invalid',event=>{
    const section=event.target.closest?.('.plan-step');if(!section)return;
    if(!isOpen(section.dataset.step))setStep(section.dataset.step,true);
    if(invalidFirst)return;
    invalidFirst=event.target;
    requestAnimationFrame(()=>{const target=invalidFirst;invalidFirst=null;if(target&&document.activeElement!==target&&!target.checkValidity())target.focus();});
  },true);
  // 종료 시각이 시작보다 이르면 app.js 제출 처리가 종료 칸으로 포커스를 옮긴다 — 그 전에 '언제'를 펼쳐 둔다(제출 처리는 비동기로 뒤에 검사한다).
  form.addEventListener('submit',()=>{
    const {start,end}=form.elements;
    if(start.value&&end.value&&end.value<=start.value&&!isOpen('when'))setStep('when',true);
  },true);

  // 6. 상세 조건(기본 접힘). 인원·장소 수·전체 예산(원)과 예전부터 있던 조건(실내외·테마 구성·체류·피할 활동·예약·귀가·MBTI·여유·이동 제한)을 모은다.
  // 하나라도 기본값과 다르면 머리글에 '상세 조건 설정됨 · …' 요약을 붙인다(detailSummary). 요약 문구를 바꾸면 tests/test_ux_p0_form_ui.py 도 고친다.
  const optional=node('details',undefined,'simple-extra-options');
  const optionalSummary=node('summary',undefined,'simple-extra-summary'),optionalBadge=node('span','','detail-badge');
  optionalSummary.append(node('span','상세 조건 더보기','simple-extra-title'),node('span','도보 제한 · 실내외 · 귀가 동선 · MBTI','simple-extra-hint'),optionalBadge);optional.append(optionalSummary);
  // 줄 1: 인원 · 방문 장소 수 · 실내·실외(숨긴 select setting 을 세 칸 막대로).
  const row1=node('div',undefined,'field-grid detail-row detail-row-3');
  for(const name of ['people','count']){const label=take(name);if(label)row1.append(label);}
  const settingBox=node('div',undefined,'detail-setting'),settingTitle=node('span','실내 · 실외 비중','detail-label');settingTitle.id='detail-setting-label';
  const settingRow=chipRow('실내 · 실외 비중');settingRow.classList.add('segmented','detail-segmented');
  const settingChips=[...form.elements.setting.options].map(option=>{const item=chip({any:'모두',indoor:'실내만',outdoor:'실외만'}[option.value]||option.textContent,()=>{setValue('setting',option.value);refresh();});item.dataset.setting=option.value;return item;});
  settingRow.append(...settingChips);settingBox.append(settingTitle,settingRow);row1.append(settingBox);
  // 줄 2: 전체 도보 제한 슬라이더(10~60분, 60 = 제한 없음 → max_walk 빈칸) · 구간당 최대 이동(분).
  const row2=node('div',undefined,'field-grid detail-row');
  const walkCard=node('div',undefined,'detail-card walk-card'),walkHead=node('div',undefined,'detail-card-head');
  const walkValue=node('span','','walk-value');walkValue.setAttribute('aria-hidden','true');
  const walkRange=node('input');walkRange.type='range';walkRange.min='10';walkRange.max='60';walkRange.step='5';walkRange.id='walk-range';walkRange.setAttribute('aria-label','전체 도보 제한(분), 60은 제한 없음');
  walkHead.append(Object.assign(node('label','전체 도보 제한'),{htmlFor:'walk-range'}),walkValue);
  const walkScale=node('div',undefined,'walk-scale');walkScale.setAttribute('aria-hidden','true');for(const t of ['10분','20분','35분','60분 (무관)'])walkScale.append(node('span',t));
  walkCard.append(walkHead,walkRange,walkScale);
  walkRange.addEventListener('input',()=>{const v=Number(walkRange.value);setValue('max_walk',v>=60?'':v);});
  const legCard=node('div',undefined,'detail-card');const legLabel=take('max_leg');if(legLabel){legLabel.firstChild.textContent='구간당 최대 이동 시간 (분)';legCard.append(legLabel);}
  row2.append(walkCard,legCard);
  const walkInput=take('max_walk');  // 숫자 칸은 '더 많은 조건'으로(슬라이더가 못 고르는 값 — 예: 12분 — 을 직접 넣을 때).
  // 줄 3: 귀가 · 예약 토글 카드. 귀가를 켜면 귀가지(지도·주소)를 고르는 칸이 함께 필요하다(app.js 가 return_home 이면 home 위치를 싣는다).
  const row3=node('div',undefined,'field-grid detail-row detail-toggles');
  for(const [name,title,sub] of [['return_home','귀가 시간 · 교통비 포함','종료 시각 기준 귀가 동선까지 계산해요'],['reservation','예약 필요 장소 허용','인기 다이닝·원데이 클래스를 포함해요']]){
    const label=take(name);if(!label)continue;
    const input=label.querySelector('input');label.replaceChildren(node('span',undefined,'toggle-text'),input);
    label.firstChild.append(node('strong',title),node('small',sub));label.classList.add('toggle-card');row3.append(label);
  }
  const homeHost=document.getElementById('home-location');
  // 줄 4: 피할 활동 · MBTI.
  const row4=node('div',undefined,'field-grid detail-row');
  const avoid=take('avoid');if(avoid)row4.append(avoid);
  const mbtiBox=node('div',undefined,'detail-mbti');for(const name of ['mbti','use_mbti']){const label=take(name);if(label)mbtiBox.append(label);}
  row4.append(mbtiBox);
  optional.append(row1,row2,row3);if(homeHost)optional.append(homeHost);optional.append(row4);
  // 더 많은 조건: 정확한 전체 예산(원)·테마 구성·체류·식사·여유·지난 반응·새 장소·필수 조건·가격 추정.
  const more=node('details',undefined,'detail-more');more.append(node('summary','더 많은 조건'));
  const moreGrid=node('div',undefined,'field-grid');
  const budgetLabel=take('budget');if(budgetLabel){budgetLabel.firstChild.textContent='전체 예산 (원, 일행 합계)';moreGrid.append(budgetLabel);}
  for(const name of ['theme_mode','stay_minutes']){const label=take(name);if(label)moreGrid.append(label);}
  if(walkInput){walkInput.firstChild.textContent='전체 도보 제한 (분, 직접 입력)';moreGrid.append(walkInput);}
  more.append(moreGrid);
  const preview=document.querySelector('.price-input-preview');if(preview)more.append(preview);
  more.append(take('include_meal'));
  const feedback=take('use_feedback');if(feedback)more.append(feedback);
  const fresh=take('fresh_one');if(fresh)more.append(fresh);
  const buffer=node('label','이동 구간별 여유시간'),bufferSelect=node('select');bufferSelect.name='transition_buffer_minutes';
  for(const [value,title] of [[0,'기본 · 추가 여유 없음'],[5,'구간마다 5분 여유'],[10,'느긋하게 · 구간마다 10분 여유']]){const option=node('option',title);option.value=value;bufferSelect.append(option);}buffer.append(bufferSelect);more.append(buffer);
  const hard=retained.querySelector('.experience-controls details');
  if(hard)more.append(hard);
  const estimates=take('allow_price_estimates');if(estimates)more.append(estimates);
  optional.append(more);
  PlanningStudy.mount(more);
  const submit=document.getElementById('submit-plan');submit.textContent='3가지 맞춤 코스 비교하기 →';
  // 아래 고정 줄(2026-12-25): 고른 조건 요약 + 추천 단추. 폼이 화면에 있는 동안 화면 아래(하단 메뉴 위)에 붙어 늘 보인다(home-stage.css).
  // 요약은 긴 글(넓은 화면)과 짧은 글(600px 이하, 두 줄 안에 다 보이게)을 함께 두고 home-stage.css 가 하나만 보인다.
  const submitBar=node('div',undefined,'plan-submit-bar glass'),submitSummary=node('p','','plan-submit-summary');
  const summaryLong=node('span','','plan-submit-long'),summaryShort=node('span','','plan-submit-short');submitSummary.append(summaryLong,summaryShort);
  submitBar.append(submitSummary,submit);
  // 줄이 보이는 동안 html 의 --plan-bar = 줄 높이 + 아래 띄움 10px. 알림·scroll-padding 이 쓴다(QA-28·31, home-stage.css 4)). 숨으면 지운다.
  function syncPlanBar(){
    const root=document.documentElement,height=submitBar.getClientRects().length?submitBar.offsetHeight:0;
    if(height)root.style.setProperty('--plan-bar',Math.ceil(height+10)+'px');else root.style.removeProperty('--plan-bar');
  }
  if(typeof ResizeObserver==='function')new ResizeObserver(syncPlanBar).observe(submitBar);
  form.append(optional,submitBar,node('p','조건에 맞는 후보가 부족하면 범위를 넓혀 찾고, 바뀐 조건을 알려드려요. 비용·이동 시간은 추정이 포함될 수 있어요.','hint'),
    button('내가 결정한 코스 다시 보기',()=>PlanningStudy.showDecisions(),'secondary saved-decisions'));
  syncPlanBar();
  // 자동으로 정하는 값. MBTI 는 상세 조건에서 사용자가 고르므로 비우지 않는다(2026-11-24 UX P0).
  form.elements.trust_mode.value='balanced';
  retained.querySelectorAll('[required]').forEach(input=>input.required=false);
  // 상세 조건 안의 칸이 잘못되면(예: 인원 0) 접힘을 펼쳐 바로 고칠 수 있게 한다.
  form.addEventListener('invalid',event=>{if(optional.contains(event.target))optional.open=true;},true);
  // 상세 조건 요약 배지. 기본값과 다른 것만 이 순서로 센다(앞 두 개를 보여 주고 나머지는 '외 N건').
  const DETAIL_DEFAULTS={setting:'any',theme_mode:'mix',stay_minutes:'60',max_leg:'30',transition_buffer_minutes:'0',people:'2',count:'3'};
  function detailSummary(){
    const f=form.elements,parts=[];
    if(f.max_walk?.value)parts.push(`도보 ${f.max_walk.value}분 제한`);
    if(f.setting&&f.setting.value!==DETAIL_DEFAULTS.setting)parts.push({indoor:'실내만',outdoor:'실외만'}[f.setting.value]||f.setting.selectedOptions[0]?.textContent);
    if(f.people&&f.people.value!==DETAIL_DEFAULTS.people)parts.push(`${f.people.value}명`);
    if(f.count&&f.count.value!==DETAIL_DEFAULTS.count)parts.push(`${f.count.value}곳`);
    if(f.avoid?.value.trim())parts.push(`피할 활동 ${f.avoid.value.trim()}`);
    if(f.max_leg&&f.max_leg.value!==DETAIL_DEFAULTS.max_leg)parts.push(`구간 이동 ${f.max_leg.value}분까지`);
    if(f.theme_mode&&f.theme_mode.value!==DETAIL_DEFAULTS.theme_mode)parts.push(f.theme_mode.selectedOptions[0]?.textContent||'테마 집중');
    if(f.stay_minutes&&f.stay_minutes.value!==DETAIL_DEFAULTS.stay_minutes)parts.push(`장소당 ${f.stay_minutes.value}분`);
    if(f.transition_buffer_minutes&&f.transition_buffer_minutes.value!==DETAIL_DEFAULTS.transition_buffer_minutes)parts.push(`구간마다 ${f.transition_buffer_minutes.value}분 여유`);
    if(f.reservation?.checked)parts.push('예약 필요한 곳 포함');
    if(f.return_home?.checked)parts.push('귀가 포함');
    if(f.use_mbti?.checked&&f.mbti?.value)parts.push(`MBTI ${f.mbti.value.toUpperCase()}`);
    if(f.include_meal&&!f.include_meal.checked)parts.push('식사 빼기');
    // 테마 카드가 채운 분류(숨긴 체크박스 themes, theme-cards.js)도 배지에 보인다 — 활동 칩과 같은 값이다.
    const themes=[...form.querySelectorAll('[name=themes]:checked')].map(input=>input.value);
    if(themes.length)parts.push('분류 '+themes.join('·'));
    const shown=parts.slice(0,2).join(', ')+(parts.length>2?` 외 ${parts.length-2}건`:'');
    optionalBadge.textContent=parts.length?'상세 조건 설정됨 · '+shown:'';
    optionalBadge.hidden=!parts.length;
  }
  for(const type of ['input','change'])optional.addEventListener(type,detailSummary);
  form.addEventListener('change',()=>setTimeout(detailSummary));
  detailSummary();

  function budgetText(value,free=false){if(free)return '예산 무관';const n=Number(value);if(value===''||!Number.isFinite(n))return '예산 미정';return won(n);}
  const transportText=value=>[...form.elements.transport.options].find(option=>option.value===value)?.textContent||value;
  function refresh(){
    const f=form.elements,origin=locationState.origin;
    syncOrigin();
    for(const item of areaChips){const spot=item.spot;
      item.setAttribute('aria-pressed',String(Boolean(origin&&origin.name===spot.origin&&Math.abs(origin.lat-spot.lat)<1e-6&&Math.abs(origin.lon-spot.lon)<1e-6)));}
    if(origin&&regionSelect.value&&regionSelect.value!==f.region.value)regionSelect.value=f.region.value;
    for(const item of activityChips)item.setAttribute('aria-pressed',String(Boolean(form.querySelector(`[name=themes][value="${item.dataset.theme}"]`)?.checked)));
    for(const item of transportChips)item.setAttribute('aria-pressed',String(item.dataset.transport===f.transport.value));
    for(const item of settingChips)item.setAttribute('aria-pressed',String(item.dataset.setting===f.setting.value));
    // 도보 슬라이더 ↔ max_walk(빈칸 = 제한 없음). 슬라이더가 못 고르는 값(예: 12)은 가장 가까운 칸에 두고 글자는 실제 값.
    const walk=f.max_walk.value===''?60:Math.min(60,Math.max(10,Math.round(Number(f.max_walk.value)/5)*5));
    if(document.activeElement!==walkRange)walkRange.value=String(walk);
    walkValue.textContent=f.max_walk.value===''?'제한 없음':`${f.max_walk.value}분 이하`;
    // 예산 칩: 합계가 '1인 상한 × 인원'과 같은 칩. 마지막으로 누른 칩이 있으면 그 칩(합계가 같은 칩이 둘일 수 있다).
    const free=Boolean(unlimited?.checked),total=Number(f.budget.value),count=people();
    const match=free?null:(budgetChips.find(item=>item.per===tier&&item.per*count===total)||budgetChips.find(item=>item.per*count===total));
    for(const item of budgetChips){item.setAttribute('aria-pressed',String(item===match));item.disabled=free;}
    const note=free?'예산 상한 없이 코스를 찾아요.':match?`1인 ${won(match.per)}까지 · ${count}명 합계 ${won(total)}으로 찾아요.`
      :Number.isFinite(total)&&f.budget.value!==''?`전체 예산 ${won(total)}(직접 입력) · 1인 약 ${won(Math.round(total/count/1000)*1000)}`:'예산을 골라 주세요.';
    if(budgetNote.textContent!==note)budgetNote.textContent=note;
    syncRange();syncSteps();
  }
  // 단계 머리·고정 줄 요약과 예시 그림에 보내는 초안(datemate:plan-draft). 값이 바뀔 때만 보낸다.
  function areaLabel(){
    const pressed=areaChips.find(item=>item.getAttribute('aria-pressed')==='true');if(pressed)return pressed.dataset.area;
    const name=locationState.origin?.name;if(!name)return '';
    return name.split(' · ')[0].replace(/ 지역 중심$/,'').split(/\s+/).slice(0,3).join(' ');
  }
  function shortDate(value){const text=dateText(value);return text.replace(/ \(.\)$/,'');}
  let lastDraft='';
  function syncSteps(){
    const f=form.elements,area=areaLabel(),free=Boolean(unlimited?.checked);
    const themes=[...form.querySelectorAll('[name=themes]:checked')].length;
    const note=typeof requestRegionNote==='function'?requestRegionNote():null,pick=!area&&note?.kind==='pick'?note.region:'';
    const labels={where:area||(pick?`${pick} · 동네를 골라 주세요`:'지역을 골라 주세요'),when:`${shortDate(f.visit_date.value)} · ${f.start.value}–${f.end.value}`,
      how:[budgetText(f.budget.value,free)+(free?'':' (일행 합계)'),transportText(f.transport.value),themes?`활동 ${themes}개`:''].filter(Boolean).join(' · ')};
    for(const key in labels)if(steps[key].value.textContent!==labels[key])steps[key].value.textContent=labels[key];
    steps.where.section.classList.toggle('is-done',Boolean(area));
    const summary=area?`${area} · ${labels.when}`:pick?`${pick}의 동네를 고르면 바로 추천받을 수 있어요`:'지역을 고르면 바로 추천받을 수 있어요';
    const day=/^\d{4}-(\d{2})-(\d{2})$/.exec(f.visit_date.value),short=area?`${area}${day?` · ${Number(day[1])}/${Number(day[2])}`:''}`:pick?`${pick} 동네를 골라 주세요`:'지역을 골라 주세요';
    if(summaryLong.textContent!==summary)summaryLong.textContent=summary;
    if(summaryShort.textContent!==short)summaryShort.textContent=short;
    syncRegionNote(note,area);
    const draft={region:area||null,date:f.visit_date.value,start:f.start.value,end:f.end.value,budget:free?null:Number(f.budget.value)||null};
    const key=JSON.stringify(draft);
    if(key!==lastDraft){lastDraft=key;document.dispatchEvent(new CustomEvent('datemate:plan-draft',{detail:draft}));}
  }

  // 글에 쓴 시·도 안내(QA-26, app.js requestRegionNote). #parse-notice 아래라 단계가 접혀도 보인다. 단추는 옛 출발지를 비우고
  // '어디서'를 펼쳐 그 시·도의 중심가로 찾는다. other: '…서울 성수에서 찾아요 · [부산에서 찾기]', pick: '…부산의 동네를 골라 주세요'.
  const regionNote=node('p','','request-region-note');regionNote.hidden=true;regionNote.setAttribute('role','status');
  document.getElementById('parse-notice').after(regionNote);
  let regionNoteKey='';
  function syncRegionNote(note,area){
    const key=note?[note.kind,note.region,area].join('|'):'';
    if(key===regionNoteKey)return;
    regionNoteKey=key;regionNote.replaceChildren();regionNote.hidden=!note;
    if(!note)return;
    const other=note.kind==='other',go=button(`${note.region}에서 ${other?'':'동네 '}찾기`,()=>chooseRequestRegion(note.region),'request-region-change');
    const text=other?`글에 쓴 지역(${note.region})과 달라 지금은 ${area||'고른 곳'}에서 찾아요`:`글의 지역 ${withObjectParticle(note.region)} 넣었어요. ‘어디서’에서 ${note.region}의 동네를 골라 주세요`;
    regionNote.append(node('span',text),' · ',go);
  }
  function chooseRequestRegion(name){
    if(!REGION_HUBS[name])return;
    // 지역 change(app.js)가 옛 출발지·결과를 지운다. 포커스는 사라지는 단추 대신 검색 칸으로.
    if(form.elements.region.value!==name||locationState.origin){form.elements.region.value=name;form.elements.region.dispatchEvent(new Event('change',{bubbles:true}));}
    setStep('where',true,true);regionSelect.value=name;refresh();originInput.focus();
    findInRegion(name);
  }

  // 다시 온 사용자는 맨 위 ‘지난번처럼 추천’ 한 번으로 같은 조건(날짜는 오늘)으로 추천받는다.
  function savedText(saved){
    const area=saved.origin.name.split(' · ')[0].replace(/ 지역 중심$/,'');
    return [area,`${saved.start}–${saved.end}`,`${saved.people}명`,budgetText(saved.budget,saved.budget_unlimited),`${saved.count}곳`,transportText(saved.transport)].join(' · ');
  }
  function renderAgain(){
    const saved=LastConditions.load(),known=saved&&[...form.elements.region.options].some(option=>option.value===saved.region);
    again.replaceChildren();again.hidden=!known;if(!known)return;
    const action=button('',()=>useSaved(saved),'primary full again-button');
    action.append(node('strong','지난번처럼 추천'),node('span',savedText(saved),'again-summary'));
    again.append(action,node('p','오늘 날짜로 바로 추천해요. 시작 시각이 지났으면 내일로 맞춰요. 조건을 바꾸려면 아래에서 고르세요.','hint'));
  }
  let savedWait=null;
  // 2027-01-01 점검 QA-50: 전에는 시간·예산·인원·장소 수·이동 수단만 되돌리고 적어 둔 글·테마·활동·날씨·상세 조건은 그대로 보내
  // 단추에 없는 조건이 섞였다('선택한 테마 외의 활동 유형까지 넓혔어요'). 단추에 적힌 조건만 쓰고 나머지는 처음 연 화면의 값(pristine)으로 돌린다.
  // 처음 값은 이 준비가 끝난 때(아래 LastConditions.changed 바로 뒤, 사용자가 만지기 전) 한 번 잰다. 서버 상태를 받은 뒤 생기는 분류 체크(themes·
  // date_subcategory)는 처음에 고른 것이 없다. 적어 둔 글은 지우되 말없이 사라지지 않게 '적어 둔 글 되돌리기'를 둔다(추천이 실패하거나 취소돼도).
  const SAVED_FIELDS=new Set(['mode','region','origin_name','home_name','visit_date','start','end','budget','budget_unlimited','people','count','transport']);
  let pristine=null;
  function snapshotPristine(){
    pristine=new Map();
    for(const el of form.elements)if(el.name&&!SAVED_FIELDS.has(el.name))pristine.set(el,el.type==='checkbox'||el.type==='radio'?el.checked:el.value);
  }
  function resetToPristine(){
    for(const el of form.elements){
      if(!el.name||SAVED_FIELDS.has(el.name))continue;
      const value=pristine?.get(el),check=el.type==='checkbox'||el.type==='radio';
      if(check)el.checked=value===undefined?false:value;
      else if(value!==undefined)el.value=value;
      else if(el.tagName!=='SELECT'&&el.type!=='hidden')el.value='';
    }
    // 분류 고르기는 소분류를 다시 만들고 테마 체크를 모두 끈다(date-categories.js).
    const category=[...(pristine||new Map())].find(([el])=>el.name==='date_category')?.[1]||'콘셉트별';
    if(typeof setDateClassification==='function')setDateClassification(category,'');
    // 글 해석이 넣은 값의 기록(app.js)·고른 테마 안내(theme-cards.js)·지난 결과에서 고정한 장소도 처음으로.
    requestApplied.clear();requestAvoid.clear();locks.clear();
    ThemePresets.forget();
    const banner=document.getElementById('preset-tags');
    if(banner&&banner.getAttribute('aria-label')==='고른 테마로 채운 조건')banner.hidden=true;
    document.querySelectorAll('#curation .curation-card').forEach(card=>card.setAttribute('aria-pressed','false'));
  }
  function offerDream(text){
    if(!text)return;
    const notice=document.getElementById('parse-notice');
    const restore=button('적어 둔 글 되돌리기',()=>{
      const request=form.elements.request;request.value=text;request.dispatchEvent(new Event('input',{bubbles:true}));
      const dream=form.querySelector('.simple-dream');if(dream)dream.open=true;
      notice.textContent='적어 둔 글을 되돌렸어요.';request.focus();
    },'request-restore');
    notice.append(' 적어 둔 글은 이번 추천에 쓰지 않았어요. ',restore);
  }
  function useSaved(saved){
    // 서버가 켜지는 중에 누른 ‘지난번처럼 추천’은 준비되면 그대로 진행한다.
    if(!statusData&&ServerWake.waiting){
      if(!savedWait){toast('서버를 준비하고 있어요. 준비되면 바로 추천할게요.');savedWait=ServerWake.ready().then(()=>{savedWait=null;if(statusData)useSaved(saved);});}
      return;
    }
    if(!ready())return;
    if(document.getElementById('submit-plan').disabled){toast('코스를 찾는 중이에요. 끝난 뒤 다시 눌러 주세요.');return;}
    const dream=form.elements.request.value.trim();
    resetToPristine();
    applyArea(saved.region,saved.origin);
    setValue('visit_date',today());
    for(const name of ['start','end','budget','people','count','transport'])setValue(name,saved[name]);
    setUnlimited(saved.budget_unlimited===true);tier=null;
    // 단추에 적힌 값만 직접 고른 조건이다(값이 같아 이벤트가 나지 않은 칸도 같게 센다).
    FormState.edited.clear();for(const name of ['people','budget','count','transport'])FormState.edited.add(name);
    let note='';
    if(startPassed(saved.start)){setValue('visit_date',dayAfter(1));note=' 오늘은 시작 시각이 지나 내일로 맞췄어요.';}
    whenNote.textContent='';
    refresh();detailSummary();
    document.getElementById('parse-notice').textContent='지난번 조건으로 추천해요.'+note;
    offerDream(dream);
    form.requestSubmit();
  }
  LastConditions.changed=renderAgain;renderAgain();
  snapshotPristine();

  // 다른 화면(테마 카드·지도 창·축제)이 값을 바꾼 뒤에도 칩 상태를 맞춘다.
  for(const type of ['input','change','submit'])form.addEventListener(type,()=>setTimeout(refresh));
  document.addEventListener('click',()=>setTimeout(refresh));
  document.getElementById('dialog').addEventListener('close',()=>setTimeout(refresh));
  refresh();
});
