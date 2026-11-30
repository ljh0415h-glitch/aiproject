import streamlit as st
import requests
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

try:
    st.set_page_config(
        page_title="서울 동북·서북권 날씨 예보",
        page_icon="🌤️",
        layout="wide"
    )
except Exception:
    pass

st.markdown("""
<style>
.stApp {
    background-color: #F8FAFC;
    color: #1E293B;
}
.hero-box {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 20px;
}
.slot-box {
    background-color: #F1F5F9;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
</style>
""", unsafe_allow_html=True)

SEOUL_LOCATIONS = {
    "강북구": {"nx": 61, "ny": 128},
    "성북구": {"nx": 61, "ny": 127},
    "도봉구": {"nx": 61, "ny": 129},
    "노원구": {"nx": 61, "ny": 129},
    "강북구 번동": {"nx": 61, "ny": 128},
    "은평구": {"nx": 59, "ny": 127},
}

def get_kst_now():
    kst = timezone(timedelta(hours=9))
    return datetime.now(kst)

def get_service_key():
    try:
        raw_key = st.secrets["kma_api"].strip()
        if "%" in raw_key:
            return unquote(raw_key)
        return raw_key
    except Exception:
        st.error("Streamlit Secrets에서 `kma_api` 키를 찾을 수 없습니다. Settings > Secrets 설정을 확인해 주세요.")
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
    target_time = now - timedelta(hours=1) if now.minute < 15 else now
    base_date = target_time.strftime("%Y%m%d")
    base_time = target_time.strftime("%H00")

    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"
    params = {
        "serviceKey": service_key,
        "pageNo": "1",
        "numOfRows": "20",
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    try:
        res = requests.get(url, params=params, timeout=10)
        items = res.json()["response"]["body"]["items"]["item"]
        result = {"T1H": None, "PTY": "0"}
        for item in items:
            cat = item["category"]
            if cat in result:
                result[cat] = item["obsrValue"]
        return result
    except Exception:
        return None

@st.cache_data(ttl=1800)
def fetch_short_term_forecast(nx, ny, service_key):
    now = get_kst_now()
    base_hours = [2, 5, 8, 11, 14, 17, 20, 23]
    valid_hours = [h for h in base_hours if (now.hour > h) or (now.hour == h and now.minute >= 15)]

    if valid_hours:
        base_date = now.strftime("%Y%m%d")
        base_time = f"{max(valid_hours):02d}00"
    else:
        yesterday = now - timedelta(days=1)
        base_date = yesterday.strftime("%Y%m%d")
        base_time = "2300"

    url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
    params = {
        "serviceKey": service_key,
        "pageNo": "1",
        "numOfRows": "1000",
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny,
    }

    try:
        res = requests.get(url, params=params, timeout=10)
        items = res.json()["response"]["body"]["items"]["


        
