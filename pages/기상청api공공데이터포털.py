import streamlit as st
import requests
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

try:
    st.set_page_config(
        page_title="서울 동북·서북권 날씨 예보",
        page_icon="🌤️",
        layout="wide",
    )
except Exception:
    pass

st.markdown(
    """
    <style>
    .stApp {
        background-color: #F8FAFC;
        color: #1E293B;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SEOUL_LOCATIONS = {
    "강북구": (61, 128),
    "성북구": (61, 127),
    "도봉구": (61, 129),
    "노원구": (61, 129),
    "강북구 번동": (61, 128),
    "은평구": (59, 127),
}


def get_kst_now():
    return datetime.now(timezone(timedelta(hours=9)))


def get_service_key():
    try:
        key = st.secrets["kma_api"].strip()
        return unquote(key) if "%" in key else key
    except Exception:
        st.error("Streamlit Secrets에 `kma_api`가 없습니다.")
        st.stop()


def get_weather_emoji(sky, pty):
    if pty in ("1", "4"):
        return "🌧️", "비"
    if pty == "2":
        return "🌨️", "비/눈"
    if pty == "3":
        return "❄️", "눈"
    if sky == "1":
        return "☀️", "맑음"
    if sky == "3":
        return "⛅", "구름많음"
    if sky == "4":
        return "☁️", "흐림"
    return "🌤️", "맑음"


@st.cache_data(ttl=600)
def fetch_current_weather(nx, ny, service_key):
    now = get_kst_now()
    target = now - timedelta(hours=1) if now.minute < 15 else now
    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"
    params = {
        "serviceKey": service_key,
        "pageNo": "1",
        "numOfRows": "20",
        "dataType": "JSON",
        "base_date": target.strftime("%Y%m%d"),
        "base_time": target.strftime("%H00"),
        "nx": nx,
        "ny": ny,
    }
    try:
        items = requests.get(url, params=params, timeout=10).json()["response"]["body"]["items"]["item"]
        out = {"T1H": None, "PTY": "0"}
        for it in items:
            if it["category"] in out:
                out[it["category"]] = it["obsrValue"]
        return out
    except Exception:
        return None


@st.cache_data(ttl=1800)
def fetch_short_term_forecast(nx, ny, service_key):
    now = get_kst_now()
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]
    valid = [h for h in base_hours if (now.hour > h) or (now.hour == h and now.minute >= 15)]
    if valid:
        b_date = now.strftime("%Y%m%d")
        b_time = f"{max(valid):02d}00"
    else:
        yday = now - timedelta(days=1)
        b_date = yday.strftime("%Y%m%d")
        b_time = "2300"

    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
    params = {
        "serviceKey": service_key,
        "pageNo": "1",
        "numOfRows": "1000",
        "dataType": "JSON",
        "base_date": b_date,
        "base_time": b_time,
        "nx": nx,
        "ny": ny,
    }
    try:
        items = requests.get(url, params=params, timeout=10).json()["response"]["body"]["items"]["item"]
        parsed = {}
        for it in items:
            key = (it["fcstDate"], it["fcstTime"])
            cat = it["category"]
            if cat in ("TMP", "SKY", "PTY", "POP"):
                parsed.setdefault(key, {})[cat] = it["fcstValue"]
        return parsed, b_date, b_time
    except Exception:
        return None, None, None


service_key = get_service_key()
now_kst = get_kst_now()

st.title("🌤️ 서울 주요 지역 실시간 날씨 & 3일 예보")
st.caption(f"기준 시각: {now_kst.strftime('%Y년 %m월 %d일 %H:%M')} (KST)")

region = st.selectbox("📍 서울 지역 선택", list(SEOUL_LOCATIONS.keys()), index=1)
nx, ny = SEOUL_LOCATIONS[region]

with st.spinner(f"{region} 날씨를 불러오는 중..."):
    cur = fetch_current_weather(nx, ny, service_key)
    fcst, b_date, b_time = fetch_short_term_forecast(nx, ny, service_key)

today_ymd = now_kst.strftime("%Y%m%d")
cur_temp = "--"
cur_emoji = "🌤️"
cur_desc = "확인 중"
cur_pop = "-"

if cur and cur.get("T1H") is not None:
    cur_temp = f"{cur['T1H']}°C"
    sky = "1"
    if fcst:
        keys = sorted([k for k in fcst if k[0] == today_ymd])
        if keys:
            sky = fcst[keys[0]].get("SKY", "1")
            cur_pop = fcst[keys[0]].get("POP", "0")
    cur_emoji, cur_desc = get_weather_emoji(sky, cur.get("PTY", "0"))
elif fcst:
    keys = sorted([k for k in fcst if k[0] >= today_ymd])
    if keys:
        slot = fcst[keys[0]]
        cur_temp = f"{slot.get('TMP', '--')}°C"
        cur_emoji, cur_desc = get_weather_emoji(slot.get("SKY", "1"), slot.get("PTY", "0"))
        cur_pop = slot.get("POP", "0")

with st.container(border=True):
    st.markdown(f"**📅 {now_kst.strftime('%Y년 %m월 %d일 (%a)')} · 서울특별시 {region}**")
    c1, c2 = st.columns([1.3, 2])
    with c1:
        st.markdown(f"# {cur_emoji} {cur_temp}")
    with c2:
        st.markdown(f"### 현재 날씨: {cur_desc}")
        st.markdown(f"**💧 강수확률: {cur_pop}%**")

st.subheader("🗓️ 3일간 예보 (아침 · 정오 · 저녁)")

if not fcst:
    st.error("기상청 API 데이터를 가져오지 못했습니다. Secrets의 `kma_api` 키나 공공데이터포털 활용승인 상태를 확인해 주세요.")
else:
    slots = [("아침 (06:00)", "0600"), ("정오 (12:00)", "1200"), ("저녁 (18:00)", "1800")]
    day_names = ["오늘", "내일", "모레"]
    cols = st.columns(3)

    for i in range(3):
        d = now_kst + timedelta(days=i)
        ymd = d.strftime("%Y%m%d")
        with cols[i]:
            with st.container(border=True):
                st.markdown(f"#### {day_names[i]} · {d.strftime('%m월 %d일 (%a)')}")
                for label, hhmm in slots:
                    info = fcst.get((ymd, hhmm))
                    l_col, r_col = st.columns([2, 1])
                    if info:
                        emoji, desc = get_weather_emoji(info.get("SKY", "1"), info.get("PTY", "0"))
                        l_col.markdown(f"**{label}**  \n{desc} · 💧 {info.get('POP', '0')}%")
                        r_col.markdown(f"### {emoji} {info.get('TMP', '-')}°C")
                    else:
                        l_col.markdown(f"**{label}**  \n발표 시각 경과")
                        r_col.markdown("### -")

    st.caption(f"※ 예보 발표 기준: {b_date[:4]}-{b_date[4:6]}-{b_date[6:]} {b_time[:2]}:00")
