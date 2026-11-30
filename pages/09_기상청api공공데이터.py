
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import math
import re

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# =========================================================
# 1. 기본 설정
# =========================================================

st.set_page_config(
    page_title="대한민국 프리미엄 날씨",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

KST = ZoneInfo("Asia/Seoul")

KMA_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

AIR_URL = (
    "https://apis.data.go.kr/B552584/"
    "ArpltnInforInqireSvc"
)

REGION_URL = (
    "https://raw.githubusercontent.com/"
    "junjun3180/JSON-South-Korea-Administrative-District-JSON-Data/"
    "main/regions.json"
)

# =========================================================
# 2. 디자인 CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Pretendard', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 0%, #173B75 0%, transparent 32%),
        linear-gradient(145deg, #07152E 0%, #102D56 55%, #07152E 100%);
    color: #F8FAFC;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #10294B, #08172D);
    border-right: 1px solid rgba(255,255,255,0.1);
}

[data-testid="stSidebar"] * {
    color: #E2E8F0;
}

h1, h2, h3, h4, p, label {
    color: #F8FAFC;
}

.main-title {
    font-size: 38px;
    font-weight: 800;
    letter-spacing: -1.5px;
    background: linear-gradient(90deg,#FFFFFF,#A5D8FF);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.sub-title {
    color: #A9C5E8;
    font-size: 14px;
    margin-top: -10px;
}

.weather-hero {
    background: linear-gradient(
        125deg,
        rgba(54,135,231,0.75),
        rgba(31,82,150,0.48),
        rgba(95,120,220,0.28)
    );
    border: 1px solid rgba(255,255,255,0.23);
    border-radius: 28px;
    padding: 32px;
    box-shadow: 0 18px 55px rgba(0,0,0,0.2);
    backdrop-filter: blur(18px);
}

.hero-temp {
    font-size: 78px;
    font-weight: 800;
    letter-spacing: -5px;
    line-height: 1.1;
}

.hero-icon {
    font-size: 65px;
}

.hero-description {
    font-size: 19px;
    color: #E0EEFF;
    font-weight: 600;
}

.weather-card {
    background: rgba(255,255,255,0.075);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 20px;
    padding: 20px;
    margin-bottom: 12px;
    backdrop-filter: blur(12px);
}

.forecast-card {
    background: linear-gradient(
        145deg,
        rgba(64,125,205,0.28),
        rgba(255,255,255,0.055)
    );
    border: 1px solid rgba(255,255,255,0.15);
    border-radius: 22px;
    padding: 22px 18px;
    min-height: 285px;
}

.forecast-time {
    color: #B8D5F5;
    font-size: 13px;
    font-weight: 600;
}

.forecast-icon {
    font-size: 34px;
    margin: 12px 0;
}

.forecast-temp {
    font-size: 23px;
    font-weight: 800;
}

.info-label {
    color: #A8C4E6;
    font-size: 12px;
}

.info-value {
    font-size: 21px;
    font-weight: 700;
    margin-top: 5px;
}

.section-title {
    font-size: 23px;
    font-weight: 800;
    margin-top: 28px;
    margin-bottom: 15px;
}

.small-muted {
    color: #A9C5E8;
    font-size: 12px;
}

div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px;
    padding: 15px;
}

div[data-testid="stMetric"] label {
    color: #BDD5F2 !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: white !important;
}

.stButton button {
    border-radius: 12px;
    background: linear-gradient(90deg,#3B82F6,#2563EB);
    color: white;
    border: none;
    font-weight: 700;
    min-height: 44px;
}

.stButton button:hover {
    background: linear-gradient(90deg,#60A5FA,#3B82F6);
    color: white;
}

[data-testid="stSelectbox"] > div > div,
[data-testid="stTextInput"] input {
    background-color: #19375F;
    color: white;
    border-radius: 12px;
}

hr {
    border-color: rgba(255,255,255,0.13);
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. API 키 확인
# =========================================================

try:
    KMA_KEY = st.secrets["kma_api"]
except Exception:
    KMA_KEY = ""

try:
    AIR_KEY = st.secrets["airkorea_api"]
except Exception:
    AIR_KEY = ""


# =========================================================
# 4. 시간 및 기상청 발표시각 계산
# =========================================================

def now_kst():
    return datetime.now(KST)


def get_latest_forecast_base():
    now = now_kst() - timedelta(minutes=10)

    hours = [2, 5, 8, 11, 14, 17, 20, 23]

    candidates = [
        datetime(
            now.year, now.month, now.day,
            hour, 0, tzinfo=KST
        )
        for hour in hours
    ]

    valid = [x for x in candidates if x <= now]

    if valid:
        base = valid[-1]
    else:
        yesterday = now - timedelta(days=1)
        base = yesterday.replace(
            hour=23, minute=0, second=0, microsecond=0
        )

    return base.strftime("%Y%m%d"), base.strftime("%H00")


def get_latest_ncst_base():
    now = now_kst() - timedelta(minutes=10)
    return now.strftime("%Y%m%d"), now.strftime("%H00")


# =========================================================
# 5. 전국 행정구역 불러오기
# =========================================================

@st.cache_data(ttl=86400)
def load_regions():
    response = requests.get(
        REGION_URL,
        timeout=20
    )
    response.raise_for_status()

    data = response.json()
    return data["regions"]


# =========================================================
# 6. 지역명으로 위도와 경도 찾기
# =========================================================

@st.cache_data(ttl=86400)
def get_coordinates(address):

    url = "https://nominatim.openstreetmap.org/search"

    headers = {
        "User-Agent": "KoreaPremiumWeatherApp/1.0"
    }

    params = {
        "q": address,
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "kr"
    }

    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    if not result:
        raise ValueError(
            "선택한 지역의 좌표를 찾을 수 없습니다."
        )

    return float(result[0]["lat"]), float(result[0]["lon"])


# =========================================================
# 7. 위경도 -> 기상청 격자 좌표 변환
# =========================================================

def convert_to_grid(lat, lon):

    RE = 6371.00877
    GRID = 5.0
    SLAT1 = 30.0
    SLAT2 = 60.0
    OLON = 126.0
    OLAT = 38.0
    XO = 43
    YO = 136

    DEGRAD = math.pi / 180.0

    re = RE / GRID

    slat1 = SLAT1 * DEGRAD
    slat2 = SLAT2 * DEGRAD

    olon = OLON * DEGRAD
    olat = OLAT * DEGRAD

    sn = (
        math.log(math.cos(slat1) / math.cos(slat2))
        / math.log(
            math.tan(math.pi * 0.25 + slat2 * 0.5)
            / math.tan(math.pi * 0.25 + slat1 * 0.5)
        )
    )

    sf = (
        math.tan(math.pi * 0.25 + slat1 * 0.5) ** sn
        * math.cos(slat1) / sn
    )

    ro = (
        re * sf
        / math.tan(math.pi * 0.25 + olat * 0.5) ** sn
    )

    ra = (
        re * sf
        / math.tan(math.pi * 0.25 + lat * DEGRAD * 0.5) ** sn
    )

    theta = lon * DEGRAD - olon

    if theta > math.pi:
        theta -= 2.0 * math.pi

    if theta < -math.pi:
        theta += 2.0 * math.pi

    theta *= sn

    x = ra * math.sin(theta) + XO + 0.5
    y = ro - ra * math.cos(theta) + YO + 0.5

    return int(x), int(y)


# =========================================================
# 8. 기상청 API 요청
# =========================================================

def request_kma(endpoint, base_date, base_time, nx, ny):

    url = f"{KMA_URL}/{endpoint}"

    params = {
        "serviceKey": KMA_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    try:
        data = response.json()
    except ValueError:
        raise ValueError(
            "기상청에서 JSON 응답을 받지 못했습니다. "
            "API 키가 디코딩 키인지 확인해주세요."
        )

    header = data.get(
        "response", {}
    ).get("header", {})

    result_code = str(header.get("resultCode", ""))

    if result_code != "00":
        message = header.get(
            "resultMsg", "알 수 없는 API 오류"
        )
        raise ValueError(
            f"기상청 API 오류 ({result_code}): {message}"
        )

    items = (
        data.get("response", {})
        .get("body", {})
        .get("items", {})
        .get("item", [])
    )

    if isinstance(items, dict):
        items = [items]

    if not items:
        raise ValueError(
            "기상청에서 예보 데이터를 제공하지 않았습니다."
        )

    return items


# =========================================================
# 9. 예보 데이터 가져오기
# =========================================================

@st.cache_data(ttl=600)
def get_weather_data(nx, ny):

    base_date, base_time = get_latest_forecast_base()

    forecast = request_kma(
        "getVilageFcst",
        base_date,
        base_time,
        nx,
        ny
    )

    ncst = None

    try:
        ncst_date, ncst_time = get_latest_ncst_base()

        ncst = request_kma(
            "getUltraSrtNcst",
            ncst_date,
            ncst_time,
            nx,
            ny
        )

    except Exception:
        ncst = None

    return forecast, ncst, base_date, base_time


# =========================================================
# 10. 대기질 API
# =========================================================

AIR_SIDO = {
    "서울특별시": "서울",
    "부산광역시": "부산",
    "대구광역시": "대구",
    "인천광역시": "인천",
    "광주광역시": "광주",
    "대전광역시": "대전",
    "울산광역시": "울산",
    "세종특별자치시": "세종",
    "경기도": "경기",
    "강원특별자치도": "강원",
    "충청북도": "충북",
    "충청남도": "충남",
    "전북특별자치도": "전북",
    "전라남도": "전남",
    "경상북도": "경북",
    "경상남도": "경남",
    "제주특별자치도": "제주"
}


def air_grade(value, fine=False):

    if value is None:
        return "정보 없음"

    if fine:
        if value <= 15:
            return "좋음"
        elif value <= 35:
            return "보통"
        elif value <= 75:
            return "나쁨"
        return "매우 나쁨"

    if value <= 30:
        return "좋음"
    elif value <= 80:
        return "보통"
    elif value <= 150:
        return "나쁨"

    return "매우 나쁨"


@st.cache_data(ttl=1800)
def get_air_quality(sido):

    if not AIR_KEY:
        return None

    url = f"{AIR_URL}/getCtprvnRltmMesureDnsty"

    params = {
        "serviceKey": AIR_KEY,
        "returnType": "json",
        "numOfRows": 100,
        "pageNo": 1,
        "sidoName": sido,
        "ver": "1.0"
    }

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    items = (
        data.get("response", {})
        .get("body", {})
        .get("items", [])
    )

    if not items:
        return None

    if isinstance(items, dict):
        items = [items]

    def average(key):
        values = []

        for item in items:
            try:
                value = float(item.get(key, "-"))
                if value >= 0:
                    values.append(value)
            except (ValueError, TypeError):
                pass

        if not values:
            return None

        return round(sum(values) / len(values), 1)

    return {
        "pm10": average("pm10Value"),
        "pm25": average("pm25Value"),
        "station_count": len(items)
    }


# =========================================================
# 11. 날씨 코드 해석
# =========================================================

def weather_info(sky, pty):

    try:
        sky = int(float(sky))
    except (ValueError, TypeError):
        sky = 3

    try:
        pty = int(float(pty))
    except (ValueError, TypeError):
        pty = 0

    if pty == 1:
        return "비", "🌧️"

    if pty == 2:
        return "비/눈", "🌨️"

    if pty == 3:
        return "눈", "❄️"

    if pty == 4:
        return "소나기", "🌦️"

    if pty == 5:
        return "빗방울", "🌦️"

    if pty == 6:
        return "빗방울/눈날림", "🌨️"

    if pty == 7:
        return "눈날림", "🌨️"

    if sky == 1:
        return "맑음", "☀️"

    if sky == 3:
        return "구름 많음", "⛅"

    if sky == 4:
        return "흐림", "☁️"

    return "날씨 정보 없음", "🌤️"


def parse_number(value):

    if value is None:
        return None

    value = str(value).strip()

    if value in ["", "-", "None"]:
        return None

    match = re.search(r"-?\d+\.?\d*", value)

    if not match:
        return None

    return float(match.group())


def category_value(data, category):

    for item in data:
        if item.get("category") == category:
            return item.get("obsrValue")

    return None


def forecast_value(items, category, date, time):

    for item in items:

        if (
            item.get("category") == category
            and item.get("fcstDate") == date
            and item.get("fcstTime") == time
        ):
            return item.get("fcstValue")

    return None


def direction_text(degree):

    if degree is None:
        return "-"

    directions = [
        "북", "북북동", "북동", "동북동",
        "동", "동남동", "남동", "남남동",
        "남", "남남서", "남서", "서남서",
        "서", "서북서", "북서", "북북서"
    ]

    index = int((float(degree) + 11.25) / 22.5) % 16

    return directions[index]


# =========================================================
# 12. 체감온도 참고 계산
# =========================================================

def calculate_feels_like(temp, wind):

    if temp is None or wind is None:
        return None

    # 바람 냉각 지수는 기온 10도 이하,
    # 풍속 약 4.8km/h 이상일 때만 적용
    wind_kmh = wind * 3.6

    if temp > 10 or wind_kmh < 4.8:
        return None

    feels = (
        13.12
        + 0.6215 * temp
        - 11.37 * (wind_kmh ** 0.16)
        + 0.3965 * temp * (wind_kmh ** 0.16)
    )

    return round(feels, 1)


# =========================================================
# 13. 시간대별 예보 구성
# =========================================================

def make_daypart(items, date, target_hour, start_hour, end_hour):

    available = []

    for item in items:

        if item.get("fcstDate") != date:
            continue

        hour = int(item.get("fcstTime", "0000")[:2])

        if start_hour <= hour <= end_hour:

            available.append(hour)

    if not available:

        for item in items:
            if item.get("fcstDate") == date:
                available.append(
                    int(item.get("fcstTime", "0000")[:2])
                )

    if not available:
        return None

    selected_hour = min(
        available,
        key=lambda x: abs(x - target_hour)
    )

    selected_time = f"{selected_hour:02d}00"

    temp = parse_number(
        forecast_value(items, "TMP", date, selected_time)
    )

    sky = forecast_value(
        items, "SKY", date, selected_time
    )

    pty = forecast_value(
        items, "PTY", date, selected_time
    )

    pop = parse_number(
        forecast_value(items, "POP", date, selected_time)
    )

    reh = parse_number(
        forecast_value(items, "REH", date, selected_time)
    )

    wsd = parse_number(
        forecast_value(items, "WSD", date, selected_time)
    )

    pcp = forecast_value(
        items, "PCP", date, selected_time
    )

    description, icon = weather_info(sky, pty)

    return {
        "hour": selected_hour,
        "temp": temp,
        "sky": sky,
        "pty": pty,
        "description": description,
        "icon": icon,
        "pop": pop,
        "reh": reh,
        "wsd": wsd,
        "pcp": pcp
    }


# =========================================================
# 14. 옷차림 추천
# =========================================================

def outfit_recommendation(temp):

    if temp is None:
        return "기온 정보 확인 필요", "👕"

    if temp < 0:
        return "두꺼운 패딩, 목도리, 장갑", "🧥"

    elif temp < 5:
        return "패딩, 두꺼운 코트, 니트", "🧣"

    elif temp < 10:
        return "코트, 재킷, 따뜻한 니트", "🧥"

    elif temp < 15:
        return "가디건, 얇은 재킷, 긴팔", "🧥"

    elif temp < 20:
        return "맨투맨, 얇은 가디건", "👕"

    elif temp < 23:
        return "긴팔 티셔츠, 얇은 셔츠", "👔"

    elif temp < 28:
        return "반팔, 얇은 바지", "👕"

    else:
        return "반팔, 반바지, 시원한 옷", "🩳"


# =========================================================
# 15. 우산 필요 여부
# =========================================================

def umbrella_recommendation(pop, pty, pcp):

    rain = parse_number(pcp)

    if pop is not None and pop >= 50:
        return "우산 챙기기 추천", "☂️"

    if pty is not None:

        try:
            if int(float(pty)) != 0:
                return "우산 챙기기 추천", "☂️"
        except (ValueError, TypeError):
            pass

    if rain is not None and rain > 0:
        return "우산 챙기기 추천", "☂️"

    return "우산 필요 가능성 낮음", "☀️"


# =========================================================
# 16. UI 시작
# =========================================================

st.markdown(
    '<div class="main-title">WEATHER KOREA</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    '대한민국 프리미엄 실시간 날씨 예보 서비스'
    '</div>',
    unsafe_allow_html=True
)

st.write("")

# =========================================================
# 17. 지역 선택
# =========================================================

if not KMA_KEY:
    st.error(
        "기상청 API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Settings → Secrets에서 "
        "kma_api 설정을 확인해주세요."
    )
    st.stop()

with st.sidebar:

    st.markdown("## 📍 지역 선택")
    st.caption("전국 시·군·구 날씨를 검색할 수 있습니다.")

    try:
        regions = load_regions()
    except Exception as e:
        st.error(f"전국 지역 목록을 불러오지 못했습니다: {e}")
        st.stop()

    sido_names = [
        region["adm_nm"] for region in regions
    ]

    sido = st.selectbox(
        "시·도 선택",
        sido_names,
        index=0
    )

    selected_region = next(
        x for x in regions if x["adm_nm"] == sido
    )

    districts = selected_region.get("districts", [])

    search_region = st.text_input(
        "🔎 시·군·구 검색",
        placeholder="예: 강남구, 수원시, 춘천시"
    )

    district_names = [
        x["adm_nm"] for x in districts
    ]

    if search_region.strip():

        filtered = [
            name for name in district_names
            if search_region.strip() in name
        ]

        if filtered:
            district_names = filtered
        else:
            st.warning("검색 결과가 없습니다.")

    if district_names:

        district = st.selectbox(
            "시·군·구 선택",
            district_names
        )

        district_data = next(
            (
                x for x in districts
                if x["adm_nm"] == district
            ),
            None
        )

        location_name = f"{sido} {district}"

    else:
        district = sido
        district_data = None
        location_name = sido

    st.divider()

    st.markdown("### ⚙️ 서비스 정보")
    st.caption("기상청 단기예보 API")
    st.caption("전국 행정구역 지원")
    st.caption("10분 단위 데이터 캐시")

    refresh = st.button(
        "🔄 날씨 새로고침",
        use_container_width=True
    )

    if refresh:
        get_weather_data.clear()
        get_air_quality.clear()
        st.rerun()


# =========================================================
# 18. 좌표 및 날씨 데이터
# =========================================================

try:

    with st.spinner("선택한 지역의 날씨를 불러오는 중입니다..."):

        lat, lon = get_coordinates(
            f"{location_name}, South Korea"
        )

        nx, ny = convert_to_grid(lat, lon)

        forecast_items, ncst_items, base_date, base_time = (
            get_weather_data(nx, ny)
        )

except Exception as e:

    st.error(
        f"날씨 데이터를 불러오지 못했습니다.\n\n{e}"
    )

    st.info(
        "API 인증키, 이용 신청 상태, 인터넷 연결, "
        "지역 좌표를 확인해주세요."
    )

    st.stop()


# =========================================================
# 19. 현재 날씨 데이터 계산
# =========================================================

now = now_kst()

today = now.strftime("%Y%m%d")

current_hour = now.hour

current_temp = None
current_rain = None
current_humidity = None
current_wind = None
current_wind_direction = None

if ncst_items:

    current_temp = parse_number(
        category_value(ncst_items, "T1H")
    )

    current_rain = category_value(
        ncst_items, "RN1"
    )

    current_humidity = parse_number(
        category_value(ncst_items, "REH")
    )

    current_wind = parse_number(
        category_value(ncst_items, "WSD")
    )

    current_wind_direction = parse_number(
        category_value(ncst_items, "VEC")
    )

# 현재 시각과 가장 가까운 예보 시간
current_forecast_hour = min(
    range(24),
    key=lambda x: abs(x - current_hour)
)

current_forecast_time = f"{current_forecast_hour:02d}00"

current_sky = forecast_value(
    forecast_items,
    "SKY",
    today,
    current_forecast_time
)

current_pty = forecast_value(
    forecast_items,
    "PTY",
    today,
    current_forecast_time
)

current_pop = parse_number(
    forecast_value(
        forecast_items,
        "POP",
        today,
        current_forecast_time
    )
)

current_description, current_icon = weather_info(
    current_sky,
    current_pty
)

# 관측값이 없는 경우 예보 기온 사용
if current_temp is None:

    current_temp = parse_number(
        forecast_value(
            forecast_items,
            "TMP",
            today,
            current_forecast_time
        )
    )

# 오늘 최고 / 최저 기온
today_max = None
today_min = None

for item in forecast_items:

    if item.get("fcstDate") != today:
        continue

    category = item.get("category")
    value = parse_number(item.get("fcstValue"))

    if category == "TMX" and value is not None:
        today_max = value

    if category == "TMN" and value is not None:
        today_min = value

# 체감온도
feels_like = calculate_feels_like(
    current_temp,
    current_wind
)

# 풍향
wind_direction = direction_text(
    current_wind_direction
)


# =========================================================
# 20. 오늘 날씨 메인 화면
# =========================================================

st.markdown(
    f"""
    <div class="weather-hero">
        <div style="color:#D6E8FF;font-size:15px;font-weight:600;">
            📍 {location_name}
        </div>
        <div style="display:flex;justify-content:space-between;
                    align-items:center;flex-wrap:wrap;">
            <div>
                <div class="hero-temp">
                    {f"{current_temp:.1f}°" if current_temp is not None else "--"}
                </div>
                <div class="hero-description">
                    {current_description}
                </div>
                <div style="color:#D6E8FF;margin-top:12px;">
                    {now.strftime("%Y년 %m월 %d일 %H:%M")}
                </div>
            </div>
            <div class="hero-icon">
                {current_icon}
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    '<div class="section-title">🌡️ 오늘의 상세 날씨</div>',
    unsafe_allow_html=True
)

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric(
        "최고 기온",
        f"{today_max:.1f}°C" if today_max is not None else "-"
    )

with c2:
    st.metric(
        "최저 기온",
        f"{today_min:.1f}°C" if today_min is not None else "-"
    )

with c3:
    st.metric(
        "체감온도",
        f"{feels_like:.1f}°C" if feels_like is not None else "계산 조건 아님"
    )

with c4:
    st.metric(
        "강수확률",
        f"{current_pop:.0f}%" if current_pop is not None else "-"
    )

c5, c6, c7, c8 = st.columns(4)

with c5:
    st.metric(
        "습도",
        f"{current_humidity:.0f}%" if current_humidity is not None else "-"
    )

with c6:
    st.metric(
        "풍속",
        f"{current_wind:.1f} m/s" if current_wind is not None else "-"
    )

with c7:
    st.metric(
        "풍향",
        wind_direction
    )

with c8:
    st.metric(
        "강수량",
        str(current_rain) if current_rain is not None else "-"
    )

st.caption(
    "체감온도는 기상청 직접 제공 항목이 아닌 바람 냉각 지수 참고값입니다. "
    "기온 10℃ 이하 및 풍속 조건을 충족할 때만 표시합니다."
)


# =========================================================
# 21. 3일 예보 카드
# =========================================================

st.markdown(
    '<div class="section-title">📅 3일간의 날씨 예보</div>',
    unsafe_allow_html=True
)

forecast_dates = [
    (now + timedelta(days=i)).strftime("%Y%m%d")
    for i in range(3)
]

day_labels = ["오늘", "내일", "모레"]

day_columns = st.columns(3)

for i, date in enumerate(forecast_dates):

    morning = make_daypart(
        forecast_items,
        date,
        8,
        6,
        9
    )

    noon = make_daypart(
        forecast_items,
        date,
        13,
        11,
        14
    )

    evening = make_daypart(
        forecast_items,
        date,
        19,
        18,
        21
    )

    day_items = [
        morning,
        noon,
        evening
    ]

    day_temps = [
        x["temp"] for x in day_items
        if x is not None and x["temp"] is not None
    ]

    min_temp = min(day_temps) if day_temps else None
    max_temp = max(day_temps) if day_temps else None

    with day_columns[i]:

        st.markdown(
            f"""
            <div class="forecast-card">
                <div style="font-size:20px;font-weight:800;">
                    {day_labels[i]}
                </div>
                <div class="small-muted">
                    {date[4:6]}월 {date[6:8]}일
                </div>
                <div style="margin:12px 0;font-size:14px;color:#C5DCFA;">
                    최고 {f"{max_temp:.1f}°" if max_temp is not None else "-"}
                    &nbsp; / &nbsp;
                    최저 {f"{min_temp:.1f}°" if min_temp is not None else "-"}
                </div>
            """,
            unsafe_allow_html=True
        )

        for name, data in zip(
            ["🌅 아침", "☀️ 정오", "🌙 저녁"],
            day_items
        ):

            if data is None:

                st.markdown(
                    f"""
                    <div style="border-top:1px solid rgba(255,255,255,0.1);
                                padding:12px 0;">
                        <div class="forecast-time">{name}</div>
                        <div style="color:#A9C5E8;">예보 없음</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                continue

            temp_text = (
                f"{data['temp']:.1f}°C"
                if data["temp"] is not None
                else "-"
            )

            pop_text = (
                f"{data['pop']:.0f}%"
                if data["pop"] is not None
                else "-"
            )

            st.markdown(
                f"""
                <div style="border-top:1px solid rgba(255,255,255,0.1);
                            padding:12px 0;">
                    <div class="forecast-time">
                        {name} · {data['hour']:02d}:00
                    </div>
                    <div style="display:flex;align-items:center;
                                justify-content:space-between;">
                        <div class="forecast-icon">
                            {data['icon']}
                        </div>
                        <div style="text-align:right;">
                            <div class="forecast-temp">{temp_text}</div>
                            <div class="small-muted">
                                {data['description']}
                            </div>
                        </div>
                    </div>
                    <div class="small-muted">
                        강수확률 {pop_text}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("</div>", unsafe_allow_html=True)


# =========================================================
# 22. 시간대별 기온 그래프
# =========================================================

st.markdown(
    '<div class="section-title">📈 시간대별 기온 변화</div>',
    unsafe_allow_html=True
)

graph_rows = []

for item in forecast_items:

    if (
        item.get("category") == "TMP"
        and item.get("fcstDate") in forecast_dates
    ):

        temp = parse_number(item.get("fcstValue"))

        if temp is not None:

            graph_rows.append({
                "시간": (
                    item["fcstDate"][4:6] + "/"
                    + item["fcstDate"][6:8] + " "
                    + item["fcstTime"][:2] + "시"
                ),
                "기온": temp
            })

graph_df = pd.DataFrame(graph_rows)

if not graph_df.empty:

    fig = px.line(
        graph_df,
        x="시간",
        y="기온",
        markers=True,
        title="3일간 시간대별 기온 변화"
    )

    fig.update_traces(
        line=dict(color="#60A5FA", width=3),
        marker=dict(size=7)
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.035)",
        font=dict(color="#E2EEFF"),
        xaxis=dict(
            title="예보 시간",
            gridcolor="rgba(255,255,255,0.08)"
        ),
        yaxis=dict(
            title="기온 (℃)",
            gridcolor="rgba(255,255,255,0.08)"
        ),
        height=400,
        margin=dict(l=20,r=20,t=55,b=20)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

else:
    st.info("기온 그래프 데이터가 없습니다.")


# =========================================================
# 23. 미세먼지 / 초미세먼지
# =========================================================

st.markdown(
    '<div class="section-title">🌫️ 실시간 대기질 정보</div>',
    unsafe_allow_html=True
)

if not AIR_KEY:

    st.warning(
        "에어코리아 API 키가 등록되지 않았습니다. "
        "미세먼지 기능을 이용하려면 airkorea_api 키를 추가해주세요."
    )

else:

    try:

        air_sido = AIR_SIDO[sido]

        air_data = get_air_quality(air_sido)

        if air_data:

            pm10 = air_data["pm10"]
            pm25 = air_data["pm25"]

            a1, a2 = st.columns(2)

            with a1:

                st.markdown(
                    '<div class="weather-card">',
                    unsafe_allow_html=True
                )

                st.markdown("### 미세먼지 PM10")

                st.markdown(
                    f"## {pm10 if pm10 is not None else '-'} ㎍/㎥"
                )

                st.markdown(
                    f"**{air_grade(pm10)}**"
                )

                st.markdown("</div>", unsafe_allow_html=True)

            with a2:

                st.markdown(
                    '<div class="weather-card">',
                    unsafe_allow_html=True
                )

                st.markdown("### 초미세먼지 PM2.5")

                st.markdown(
                    f"## {pm25 if pm25 is not None else '-'} ㎍/㎥"
                )

                st.markdown(
                    f"**{air_grade(pm25, fine=True)}**"
                )

                st.markdown("</div>", unsafe_allow_html=True)

            st.caption(
                f"{sido} 전체 측정소 {air_data['station_count']}곳의 "
                "실시간 측정값 평균입니다. 선택한 시·군·구의 개별 측정값은 아닙니다."
            )

        else:

            st.info("현재 대기질 자료가 없습니다.")

    except Exception as e:

        st.warning(
            f"대기질 정보를 가져오지 못했습니다: {e}"
        )


# =========================================================
# 24. 옷차림 및 우산 추천
# =========================================================

st.markdown(
    '<div class="section-title">👕 오늘의 생활 날씨 가이드</div>',
    unsafe_allow_html=True
)

outfit, outfit_icon = outfit_recommendation(
    current_temp
)

umbrella, umbrella_icon = umbrella_recommendation(
    current_pop,
    current_pty,
    current_rain
)

guide1, guide2 = st.columns(2)

with guide1:

    st.markdown(
        f"""
        <div class="weather-card">
            <div style="font-size:15px;color:#B8D5F5;">
                👕 추천 옷차림
            </div>
            <div style="font-size:38px;margin:10px 0;">
                {outfit_icon}
            </div>
            <div style="font-size:20px;font-weight:800;">
                {outfit}
            </div>
            <div class="small-muted">
                오늘 기온을 기준으로 한 참고 추천
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

with guide2:

    st.markdown(
        f"""
        <div class="weather-card">
            <div style="font-size:15px;color:#B8D5F5;">
                ☂️ 우산 준비
            </div>
            <div style="font-size:38px;margin:10px 0;">
                {umbrella_icon}
            </div>
            <div style="font-size:20px;font-weight:800;">
                {umbrella}
            </div>
            <div class="small-muted">
                현재 시간대의 강수 정보를 기준으로 한 참고 안내
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =========================================================
# 25. 하단 정보
# =========================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;padding:20px 0;color:#A9C5E8;">
        <div style="font-size:17px;font-weight:800;">
            WEATHER KOREA
        </div>
        <div style="font-size:12px;margin-top:8px;">
            기상청 단기예보 조회서비스 · 에어코리아 실시간 대기질 정보
        </div>
        <div style="font-size:11px;margin-top:6px;">
            기상정보는 API 제공 시각과 관측 상황에 따라 차이가 발생할 수 있습니다.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)
