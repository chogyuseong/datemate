---
name: 데이트메이트
description: 낮에 만나 저녁에 헤어지는 하루의 길을 짜는 데이트 코스 서비스
colors:
  sunset-coral: "#FC656D"
  sunset-coral-hover: "#EE4A58"
  on-coral: "#12132A"
  coral-ink: "#C61B49"
  coral-soft: "#FEF0F0"
  night-sky: "#2B2E65"
  night-sky-hover: "#1E1F4F"
  night-sky-soft: "#EEEFFA"
  canvas: "#F2F2F7"
  surface: "#FFFFFF"
  subtle: "#EFEFF4"
  hover: "#EAEAEF"
  ink: "#171928"
  ink-secondary: "#515465"
  ink-muted: "#7D7F8E"
  line: "#E1E1E8"
  field-line: "#838594"
  safe: "#04764C"
  safe-soft: "#E9F9EF"
  info: "#0568A4"
  info-soft: "#ECF6FF"
  warn: "#965802"
  warn-soft: "#FFF3D5"
  danger: "#A50F11"
  danger-soft: "#FEEEEC"
  cafe: "#B96A00"
  food: "#940015"
  exhibition: "#A473EE"
  walk: "#049675"
  activity: "#005BB3"
  festival: "#6D3562"
typography:
  display:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "66px"
    fontWeight: 800
    lineHeight: 1.08
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "36px"
    fontWeight: 800
  title:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 800
    lineHeight: 1.4
    letterSpacing: "-0.7px"
  body:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.7
  control:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.6
  label:
    fontFamily: "Pretendard, Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.8
rounded:
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  group: "26px"
  sheet: "34px"
  pill: "9999px"
components:
  button-submit:
    backgroundColor: "{colors.sunset-coral}"
    textColor: "{colors.on-coral}"
    rounded: "{rounded.pill}"
    padding: "15px 22px"
  button-submit-hover:
    backgroundColor: "{colors.sunset-coral-hover}"
    textColor: "{colors.on-coral}"
  button-primary:
    backgroundColor: "{colors.sunset-coral}"
    textColor: "{colors.on-coral}"
    typography: "{typography.control}"
    rounded: "10px"
    padding: "10px 16px"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "12px"
  chip:
    backgroundColor: "{colors.subtle}"
    textColor: "{colors.ink}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "8px 16px"
  chip-selected:
    backgroundColor: "{colors.night-sky}"
    textColor: "{colors.surface}"
    rounded: "{rounded.pill}"
  nav-item:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.pill}"
    padding: "8px 16px"
  nav-item-selected:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.night-sky}"
    rounded: "{rounded.pill}"
  course-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.group}"
    padding: "15px 17px"
  input-text:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "10px"
    padding: "14px"
  input-date:
    backgroundColor: "{colors.subtle}"
    textColor: "{colors.ink}"
    rounded: "10px"
    padding: "12px 14px"
    height: "52px"
---

# Design System: 데이트메이트

지금 화면에서 쓰는 디자인을 2026-12-29에 코드와 실제 화면(1440px, 390px)에서 재서 적었다. 값의 원본은 `datemate/static/tokens.css`이고, 이 문서와 다르면 그 파일이 맞다.

## Overview

**Creative North Star: "낮에 만나 저녁에 헤어지는 하루의 길"**

데이트 하루는 낮에 시작해 저녁에 끝난다. 화면은 그 하루를 두 색으로 나타낸다. 노을의 산호색은 **지금 할 행동과 걸어갈 길**이고, 밤하늘의 남색은 **이미 고른 것**이다. 첫 화면의 하늘은 만나는 시각에 따라 아침, 낮, 노을 직전, 노을, 밤으로 바뀐다. 이 하늘이 데이트메이트에만 있는 모습이다.

나머지는 최신 iOS처럼 차분하다. 옅은 회색 바탕 위에 크게 둥근 흰 카드를 놓고, 화면 위에 떠 있는 것에만 유리를 쓴다. 글을 읽는 카드는 불투명하다. 움직임은 누른 것에 답할 때 쓰고, 스스로 계속 움직이는 것은 첫 화면의 걷는 점 하나뿐이다.

**Key Characteristics:**
- 산호색은 행동과 길, 남색은 고른 것
- 만나는 시각을 따라 바뀌는 첫 화면의 하늘
- 옅은 회색 바탕, 26px로 둥근 흰 카드
- 유리는 떠 있는 것에만
- 고른 표시는 전 자리에서 새 자리로 미끄러진다

## Colors

노을의 산호색과 밤하늘의 남색이 축이고, 바탕은 차가운 옅은 회색이다. 산호색과 남색은 적록 색각 이상에서도 구분된다.

### Primary
- **노을 산호** (`sunset-coral`): 주 행동 단추, 지도 그림의 길. 위 글자는 흰색이 아니라 짙은 남색(`on-coral`)이다.
- **산호 잉크** (`coral-ink`): 흰 바탕 위 강조 글자와 링크, 지도의 번호 핀. 노을 산호는 흰 바탕에서 대비가 3:1보다 낮아 글자로 쓰지 않는다.

### Secondary
- **밤하늘** (`night-sky`): 고른 칩, 탭, 코스 카드 테두리, 스위치, 키보드 포커스. 위 글자는 흰색이다.

### Tertiary
- **분류 6색**: 카페 `cafe`, 식사 `food`, 전시 `exhibition`, 산책 `walk`, 활동 `activity`, 축제 `festival`. 점, 핀, 띠에 쓴다. 글자는 각각의 진한 색(`--cat-*-ink`), 바탕은 옅은 색(`--cat-*-bg`)을 쓴다. 정상, 적색맹, 녹색맹, 청색맹 시뮬레이션에서 서로 가장 멀어지도록 고른 조합이다.
- **하늘 5단계**: 아침, 낮, 노을 직전, 노을, 밤. 첫 화면 배경, 도시 그림, 시간 막대에 쓴다(`--sky-*`). 한낮과 노을 직전은 옅게 둔다. 하늘이 지역 고르기와 산호색 추천 단추보다 먼저 보이면 안 된다(2026-12-30).

### Neutral
- **바탕** (`canvas`), **카드** (`surface`), **옅은 칸** (`subtle`), **마우스 올림** (`hover`)
- **글자** (`ink`), **보조 글자** (`ink-secondary`), **흐린 표시** (`ink-muted`: 보조 그림과 꺼진 상태에만)
- **구분선** (`line`), **입력칸 테두리** (`field-line`: 대비 3:1)

### 상태
안전 `safe`, 안내 `info`, 주의 `warn`, 위험 `danger`. 옅은 바탕(`*-soft`)과 함께 쓰고, 색만으로 뜻을 전하지 않는다.

### Named Rules
**The 한 색 한 뜻 Rule.** 산호색은 행동과 길, 남색은 고른 것이다. 고른 것을 산호색으로 칠하거나 행동 단추를 남색으로 칠하지 않는다.

**The 결과 화면의 산호 둘 Rule.** 추천 결과 화면의 코스 행동에서 산호색은 '이 코스로 결정'과 '일정·링크 복사'에만 쓴다. '공유 티켓'을 비롯한 나머지는 흰 보조 단추다.

**The 색 값 한 곳 Rule.** 색 값은 `tokens.css`에만 둔다. 다른 CSS는 변수 이름만 쓴다.

## Typography

**Display / Body / Label Fonts:** Pretendard 한 가족. 대체 글꼴은 Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic이다. 제목과 본문을 다른 글꼴이 아니라 굵기와 크기로 나눈다.

### Hierarchy
- **Display** (800, 컴퓨터 66px, 휴대폰 38px, 자간 -0.04em): 첫 화면 제목 하나에만 쓴다.
- **Headline** (800, 컴퓨터 36px, 휴대폰 22px): 결과 화면 제목. 구역 제목은 컴퓨터 24~30px, 휴대폰 19~25px이다.
- **Title** (800, 20px, 줄 높이 1.4): 장소 이름과 카드 제목.
- **Body** (400, 16px, 줄 높이 1.7): 설명 글.
- **Control** (600~800, 15px): 단추, 칩, 탭.
- **Label** (400~700, 14px): 보조 설명과 표시. 화면에서 가장 많이 쓰는 크기다.

### Named Rules
**The 14px 바닥 Rule.** 읽어야 하는 글자는 14px 아래로 줄이지 않는다. 지금 결과 화면에는 12~13.5px 글자가 남아 있다(처음 열었을 때 컴퓨터 5곳, 접힌 곳을 모두 펼치면 33곳). 새로 늘리지 않는다.

**The 자릿수 맞춤 Rule.** 시각, 금액, 분은 숫자 폭이 같은 글자(`tabular-nums`)로 쓴다.

## Layout

- **컴퓨터 결과 화면**: 왼쪽 일정, 오른쪽 지도(폭 `clamp(340px, 40%, 640px)`), 사이 24px. 전체 최대 1400px. 1440px 화면에서 일정은 792px, 지도 칸은 544px 안팎이다.
- **컴퓨터 첫 화면**: 왼쪽 조건 입력(최대 640px), 오른쪽 예시 하루(360~420px), 사이 64px.
- **지도 범위**: 코스가 먼저다. 주변 식당까지 넣었을 때 장소 번호가 합쳐지면 코스 범위를 유지하고, 식당 일부가 밖에 있다고 적는다.
- **지도 높이**: 화면 높이에 맞춰 240~760px. 1440x900과 1366x768에서 공유 단추와 예산·도보 숫자가 지도 옆 칸 안 스크롤 없이 보여야 한다.
- **따라다니는 윗줄**: 결과 화면의 조건 줄은 늘 한 줄이다. 넘치면 남은 쪽 끝을 흐리게 해 더 있음을 알린다.
- **휴대폰**: 한 줄 배치, 좌우 여백 16px. 주요 행동은 화면 아래 떠 있는 막대에 둔다.
- **화면 폭 기준**: 480px, 600px, 720px, 800px, 1000px을 주로 쓴다. 800px 아래에서 지도가 일정 아래로 내려가고, 720px 아래에서 메뉴가 화면 아래로 간다.
- **카드 안 배치**는 화면 폭이 아니라 카드 폭을 따른다. 네이버 이미지 검색 결과가 이 방식이다(컨테이너 쿼리 210px, 380px, 560px).
- **누르는 영역**은 44px 이상이다.

## Elevation & Depth

기본은 평평하다. 깊이는 옅은 회색 바탕과 흰 카드의 밝기 차이로 나타내고, 그림자는 떠 있는 것에만 뚜렷하게 쓴다.

**Shadow Vocabulary**
- **카드** (`--shadow-card`: `0 1px 2px rgba(23,25,40,.04), 0 4px 12px rgba(23,25,40,.03)`): 거의 보이지 않는 그림자.
- **떠 있는 것** (`--shadow-float`: `0 12px 32px rgba(23,25,40,.12)`): 화면 위에 겹쳐 뜨는 것.
- **유리** (`--glass-shadow`: `0 8px 26px rgba(23,25,40,.14)`): 머리글과 아래 막대. 바탕은 흰색 80%, 흐림 22px.

### Named Rules
**The 유리는 떠 있는 것만 Rule.** 유리는 머리글, 아래 막대, 시트에만 쓴다. 동시에 보이는 흐림은 셋 이하다. 투명도 줄이기 설정에서는 불투명한 흰색으로 바꾼다.

## Shapes

모서리는 크게 둥글다. 카드와 묶음은 26px, 아래에서 올라오는 판은 34px, 칩과 탭과 메뉴는 완전히 둥근 알약 모양이다. 보조 단추는 12px, 입력칸은 10px이다. 안내 상자는 작은 것 12px, 큰 것 16px이다. 안내 상자는 옅은 바탕과 필요하면 1px 전체 테두리로 구분하고, 한쪽에만 굵은 색 띠를 두지 않는다.

**지금 어긋난 곳:** 같은 산호색 주 행동 단추가 첫 화면과 지도 옆에서는 알약 모양, 일정 안에서는 10px이다. 대중교통 안내와 축제 출처 안내에는 왼쪽 굵은 색 띠가, 주변 식당 묶음에는 0px 모서리가 남아 있다. 정해진 규칙이 아니라 여러 번 고치며 남은 차이다.

## Components

### Buttons
손가락으로 누르기 쉬운 크기와 굵은 글자.
- **주 행동**: 노을 산호 바탕, 짙은 남색 글자, 그림자 없음. 마우스를 올리면 `sunset-coral-hover`.
- **보조**: 흰 바탕, 1px 구분선 테두리, 12px 모서리.
- **포커스**: 밤하늘색 테두리 3px, 간격 4px.
- **꺼짐**: 투명도 55%.
- **누름**: 97%로 줄었다 돌아온다. 움직임 줄이기 설정에서는 끈다.

### Chips
- 고르지 않은 칩은 옅은 회색 알약, 고른 칩은 밤하늘색 알약에 흰 글자다. 높이 44px.
- 하나만 고르는 묶음에서는 고른 표시가 전 자리에서 새 자리로 미끄러진다.

### Cards
- **코스 카드**: 흰 바탕, 26px 모서리. 고른 카드는 밤하늘색 2px 테두리와 '선택됨' 표시를 함께 쓴다.
- **장소 카드**: 시각과 순서 번호, 분류 아이콘, 이름, 비용 순서. 왼쪽의 길 표시로 이어진다.

### Folds
접어 둔 내용의 제목 줄에는 아래쪽 V자 화살표를 붙이고, 펼치면 위로 돌린다. 화살표 없이 글만 두지 않는다.

### Inputs
- 입력칸은 1px `field-line` 테두리, 10px 모서리. 날짜와 시간 칸은 옅은 회색 바탕에 52px 높이.
- 포커스는 밤하늘색 3px, 오류는 `danger` 테두리와 글로 함께 알린다.

### Navigation
- 컴퓨터는 머리글 가운데의 알약 묶음, 휴대폰은 화면 아래에 떠 있는 유리 막대다.
- 고른 메뉴의 표시가 미끄러져 옮겨 간다.
- 휴대폰 결과 화면에서는 아래 막대가 '지도 보기 / 일정·링크 복사 / 공유 티켓'으로 바뀐다. 머리글의 '메뉴' 단추를 누르면 그 자리에 원래 메뉴가 나온다.

### Hints
조작 안내는 그 조작이 되는 화면에서만 보인다. 표가 넘칠 때만 '좌우로 넘길 수 있어요', 마우스가 있을 때만 휠 안내를 둔다.

### 시각을 따르는 하늘 (Signature Component)
첫 화면의 하늘, 도시, 해와 달이 방문 시각에 맞춰 바뀐다. 그 위의 길과 핀은 예시이고 실제 지도가 아니므로 '예시' 표시를 늘 함께 보인다.

### 미끄러지는 고른 표시 (Signature Component)
고른 자리를 바꾸면 유리 같은 표시가 420ms 동안 옮겨 간다. 흐림을 새로 더하지 않고 옅은 색, 밝은 테두리, 위쪽 빛으로 유리처럼 보이게 한다. 움직임 줄이기와 강제 색상 설정에서는 바로 바뀐다.

## Do's and Don'ts

### Do:
- **Do** 산호색 위 글자는 `on-coral`(#12132A)로 쓴다.
- **Do** 글자 대비 4.5:1, 입력칸 테두리와 표시 3:1을 지킨다.
- **Do** 분류와 상태는 색과 함께 이름, 번호, 아이콘을 보인다.
- **Do** 움직임은 `transform`과 `opacity`로 만들고, 움직임 줄이기 설정에서는 끝난 모습을 바로 보인다.
- **Do** 추정하거나 확인하지 못한 값에는 그 사실을 함께 적는다.

### Don't:
- **Don't** 글을 읽는 카드를 유리로 만들지 않는다.
- **Don't** 노을 산호(#FC656D)를 흰 바탕의 글자나 얇은 선에 쓰지 않는다.
- **Don't** 튀는 효과, 깜박임, 보라색 그라디언트를 쓰지 않는다.
- **Don't** 스스로 계속 움직이는 요소를 첫 화면의 걷는 점 말고 더 만들지 않는다.
- **Don't** 새 `!important`를 쓰지 않는다.
- **Don't** 네이버 검색 결과를 고르거나 자르지 않는다. 배치만 바꾼다.
