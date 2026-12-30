# 결과 화면에서 조건 바로 고치기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 결과 화면의 조건 칩을 눌러 항목 하나만 고치고 그 자리에서 다시 추천받는다.

**Architecture:** 새 파일 `static/condition-edit.js`(나중 묶음)가 칩·편집 창·적용을 맡는다. 적용은 보고 있는 코스의 조건으로 숨은 조건 폼을 채우고 한 항목만 바꾼 뒤 기존 `form.requestSubmit()`을 부른다.

**Tech Stack:** 묶음 없는 전역 스크립트 JS, CSS, pytest + Playwright(msedge)

**Spec:** docs/superpowers/specs/2026-12-26-edit-conditions-on-results-design.md

## Global Constraints
- 서버(app/)·DB·의존성은 바꾸지 않는다. 인라인 script/style 금지(CSP).
- 화면 글은 한국어 해요체. 누르는 높이는 휴대폰에서 44px 이상. 390px·320px 가로 넘침 0.
- 네이버 지역 검색 결과는 `naverResultBlock` 안에 API 값만 받은 순서로 넣는다. 우리 글을 블록 안이나 바로 위에 보이게 넣지 않는다(simple-form.js showResults 와 같은 규칙).
- 첫 묶음이 나중 묶음 이름을 직접 쓰지 않는다. `window.이름?.()` 꼴로 부르거나 tests/test_js_split.py ENTRY 에 까닭과 함께 더한다.
- 색은 tokens.css 변수만(tests/test_palette.py). `static/bundles`·`static/min`은 고치지 않는다(생성물, git 제외).

## Review Focus
1. 새로고침이나 `?plan=`으로 연 코스에서 한 항목만 바꿈 → 폼 기본값이 아니라 그 코스의 조건이 나머지에 실린다.
2. 자유 글에 "4명"·"1인당 5만원"이 있는데 칩에서 인원·예산을 바꿈 → 칩에서 고른 값이 이긴다.
3. 지난 날짜의 코스에서 인원만 바꿈 → 서버 오류 대신 날짜 창이 열리고 까닭을 알린다.
4. 결과 0개·검색 실패 → 칩이 남고 눌린다.
5. 새로고침 뒤 네이버 검색에서 왔을지 모르는 출발지 → `지난번처럼 추천`에 기한 없이 저장되지 않는다.

---

### Task 1: 칩으로 한 항목만 바꿔 다시 추천받기(날짜·시간, 인원, 예산, 도보)

**Files:** Create `datemate/static/condition-edit.js`, `datemate/tests/test_condition_edit_ui.py`; Modify `index.html`(template#later-scripts 에서 plan-results.js 앞, `#results-bar` 안에 `#condition-editor`), `plan-results.js`, `app.js`, `redesign.css`, `results-flow.css`

**Interfaces (Produces):**
- `app.js`: `let searchConditions = null` — 마지막으로 보낸 추천 조건. 제출 때 `data`, 이어보기처럼 모르면 `null`.
- `ConditionEdit.chips(c, busy=false): Node[]` — `button.condition-chip[data-condition=area|when|people|budget|walk]`, `aria-haspopup="dialog"`, `aria-expanded`, `aria-label="{항목} {값} 바꾸기"`. 글자는 지금 칩과 같다.
- `ConditionEdit.open(key, message='')`, `ConditionEdit.close(returnFocus=true)`
- `ConditionEdit.apply(patch)` — `patch`는 Conditions 필드 이름(`people`, `budget`, `budget_unlimited`, `visit_date`, `start`, `end`, `max_walk`, `region`, `origin`).
- `window.syncConditionChips()` — 기준 조건은 `(selected||plans[0])?.conditions || searchConditions`. 검색 중이면 `searchConditions`를 잠긴 칩으로 그린다.

**결정**
- 폼 채우기 `fillConditions(c)`는 `values()`·`updateExperienceValues()`가 읽는 **모든** 이름을 채운다. 지역·코스 종류의 change 이벤트는 출발지·결과를 지우므로 보내지 않는다. 끝나면 `PlanSteps.refresh()`.
- `FormState.edited`에 `c.explicit_fields`와 `people`·`budget`·`max_walk`를 더한다(글의 다시 해석이 덮지 않게). `c.request_ignore`도 `RequestUnderstanding`에 되살린다.
- 출발지: 지금 `locationState.origin`과 이름·좌표가 같으면 그 객체를 그대로 둔다. 다르면 `NaverDeviceRetention.mark(origin,'local',0)`(기한 지남 = 저장 안 함). 체험 코스의 출발점은 표시하지 않는다.
- 인원 change 이벤트는 폼의 1인 상한(tier)으로 예산을 바꾸므로 총예산이 그대로인지 확인한다.
- 편집 창은 `#results-bar`의 자식이다(휴대폰 `.results-meta`는 overflow 로 잘린다). `role="dialog"`, 제목 연결, 열면 첫 칸에 포커스, Esc·바깥 누름·취소로 닫고 칩으로 포커스를 돌린다. Enter 는 적용. 오류는 창 안 `role="alert"`.

- [ ] **Step 1: 실패하는 테스트** — `audit_page`·`generate`·`wait_for_selected_detail`을 쓰고 `POST /api/plan-jobs` 본문을 모아 확인한다.
  - `test_each_chip_changes_only_its_own_condition[when|people|budget|walk]`: 요청 1회. 바꾼 필드 말고는 첫 요청과 같고(`explicit_fields`·`planning_session_id`·`locked` 제외) `body.show-date-plan` 유지, 칩에 새 값.
  - `test_people_change_keeps_total_budget`: 2명→3명, `budget` 1000000 그대로, 창에 1인당 금액.
  - `test_unchanged_value_does_not_search`: 요청 0회, 토스트 `바뀐 조건이 없어요.`
  - `test_bad_time_is_blocked_in_the_editor`: 종료≤시작, 지난 날짜, 오늘의 지난 시작 → 요청 0회, alert.
  - `test_edit_after_reload_uses_the_shown_course`: 장소 수·테마·이동 수단을 기본값과 다르게 추천 → 새로고침 → 인원만 변경 → 나머지 유지. `?plan=`도 같다.
  - `test_chip_value_beats_the_request_text`: 글 `4명 1인당 5만원` → 인원 3 → 요청과 결과 조건이 3명, 총예산 유지.
  - `test_past_course_asks_for_a_date`: 날짜 창과 안내, 요청 0회.
  - `test_chips_stay_after_empty_or_failed_search`: 빈 결과·실패 응답 각각 칩이 있고 눌린다. 검색 중에는 disabled.
  - `test_unknown_origin_is_not_saved_for_next_time`
  - `test_editor_keyboard_and_phone[390|320]`: Esc 포커스 복귀, 창이 화면 안, 가로 넘침 0, 칩 높이 ≥44.
  - `test_print_still_shows_conditions_as_text`
- [ ] **Step 2:** `cd datemate && python -m pytest tests/test_condition_edit_ui.py -q` → 새 이름이 없어 FAIL
- [ ] **Step 3:** 구현
- [ ] **Step 4:** 같은 명령 → PASS

### Task 2: 지역 칩

**Files:** Modify `condition-edit.js`, `simple-form.js`, `theme-cards.js` 또는 `location-picker.js`(함께 쓸 값·함수), 같은 테스트 파일

**Interfaces (Produces):** 폼과 칩이 함께 쓰도록 `simple-form.js` 안에서 꺼낸 전역 — `AREA_SPOTS: {label,state,origin,lat,lon}[]`, `pointRegion(point): string`, `pointOriginName(point, area): string`. 폼 동작은 바뀌지 않는다.

**결정:** 동네나 검색 결과를 고르면 선택 표시만 하고 [적용]에서 검색한다. 지역을 바꾸면 `locks`와 둘러보기에서 담은 장소를 비운다. 네이버 결과는 `NaverDeviceRetention.mark(origin,'local',received_at)`, 새 검색 전에 `LastConditions.newQuery('local')`. 체험 코스에서 지역을 바꾸면 `mode='real'`로 찾는다. 시·도를 알 수 없는 결과는 고를 수 없다.

- [ ] **Step 1: 실패하는 테스트**(추천 작업 응답은 가짜로 막아 외부 호출 없음)
  - `test_area_chip_spot_changes_region_and_origin_only`
  - `test_area_search_result_applies`: 주소 결과와 `place_name` 결과. 네이버 블록 안에 우리 글 없음, 요청에 `naver_at` 없음.
  - `test_area_change_releases_locked_and_basket_places`: `locked == {}`
  - `test_area_search_unknown_region_cannot_be_chosen`
- [ ] **Step 2:** 실행 → FAIL
- [ ] **Step 3:** 구현
- [ ] **Step 4:** `python -m pytest tests/test_condition_edit_ui.py tests/test_results_bars_ui.py tests/test_quick_conditions_ui.py tests/test_js_split.py tests/test_js_bundle.py tests/test_css_structure.py tests/test_palette.py tests/test_living_results_ui.py tests/test_qa_4th_2026_12_25.py -q` → PASS

### Task 3: 지도에서 고르기 창의 `내 위치 찾기`

**Files:** Modify `datemate/static/location-picker.js`, `simple-form.js`(위치 읽기·안내 글을 함께 쓰게 꺼냄, 동작은 그대로), `location-picker.css`; Create `datemate/tests/test_map_my_location_ui.py`

**결정**
- 단추는 지도 영역 안 오른쪽 위에 겹쳐 둔다(지도 확대 단추·저작권 표시와 겹치지 않게). 지도를 그리지 못했으면 지도 영역 대신 아래 `지도 중심을 선택` 앞에 보여 위치 선택은 되게 한다.
- 출발지는 지도 클릭과 같은 길(시·도 확인 `/locations/region`)을 탄다. 이름은 `{동네} · 현재 위치`. 귀가지는 시·도를 바꾸지 않는다.
- 위치 읽기(정확한 위치 먼저, 시간 초과면 낮은 정확도 한 번 더)와 권한 안내 글은 `simple-form.js` 의 현재 위치 칩과 한 벌을 함께 쓴다.
- 찾는 동안 단추를 잠그고 `role=status` 로 알린다. 창을 닫았거나 그사이 다른 곳을 고르면 늦게 온 응답은 버린다.

- [ ] **Step 1: 실패하는 테스트**(가짜 위치 권한·좌표, `/locations/region` 가짜 응답): 허용 → 지도 중심 이동·선택·확정 뒤 출발지와 시·도 / 권한 거부 → 안내와 앞 선택 유지 / 오차 5km → 선택과 오차 안내 / 오차 30km → 선택하지 않음 / 찾는 중 다른 곳 선택·창 닫기 → 늦은 응답 무시 / 390px 단추 높이 ≥44·가로 넘침 0
- [ ] **Step 2:** 실행 → FAIL
- [ ] **Step 3:** 구현
- [ ] **Step 4:** 새 테스트와 위치·지도 창을 다루는 기존 테스트 → PASS
