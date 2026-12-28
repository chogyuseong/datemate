/* 주소 입력과 선택 좌표를 분리해 주소만 바꾼 채 이전 좌표로 제출되는 것을 막는다. */
const locationState={origin:null,home:null};
let locationMap=null;
function mountLocationFields(){
  for(const kind of ['origin','home']){
    const host=document.getElementById(kind+'-location');
    const title=kind==='origin'?'데이트할 지역':'귀가지';
    const label=node('label',title),selectedInput=node('input');
    selectedInput.name=kind+'_name';selectedInput.readOnly=true;
    selectedInput.value=locationState[kind]?.name||'';
    selectedInput.placeholder=kind==='home'?'아직 고르지 않았어요 · 눌러서 주소 검색이나 지도로 고르기':'주소 검색 또는 지도에서 선택하세요';
    label.append(selectedInput);
    // 귀가지 칸은 직접 쓰는 칸이 아니다(읽기 전용). 칸처럼 보여 눌러 보는 사람이 많아, 누르거나 Enter 를 치면 고르는 창을 연다(2026-11-24 사용자 피드백).
    if(kind==='home'){
      selectedInput.addEventListener('click',()=>openLocationPicker(kind));
      selectedInput.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();openLocationPicker(kind);}});
    }
    // 데이트할 지역은 조건 화면이 이 칸을 바로 검색하는 칸으로 바꾸고(simple-form.js), 이 버튼은 지도에서 고를 때 쓴다.
    host.append(label,button(kind==='origin'?'지도에서 고르기':'주소 검색 · 지도에서 선택',()=>openLocationPicker(kind),'secondary full'));
  }
}
function selectedLocation(kind){
  const point=locationState[kind];
  if(!point)throw Error(kind==='origin'?'데이트할 지역을 동네 칩·검색·지도에서 골라 주세요.':'귀가지를 주소 검색 또는 지도에서 선택해 주세요.');
  return {...point};
}
function clearLocationsForMode(){
  locationState.origin=form.elements.mode.value==='demo'?{name:'데모 출발점',lat:37.575,lon:126.985}:null;
  locationState.home=null;
  for(const kind of ['origin','home'])form.elements[kind+'_name'].value=locationState[kind]?.name||'';
}
async function openLocationPicker(kind){
  // 대화창(place-dialog.js openDialog)과 지도(maps.js)는 나중 묶음이다(later-scripts.js). 아직이면 기다리고, 받지 못했으면 알린다(다시 누르면 다시 받는다).
  try{await DatemateLater.need();}catch(error){toast(error.message);return;}
  if(locationMap){locationMap.remove();locationMap=null;}
  const title=kind==='origin'?'데이트할 지역':'귀가지';
  const root=openDialog(title+' 선택');
  $('#dialog').classList.add('location-dialog');
  // 휴대폰은 아래 시트, 손잡이에서만 끌어 닫는다(지도 위 끌기는 지도 이동). 닫기 단추·Esc 는 그대로.
  addSheetGrab($('#dialog'));
  const content=node('div',undefined,'location-body');
  const footer=node('div',undefined,'location-footer');
  const searchForm=node('form',undefined,'location-search');
  // 칸 이름은 화면 읽기용(지도를 크게).
  const label=node('label'),query=node('input');label.append(node('span','도로명 주소 또는 지번 주소','visually-hidden'));
  query.placeholder='예: 부산 해운대구 해운대로 264';query.enterKeyHint='search';query.maxLength=200;query.required=true;query.minLength=2;
  label.append(query);const searchButton=node('button','주소 검색','primary');searchForm.append(label,searchButton);
  const message=node('p',kind==='origin'?'데이트할 지역의 주소를 검색하거나 지도에서 선택하세요. 선택한 위치가 코스의 시작 기준이 됩니다.':'주소를 검색하거나 지도를 움직여 원하는 위치를 선택하세요.','hint visually-hidden');message.setAttribute('role','status');
  // 처음 안내는 화면 읽기용, 다음 안내(검색·오류)는 보인다(show).
  const show=text=>{message.textContent=text;message.classList.remove('visually-hidden');};
  const results=node('div',undefined,'location-results');
  const canvas=node('div',undefined,'location-map');canvas.id='location-map';canvas.setAttribute('aria-label',title+' 선택 지도');
  const picked=node('p','위치를 선택하면 아래 버튼으로 확정할 수 있어요.','location-picked');picked.setAttribute('aria-live','polite');
  const confirm=button(kind==='origin'?'이 지역에서 데이트하기':'이 위치를 귀가지로 사용',()=>{
    if(!candidate||confirm.disabled)return;
    locationState[kind]={name:candidate.name,lat:candidate.lat,lon:candidate.lon};form.elements[kind+'_name'].value=candidate.name;
    // 장소 이름으로 찾은 결과(네이버 지역 검색)는 받은 시각을 들고 간다(form-state.js NaverDeviceRetention, 기기 보관 24시간).
    if(NaverDeviceRetention.isNaver(candidate))Object.assign(locationState[kind],{naver_at:candidate.naver_at,naver_query:candidate.naver_query});
    if(kind==='origin'){
      // change 이벤트를 보내지 않는다. 보내면 방금 고른 출발지가 초기화된다.
      const region=candidate.region||regionFromAddress(candidate.name);
      if(region)form.elements.region.value=region;
    }
    $('#dialog').close();toast((kind==='origin'?'데이트할 지역을':'귀가지를')+' 선택했습니다.');
  },'primary full');confirm.disabled=true;
  // 지도 선택 좌표의 시·도를 확인하지 못하면 직접 고르게 한다(서울로 조용히 남기지 않음).
  const regionBox=node('label','시·도 직접 선택','location-region'),regionSelect=node('select');
  regionSelect.name='location_region';regionSelect.append(new Option('시·도를 선택하세요',''));
  for(const region of new Set(Object.values(REGION_ALIASES)))regionSelect.append(new Option(region,region));
  regionBox.append(regionSelect);regionBox.hidden=true;
  regionSelect.onchange=()=>{
    if(!candidate||!regionSelect.value)return;
    candidate={...candidate,name:regionSelect.value+' · 지도에서 선택',region:regionSelect.value};
    picked.textContent='선택한 위치: '+candidate.name;confirm.disabled=false;
  };
  // 「내 위치 찾기」: 지도 오른쪽 아래 그림 + 글 알약(확대 단추·저작권 표시와 안 겹침). 찾으면 파란 점·오차 원(showMe).
  // 지도 상자(canvas) 밖의 형제라 지도 라이브러리가 상자 안을 바꿔도 남고, 누름이 지도 누름(지도에서 선택)으로 가지 않는다.
  const mapBox=node('div',undefined,'location-map-box'),locate=button('',()=>findMe(),'location-locate');
  locate.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5" fill="currentColor"/></svg>';
  locate.append(node('span','내 위치 찾기','location-locate-text'));locate.title='내 위치 찾기';
  // 안내는 아래 고정 줄 맨 위 — 스크롤 영역에 두면 휴대폰에서 가려졌다(QA-43).
  const locateStatus=node('p','','hint location-locate-status');locateStatus.setAttribute('role','status');
  mapBox.append(canvas,locate);
  content.append(searchForm,message,results,mapBox);
  footer.append(picked,regionBox,confirm);
  let candidate=null,marker=null,map=null,naverMap=null,naverMarker=null,regionCheck=0;
  const previous=locationState[kind]||locationState.origin||{lat:37.5665,lon:126.978};
  function choose(point,recenter=true){
    regionCheck++;regionBox.hidden=true;regionSelect.value='';
    candidate={name:point.name,lat:Number(point.lat),lon:Number(point.lon),region:regionFromAddress(point.name)};
    if(point.place_name)candidate=NaverDeviceRetention.mark(candidate,'local',point.received_at);
    picked.textContent='선택한 위치: '+candidate.name;confirm.disabled=false;
    if(map){if(marker)marker.setLatLng([candidate.lat,candidate.lon]);else marker=L.circleMarker([candidate.lat,candidate.lon],{radius:10,color:getComputedStyle(document.documentElement).getPropertyValue('--brand-ink').trim()||'#C61B49',fillColor:'#fff',fillOpacity:1,weight:3}).addTo(map);if(recenter)map.setView([candidate.lat,candidate.lon],17,{animate:false});}
    if(naverMap){const coord=new naver.maps.LatLng(candidate.lat,candidate.lon);if(naverMarker)naverMarker.setPosition(coord);else naverMarker=new naver.maps.Marker({map:naverMap,position:coord});if(recenter)naverMap.setCenter(coord);}
  }
  function pickOnMap(lat,lon){
    choose({name:'지도에서 선택한 '+title,lat,lon},false);
    // 귀가지는 시·도를 바꾸지 않는다.
    if(kind==='origin')resolveRegion(candidate);
  }
  // suffix: 이름 뒤에 붙일 말(지도 누름 ' · 지도에서 선택', 내 위치 ' · 현재 위치' — 조건 화면 현재 위치 칩과 같은 이름).
  async function resolveRegion(point,suffix=' · 지도에서 선택'){
    const token=++regionCheck,current=()=>token===regionCheck&&canvas.isConnected&&$('#dialog').open;
    confirm.disabled=true;picked.textContent='선택한 위치의 시·도를 확인하고 있어요…';
    let data=null;
    for(let attempt=0;attempt<3&&!data;attempt++){
      try{data=await api('/locations/region',{lat:point.lat,lon:point.lon});}
      catch(error){if(error.status!==429)break;await new Promise(resolve=>setTimeout(resolve,1100));}
      if(!current())return;
    }
    if(!current())return;
    if(data?.status==='ok'&&data.region){
      candidate={...point,name:(data.label||data.region)+suffix,region:data.region};
      picked.textContent='선택한 위치: '+candidate.name;confirm.disabled=false;return;
    }
    candidate={...point,region:null};
    picked.textContent=data?.message||'선택한 위치의 시·도를 확인하지 못했어요. 시·도를 직접 골라 주세요.';
    regionSelect.value='';regionBox.hidden=false;
  }
  // '지도 중심을 선택'(키보드 방법)과 짧은 안내는 아래 고정 줄 한 줄. 키보드 설명은 aria-describedby.
  const centerButton=button('지도 중심을 선택',()=>{
    const center=naverMap?naverMap.getCenter():map?.getCenter();
    if(center)pickOnMap(naverMap?center.lat():center.lat,naverMap?center.lng():center.lng);
  },'secondary location-center');
  const tools=node('div',undefined,'location-tools'),howTo=node('p','지도를 눌러 골라도 돼요.','hint location-howto');
  const keys=node('span','키보드로 지도를 이동한 뒤 이 단추로 지도 가운데를 고를 수 있어요.','visually-hidden');keys.id='location-center-help';
  centerButton.setAttribute('aria-describedby',keys.id);
  tools.append(centerButton,howTo,keys);
  footer.prepend(tools);footer.prepend(locateStatus);
  // 파란 점 + 오차 원(모르면 원 없음), 다시 찾으면 바꿔 그린다.
  let meLayers=[];
  function showMe(lat,lon,meters){
    const blue=getComputedStyle(document.documentElement).getPropertyValue('--map-me').trim()||'#0A7AFF',known=Number.isFinite(meters)&&meters>0;
    for(const layer of meLayers)layer.setMap?layer.setMap(null):layer.remove();
    meLayers=[];
    if(map){
      if(known)meLayers.push(L.circle([lat,lon],{radius:meters,color:blue,weight:1,opacity:.5,fillColor:blue,fillOpacity:.12,interactive:false}).addTo(map));
      meLayers.push(L.circleMarker([lat,lon],{radius:7,color:'#fff',weight:3,fillColor:blue,fillOpacity:1,interactive:false,className:'location-me'}).addTo(map));
    }
    if(naverMap){
      const at=new naver.maps.LatLng(lat,lon);
      if(known)meLayers.push(new naver.maps.Circle({map:naverMap,center:at,radius:meters,strokeColor:blue,strokeWeight:1,strokeOpacity:.5,fillColor:blue,fillOpacity:.12,clickable:false}));
      meLayers.push(new naver.maps.Marker({map:naverMap,position:at,clickable:false,icon:{content:'<span class="location-me-dot"></span>',anchor:new naver.maps.Point(10,10)}}));
    }
  }
  function moveMap(lat,lon,zoom){
    if(map)map.setView([lat,lon],zoom,{animate:false});
    if(naverMap){naverMap.setCenter(new naver.maps.LatLng(lat,lon));naverMap.setZoom?.(zoom);}
  }
  // 내 위치: 읽기·안내 글·기준값은 조건 화면의 현재 위치 칩과 같다(simple-form.js readCurrentPosition, 1km·20km).
  // 1km 이내는 그곳을 선택, 1–20km 는 선택하되 오차를 알림, 20km 초과·정확도 모름은 지도만 옮기고 직접 누르게 한다. 확정은 아래 단추로(바로 적용하지 않는다).
  // 출발지는 지도 누름과 같은 시·도 확인(resolveRegion)을 거치고, 귀가지는 시·도를 바꾸지 않는다. 실패하면 창 안에 알리고 앞서 고른 위치는 그대로 둔다.
  // 찾는 동안 다른 곳을 고르거나(choose 가 regionCheck 를 올린다) 창을 닫으면 늦게 온 위치는 버린다.
  async function findMe(){
    if(locate.disabled)return;
    if(!navigator.geolocation){locateStatus.textContent='이 브라우저에서는 현재 위치를 쓸 수 없어요. 주소를 검색하거나 지도를 눌러 골라 주세요.';return;}
    // 지금 진행 중인 시·도 확인은 건드리지 않는다(실패하면 앞서 고른 위치가 그대로 남아야 한다).
    const turn=regionCheck,current=()=>turn===regionCheck&&canvas.isConnected&&$('#dialog').open;
    locate.disabled=true;locateStatus.textContent='내 위치를 찾고 있어요…';
    try{
      let position;
      try{position=await readCurrentPosition(()=>{if(current())locateStatus.textContent=LOCATION_RETRY;});}
      catch(error){if(current())locateStatus.textContent=error.message+' 주소를 검색하거나 지도를 눌러 골라 주세요.';return;}
      if(!current())return;
      const lat=position.coords.latitude,lon=position.coords.longitude,meters=Number(position.coords.accuracy),known=Number.isFinite(meters);
      showMe(lat,lon,meters);
      if(!known||meters>ROUGH_LIMIT_METERS){
        moveMap(lat,lon,13);
        locateStatus.textContent=known?`대략적인 위치예요(오차 ${distanceText(meters)}). 오차가 너무 커서 이 위치로 정하지 않고 지도만 옮겼어요. 맞는 곳을 지도를 눌러 골라 주세요.`
          :'위치의 정확도를 알 수 없어 지도만 내 위치 근처로 옮겼어요. 맞는 곳을 지도를 눌러 골라 주세요.';
        return;
      }
      choose({name:kind==='origin'?'현재 위치':'현재 위치의 '+title,lat,lon});
      if(kind==='origin')resolveRegion(candidate,' · 현재 위치');
      locateStatus.textContent=meters<=PRECISE_METERS?'지도를 내 위치로 옮기고 선택했어요. 맞으면 아래 단추로 정해 주세요.'
        :`대략적인 위치예요(오차 ${distanceText(meters)}). 지도를 옮기고 선택했어요. 다르면 지도를 눌러 다시 골라 주세요.`;
    }finally{locate.disabled=false;}
  }
  root.append(content,footer);
  searchForm.onsubmit=async event=>{
    event.preventDefault();searchButton.disabled=true;results.replaceChildren();message.classList.remove('visually-hidden');message.textContent='주소를 검색하고 있어요…';
    // 새 질의: 앞서 지역 검색으로 고른 출발지를 이 브라우저(지난번처럼 추천)에서 지운다(특약 1.4, form-state.js).
    LastConditions.newQuery('local');
    try{
      const data=await api('/locations/search',{query:query.value.trim()}),at=Date.now();
      if(!canvas.isConnected||!$('#dialog').open)return;
      message.textContent=data.message||'검색 결과에서 원하는 주소를 선택하세요. 도로명 주소를 우선 표시합니다.';
      // 장소 이름으로 찾은 결과(네이버 지역 검색)는 받은 순서 그대로 '네이버 검색결과' 블록 하나에 담는다(naver-attribution.js naverResultBlock).
      // 주소 검색(네이버 Maps 지오코딩) 결과는 검색 API 결과가 아니라 블록 없이 그린다.
      const local=data.results.some(found=>found.place_name);
      const block=local?naverResultBlock('지역 검색','https://map.naver.com/p/search/'+encodeURIComponent(query.value.trim()),{tag:'div',className:'location-naver-block'}):null;
      const target=block?block.body:results;
      if(block)results.append(block);
      // 네이버 블록이 있으면 블록 바로 위 우리 안내(message)는 보이지 않게(화면 읽기용으로만) 한다 — 네이버 답 2-2 앞 삽입(2026-11-26).
      message.classList.toggle('visually-hidden',Boolean(block));
      // 블록 안 항목에는 API 가 준 값만: 장소 이름·도로명 주소·지번 주소(우리 꼬리표 '지번: '은 붙이지 않는다 — 2-1 중간 삽입).
      for(const found of data.results){const point={...found,received_at:at};const option=button('',()=>choose(point),'location-result');if(point.place_name){option.append(node('strong',point.place_name));if(point.road_address)option.append(node('span',point.road_address,'location-result-address'));if(point.jibun_address&&point.jibun_address!==point.road_address)option.append(node('span',point.jibun_address,'hint'));}else{option.append(node('strong',point.road_address||point.name));if(point.jibun_address)option.append(node('span','지번: '+point.jibun_address,'hint'));}target.append(option);}
    }catch(error){message.textContent=error.message;}finally{searchButton.disabled=false;}
  };
  // 키가 있으면 네이버 지도를 우선 사용하고, 없거나 로딩 실패면 공개 지도 사용.
  if(statusData?.map_js_key){try{
    await loadNaverMaps(statusData.map_js_key);
    if(!canvas.isConnected||!$('#dialog').open)return;
    naverMap=new naver.maps.Map(canvas,{center:new naver.maps.LatLng(previous.lat,previous.lon),zoom:15});
    naver.maps.Event.addListener(naverMap,'click',event=>pickOnMap(event.coord.lat(),event.coord.lng()));
  }catch{show('네이버 지도에 연결하지 못해 OpenStreetMap 지도를 사용합니다.');}}
  // 공개 지도(Leaflet)는 여기서 처음 불러온다. 받지 못하면 지도 없이 주소 검색만 쓴다.
  if(!naverMap&&!await loadLeaflet().then(()=>true,()=>false)){
    show('지도를 불러오지 못했어요. 주소 검색을 이용해 주세요.');
    // 지도가 없으면 내 위치 단추를 지도 자리 대신 아래 줄에 둔다(위치 선택은 그대로 된다).
    locate.classList.add('is-inline');centerButton.before(locate);
  }
  else if(!naverMap&&canvas.isConnected&&$('#dialog').open){
    map=L.map(canvas,{scrollWheelZoom:false,zoomAnimation:false,fadeAnimation:false,markerZoomAnimation:false}).setView([previous.lat,previous.lon],15);locationMap=map;
    const credit=document.createElement('a');credit.href='https://www.openstreetmap.org/copyright';credit.target='_blank';credit.rel='noopener';credit.textContent=statusData?.map_tile_attribution||'© OpenStreetMap contributors';
    const tiles=L.tileLayer(statusData?.map_tile_url||'https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:credit.outerHTML}).addTo(map);
    tiles.on('tileerror',()=>show('지도 이미지를 불러오지 못했습니다. 네트워크를 확인하거나 주소 검색을 이용하세요.'));
    map.on('click',event=>pickOnMap(event.latlng.lat,event.latlng.lng));
    requestAnimationFrame(()=>{if(locationMap===map&&canvas.isConnected&&$('#dialog').open)map.invalidateSize();});
  }
  if(locationState[kind])choose(locationState[kind],false);
  if(statusData&&!statusData.geocoding_available)show('주소 검색은 네이버 Maps 키 설정 후 사용할 수 있습니다. 지금은 지도에서 선택해 주세요.');
}

// 시트 손잡이: 110px 넘게 끌어 내리면 닫고, 덜 내리면 돌아간다.
function addSheetGrab(dialog){
  if(dialog.querySelector(':scope > .location-grab'))return;
  const grab=node('div',undefined,'location-grab');grab.setAttribute('aria-hidden','true');
  let from=null;
  grab.addEventListener('pointerdown',event=>{from=event.clientY;grab.setPointerCapture(event.pointerId);dialog.classList.add('is-dragging');});
  grab.addEventListener('pointermove',event=>{if(from!==null)dialog.style.transform=`translateY(${Math.max(0,event.clientY-from)}px)`;});
  const end=event=>{
    if(from===null)return;
    const moved=event.clientY-from;from=null;dialog.classList.remove('is-dragging');dialog.style.transform='';
    if(event.type==='pointerup'&&moved>110)dialog.close();
  };
  grab.addEventListener('pointerup',end);grab.addEventListener('pointercancel',end);
  dialog.prepend(grab);
}
document.getElementById('dialog').addEventListener('close',()=>{
  document.getElementById('dialog').querySelector(':scope > .location-grab')?.remove();
  document.getElementById('dialog').classList.remove('location-dialog');
  if(locationMap){locationMap.remove();locationMap=null;}
});
