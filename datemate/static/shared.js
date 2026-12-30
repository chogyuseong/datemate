'use strict';
// festivals.js 가 쓰는 화면 도구(app.js 의 같은 이름 함수와 같은 동작). 공유 화면은 https 출처 링크만 연다.
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function link(text,url){
  let href=null;try{const u=new URL(String(url||''));if(u.protocol==='https:'&&!u.username&&!u.password)href=u.href;}catch{}
  if(!href)return node('span',text||'출처 주소 없음');
  const a=node('a',text);a.href=href;a.target='_blank';a.rel='noopener noreferrer';return a;
}
(() => {
  const token=location.hash.slice(1), status=document.getElementById('shared-status'), form=document.getElementById('shared-form');
  const list=document.getElementById('shared-places'), state=document.getElementById('shared-state'), dock=document.getElementById('shared-dock');
  const send=document.getElementById('shared-send'), ring=document.getElementById('shared-ring');
  // 의견 종류(서버 app/sharing.py SharedVote 의 값 그대로). 예전 고르기 칸(select)의 '아직 안 정했어요'는 단추를 다시 눌러 고른 것을 풀면 된다(보내지 않음).
  // 2026-12-28 iOS 느낌 개편: 고르기 칸 대신 장소마다 단추 넷(aria-pressed). 고른 값은 숨은 칸(input name=장소 id)에 넣어 FormData 로 읽는다.
  const CHOICES=[['yes','좋아요'],['must','꼭 가고 싶어요'],['neutral','상관없어요'],['no','빼주세요']];
  // 단추 그림(선). 고른 단추는 CSS 가 그림을 채우고 체크 표시(.vote-check)를 보인다 — 색만으로 구분하지 않는다.
  const ICONS={yes:'<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    must:'<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
    neutral:'<circle cx="12" cy="12" r="8.5"/><path class="vote-line" d="M8 12h8"/>',
    no:'<circle cx="12" cy="12" r="8.5"/><path class="vote-line" d="M9 9l6 6M15 9l-6 6"/>',
    check:'<path d="M6 12.5l4 4 8-9"/>'};
  function icon(name,cls){
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('class',cls||'vote-icon');svg.innerHTML=ICONS[name];return svg;
  }
  // 하늘 단계(sky.js): 시각('HH:MM')이 있으면 그날 그 시각의 단계, 없으면 낮.
  let visitDay=null;
  const stageOf=clock=>typeof DatemateSky==='object'&&/^\d{1,2}:\d{2}$/.test(String(clock||''))?DatemateSky.stageAt(visitDay,clock):'day';
  function paintSky(stage){
    const root=document.documentElement;root.dataset.sky=stage;
    const color=getComputedStyle(root).getPropertyValue(`--sky-${stage}-top`).trim(),meta=document.querySelector('meta[name=theme-color]');
    if(meta&&color)meta.content=color;
  }

  // 상태 카드: 무엇이 됐고 다음에 무엇을 하면 되는지. action 은 [글, 주소] 또는 [글, 누를 때 할 일].
  function showState(kind,title,text,action){
    const head=node('h2',title);head.id='shared-state-title';head.tabIndex=-1;
    const mark=node('span',undefined,'shared-state-mark');mark.append(icon(kind==='sent'?'check':'no','shared-state-icon'));
    state.replaceChildren(...(kind==='loading'?[]:[mark]),head,node('p',text));
    if(action){
      const [label,to]=action,go=node(typeof to==='string'?'a':'button',label,'shared-state-action');
      if(typeof to==='string')go.href=to;else{go.type='button';go.onclick=to;}
      state.append(go);
    }
    state.dataset.kind=kind;state.hidden=false;return head;
  }
  function hideState(){state.hidden=true;delete state.dataset.kind;}

  // 개선안 28·34: '아직 안 정했어요'(무응답)는 보내지 않는다. 마지막으로 저장한 의견(saved)과 지금 폼을 비교해,
  // 바꿨지만 아직 전달하지 않은 곳이 있으면 알려 준다(저장 직후 다른 선택을 하고 전달됐다고 착각하지 않게).
  let saved={},total=0,sending=false;
  const dirty=dock.querySelector('.shared-dirty');
  const current=()=>Object.fromEntries([...new FormData(form)].filter(([,value])=>value));
  function showDirty(){
    const now=current(),ids=new Set([...Object.keys(now),...Object.keys(saved)]);
    const changed=[...ids].filter(id=>now[id]!==saved[id]).length;
    dirty.textContent=!Object.keys(saved).length&&!changed?'아직 전달한 의견이 없어요. 원하는 곳만 골라도 돼요.':changed?`바꿨지만 아직 전달하지 않은 곳이 ${changed}곳 있어요. '내 의견 전달하기'를 눌러야 전해져요.`:'전달한 의견과 지금 선택이 같아요.';
    // 진행 표시: 의견을 고른 곳 / 장소 수(고리 그림 + 숫자, 화면 읽기에는 문장으로).
    const picked=Object.keys(now).length;
    ring.querySelector('span').textContent=`${picked}/${total}`;
    ring.setAttribute('aria-label',`${total}곳 중 ${picked}곳에 의견을 골랐어요`);
    ring.style.setProperty('--done',total?String(picked/total):'0');ring.dataset.picked=String(picked);
    if(changed&&state.dataset.kind==='sent')hideState();
    dock.dataset.state=changed?'dirty':Object.keys(saved).length?'saved':'empty';
  }
  // 단추를 누르면 그 장소의 의견을 고르고, 고른 단추를 다시 누르면 푼다(아직 안 정함).
  list.addEventListener('click',event=>{
    const button=event.target.closest('button[data-choice]');if(!button)return;
    const group=button.closest('[role=group]'),input=group.querySelector('input'),on=button.getAttribute('aria-pressed')!=='true';
    input.value=on?button.dataset.choice:'';
    for(const other of group.querySelectorAll('button[data-choice]'))other.setAttribute('aria-pressed',String(on&&other===button));
    showDirty();
  });

  // 응답 없이 실패한 fetch(연결 끊김 'Failed to fetch', 시간 초과 'signal timed out')는 브라우저 원문 대신 코스 화면과 같은
  // 한국어 문구로(http-client.mjs, 2026-11-25 운영 QA 덧붙임). status 를 붙이지 않아 서버 깨우기(server-wake.js)는 전처럼 다시 묻는다.
  async function noAnswer(cause){
    // 문구 모듈마저 받지 못했으면(첫 화면 직후 끊김) 짧은 한국어 문구로 대신한다.
    const texts=await httpClient.catch(()=>({}));
    const timedOut=cause?.name==='TimeoutError'||cause?.name==='AbortError';
    const text=(timedOut?texts.TIMEOUT_ERROR_TEXT:texts.NETWORK_ERROR_TEXT)||'서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.';
    const error=Error(text);error.network=!timedOut;error.cause=cause;return error;
  }
  async function request(path,body,timeout=15000){
    let response;
    try{response=await fetch(path,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(timeout)});}
    catch(cause){throw await noAnswer(cause);}
    let data;try{data=await response.json();}catch{const error=Error('연결하지 못했어요.');error.status=response.status;error.unreadable=true;throw error;}
    if(!response.ok){const error=Error(data.detail||'연결하지 못했어요.');error.status=response.status;throw error;}return data;
  }

  function placeCard(place,index,places){
    const article=document.createElement('article'),card=node('div',undefined,'shared-card'),head=node('div',undefined,'shared-card-head');
    article.className='shared-stop';article.style.setProperty('--k',String(index));
    // 레일: 이 장소 도착 시각의 하늘 색에서 다음 장소 도착(마지막이면 이 장소를 떠나는 시각)의 하늘 색으로.
    article.style.setProperty('--rail-from',`var(--sky-${stageOf(place.arrival)}-rail)`);
    article.style.setProperty('--rail-to',`var(--sky-${stageOf(places[index+1]?.arrival||place.departure)}-rail)`);
    head.append(node('h2',place.name));
    if(place.category)head.append(node('span',place.category,'shared-kind'));
    // 주소가 없는 장소는 시각만 적는다(예전에는 '14:26 ~ 15:26 · null' 로 보였다). 서버도 빈 글로 보내지만(app/sharing.py) 옛 응답·캐시에 대비해 여기서도 거른다.
    card.append(head,node('p',`${place.arrival} ~ ${place.departure}`+(place.address?` · ${place.address}`:''),'shared-when'));
    if(typeof isNaverResult==='function'&&isNaverResult(place))card.append(naverAttribution('지역 검색',place.source));
    const group=node('div',undefined,'shared-vote');group.setAttribute('role','group');group.setAttribute('aria-label',place.name+'에 대한 의견');
    const input=document.createElement('input');input.type='hidden';input.name=place.id;input.value=CHOICES.some(([value])=>value===saved[place.id])?saved[place.id]:'';
    group.append(input);
    for(const [value,label] of CHOICES){
      const button=node('button',undefined,'shared-choice');button.type='button';button.dataset.choice=value;button.setAttribute('aria-pressed',String(input.value===value));
      button.append(icon(value),node('span',label),icon('check','vote-check'));group.append(button);
    }
    card.append(group);article.append(card);return article;
  }

  if(!token){
    // 주소의 # 뒤(공유 열쇠)가 없다: 메신저가 링크를 자르거나 주소만 옮겨 적은 경우. 서버에 묻지 않는다.
    status.textContent='공유 링크 주소가 끝까지 열리지 않았어요.';
    showState('missing','링크 주소가 잘렸어요','받은 링크 전체가 그대로 열렸는지 확인해 주세요. 주소 끝의 # 뒤까지 있어야 코스가 열려요. 다시 열어도 안 되면 보낸 사람에게 링크를 다시 부탁해 주세요.',['데이트메이트 처음 화면으로','/']);
    return;
  }
  showState('loading','코스를 불러오고 있어요','잠시만 기다려 주세요.');
  // 잠든 서버가 켜지는 동안에는 다시 물으며 안내를 보여 준다(server-wake.js).
  ServerWake.load(timeout=>request('/api/shared-plan',undefined,timeout)).then(data=>{
    hideState();
    status.textContent=data.notice;
    const places=data.places||[];
    visitDay=data.festival_search?.visit_date||null;total=places.length;saved={...(data.my_choices||{})};
    paintSky(stageOf(places[0]?.arrival));
    // 운영 시간에 맞춰 고정한 축제(이름·시각·자리만 공유된다). 의견을 고르는 장소 칸(article)이 아니라 장소 앞(저녁 축제면 장소 뒤,
    // 코스 중간 축제면 after 번째 장소 뒤)의 section 이다.
    const visit=data.festival_visit,last=visit?.position==='last';
    const middle=visit?.position==='middle'&&Number.isInteger(visit.after)&&visit.after>=0&&visit.after<places.length-1?visit.after:null;
    function festivalBlock(){
      const block=node('section',undefined,'shared-festival-visit'+(last?' last':middle!==null?' middle':''));
      block.setAttribute('aria-label',last?'코스 끝에 둔 축제 방문':middle!==null?'코스 중간에 둔 축제 방문':'코스 맨 앞에 고정한 축제 방문');
      // apart: 만든 코스에 나중에 넣은 축제(행사장이 출발지가 아님, app/sharing.festival_visit). 돌아오는 게 아니라 가는 것이다.
      const text=last?`장소를 둘러본 뒤 행사장으로 ${visit.apart?'가서':'돌아와'} 축제로 마무리해요.`:middle!==null?`${withObjectParticle(places[middle].name)} 둘러본 뒤 행사장에 들러 축제를 보고 다음 장소로 이동해요.`:'축제를 먼저 들른 뒤 아래 장소로 이동해요.';
      block.append(node('h2',`${visit.title} · ${visit.arrival}~${visit.departure}`),node('p',text+' 개최·운영 시간은 방문 전 주최 측 안내를 확인해 주세요.','hint'));
      list.append(block);
    }
    if(visit&&!last&&middle===null)festivalBlock();
    for(const [index,place] of places.entries()){
      list.append(placeCard(place,index,places));
      if(index===middle)festivalBlock();
    }
    if(visit&&last)festivalBlock();
    form.hidden=false;dock.hidden=false;showDirty();
    // 좁은 화면에서 아래에 떠 있는 전달 막대의 높이 — 본문 끝 여백과 포커스 이동 여백(shared.css --dock-h)이 막대에 가리지 않게.
    if(typeof ResizeObserver==='function')new ResizeObserver(()=>document.documentElement.style.setProperty('--dock-h',dock.offsetHeight+'px')).observe(dock);
    // 코스의 지역·방문일(공유되는 정보는 이 둘뿐)로 그날 축제를 보여 준다. 실패해도 의견 전달에는 영향이 없다.
    if(data.festival_search){
      try{FestivalPanel.readOnly=true;FestivalPanel.load({region:data.festival_search.region,visit_date:data.festival_search.visit_date});}catch{}
    }
  }).catch(error=>{
    status.textContent=error.message;
    // 404: 만료·취소·없는 링크(서버는 셋을 나누지 않는다 — app/sharing.resolve). 그 밖은 연결·서버 문제라 다시 시도할 수 있다.
    if(error.status===404)showState('expired','이 링크는 더 열 수 없어요','링크는 발급 후 24시간 동안 열 수 있고, 보낸 사람이 공유를 취소하면 바로 닫혀요. 코스를 보낸 사람에게 새 링크를 부탁해 주세요.',['데이트메이트 처음 화면으로','/']);
    else showState('failed','코스를 불러오지 못했어요','인터넷 연결을 확인하고 다시 시도해 주세요. 링크는 그대로 써도 돼요.',['다시 시도',()=>location.reload()]);
  });
  form.onsubmit=async event=>{
    // 보내는 동안 단추를 disabled 로 두지 않는다 — 포커스가 문서 처음으로 튀어 키보드 사용자가 자리를 잃는다. 대신 두 번 보내기만 막는다.
    event.preventDefault();if(sending)return;
    const choices=current();
    if(!Object.keys(choices).length){
      status.textContent='한 곳 이상 의견을 골라 주세요. 고르지 않은 곳은 아직 안 정한 것으로 남아요.';dirty.textContent=status.textContent;dock.dataset.state='ask';
      list.querySelector('button[data-choice]')?.focus();return;
    }
    sending=true;send.setAttribute('aria-busy','true');dock.dataset.state='sending';
    try{
      await request('/api/shared-plan/vote',{choices});saved=choices;showDirty();
      status.textContent='의견을 전달했어요. 코스를 만든 사람이 두 사람의 취향으로 다시 계산할 수 있어요.';
      const head=showState('sent','의견을 전달했어요',"만든 사람이 자기 코스의 '둘이 함께 코스 고르기'에서 의견을 보고, 두 사람의 취향으로 다시 계산할 수 있어요. 마음이 바뀌면 다시 골라 전달하면 돼요.",['나도 코스 만들어 보기','/']);
      // 아래에 떠 있는 단추로 보냈다면(좁은 화면) 완료 카드가 화면 위쪽 밖에 있다 — 그 카드로 옮겨 보여 준다.
      if(getComputedStyle(dock).position==='fixed'){head.focus({preventScroll:true});state.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
    }catch(error){
      status.textContent=error.message;dock.dataset.state='failed';
      dirty.textContent='전달하지 못했어요. '+error.message;
      showState('unsent','아직 전달되지 않았어요','고른 의견은 이 화면에 그대로 있어요. 연결을 확인하고 \'내 의견 전달하기\'를 다시 눌러 주세요.');
    }finally{sending=false;send.removeAttribute('aria-busy');}
  };
})();
