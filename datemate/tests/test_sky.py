"""하늘 단계(static/sky.js, 2026-12-28 iOS 느낌 개편 1차)의 순수 함수를 node 로 부른다(브라우저 없이).

여기서 보는 것
1. 서울의 해 뜨고 지는 시각(외부 API 없이 계산한 어림값)이 계절마다 알려진 값과 10분 안으로 맞는다.
2. 단계 경계: 해 뜨기 30분 전까지 밤, 뜬 뒤 75분까지 아침, 지기 95분 전까지 한낮, 지기 15분 전까지 해가 기울 때, 진 뒤 45분까지 노을, 그 뒤 밤.
3. 부제 글은 '12월 29일 화요일, 한낮에 만나요' 꼴이고 해 지는 시각 같은 숫자를 보이지 않는다(날짜 숫자만).
4. 시각 막대의 단계 띠는 0 에서 시작해 순서대로 오르고, 색은 tokens.css 의 --sky-*-rail 만 쓴다. 잘못된 시각·날짜는 11:00·오늘로 본다.
"""
import json
import re
import shutil
import subprocess

import pytest

from app.config import ROOT

SKY = ROOT / 'static' / 'sky.js'
NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='node 가 없다')


def call(expression):
    script = (
        "const fs=require('fs');"
        f"const DatemateSky=new Function(fs.readFileSync({json.dumps(str(SKY))},'utf8')+';return DatemateSky;')();"
        f"process.stdout.write(JSON.stringify({expression}));"
    )
    out = subprocess.run([NODE, '-e', script], capture_output=True, text=True, encoding='utf-8', timeout=20, check=True)
    return json.loads(out.stdout)


def hm(minutes):
    return f'{minutes // 60:02d}:{minutes % 60:02d}'


# 한국천문연구원 서울 일출·일몰(분). 동지 무렵 07:46/17:23, 하지 무렵 05:11/19:57, 춘분 06:35/18:46.
@pytest.mark.parametrize('date,sunrise,sunset', [('2026-12-29', 466, 1043), ('2026-06-21', 311, 1197), ('2026-03-20', 395, 1126)])
def test_sun_times_are_close_to_the_published_seoul_times(date, sunrise, sunset):
    up, down = call(f"DatemateSky.sunTimes('{date}')")
    assert abs(up - sunrise) <= 10 and abs(down - sunset) <= 10, (date, hm(up), hm(down))


def test_stage_boundaries_follow_sunrise_and_sunset():
    date = '2026-12-29'
    up, down = call(f"DatemateSky.sunTimes('{date}')")
    cases = {0: 'night', up - 31: 'night', up - 30: 'morning', up + 74: 'morning', up + 75: 'day', 720: 'day',
             down - 96: 'day', down - 95: 'golden', down - 16: 'golden', down - 15: 'dusk', down + 44: 'dusk', down + 45: 'night', 1439: 'night'}
    got = call('[' + ','.join(f"DatemateSky.stageAt('{date}',{m})" for m in cases) + ']')
    assert dict(zip(cases, got)) == cases


def test_meet_line_names_the_day_and_stage_without_clock_numbers():
    lines = call("['11:00','18:00','21:30'].map(t=>DatemateSky.meetLine('2026-12-29',DatemateSky.minutesOf(t)))")
    assert lines == ['12월 29일 화요일, 한낮에 만나요', '12월 29일 화요일, 노을 질 때 만나요', '12월 29일 화요일, 밤에 만나요']
    assert all(re.findall(r'\d+', line) == ['12', '29'] for line in lines)


def test_rail_stops_rise_in_order_and_use_rail_tokens_only():
    stops = call("DatemateSky.railStops('2026-12-29',480,1320)")
    assert stops[0][0] == 0 and [s for _, s in stops] == ['morning', 'day', 'golden', 'dusk', 'night']
    assert all(a[0] < b[0] for a, b in zip(stops, stops[1:]))
    gradient = call("DatemateSky.railGradient('2026-12-29',480,1320)")
    assert gradient.startswith('linear-gradient(90deg,')
    assert set(re.findall(r'var\(--([\w-]+)\)', gradient)) == {f'sky-{s}-rail' for _, s in stops}
    assert not re.search(r'#[0-9A-Fa-f]{3,8}', gradient)


def test_bad_values_fall_back_to_eleven_and_today():
    assert call("[DatemateSky.minutesOf('25:99'),DatemateSky.minutesOf(''),DatemateSky.minutesOf(2000),DatemateSky.minutesOf('09:30')]") == [660, 660, 1439, 570]
    assert call("DatemateSky.stageAt('엉뚱한 날',720)") in ('day', 'golden')
