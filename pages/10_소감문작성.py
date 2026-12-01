
import streamlit as st
import math
from google import genai
from google.genai import types

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="AI 소감문 작성기",
    page_icon="✍️",
    layout="centered"
)

# ==========================================
# 2. 디자인 CSS
# ==========================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Noto Sans KR', sans-serif;
    }

    .stApp {
        background-color: #FFFFFF;
    }

    .block-container {
        max-width: 850px;
        padding-top: 2.5rem;
        padding-bottom: 4rem;
    }

    .main-title {
        font-size: 35px;
        font-weight: 800;
        color: #202124;
        letter-spacing: -1.5px;
        margin-bottom: 8px;
    }

    .sub-title {
        color: #777777;
        font-size: 15px;
        margin-bottom: 30px;
    }

    .section-title {
        font-size: 19px;
        font-weight: 700;
        color: #202124;
        margin-top: 25px;
        margin-bottom: 10px;
    }

    .info-box {
        background: #F7F8FA;
        border: 1px solid #E8EAED;
        padding: 15px 18px;
        border-radius: 12px;
        color: #555555;
        font-size: 13px;
        line-height: 1.8;
    }

    .result-box {
        background: #FAFAFA;
        border: 1px solid #E5E7EB;
        border-radius: 14px;
        padding: 20px;
        margin-top: 15px;
        color: #252525;
        line-height: 2;
    }

    div.stButton > button {
        border-radius: 10px;
        height: 48px;
        font-weight: 700;
        border: 1px solid #E5E7EB;
    }

    div.stButton > button[kind="primary"] {
        background: #202124;
        color: white;
        border: none;
    }

    div.stButton > button[kind="primary"]:hover {
        background: #444444;
        color: white;
    }

    div[data-testid="stTextArea"] textarea {
        border-radius: 10px;
        line-height: 1.8;
    }

    div[data-testid="stTextInput"] input {
        border-radius: 10px;
    }

    .footer {
        text-align: center;
        color: #AAAAAA;
        font-size: 12px;
        margin-top: 50px;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 필수 단어 30개
# ==========================================

WORDS = [
    "성찰하다", "깨달음", "밑거름", "터닝포인트", "도약하다",
    "내면화하다", "시야", "자양분", "벅차오르다", "뭉클하다",
    "여운", "전율", "울림", "매료되다", "경이롭다",
    "정진하다", "되새기다", "마음가짐", "원동력", "발돋움",
    "초심", "실천하다", "헌신하다", "소중함", "동행하다",
    "유대감", "시너지", "배려", "고마움", "뜻깊다"
]


# ==========================================
# 4. Gemini API 연결
# ==========================================

def get_gemini_client():

    try:
        api_key = st.secrets["gemini_api"]

        if not api_key:
            raise ValueError("API 키가 비어 있습니다.")

        return genai.Client(api_key=api_key)

    except KeyError:
        st.error(
            "Gemini API 키를 찾을 수 없습니다. "
            "Streamlit Secrets에 gemini_api를 등록했는지 확인해 주세요."
        )
        return None

    except Exception as e:
        st.error(f"API 연결 오류: {e}")
        return None


# ==========================================
# 5. 글자 수 계산
# ==========================================

def count_characters(text):
    """공백과 줄바꿈을 포함한 글자 수"""
    return len(text)


def get_length_range(target):
    minimum = math.ceil(target * 0.95)
    maximum = math.floor(target * 1.05)

    return minimum, maximum


# ==========================================
# 6. 선택 단어 사용 여부 검사
# ==========================================

def check_keywords(text, selected_words):

    results = []

    for word in selected_words:

        # 동사의 기본형을 어간 중심으로 검사
        if word.endswith("하다"):
            search_word = word[:-2]
        elif word.endswith("되다"):
            search_word = word[:-2]
        elif word.endswith("르다"):
            search_word = word[:-1]
        else:
            search_word = word

        used = search_word in text

        results.append({
            "word": word,
            "used": used
        })

    return results


# ==========================================
# 7. Gemini 소감문 생성 함수
# ==========================================

def generate_review(
    education,
    target_length,
    selected_words,
    short_impression,
    previous_text=""
):

    client = get_gemini_client()

    if client is None:
        return None

    minimum, maximum = get_length_range(target_length)

    words_text = ", ".join(selected_words)

    if short_impression.strip():
        impression_text = short_impression.strip()
    else:
        impression_text = "사용자가 별도의 소감을 입력하지 않았습니다. 교육 주제를 바탕으로 자연스럽게 작성해 주세요."

    if previous_text:
        previous_instruction = f"""
기존에 작성한 글이 있습니다.

{previous_text}

위 글을 그대로 반복하지 말고 새로운 문장 구성과 표현을 사용하여
다시 작성해 주세요.
"""
    else:
        previous_instruction = ""

    prompt = f"""
당신은 한국 고등학생의 학교 교육 소감문 작성을 도와주는 글쓰기 전문가입니다.

다음 조건을 모두 지켜 소감문을 작성해 주세요.

[교육 정보]
교육 주제: {education}

[글자 수]
목표 글자 수: {target_length}자
허용 범위: {minimum}자 ~ {maximum}자

공백과 줄바꿈을 포함하여 글자 수를 계산합니다.
반드시 허용 범위 안에 들어오도록 작성해 주세요.

[반드시 활용해야 하는 단어]
{words_text}

매우 중요한 조건:
1. 위에 제시된 선택 단어를 전부 활용해야 합니다.
2. 단어를 억지로 나열하지 말고 문맥에 맞게 자연스럽게 사용합니다.
3. 동사나 형용사는 자연스럽게 활용형으로 바꾸어도 됩니다.
4. 단어의 원래 의미가 유지되어야 합니다.
5. 선택된 단어가 빠지지 않았는지 마지막에 스스로 확인합니다.

[사용자가 입력한 간단한 소감]
{impression_text}

[작성 스타일]
1. 실제 고등학생이 직접 작성한 것처럼 자연스럽고 진솔하게 작성합니다.
2. 지나치게 어려운 단어와 전문적인 표현은 피합니다.
3. 지나치게 감성적이거나 과장된 표현은 사용하지 않습니다.
4. 교육에서 느낀 점, 새롭게 알게 된 점, 앞으로의 실천 의지를 구체적으로 작성합니다.
5. 문장 사이의 흐름이 자연스럽도록 구성합니다.
6. 사용자가 입력하지 않은 구체적인 교육 경험이나 사실을 지어내지 않습니다.
7. 뻔한 표현을 반복하지 않습니다.
8. 소감문은 하나의 완성된 글로 작성합니다.

[출력 형식]
소감문 본문만 출력합니다.
제목, 인사말, 설명, 글자 수 안내, 단어 목록은 출력하지 않습니다.

{previous_instruction}

최종 출력 전에 글자 수와 선택 단어 활용 여부를 스스로 점검해 주세요.
"""

    try:

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.75
            )
        )

        result = response.text

        if not result or not result.strip():
            st.error("AI가 빈 결과를 반환했습니다. 다시 시도해 주세요.")
            return None

        result = result.strip()

        # 글자 수 범위 확인 및 한 차례 보정
        for attempt in range(2):

            current_length = count_characters(result)

            if minimum <= current_length <= maximum:
                break

            correction_prompt = f"""
아래 소감문을 수정해 주세요.

목표 글자 수: {target_length}자
허용 범위: {minimum}~{maximum}자
현재 글자 수: {current_length}자

선택 단어: {words_text}

기존 소감문:
{result}

조건:
- 공백 포함 글자 수가 반드시 허용 범위 안에 들어가야 합니다.
- 기존의 자연스럽고 진솔한 학생 문체를 유지합니다.
- 선택한 단어를 전부 자연스럽게 활용합니다.
- 내용을 불필요하게 반복하지 않습니다.
- 소감문 본문만 출력합니다.
"""

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=correction_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.5
                )
            )

            if response.text and response.text.strip():
                result = response.text.strip()

        return result

    except Exception as e:
        st.error(f"소감문 생성 중 오류가 발생했습니다: {e}")
        return None

    finally:
        if client is not None:
            client.close()


# ==========================================
# 8. 세션 상태 초기화
# ==========================================

if "review_result" not in st.session_state:
    st.session_state.review_result = ""

if "last_config" not in st.session_state:
    st.session_state.last_config = None


# ==========================================
# 9. 메인 화면
# ==========================================

st.markdown(
    '<div class="main-title">✍️ AI 소감문 작성기</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">교육에서 느낀 점을 바탕으로 나만의 소감문을 완성해 보세요.</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="info-box">
    <b>AI Reflection Writer</b><br>
    교육 주제와 핵심 단어를 선택하면 Gemini AI가
    자연스럽고 진솔한 소감문을 작성해 줍니다.
</div>
""", unsafe_allow_html=True)


# ==========================================
# 10. 교육 주제 입력
# ==========================================

st.markdown(
    '<div class="section-title">01. 어떤 교육을 받았나요?</div>',
    unsafe_allow_html=True
)

education = st.text_input(
    "교육 주제",
    placeholder="예: 학교폭력 예방 교육, 성폭력 예방 교육, 인성 교육 등",
    max_chars=150
)


# ==========================================
# 11. 글자 수 입력
# ==========================================

st.markdown(
    '<div class="section-title">02. 원하는 글자 수</div>',
    unsafe_allow_html=True
)

target_length = st.number_input(
    "목표 글자 수 (공백 포함)",
    min_value=100,
    max_value=3000,
    value=500,
    step=50
)

minimum, maximum = get_length_range(target_length)

st.caption(
    f"실제 작성 목표: {minimum}자 ~ {maximum}자 (±5%)"
)


# ==========================================
# 12. 단어 선택
# ==========================================

st.markdown(
    '<div class="section-title">03. 소감문에 활용할 단어 선택</div>',
    unsafe_allow_html=True
)

st.caption(
    "아래 30개 단어 중 최소 5개, 최대 20개를 선택해 주세요."
)

selected_words = st.multiselect(
    "활용할 단어",
    options=WORDS,
    max_selections=20,
    placeholder="소감문에 활용하고 싶은 단어를 선택하세요.",
    key="selected_words"
)

word_count = len(selected_words)

col1, col2 = st.columns(2)

with col1:
    st.metric("선택한 단어", f"{word_count} / 20개")

with col2:
    if word_count < 5:
        st.metric("선택 상태", "5개 이상 필요")
    else:
        st.metric("선택 상태", "선택 완료")

if word_count < 5:
    st.warning("단어를 최소 5개 이상 선택해야 합니다.")

elif word_count >= 5:
    st.success(f"{word_count}개의 단어를 선택했습니다.")


# ==========================================
# 13. 간단한 소감 입력
# ==========================================

st.markdown(
    '<div class="section-title">04. 나의 간단한 소감</div>',
    unsafe_allow_html=True
)

st.caption(
    "선택사항입니다. 직접 느낀 점을 입력하면 더욱 자연스러운 소감문을 만들 수 있습니다."
)

short_impression = st.text_area(
    "간단한 소감 입력",
    placeholder="예: 평소에는 별로 관심이 없었던 주제였지만 교육을 듣고 생각이 달라졌다...",
    height=130,
    max_chars=1500
)


# ==========================================
# 14. 소감문 생성
# ==========================================

st.markdown("---")

if st.button(
    "✨ AI 소감문 생성하기",
    type="primary",
    use_container_width=True
):

    if not education.strip():
        st.error("어떤 교육에 대한 소감문인지 입력해 주세요.")

    elif word_count < 5:
        st.error("단어를 최소 5개 이상 선택해 주세요.")

    elif word_count > 20:
        st.error("단어는 최대 20개까지 선택할 수 있습니다.")

    else:

        config = {
            "education": education,
            "target_length": int(target_length),
            "selected_words": list(selected_words),
            "short_impression": short_impression
        }

        st.session_state.last_config = config

        with st.spinner("Gemini AI가 소감문을 작성하고 있습니다..."):

            result = generate_review(
                education=education,
                target_length=int(target_length),
                selected_words=selected_words,
                short_impression=short_impression
            )

        if result:
            st.session_state.review_result = result
            st.rerun()


# ==========================================
# 15. 결과 출력 및 수정
# ==========================================

if st.session_state.review_result:

    st.markdown("---")

    st.markdown(
        '<div class="section-title">05. 완성된 소감문</div>',
        unsafe_allow_html=True
    )

    result = st.session_state.review_result

    current_length = count_characters(result)

    minimum, maximum = get_length_range(
        st.session_state.last_config["target_length"]
    )

    st.markdown("**소감문 직접 수정하기**")

    edited_result = st.text_area(
        "작성된 소감문",
        value=result,
        height=320,
        key="editable_result"
    )

    # 수정된 내용을 세션에 반영
    st.session_state.review_result = edited_result

    current_length = count_characters(edited_result)

    # 글자 수 표시
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("현재 글자 수", f"{current_length}자")

    with col2:
        st.metric(
            "목표 글자 수",
            f"{st.session_state.last_config['target_length']}자"
        )

    with col3:

        if minimum <= current_length <= maximum:
            st.metric("글자 수 상태", "적정")
        else:
            st.metric("글자 수 상태", "범위 초과")

    if minimum <= current_length <= maximum:
        st.success("목표 글자 수 범위에 들어왔습니다.")

    else:
        st.warning(
            f"목표 범위는 {minimum}~{maximum}자입니다. "
            "내용을 직접 수정하거나 다시 생성해 주세요."
        )

    # ======================================
    # 16. 단어 사용 여부 검사
    # ======================================

    st.markdown(
        '<div class="section-title">06. 선택 단어 사용 검사</div>',
        unsafe_allow_html=True
    )

    keyword_results = check_keywords(
        edited_result,
        st.session_state.last_config["selected_words"]
    )

    used_count = sum(
        1 for item in keyword_results if item["used"]
    )

    total_count = len(keyword_results)

    st.progress(
        used_count / total_count if total_count else 0
    )

    st.write(
        f"선택 단어 사용 확인: **{used_count} / {total_count}개**"
    )

    for item in keyword_results:

        if item["used"]:
            st.markdown(
                f"🟢 **{item['word']}** — 사용 확인"
            )
        else:
            st.markdown(
                f"🔴 **{item['word']}** — 사용 확인 필요"
            )

    if used_count == total_count:
        st.success("선택한 모든 단어가 소감문에 반영되었습니다.")
    else:
        st.warning(
            "사용되지 않은 단어가 있습니다. 다시 생성하거나 직접 수정해 주세요."
        )

    # ======================================
    # 17. 복사 및 다운로드
    # ======================================

    st.markdown("---")

    st.markdown(
        '<div class="section-title">07. 결과 저장하기</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "아래 소감문 코드 영역의 복사 버튼을 이용하면 내용을 복사할 수 있습니다."
    )

    st.code(
        edited_result,
        language=None
    )

    st.download_button(
        label="📄 TXT 파일 다운로드",
        data=edited_result.encode("utf-8-sig"),
        file_name="AI_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    # ======================================
    # 18. 다시 생성
    # ======================================

    st.markdown("---")

    if st.button(
        "🔄 같은 조건으로 소감문 다시 생성하기",
        use_container_width=True
    ):

        config = st.session_state.last_config

        with st.spinner("새로운 소감문을 작성하고 있습니다..."):

            new_result = generate_review(
                education=config["education"],
                target_length=config["target_length"],
                selected_words=config["selected_words"],
                short_impression=config["short_impression"],
                previous_text=edited_result
            )

        if new_result:
            st.session_state.review_result = new_result
            st.rerun()


# ==========================================
# 19. 하단 안내
# ==========================================

st.markdown("""
<div class="footer">
    AI Reflection Writer · Powered by Gemini<br>
    나만의 생각을 담아 더욱 뜻깊은 소감문을 완성하세요.
</div>
""", unsafe_allow_html=True)
