// 확정 전 후보(가격 확인 단계). 서버가 준 preview_options(안별 이름과 장소)로만 그리는 읽기 전용 카드다.
// 버튼·비용·조건 확인은 넣지 않는다: 저장·공유·장소 바꾸기는 확정된 코스(id)가 있어야 하고, 가격은 아직 확인 중이다.
// 확정되면 결과가 이 카드를 대신하고, 확정 전 후보와 달라진 점(빠짐·자리·순서·이름)이 있으면 결과 위에 적는다.
// 자리: #results 바로 앞(.results-area 의 자식). #results 안에 두면 확정 순간 안내 상자가 줄며 #results 가 통째로 위로 올라가
// 브라우저가 화면 밀림으로 쳤다(2026-12-25 fix/search-shift-1225). 밖에 두면 #results 는 검색 중 비어 있어 밀림으로 치지 않는다.
const PlanPreview={
  options:null,key:'',changes:[],planKey:null,result:null,
  reset(){this.options=null;this.key='';this.changes=[];this.planKey=null;this.result=null;this.remove();},
  remove(){document.querySelector('.results-area > .plan-preview')?.remove();},
  route(places){return places.map(p=>p.name).join(' → ');},
  show(options){
    const key=JSON.stringify(options);if(key===this.key)return false;
    this.key=key;this.options=options;
    const root=document.querySelector('#results');if(!root)return true;
    const box=node('section',undefined,'plan-preview');box.setAttribute('aria-labelledby','plan-preview-title');
    const title=node('h3','확정 전 후보 · 가격 확인 중');title.id='plan-preview-title';
    box.append(title,node('p','가격과 필수 조건을 확인하면 코스가 확정돼요. 확인 뒤 빠지거나 바뀐 후보가 있으면 무엇이 달라졌는지 알려 드려요. 저장·공유·장소 바꾸기는 확정된 뒤에 할 수 있어요.','hint'));
    const list=node('ol',undefined,'plan-preview-list');
    options.forEach((option,i)=>{
      const item=node('li',undefined,'plan-preview-card'),label=node('span',`후보 ${i+1}`,'option-label');
      if(option.purpose)label.append(node('span',' · '+option.purpose,'option-purpose'));
      item.append(label,node('strong',this.route(option.places),'option-route'),node('span','비용 · 가격 확인 중','plan-preview-pending'));
      list.append(item);
    });
    box.append(list);this.remove();root.before(box);
    return true;
  },
  // 확정된 코스와 확정 전 후보를 장소 id 로 맞춰 본다. 달라진 것만 적고, 서버가 알려 주지 않은 이유는 지어내지 않는다.
  compare(result){
    const options=this.options||[],plans=result?.plans||[];this.changes=[];this.result=result;
    this.planKey=plans.map(p=>p.id).join('|');
    const ids=places=>places.map(p=>p.id),set=places=>ids(places).sort().join('|');
    options.forEach((option,i)=>{
      const j=plans.findIndex(plan=>set(plan.places)===set(option.places));
      if(j<0){this.changes.push(`후보 ${i+1}(${this.route(option.places)}) · 최종 코스에서 빠졌어요.`);return;}
      const plan=plans[j],parts=[];
      if(j!==i)parts.push(`코스 ${j+1} 자리로 옮겼어요`);
      if(ids(plan.places).join('|')!==ids(option.places).join('|'))parts.push('방문 순서가 바뀌었어요');
      if((plan.option_purpose||'')!==(option.purpose||''))parts.push(`이름이 ‘${option.purpose||'없음'}’에서 ‘${plan.option_purpose||'없음'}’(으)로 바뀌었어요`);
      if(parts.length)this.changes.push(`후보 ${i+1} · `+parts.join(' · ')+'.');
    });
    if(options.length)plans.forEach((plan,j)=>{if(!options.some(option=>set(option.places)===set(plan.places)))this.changes.push(`코스 ${j+1}(${this.route(plan.places)}) · 가격 확인 뒤 새로 들어온 코스예요.`);});
    return this.changes;
  },
  // renderResults 가 부른다. 이 검색의 결과를 보여 줄 때만(코스를 바꾸거나 다른 결과로 바뀌면 보이지 않음).
  notice(result){
    if(!this.changes.length)return null;
    const current=typeof plans!=='undefined'?plans:[];
    if(current.length?current.map(p=>p.id).join('|')!==this.planKey:result!==this.result)return null;
    const box=node('div',undefined,'plan-preview-changes');
    box.append(node('strong','가격 확인 전에 보여 드린 후보와 달라진 점'));
    const list=node('ul');this.changes.forEach(text=>list.append(node('li',text)));box.append(list);
    return box;
  },
  // 완료 안내(role=status)에 덧붙일 말.
  summary(){return this.changes.length?' · 가격 확인 전 후보와 달라진 점이 있어요':'';},
  // 실패·취소 때: 확정 전 후보를 지우고, 확정되지 않았다는 것을 실패 안내에 함께 적는다.
  abandon(){const shown=!!document.querySelector('.results-area > .plan-preview');this.reset();return shown;}
};
// 서버 단계(app/plan_jobs.py '접수 완료', app/recommendation_service.py '장소 검색' → '코스 구성' → '가격 확인')를 장면의 1·2·3 으로.
// 모르는 단계 이름이면 지금 칸을 그대로 둔다. 뒤로 가지 않는다(같은 검색에서 단계는 앞으로만 간다).
const SEARCH_ROUTE_STEPS={'접수 완료':1,'장소 검색':1,'코스 구성':2,'가격 확인':3};
function searchRouteStep(stage){
  const scene=document.querySelector('#progress .search-route'),step=SEARCH_ROUTE_STEPS[stage];
  if(!scene||!step||Number(scene.dataset.step)>=step)return;
  scene.dataset.step=String(step);
}
// 검색이 끝나지 못한 이유. 실패 화면(showSearchFailure)이 이 값으로 '실제로 할 수 있는 다음 행동'만 보여 준다.
//   resumable  작업 ID 가 남아 있고 상태 조회만 일시적으로 실패했다(또는 기다림이 길어졌다) → 같은 ID 로 이어보기
//   expired    서버가 작업을 찾지 못한다(404·410, 보관 시간 지남) → 같은 조건으로 새로 검색
//   failed     서버가 실패를 확정했다 → 조건을 확인하고 다시 검색
//   cancelled  서버가 취소를 확정했다(사용자 취소 포함) → 조건을 확인하고 다시 검색
//   no_job     첫 생성 요청부터 응답을 받지 못해 ID 가 없다 → 새로 검색(서버에 닿았는지 알 수 없음을 밝힌다)
//   superseded 같은 탭에서 다른 조회(이어보기·새 검색·취소)가 이 조회를 대신했다 → 화면을 건드리지 않는다
function searchError(message,kind,cause){const error=Error(message);error.searchKind=kind;if(cause)error.status=cause.status;return error;}
const PlanSearch={
  key:'datemate-active-search',
  generation:0,
  resuming:null,
  // 축제 구역용 조건(지역·방문일, 고른 축제)도 같은 탭에 함께 남겨 새로고침 뒤 다시 그린다.
  remember(id,festival){try{sessionStorage.setItem(this.key,id);if(festival)sessionStorage.setItem(this.key+'-festival',JSON.stringify(festival));else sessionStorage.removeItem(this.key+'-festival');}catch{}},
  forget(){try{sessionStorage.removeItem(this.key);sessionStorage.removeItem(this.key+'-festival');}catch{}},
  pending(){try{return sessionStorage.getItem(this.key);}catch{return null;}},
  festival(){try{return JSON.parse(sessionStorage.getItem(this.key+'-festival'))||null;}catch{return null;}},
  async wait(id){
    const generation=++this.generation;
    const controller=new AbortController();this.controller=controller;
    const deadline=Date.now()+300000;let failures=0;let seen=null;let shown='';
    PlanPreview.reset();
    while(Date.now()<deadline){
      let state;const asked=Date.now();
      // 긴 폴링: 마지막으로 본 단계를 보내면 서버가 단계가 바뀔 때까지 최대 8초 기다렸다 답한다(app/plan_jobs.py).
      const query=seen===null?'':'?wait=8&stage='+encodeURIComponent(seen);
      try{state=await api('/plan-jobs/'+encodeURIComponent(id)+query,undefined,undefined,{signal:controller.signal});failures=0;}
      catch(error){
        if(generation!==this.generation)throw searchError('검색을 취소했어요.','superseded');
        if([404,410].includes(error.status)){this.forget();throw searchError('이 검색은 서버에서 찾을 수 없어요. 결과 보관 시간이 지났거나 서버가 다시 시작됐어요.','expired',error);}
        // 세 번 연속 실패: 작업 ID 는 지우지 않는다. 서버의 검색은 계속되고 있을 수 있어 같은 ID 로 이어볼 수 있다.
        if(++failures>=3)throw searchError('연결이 끊겨 검색 상태를 받지 못했어요. 서버의 검색은 계속되고 있을 수 있어요.','resumable',error);
        const copy=document.querySelector('#progress .search-progress-copy');
        if(copy)copy.append(node('small','연결을 다시 확인하고 있어요. 검색 요청은 중복하지 않아요.'));
        await new Promise(resolve=>setTimeout(resolve,1500));continue;
      }
      // 취소·다른 조회로 대체된 뒤 늦게 온 응답은 버린다(이전 결과를 되살리지 않는다).
      if(generation!==this.generation)throw searchError('검색을 취소했어요.','superseded');
      if(state.status==='complete'){this.forget();PlanPreview.compare(state.result);PlanPreview.remove();return state.result;}
      if(state.status==='cancelled'){this.forget();throw searchError(state.message,'cancelled');}
      if(state.status==='failed'){this.forget();throw searchError(state.message,'failed');}
      const options=state.preview_options?.length?state.preview_options:null;
      if(options)PlanPreview.show(options);
      // 진행 안내(role=status)는 내용이 바뀔 때만 다시 그린다. 같은 단계의 응답마다 다시 그리면 화면 낭독기가 같은 말을 되풀이한다.
      const copy=document.querySelector('#progress .search-progress-copy');
      const text=JSON.stringify([state.stage,state.message,options?options.length:state.preview||null]);
      if(copy&&(text!==shown||copy.querySelector(':scope>small+small'))){
        shown=text;
        copy.replaceChildren(node('strong',state.stage),node('p',state.message),node('small','장소 검색 → 코스 구성 → 가격 확인 · 사진과 후기는 따로 불러와요.'));
        if(options)copy.append(node('p',`찾은 후보 ${options.length}개를 아래에 먼저 보여 드려요. 가격 확인이 끝나면 확정돼요.`,'candidate-preview'));
        else if(state.preview?.length){const preview=node('div',undefined,'candidate-preview');preview.append(node('strong','찾은 후보 · 최종 확인 후 달라질 수 있어요'));state.preview.forEach((names,i)=>preview.append(node('p',`${i+1}. ${names.join(' → ')}`)));copy.append(preview);}
      }
      // 기다리는 장면(app.js searchRouteScene)을 서버 단계에 맞춘다. 단계가 같으면 건드리지 않는다(진행 안내 아래 그림, aria-hidden).
      searchRouteStep(state.stage);
      // 단계가 바뀌었으면 바로 다음 대기를 건다. 같은 단계로 1초 안에 돌아왔으면(기다려 주지 않는 서버) 전처럼 1초 쉰다.
      const changed=state.stage!==seen;seen=state.stage;
      if(!changed&&Date.now()-asked<1000)await new Promise(resolve=>setTimeout(resolve,1000));
    }
    throw searchError('검색이 오래 걸리고 있어요. 서버의 검색은 계속되고 있을 수 있어요.','resumable');
  },
  async cancel(){
    // 취소: 진행 중인 조회를 끊고, 확정되지 않은 후보 카드도 지운다(취소된 조회는 실패 화면을 거치지 않으므로 여기서 지운다).
    this.generation++;this.controller?.abort();PlanPreview.abandon();
    const id=this.pending();if(!id)return;
    await api('/plan-jobs/'+encodeURIComponent(id),null,'DELETE');
    this.forget();
  }
};
// 같은 탭 새로고침 뒤 방금 본 결과를 다시 보이기(2026-12-25 4차 QA-29). 결과 화면의 코스 id·고른 id 만 sessionStorage 에 두고,
// 다시 열 때 저장된 코스 조회(GET /api/plans/{id}, 만든 브라우저만)로 최신 내용을 받는다(plan-results.js restoreShownPlans). 추천은 다시 만들지 않는다.
// 결과 화면을 떠나면(showPlannerPage·setTab)·새 검색·내 데이터 삭제 때 지운다. 링크로 연 코스(?plan=)는 남기지 않는다.
// 다시 보일 것이 있으면 그릴 때까지 본문을 숨긴다(html.plan-restoring) — 첫 화면이 보였다 바뀌는 화면 밀림 방지, 늦으면 2.5초 뒤 드러낸다.
const PlanRestore={
  key:'datemate-shown-plans',timer:0,
  saved(){try{const value=JSON.parse(sessionStorage.getItem(this.key));return value&&Array.isArray(value.ids)&&value.ids.length?value:null;}catch{return null;}},
  forget(){try{sessionStorage.removeItem(this.key);}catch{}},
  wanted(){return Boolean(this.saved())&&location.hash==='#date-plan'&&!new URLSearchParams(location.search).has('plan')&&!PlanSearch.pending();},
  hold(){if(!this.wanted())return;document.documentElement.classList.add('plan-restoring');this.timer=setTimeout(()=>this.release(),2500);},
  release(){clearTimeout(this.timer);document.documentElement.classList.remove('plan-restoring');},
  sync(){
    const shown=document.body.classList.contains('show-date-plan')&&!document.querySelector('.results-area')?.hidden;
    if(!shown||!plans.length||new URLSearchParams(location.search).has('plan'))return this.forget();
    try{sessionStorage.setItem(this.key,JSON.stringify({ids:plans.map(plan=>plan.id),selected:selected?.id||null}));}catch{}
    PlanMemory.remember();
  },
  // 나중 묶음을 받지 못하면 남긴 것을 둔다(다음 새로고침에 다시). 서버에 없으면(404 등) restoreShownPlans 가 지운다.
  async restore(){
    try{if(!this.wanted())return false;await DatemateLater.need();return await restoreShownPlans(this.saved());}
    catch{return false;}finally{this.release();}
  }
};
PlanRestore.hold();
// 탭을 닫았다 열어도 방금 본 코스로 돌아가기(2027-01-01 점검 QA-49). 위 PlanRestore(12-25 결정 · sessionStorage · 결과 화면을 떠나면 지움)는 그대로 두고,
// 따로 localStorage 에 코스 번호(id)·고른 id·저장 시각만 24시간 둔다 — 장소 이름·주소·네이버 내용은 남기지 않는다(받을 때 서버에서 최신 내용을 받는다).
// 첫 화면은 저절로 바뀌지 않는다: '추천 결과'(header-mode.js)를 누를 때만 reopenLastPlans 가 GET /api/plans/{id}(만든 브라우저만)로 다시 보인다.
// 링크로 연 코스(?plan=)·만든 브라우저가 아닌 코스(can_edit false)는 남기지 않는다. 내 데이터 삭제(privacy-controls.js)가 함께 지운다.
const PlanMemory={
  key:'datemate-last-plans',ttl:24*60*60*1000,
  id:/^[A-Za-z0-9_-]{1,100}$/,
  saved(){
    let value;
    try{value=JSON.parse(localStorage.getItem(this.key));}catch{this.forget();return null;}
    if(value==null)return null;
    const now=Date.now(),ids=value.ids;
    const ok=Array.isArray(ids)&&ids.length>0&&ids.length<=10&&ids.every(id=>typeof id==='string'&&this.id.test(id))&&Number.isFinite(value.at);
    if(!ok||now-value.at>this.ttl||value.at>now+60000){this.forget();return null;}
    return {ids,selected:ids.includes(value.selected)?value.selected:null,at:value.at};
  },
  remember(){
    const own=plans.filter(plan=>plan?.id&&plan.can_edit!==false&&this.id.test(plan.id));
    if(!own.length||new URLSearchParams(location.search).has('plan'))return;
    const chosen=own.some(plan=>plan.id===selected?.id)?selected.id:null;
    try{localStorage.setItem(this.key,JSON.stringify({ids:own.map(plan=>plan.id),selected:chosen,at:Date.now()}));}catch{}
  },
  forget(){try{localStorage.removeItem(this.key);}catch{}}
};
// '추천 결과'를 눌렀고 지금 코스가 없을 때. 'shown'(다시 보임) · 'gone'(서버에 없음 · 만료 — 기록을 지움) · 'failed'(통신 실패 — 기록을 남김) ·
// 'none'(기억한 것 없음) · 'busy'(받는 중에 또 누름 · 그사이 새 검색을 시작함). 결과 화면 코드(나중 묶음)를 먼저 기다린다.
let reopening=null;
function reopenLastPlans(){
  if(reopening)return Promise.resolve('busy');
  const saved=PlanMemory.saved();if(!saved)return Promise.resolve('none');
  reopening=(async()=>{
    try{await DatemateLater.need();return await showRememberedPlans(saved);}
    catch{return 'failed';}
  })().finally(()=>{reopening=null;});
  return reopening;
}
async function createPlanWithProgress(data,festival){
  const generation=PlanSearch.generation;
  let job;
  // 생성 요청은 한 번만 보낸다(재시도하면 서버에 같은 검색이 두 개 생길 수 있다). 응답을 못 받으면 ID 가 없어 이어볼 수 없다.
  try{job=await api('/plan-jobs',data);}
  catch(error){if(error.status&&error.status<500)throw error;throw searchError('검색 요청의 응답을 받지 못했어요. 요청이 서버에 닿았는지 알 수 없어 이어볼 검색이 없어요.','no_job',error);}
  if(generation!==PlanSearch.generation){await api('/plan-jobs/'+encodeURIComponent(job.id),null,'DELETE');throw searchError('검색을 취소했어요.','superseded');}
  PlanSearch.remember(job.id,festival);return PlanSearch.wait(job.id);
}
async function resumePlanSearch(){
  const id=PlanSearch.pending();if(!id||new URLSearchParams(location.search).has('plan'))return;
  // 이어보기 단추를 연달아 눌러도 조회 루프는 하나만 돈다.
  if(PlanSearch.resuming)return PlanSearch.resuming;
  PlanSearch.resuming=resumeOnce(id).finally(()=>{PlanSearch.resuming=null;});
  return PlanSearch.resuming;
}
async function resumeOnce(id){
  const submit=document.querySelector('#submit-plan');submit.disabled=true;
  // 결과 화면 코드(나중 묶음, later-scripts.js)를 먼저 기다린다(그동안 제출 단추는 예전처럼 꺼 둔다 — 이어보기와 새 검색이 겹치지 않게).
  // 받지 못하면 알리고 그만둔다 — 남은 검색 ID 는 그대로라 새로고침하면 다시 이어 본다.
  try{await DatemateLater.need();}catch(error){submit.disabled=false;toast(error.message);return;}
  beginPlanSearch();setTab(false);showPlannerPage(true);
  // 새 추천 때처럼 축제는 코스 검색과 나란히 조회한다. 조건이 남아 있지 않으면 받은 코스의 조건으로 조회한다.
  const festival=PlanSearch.festival();
  try{if(festival)FestivalPanel.restore(festival);}catch{}
  try{
    const result=await PlanSearch.wait(id);plans=result.plans;selected=plans[0]||null;markStopEntrance();
    try{if(!festival&&selected)FestivalPanel.restore(selected.conditions);}catch{}
    renderResults(result);renderDetail();resultsStatus(`검색 복원 완료 · ${plans.length}개 일정`+PlanPreview.summary());
  }catch(error){if(error.searchKind!=='superseded')showSearchFailure(error);}
  finally{submit.disabled=false;window.syncConditionChips?.();document.querySelector('#progress .search-route')?.remove();document.querySelector('#progress').classList.remove('is-searching');document.querySelector('#results').setAttribute('aria-busy','false');}
}
function showSearchFailure(error){
  if(error.searchKind==='superseded')return;
  const kind=error.searchKind,root=document.querySelector('#progress'),form=document.querySelector('#conditions');
  root.classList.remove('is-quiet'); // 실패 안내는 늘 보인다(2026-12-29 점검 F6, plan-results.js resultsStatus)
  root.replaceChildren(node('strong',kind==='cancelled'?'검색을 취소했어요':'검색을 완료하지 못했어요'),node('p',error.message));
  if(PlanPreview.abandon())root.append(node('p','가격 확인 전에 보여 드린 후보는 확정되지 않아 지웠어요.','hint'));
  const again=button('같은 조건으로 다시 검색',()=>form?.requestSubmit(),'primary'),edit=button('조건 확인하고 다시 검색',()=>showPlannerPage(false));
  if(kind==='resumable'&&PlanSearch.pending()){
    // 같은 작업 ID 로 기존 복원 경로를 다시 탄다. 서버에서 이미 끝났으면 결과를 바로 보여 준다. 새 검색 요청은 보내지 않는다.
    const resume=button('이 검색 이어보기',async()=>{resume.disabled=true;await resumePlanSearch();},'primary');
    root.append(node('p','검색을 새로 보내지 않고, 시작한 검색의 결과를 다시 받아 와요.','hint'),resume,edit);
  }else if(kind==='expired')root.append(node('p','같은 조건으로 새로 검색하면 처음부터 다시 찾아요.','hint'),again,edit);
  else if(kind==='no_job')root.append(node('p','다시 검색하면 새 검색을 보내요. 앞 요청이 서버에 닿았더라도 결과는 새 검색으로 받아요.','hint'),again,edit);
  else root.append(edit);
  const count=document.querySelector('#result-count');count.textContent='다시 검색할 수 있어요';count.hidden=false;
}
