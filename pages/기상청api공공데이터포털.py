import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

# 페이지 기본 설정 (라이트 모드 친화적 와이드 레이아웃)
st.set_page_config(
    page_title="서울 동북·서북권 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

# 라이트 모드 카드 스타일 커스텀 CSS
st.markdown("""
<style>
    .stApp {
        background-color: #F8FAFC;
        color: #1E293B;
    }
    .main-temp-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 28px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        margin-bottom: 24px;
    }
    .forecast-day-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 20px;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.03);
        height: 100%;
    }
    .time-slot {
        background-color: #F1F5F9;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 10px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .day-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 14px;
        padding-bottom: 8px;
        border-bottom: 2px solid #E2E8F0;
    }
</style>
""", unsafe_allow_html=True)

# 서울 요청 지역별 기상청 격자 좌표 (nx, ny)
SEOUL_LOCATIONS = {
    "강북구": {"nx": 61, "ny": 128},
    "성북구": {"nx": 61, "ny": 127},
    "도봉구": {"nx": 61, "ny": 129},
    "노원구": {"nx": 61, "ny": 129},
    "강북구 번동": {"nx": 61, "ny": 128},
    "은평구": {"nx": 59, "ny": 127},
}

# 한국 표준시 (KST) 기준 현재 시각 반환
def get_kst_now():
    kst = timezone(timedelta(hours=9))
    return datetime.now(kst)

# Secrets에서 API 키 로드 및 인코딩 자동 처리
def get_service_key():
    try:
        raw_key = st.secrets["kma_api"].strip()
        # Encoding 키('%' 포함)일 경우 requests params 중복 인코딩 방지를 위해 디코딩
        if "%" in raw_key:
            return unquote(raw_key)
        return raw_key
    except Exception:
        st.error("Streamlit Secrets에서 `kma_api` 키를 찾을 수 없습니다. Settings > Secrets 설정을 확인해 주세요.")
        st.stop()

# 날씨 코드 -> 이모티콘 및 텍스트 변환
def get_weather_emoji(sky, pty):
    # PTY(강수형태): 0없음, 1비, 2비/눈, 3눈, 4소나기
    if pty == "1" or pty == "4":
        return "🌧️", "비"
    elif pty == "2":
        return "🌨️", "비/눈"
    elif pty == "3":
        return "❄️", "눈"
    
    # SKY(하늘상태): 1맑음, 3구름많음, 4흐림
    if sky == "1":
        return "☀️", "맑음"
    elif sky == "3":
        return "⛅", "구름많음"
    elif sky == "4":
        return "☁️", "흐림"
    return "🌤️", "맑음"

# 1. 초단기실황 API 호출 (현재 기온 및 현재 날씨 상태)
@st.cache_data(ttl=600)
def fetch_current_weather(nx, ny, service_key):
    now = get_kst_now()
    # 초단기실황은 매시 정각 생성, 10분 이후 호출 안전
    if now.minute < 15:
        target_time = now - timedelta(hours=1)
    else:
        target_time = now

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
        data = res.json()
        items = data["response"]["body"]["items"]["item"]
        
        result = {"T1H": None, "PTY": "0", "REH": None}
        for item in items:
            cat = item["category"]
            if cat in result:
                result[cat] = item["
