
import streamlit as st
import math
from google import genai

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="AI 소감문 작성기",
    page_icon="✍️",
    layout="centered"
)

MODEL_NAME = "gemini-3.8-flash"

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', sans-serif;
}

.stApp {
    background: #FFFFFF;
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
    padding: 17px;
    border-radius: 12px;
    color: #555555;
    font-size: 13px;
    line-height: 1.8;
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

div[data-testid="stTextArea"] textarea,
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
# 3. 단어 30개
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
# 4. Gemini 연결
# ==========================================

def get_gemini_client():

    try:
        api_key = st.secrets["gemini_api"]

        if not api_key:
            raise ValueError("API 키가 비어 있습니다.")

        return genai.Client(api_key=api_key)

    except KeyError:
        st.error(
            "Streamlit Secrets에서 gemini_api를 찾을 수 없습니다."
        )
        return None

    except Exception as e:
        st.error(f"API 연결 오류: {e}")
        return None


# ==========================================
# 5. Gemini 텍스트 생성
# ==========================================

def ask_gemini(prompt):

    client = get_gemini_client()

    if client is None:
        return None

    try:
        response = client.interactions.create(
            model=MODEL_NAME,
            input=prompt
        )

        result = response.output_text

        if not result or not result.strip():
            st.error("Gemini가 빈 응답을 반환했습니다.")
            return None

        return result.strip()

    except Exception as e:
        st.error(f"Gemini API 오류: {e}")
        return None

    finally:
        client.close()


# ==========================================
# 6. 글자 수 계산
# ==========================================

def count_characters(text):
    return len(text)


def get_length_range(target):

    minimum = math.ceil(target * 0.95)
    maximum = math.floor(target * 1.05)

    return minimum, maximum


# ==========================================
# 7. 단어 사용 여부 확인
# ==========================================

def check_keywords(text, selected_words):

    results = []

    for word in selected_words:

        # 기본형과 활용형의 공통 부분 검사
        if word.endswith("하다") or word.endswith("되다"):
            search_word = word[:-2]
        else:
            search_word = word

        used = search_word in text

        results.append({
            "word": word,
            "used": used
        })

    return results


# ==========================================
# 8. 소감문 생성
# ==========================================

def generate_review(
    education,
    target_length,
    selected_words,
    short_impression,
    previous_text=""
):

    minimum, maximum = get_length_range(target_length)

    words_text = ", ".join(selected_words)

    if short_impression.strip():
        impression_text = short_impression.strip()
    else:
        impression_text = (
            "사용자가 간단한 소감을 입력하지 않았습니다. "
            "교육 주제를 바탕으로 자연스럽게 작성하세요."
        )

    previous_instruction = ""

    if previous_text:
        previous_instruction = f"""
기존 소감문:
{previous_text}

기존 글과 다른 문장 구성으로 새롭게 작성하세요.
"""

    prompt = f"""
당신은 한국 고등학생의 학교 교육 소감문 작성을 도와주는 전문가입니다.

다음 조건을 모두 지켜 소감문을 작성하세요.

[교육 주제]
{education}

[목표 글자 수]
{target_length}자

[허용 글자 수]
{minimum}자 ~ {maximum}자

공백과 줄바꿈을 포함하여 계산합니다.

[반드시 활용할 단어]
{words_text}

[단어 활용 조건]
1. 선택한 단어를 전부 활용하세요.
2. 단어를 억지로 나열하지 마세요.
3. 문맥에 맞게 자연스럽게 활용형으로 바꾸어도 됩니다.
4. 단어의 원래 의미를 유지하세요.
5. 빠진 단어가 없는지 최종 확인하세요.

[사용자가 작성한 간단한 소감]
{impression_text}

[작성 문체]
1. 실제 고등학생이 직접 작성한 것처럼 자연스럽고 진솔하게 작성합니다.
2. 지나치게 어려운 표현은 사용하지 않습니다.
3. 교육에서 느낀 점과 새롭게 깨달은 점을 구체적으로 작성합니다.
4. 앞으로의 실천 의지를 자연스럽게 담습니다.
5. 과장된 감정 표현이나 뻔한 문장을 반복하지 않습니다.
6. 입력하지 않은 구체적인 경험을 지어내지 않습니다.

[출력 방식]
- 소감문 본문만 출력합니다.
- 제목이나 인사말은 작성하지 않습니다.
- 글자 수와 선택 단어 조건을 모두 지킵니다.

{previous_instruction}
"""

    result = ask_gemini(prompt)

    if not result:
        return None

    # 글자 수 자동 보정
    for attempt in range(2):

        current_length = count_characters(result)

        if minimum <= current_length <= maximum:
            break

        correction_prompt = f"""
다음 소감문을 수정하세요.

목표 글자 수: {target_length}자
허용 범위: {minimum}~{maximum}자
현재 글자 수: {current_length}자

반드시 활용할 단어:
{words_text}

기존 소감문:
{result}

조건:
1. 공백 포함 글자 수를 허용 범위에 맞추세요.
2. 선택한 단어를 전부 자연스럽게 활용하세요.
3. 학생다운 자연스러운 문체를 유지하세요.
4. 불필요한 반복은 피하세요.
5. 소감문 본문만 출력하세요.
"""

        corrected = ask_gemini(correction_prompt)

        if corrected:
            result = corrected

    return result


# ==========================================
# 9. 세션 상태
# ==========================================

if "review_result" not in st.session_state:
    st.session_state.review_result = ""

if "last_config" not in st.session_state:
    st.session_state.last_config = None

if "editable_result" not in st.session_state:
    st.session_state.editable_result = ""


# ==========================================
# 10. 메인 화면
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
# 11. 교육 주제
# ==========================================

st.markdown(
    '<div class="section-title">01. 어떤 교육을 받았나요?</div>',
    unsafe_allow_html=True
)

education = st.text_input(
    "교육 주제",
    placeholder="예: 학교폭력 예방 교육, 인성 교육 등",
    max_chars=150
)


# ==========================================
# 12. 글자 수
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

minimum, maximum = get_length_range(int(target_length))

st.caption(
    f"목표 글자 수: {minimum}자 ~ {maximum}자 (±5%)"
)


# ==========================================
# 13. 단어 선택
# ==========================================

st.markdown(
    '<div class="section-title">03. 소감문에 활용할 단어 선택</div>',
    unsafe_allow_html=True
)

st.caption("30개 단어 중 최소 5개, 최대 20개를 선택하세요.")

selected_words = st.multiselect(
    "활용할 단어",
    options=WORDS,
    max_selections=20,
    placeholder="원하는 단어를 선택하세요."
)

word_count = len(selected_words)

col1, col2 = st.columns(2)

with col1:
    st.metric("선택한 단어", f"{word_count} / 20개")

with col2:
    st.metric(
        "선택 가능 여부",
        "선택 완료" if word_count >= 5 else "5개 이상 필요"
    )

if word_count < 5:
    st.warning("최소 5개 이상의 단어를 선택하세요.")
else:
    st.success(f"{word_count}개 단어 선택 완료!")


# ==========================================
# 14. 간단한 소감
# ==========================================

st.markdown(
    '<div class="section-title">04. 나의 간단한 소감</div>',
    unsafe_allow_html=True
)

st.caption("선택사항입니다. 입력하면 더욱 개인적인 소감문을 작성할 수 있습니다.")

short_impression = st.text_area(
    "간단한 소감 입력",
    placeholder="예: 평소 관심이 없던 주제였지만 교육을 듣고 생각이 달라졌다...",
    height=130,
    max_chars=1500
)


# ==========================================
# 15. 소감문 생성
# ==========================================

st.markdown("---")

if st.button(
    "✨ AI 소감문 생성하기",
    type="primary",
    use_container_width=True
):

    if not education.strip():
        st.error("교육 주제를 입력해 주세요.")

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

        with st.spinner("Gemini AI가 소감문을 작성하고 있습니다..."):

            result = generate_review(
                education=education,
                target_length=int(target_length),
                selected_words=selected_words,
                short_impression=short_impression
            )

        if result:

            st.session_state.last_config = config
            st.session_state.review_result = result
            st.session_state.editable_result = result

            st.rerun()


# ==========================================
# 16. 생성 결과
# ==========================================

if st.session_state.review_result:

    st.markdown("---")

    st.markdown(
        '<div class="section-title">05. 완성된 소감문</div>',
        unsafe_allow_html=True
    )

    edited_result = st.text_area(
        "작성된 소감문 (직접 수정 가능)",
        height=320,
        key="editable_result"
    )

    st.session_state.review_result = edited_result

    config = st.session_state.last_config

    minimum, maximum = get_length_range(
        config["target_length"]
    )

    current_length = count_characters(edited_result)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("현재 글자 수", f"{current_length}자")

    with col2:
        st.metric("목표 글자 수", f"{config['target_length']}자")

    with col3:
        st.metric(
            "글자 수 상태",
            "적정" if minimum <= current_length <= maximum else "확인 필요"
        )

    if minimum <= current_length <= maximum:
        st.success("목표 글자 수 범위에 들어왔습니다.")
    else:
        st.warning(
            f"목표 범위는 {minimum}~{maximum}자입니다."
        )


    # ======================================
    # 17. 단어 검사
    # ======================================

    st.markdown(
        '<div class="section-title">06. 선택 단어 사용 검사</div>',
        unsafe_allow_html=True
    )

    keyword_results = check_keywords(
        edited_result,
        config["selected_words"]
    )

    used_count = sum(
        1 for item in keyword_results if item["used"]
    )

    total_count = len(keyword_results)

    st.progress(
        used_count / total_count if total_count else 0
    )

    st.write(f"단어 사용 확인: **{used_count}/{total_count}개**")

    for item in keyword_results:

        if item["used"]:
            st.markdown(f"🟢 **{item['word']}** - 사용 확인")
        else:
            st.markdown(f"🔴 **{item['word']}** - 사용 확인 필요")

    if used_count == total_count:
        st.success("모든 선택 단어가 반영되었습니다.")
    else:
        st.warning("빠진 단어가 있습니다. 직접 수정하거나 다시 생성하세요.")


    # ======================================
    # 18. 복사 및 다운로드
    # ======================================

    st.markdown("---")

    st.markdown(
        '<div class="section-title">07. 결과 저장하기</div>',
        unsafe_allow_html=True
    )

    st.code(
        edited_result,
        language=None
    )

    st.download_button(
        "📄 TXT 파일 다운로드",
        data=edited_result.encode("utf-8-sig"),
        file_name="AI_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )


    # ======================================
    # 19. 다시 생성
    # ======================================

    st.markdown("---")

    if st.button(
        "🔄 같은 조건으로 소감문 다시 생성하기",
        use_container_width=True
    ):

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
            st.session_state.editable_result = new_result

            st.rerun()


# ==========================================
# 20. 하단
# ==========================================

st.markdown("""
<div class="footer">
AI Reflection Writer · Powered by Gemini<br>
나만의 생각을 담아 더욱 뜻깊은 소감문을 완성하세요.
</div>
""", unsafe_allow_html=True)
