(() => {
  const section = document.createElement('section');
  // privacy-controls: 인쇄할 때 숨긴다(style.css @media print).
  section.className = 'panel privacy-controls';
  const title = document.createElement('h2');
  title.textContent = '내 데이터 관리';
  const description = document.createElement('p');
  description.textContent = '이 브라우저에서 만든 일정, 대화, 후기, 의견과 피드백, ‘지난번처럼 추천’용으로 남긴 조건, ‘추천 결과’로 다시 열 수 있게 24시간 기억한 코스 번호를 삭제할 수 있어요. 삭제하면 복구할 수 없으며, 별도 백업이나 외부 서비스 기록은 포함되지 않아요.';
  const retention = document.createElement('p');
  retention.className = 'hint';
  retention.textContent = '90일 동안 이용이 없으면 이 브라우저에서 저장한 일정·대화·의견이 자동으로 삭제돼요. 다른 사람에게 공개된 후기는 작성자 연결만 끊고 남겨 둬요.';
  const action = document.createElement('button');
  action.type = 'button';
  action.className = 'secondary';
  action.textContent = '이 브라우저의 저장 데이터 삭제';
  const result = document.createElement('p');
  result.setAttribute('role', 'status');
  action.onclick = async () => {
    if (!confirm('이 브라우저에서 만든 일정·대화·후기 등을 모두 삭제할까요? 복구할 수 없습니다.')) return;
    action.disabled = true;
    // ‘지난번처럼 추천’용으로 이 브라우저에 남긴 조건과 기억한 코스 번호(plan-progress.js PlanMemory)도 함께 지운다.
    LastConditions.forget();
    PlanMemory.forget();
    try {
      await api('/me/data', null, 'DELETE');
      PlanSearch.forget();
      PlanRestore.forget();
      location.replace('/');
    } catch (error) {
      result.textContent = error.message;
      action.disabled = false;
    }
  };
  section.append(title, description, retention, action, result);
  // 2026-12-25 화면 개편: 홈 본문 맨 아래 카드였던 것을 바닥글 '내 데이터 관리' 단추로 여는 대화상자로 옮겼다(내용·삭제 동작은 그대로).
  // 닫기: Esc·닫기 단추·바깥 누르기. 닫으면 연 단추로 포커스를 돌려준다.
  const dialog = document.createElement('dialog');
  dialog.className = 'privacy-dialog';
  title.id = 'privacy-dialog-title';
  dialog.setAttribute('aria-labelledby', title.id);
  const close = document.createElement('button');
  close.type = 'button';
  close.className = 'privacy-dialog-close';
  close.setAttribute('aria-label', '닫기');
  close.textContent = '✕';
  close.onclick = () => dialog.close();
  dialog.append(close, section);
  addSheetGrab(dialog);
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
  const opener = document.createElement('button');
  opener.type = 'button';
  opener.className = 'footer-privacy';
  opener.textContent = '내 데이터 관리';
  opener.setAttribute('aria-haspopup', 'dialog');
  opener.onclick = () => { if (!dialog.open) dialog.showModal(); };
  dialog.addEventListener('close', () => opener.focus());
  const footer = document.querySelector('body > footer');
  const beside = footer?.querySelector('.footer-feedback');
  if (beside) beside.after(opener); else (footer || document.querySelector('main')).append(opener);
  document.body.append(dialog);
})();
