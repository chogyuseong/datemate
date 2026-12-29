# 유리 표시 이동 효과 Implementation Plan

**Goal:** 하나만 고르는 모든 묶음에서 고른 표시가 전 자리에서 새 자리로 미끄러지게 한다.
**Architecture:** 늘 보이는 메뉴는 header-mode.js 가 표시 하나를 옮긴다(컴퓨터 `.nav-indicator`, 휴대폰 `nav::after`). 나머지는 새 `static/slide-mark.js` 가 aria 변화를 보고 이동하는 동안만 `.slide-mark` 를 그린다.
**Tech Stack:** 일반 스크립트(전역), CSS, Web Animations, pytest + Playwright.
**Spec:** docs/superpowers/specs/2026-12-29-glass-slide-marks-design.md

## Global Constraints
- 스펙의 '제약' 전부. 새 CSS 파일은 만들지 않는다: 공통 모양은 material.css 5), 값은 tokens.css.
- 고른 요소의 계산된 background-color 는 지금 값 그대로(기존 색 테스트). 유리 빛은 background-image·box-shadow 로 더한다.
- 이동 420ms, `var(--spring)`(스크립트에서는 tokens 의 값을 읽어 쓰고, linear() 를 모르는 브라우저는 cubic-bezier(.22,.8,.24,1)). 늘어남 최대 scale 1.12 × .95.
- 커밋·푸시·배포 금지. 기존 파일의 머리 주석 관례(맡는 범위·이유·날짜)를 따른다.

## Review Focus
1. 이동 중에 다른 칸을 연달아 누름 → 지금 떠 있는 자리에서 이어 가고 끝에 표시가 남지 않는다.
2. 코스 탭은 누른 뒤 곧 결과 전체를 다시 그린다 → 이동이 끊기거나 처음부터 다시 시작하지 않는다.
3. 전에 고른 것이 없음·같은 것을 다시 누름·묶음이 숨겨짐 → 이동 없음, 오류 없음.
4. 휴대폰에서 메뉴가 동그라미로 줄었다(dock-mini) 펴짐, 화면 돌리기 → 표시가 엇나가지 않고 가로 스크롤이 생기지 않는다.
5. 칩이 두 줄로 접힌 묶음에서 줄을 넘는 이동 → 대각선으로 바르게 간다.

### Task 1: 아래 메뉴와 컴퓨터 메뉴
**Files:** Modify `static/header-mode.js`(placeNavIndicator), `static/redesign.css`(2-1)·3)·17)), `static/home-stage.css`(dock-mini), `static/tokens.css`; Test `tests/test_slide_marks_ui.py`(새 파일)
**Interfaces — Produces:** tokens `--glass-mark`(옅은 남색 유리 바탕), `--glass-mark-edge`(밝은 테두리·그림자), `--glass-sheen`(위쪽 빛 그라디언트). nav 인라인 변수 `--mark-x --mark-y --mark-w --mark-h --mark-on`.
- [ ] 실패하는 테스트: 390px 에서 `nav::after` 가 고른 칸과 좌우·폭 2px 안에서 맞고, '장소 둘러보기'를 누른 직후(약 100ms)에는 두 칸 사이에 있으며 600ms 뒤에는 새 칸에 맞는다. 스크롤로 '테마 추천'이 될 때도 맞는다. dock-mini 에서는 ::after opacity 0, 펴면 다시 맞는다. 390 → 1440 → 390 으로 바꿔도 맞고 `scrollWidth<=innerWidth`. reduced-motion 이면 누른 다음 프레임에 이미 새 칸.
- [ ] 구현: 휴대폰은 `nav::after`(z-index 0, 칸 글자는 1, 유리 ::before 는 -1). nav 안에 요소를 더하지 않는다(메뉴 항목 수를 세는 테스트). 첫 배치·크기 변화는 전환 없이, 고른 칸이 바뀔 때만 전환 + 늘어남(`scale`).
- [ ] 새 테스트와 test_redesign_shell_ui·test_redesign_1126_ui·test_living_home_ui 통과.

### Task 2: 공통 이동 표시와 첫 화면 묶음
**Files:** Create `static/slide-mark.js`; Modify `static/index.html`(첫 묶음, simple-form.js 앞), `static/material.css` 5); Test 같은 새 파일
**Interfaces — Produces:** 전역 `SlideMark`:
- `GROUPS`: 묶음 선택자 목록(한 곳에서 관리, 여러 개 고르는 묶음은 넣지 않는다).
- `move(group, fromBox, toElement, {key, elapsed=0})`: fromBox 는 group 안쪽 기준 `{x,y,width,height}`. 이동 중 group 에 `<span class="slide-mark" aria-hidden="true">` 하나, toElement 에 `is-slide-target`. 끝나거나 취소되면 둘 다 지운다.
- `box(group, element)`: 위 형태의 자리.
- `resume(key, group, toElement)`: 다시 그린 묶음에서 지난 시간만큼 이어 간다.
- [ ] 실패하는 테스트: 이동 수단·예산·테마 탭·날씨·실내외에서 이동 중 `.slide-mark` 1개, 600ms 뒤 0개이고 고른 칩 배경이 지금 값. Review Focus 1·3·5. 선호 활동 칩에는 생기지 않음. reduced-motion 이면 생기지 않음.
- [ ] 구현: document 의 MutationObserver(attributeFilter aria-pressed·aria-selected, attributeOldValue, subtree)가 GROUPS 안에서 false→true / true→false 짝을 찾는다. 값이 같은 setAttribute 는 바로 버린다. 표시는 다른 칩 위(1), 도착 칩 글자 아래(2). 도착 칩은 이동 중 배경만 투명.
- [ ] 새 테스트, test_js_bundle·test_js_split·test_css_structure·test_color_accent_ui·test_palette·test_core_fonts·test_asset_versions 통과.

### Task 3: 결과·지도·창
**Files:** Modify `static/plan-results.js`, `static/maps.js`, 필요하면 `delay-check.js`·`leisure.js`·`condition-edit.js`·`plan-actions.js`(GROUPS 등록으로 되면 고치지 않는다)
- [ ] 실패하는 테스트: 코스 탭 2 를 누르면 다시 그린 뒤에도 고리가 이어지고 600ms 뒤 남지 않음(Review Focus 2). 지도 탭도 같음. 지연 알약·레저 종목·조건 수정 창 동네. 코스 이동 수단 단추는 고른 뒤 서버 응답으로 통째로 바뀌면 적용하지 않고 보고한다.
- [ ] 구현 후 test_course_tab_inp·test_results_ios_ui·test_delay_check_ui·test_condition_edit_ui 통과.

### Task 4: 의견·공유 화면
**Files:** Modify `static/feedback.html`, `static/shared.html`(slide-mark.js 추가), `static/slide-mark.js`(라디오는 change 이벤트), 필요하면 feedback.css·shared.css
- [ ] 실패하는 테스트: 만족도·문의 유형 라디오, 공유 화면 의견 단추에서 이동하고 남지 않음. 고른 것을 다시 눌러 끄면 이동 없음.
- [ ] 구현 후 test_feedback_ui 와 공유 화면 UI 테스트 통과.

### Task 5: 전체 확인
- [ ] `scripts/format_sources.py --check` 통과, 바꾼 화면과 관련된 테스트 전부 통과.
- [ ] CPU 4배 느림에서 지역·이동 수단 누르기 반응 시간을 바꾸기 전(git stash 대신 `git worktree`)과 비교해 숫자를 남긴다.
- [ ] 390px·1440px 에서 이동 전·중간·뒤 화면을 찍어 남긴다.
