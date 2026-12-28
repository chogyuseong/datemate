"""첫 화면 하늘 장면(2026-12-28 iOS 느낌 개편 2차 보완, home-stage.css 1) · sky.js · tokens.css --sky-*).

여기서 보는 것
1. 다섯 하늘 단계(아침·한낮·해가 기울 때·노을·밤)마다 지면과 도시 색이 실제로 다르다. 예전에는 단계 규칙이 무대 규칙의 명시도에 져서
   노을·밤에도 지면이 낮의 회색이었다.
2. 해·달은 글자·칩·카드·폼·머리글 상자와 겹치지 않는다(08:00~22:00, 360·390·768·1280·1440px). 별 점도 그 상자에 걸치지 않는다.
3. 넓은 화면(1000px 이상)에서 내려도 도시·길이 창 아래쪽에 남는다(하늘 장식층이 창 높이로 붙어 있다).
외부 API 는 부르지 않는다(화면 밖 요청은 끊는다).
"""
import pytest

from test_living_home_ui import browser_page, open_home, server  # noqa: F401  (pytest fixture)

SET_TIME = """m=>{const r=document.getElementById('start-range');r.value=String(m);r.dispatchEvent(new Event('input',{bubbles:true}));}"""

COLORS = """()=>{const g=document.querySelector('.home-sky .sky-ground'),c=document.querySelector('.home-sky .sky-city');
  return [getComputedStyle(document.documentElement).getPropertyValue('--ground').trim(),getComputedStyle(g).borderImageSource,
          getComputedStyle(c.querySelector('.near')||c).fill,document.documentElement.dataset.sky]}"""

# 서울 12월 말 기준(해 뜨기 약 07:46, 지기 약 17:23): 08:00 아침 · 12:00 한낮 · 16:30 해가 기울 때 · 17:30 노을 · 21:00 밤.
STAGES = {'morning': 480, 'day': 720, 'golden': 990, 'dusk': 1050, 'night': 1260}

OVERLAPS = """()=>{const box=e=>{if(!e||!e.getClientRects().length)return null;if(e.matches('h1,p')){const r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect();}return e.getBoundingClientRect();};
  const names=['body > header','.home-stage .romance-hero h1','#hero-when','.home-stage .hero-description','.home-stage .hero-quick button','.home-stage .hero-preview','#planner-section'];
  const blocks=names.flatMap(q=>[...document.querySelectorAll(q)].map(e=>[q,box(e)])).filter(([,b])=>b&&b.width&&b.height);
  const hit=(a,b)=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom;
  const stage=document.documentElement.dataset.sky,sky=document.querySelector('.home-sky');
  const orbs=sky.dataset.orb==='none'?[]:[...sky.querySelectorAll(':scope > .sky-sun, :scope > .sky-moon')].filter(e=>e.matches('.sky-sun')?!['dusk','night'].includes(stage):stage==='night');
  const shown=document.querySelector('.home-sky').dataset.orb!=='none';
  const bad=[];for(const o of orbs){const r=o.getBoundingClientRect();for(const [q,b] of blocks)if(hit(r,b))bad.push([o.className,q]);}
  const stars=[...document.querySelectorAll('.home-sky .sky-stars circle')].map(c=>c.getBoundingClientRect());
  const starHits=stars.filter(s=>blocks.some(([q,b])=>q!=='#planner-section'&&q!=='body > header'&&hit(s,b))).length;
  return {bad,orbs:orbs.length,shown,stars:stars.length,starHits,sky:document.documentElement.dataset.sky};}"""


def set_time(page, minutes):
    page.evaluate(SET_TIME, minutes)
    page.wait_for_timeout(120)


def test_ground_and_city_colors_change_with_every_sky_stage(server):
    with browser_page(server, {"width": 1280, "height": 800}) as (page, _):
        open_home(page, server)
        page.locator('#conditions').get_by_role('button', name='서울 성수', exact=True).click()
        page.wait_for_selector('#start-range', state='visible')
        seen = {}
        for stage, minutes in STAGES.items():
            set_time(page, minutes)
            ground, image, near, sky = page.evaluate(COLORS)
            assert sky == stage, (stage, sky)
            seen[stage] = (ground, image, near)
        # 지면(변수와 실제로 칠한 border-image)·가까운 건물 색이 다섯 단계 모두 서로 다르다.
        for index in range(3):
            values = [seen[s][index] for s in STAGES]
            assert len(set(values)) == 5, (index, seen)


@pytest.mark.parametrize("viewport", [{"width": 360, "height": 740}, {"width": 390, "height": 844}, {"width": 768, "height": 1024},
                                      {"width": 1280, "height": 800}, {"width": 1440, "height": 900}], ids=["360", "390", "768", "1280", "1440"])
def test_sun_moon_and_stars_stay_clear_of_text_chips_and_cards(server, viewport):
    with browser_page(server, viewport) as (page, _):
        open_home(page, server)
        page.wait_for_function("!document.querySelector('#hero-quick[data-placeholder]')")
        page.locator('#conditions').get_by_role('button', name='서울 성수', exact=True).click()
        page.wait_for_selector('#start-range', state='visible')
        page.evaluate("scrollTo(0,0)")
        drawn = 0
        for minutes in range(480, 1321, 60):
            set_time(page, minutes)
            info = page.evaluate(OVERLAPS)
            assert not info['bad'], (minutes, info)
            assert info['starHits'] == 0, (minutes, info)
            drawn += info['orbs']
        # 빈 칸이 있으면 해나 달이 실제로 보인다(너무 좁은 화면만 그리지 않는다).
        if viewport['width'] >= 390:
            assert drawn > 0
        assert page.evaluate('document.documentElement.scrollWidth-innerWidth') <= 0


def test_city_stays_at_the_bottom_of_the_window_on_wide_screens(server):
    with browser_page(server, {"width": 1440, "height": 900}) as (page, _):
        open_home(page, server)
        city = "(()=>{const r=document.querySelector('.home-sky .sky-city').getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)]})()"
        top0, bottom0 = page.evaluate(city)
        assert 820 <= bottom0 <= 900, (top0, bottom0)
        page.evaluate("scrollTo(0,500)")
        page.wait_for_timeout(200)
        assert page.evaluate(city) == [top0, bottom0]
