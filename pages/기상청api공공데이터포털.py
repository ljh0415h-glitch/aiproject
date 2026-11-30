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
    elif pty == "2":
        return "🌨️", "비/눈"
    elif pty == "3":
        return "❄️", "눈"

    if sky == "1":
        return "☀️", "맑음"
    elif sky == "3":
        return "⛅", "구름많음"
    elif sky == "4":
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
        data = res.json()
        items = data["response"]["body"]["items"]["item"]

        result = {"T1H": None, "PTY": "0", "REH": None}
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
        data = res.json()
        items = data["response"]["body"]["items"]["item"]

        parsed = {}
        for item in items:
            f_date = item["fcstDate"]
            f_time = item["fcstTime"]
            cat = item["category"]
            val = item["fcstValue"]

            if cat in ["TMP", "SKY", "PTY", "POP"]:
                parsed.setdefault((f_date, f_time), {})[cat] = val

        return parsed, base_date, base_time
    except Exception:
        return None, None, None

service_key = get_service_key()
now_kst = get_kst_now()

st.title("🌤️ 서울 주요 지역 실시간 날씨 & 3일 예보")
st.caption(f"기준 시각: {now_kst.strftime('%Y년 %m월 %d일 %H:%M')} (KST) · 기상청 단기예보 조회서비스")

selected_region = st.selectbox(
    "📍 조회할 서울 지역을 선택하세요",
    options=list(SEOUL_LOCATIONS.keys()),
    index=1
)

coords = SEOUL_LOCATIONS[selected_region]
nx, ny = coords["nx"], coords["ny"]

with st.spinner(f"{selected_region} 기상 데이터를 불러오는 중입니다..."):
    current_data = fetch_current_weather(nx, ny, service_key)
    forecast_data, b_date, b_time = fetch_short_term_forecast(nx, ny, service_key)

today_str = now_kst.strftime("%Y년 %m월 %d일 (%a)")
today_ymd = now_kst.strftime("%Y%m%d")

current_temp = "--"
current_emoji = "🌤️"
current_desc = "정보 불러오는 중"
current_pop = "-"

if current_data and current_data.get("T1H") is not None:
    current_temp = f"{current_data['T1H']}°C"
    sky_val = "1"
    if forecast_data:
        nearest_keys = sorted([k for k in forecast_data.keys() if k[0] == today_ymd])
        if nearest_keys:
            sky_val = forecast_data[nearest_keys[0]].get("SKY", "1")
            current_pop = forecast_data[nearest_keys[0]].get("POP", "0")
    current_emoji, current_desc = get_weather_emoji(sky_val, current_data.get("PTY", "0"))
elif forecast_data:
    nearest_keys = sorted([k for k in forecast_data.keys() if k[0] >= today_ymd])
    if nearest_keys:
        first_slot = forecast_data[nearest_keys[0]]
        current_temp = f"{first_slot.get('TMP', '--')}°C"
        current_emoji, current_desc = get_weather_emoji(first_slot.get("SKY", "1"), first_slot.get("PTY", "0"))
        current_pop = first_slot.get("POP", "0")

st.markdown(f"""
<div class="main-temp-card">
    <div style="font-size: 1.05rem; color: #64748B; font-weight: 600; margin-bottom: 6px;">
        📅 {today_str} · 서울특별시 {selected_region}
    </div>
    <div style="display: flex; align-items: center; gap: 20px; flex-wrap: wrap;">
        <div style="font-size: 4.2rem; font-weight: 800; color: #0F172A; line-height: 1.1;">
            {current_emoji} {current_temp}
        </div>
        <div style="border-left: 2px solid #E2E8F0; padding-left: 20px;">
            <div style="font-size: 1.35rem; font-weight: 700; color: #334155;">현재 날씨: {current_desc}</div>
            <div style="font-size: 1.05rem; color: #0284C7; font-weight: 600; margin-top: 4px;">
                💧 강수확률: {current_pop}%
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

st.subheader("🗓️ 3일간 시간대별 예보 (아침 · 정오 · 저녁)")

if not forecast_data:
    st.error("기상청 API 데이터를 가져오지 못했습니다. Secrets의 `kma_api` 키가 올바른지 또는 공공데이터포털 활용승인 상태를 확인해 주세요.")
else:
    target_slots = [
        ("아침 (06:00)", "0600"),
        ("정오 (12:00)", "1200"),
        ("저녁 (18:00)", "1800"),
    ]

    day_labels = ["오늘", "내일", "모레"]
    cols = st.columns(3)

    for idx in range(3):
        target_day = now_kst + timedelta(days=idx)
        ymd = target_day.strftime("%Y%m%d")
        display_date = target_day.strftime("%m월 %d일 (%a)")

        with cols[idx]:
            slots_html = ""
            for label, hhmm in target_slots:
                info = forecast_data.get((ymd, hhmm))

                if info:
                    tmp = f"{info.get('TMP', '-')}°C"
                    pop = f"{info.get('POP', '0')}%"
                    emoji, desc = get_weather_emoji(info.get("SKY", "1"), info.get("PTY", "0"))
                    slots_html += f"""
                    <div class="time-slot">
                        <div>
                            <div style="font-weight: 700; color: #1E293B; font-size: 0.95rem;">{label}</div>
                            <div style="font-size: 0.85rem; color: #64748B;">{desc} · 💧 {pop}</div>
                        </div>
                        <div style="font-size: 1.45rem; font-weight: 800; color: #0F172A;">
                            {emoji} {tmp}
                        </div>
                    </div>
                    """
                else:
                    slots_html += f"""
                    <div class="time-slot" style="opacity: 0.65;">
                        <div>
                            <div style="font-weight: 700; color: #475569; font-size: 0.95rem;">{label}</div>
                            <div style="font-size: 0.82rem; color: #94A3B8;">발표 시각 경과</div>
                        </div>
                        <div style="font-size: 1.1rem; font-weight: 600; color: #94A3B8;">
                            -
                        </div>
                    </div>
                    """

            st.markdown(f"""
            <div class="forecast-day-card">
                <div class="day-title">{day_labels[idx]} · {display_date}</div>
                {slots_html}
            </div>
            """, unsafe_allow_html=True)

    st.caption(f"※ 예보 발표 기준: {b_date[:4]}-{b_date[4:6]}-{b_date[6:]} {b_time[:2]}:00 발표 데이터")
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
    elif pty == "2":
        return "🌨️", "비/눈"
    elif pty == "3":
        return "❄️", "눈"

    if sky == "1":
        return "☀️", "맑음"
    elif sky == "3":
        return "⛅", "구름많음"
    elif sky == "4":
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
        data = res.json()
        items = data["response"]["body"]["items"]["item"]

        result = {"T1H": None, "PTY": "0", "REH": None}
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
        data = res.json()
        items = data["response"]["body"]["items"]["item"]

        parsed = {}
        for item in items:
            f_date = item["fcstDate"]
            f_time = item["fcstTime"]
            cat = item["category"]
            val = item["fcstValue"]

            if cat in ["TMP", "SKY", "PTY", "POP"]:
                parsed.setdefault((f_date, f_time), {})[cat] = val

        return parsed, base_date, base_time
    except Exception:
        return None, None, None

service_key = get_service_key()
now_kst = get_kst_now()

st.title("🌤️ 서울 주요 지역 실시간 날씨 & 3일 예보")
st.caption(f"기준 시각: {now_kst.strftime('%Y년 %m월 %d일 %H:%M')} (KST) · 기상청 단기예보 조회서비스")

selected_region = st.selectbox(
    "📍 조회할 서울 지역을 선택하세요",
    options=list(SEOUL_LOCATIONS.keys()),
    index=1
)

coords = SEOUL_LOCATIONS[selected_region]
nx, ny = coords["nx"], coords["ny"]

with st.spinner(f"{selected_region} 기상 데이터를 불러오는 중입니다..."):
    current_data = fetch_current_weather(nx, ny, service_key)
    forecast_data, b_date, b_time = fetch_short_term_forecast(nx, ny, service_key)

today_str = now_kst.strftime("%Y년 %m월 %d일 (%a)")
today_ymd = now_kst.strftime("%Y%m%d")

current_temp = "--"
current_emoji = "🌤️"
current_desc = "정보 불러오는 중"
current_pop = "-"

if current_data and current_data.get("T1H") is not None:
    current_temp = f"{current_data['T1H']}°C"
    sky_val = "1"
    if forecast_data:
        nearest_keys = sorted([k for k in forecast_data.keys() if k[0] == today_ymd])
        if nearest_keys:
            sky_val = forecast_data[nearest_keys[0]].get("SKY", "1")
            current_pop = forecast_data[nearest_keys[0]].get("POP", "0")
    current_emoji, current_desc = get_weather_emoji(sky_val, current_data.get("PTY", "0"))
elif forecast_data:
    nearest_keys = sorted([k for k in forecast_data.keys() if k[0] >= today_ymd])
    if nearest_keys:
        first_slot = forecast_data[nearest_keys[0]]
        current_temp = f"{first_slot.get('TMP', '--')}°C"
        current_emoji, current_desc = get_weather_emoji(first_slot.get("SKY", "1"), first_slot.get("PTY", "0"))
        current_pop = first_slot.get("POP", "0")

st.markdown(
    f'<div class="main-temp-card">'
    f'<div style="font-size: 1.05rem; color: #64748B; font-weight: 600; margin-bottom: 6px;">📅 {today_str} · 서울특별시 {selected_region}</div>'
    f'<div style="display: flex; align-items: center; gap: 20px; flex-wrap: wrap;">'
    f'<div style="font-size: 4.2rem; font-weight: 800; color: #0F172A; line-height: 1.1;">{current_emoji} {current_temp}</div>'
    f'<div style="border-left: 2px solid #E2E8F0; padding-left: 20px;">'
    f'<div style="font-size: 1.35rem; font-weight: 700; color: #334155;">현재 날씨: {current_desc}</div>'
    f'<div style="font-size: 1.05rem; color: #0284C7; font-weight: 600; margin-top: 4px;">💧 강수확률: {current_pop}%</div>'
    f'</div></div></div>',
    unsafe_allow_html=True
)

st.subheader("🗓️ 3일간 시간대별 예보 (아침 · 정오 · 저녁)")

if not forecast_data:
    st.error("기상청 API 데이터를 가져오지 못했습니다. Secrets의 `kma_api` 키가 올바른지 또는 공공데이터포털 활용승인 상태를 확인해 주세요.")
else:
    target_slots = [
        ("아침 (06:00)", "0600"),
        ("정오 (12:00)", "1200"),
        ("저녁 (18:00)", "1800"),
    ]

    day_labels = ["오늘", "내일", "모레"]
    cols = st.columns(3)

    for idx in range(3):
        target_day = now_kst + timedelta(days=idx)
        ymd = target_day.strftime("%Y%m%d")
        display_date = target_day.strftime("%m월 %d일 (%a)")

        with cols[idx]:
            slots_html = ""
            for label, hhmm in target_slots:
                info = forecast_data.get((ymd, hhmm))

                if info:
                    tmp = f"{info.get('TMP', '-')}°C"
                    pop = f"{info.get('POP', '0')}%"
                    emoji, desc = get_weather_emoji(info.get("SKY", "1"), info.get("PTY", "0"))
                    slots_html += (
                        f'<div class="time-slot">'
                        f'<div>'
                        f'<div style="font-weight: 700; color: #1E293B; font-size: 0.95rem;">{label}</div>'
                        f'<div style="font-size: 0.85rem; color: #64748B;">{desc} · 💧 {pop}</div>'
                        f'</div>'
                        f'<div style="font-size: 1.45rem; font-weight: 800; color: #0F172A;">{emoji} {tmp}</div>'
                        f'</div>'
                    )
                else:
                    slots_html += (
                        f'<div class="time-slot" style="opacity: 0.65;">'
                        f'<div>'
                        f'<div style="font-weight: 700; color: #475569; font-size: 0.95rem;">{label}</div>'
