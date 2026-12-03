import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="교육 소감문 작성 도우미",
    page_icon="✍️",
    layout="wide",
)

KEYWORDS_WITH_DESC = {
    "통찰": "사물이나 현상을 꿰뚫어 보는 깊은 이해를 얻었을 때 사용합니다.",
    "깨달음": "몰랐던 사실이나 이치를 새롭게 알게 된 순간을 표현합니다.",
    "배움": "경험과 지식을 통해 새롭게 습득한 내용을 가리킵니다.",
    "성찰": "자신의 마음이나 행동을 깊이 되돌아보고 반성할 때 씁니다.",
    "관점": "세상을 바라보는 시야나 생각이 넓어졌음을 나타냅니다.",
    "이해": "타인이나 특정 분야에 대해 깊이 알게 된 과정을 담습니다.",
    "성장": "내면이나 역량이 한 단계 더 발전한 모습을 강조합니다.",
    "도약": "이전보다 훨씬 높은 수준으로 뛰어오른 변화를 표현합니다.",
    "변화": "활동 전과 후의 달라진 태도나 생각을 보여줍니다.",
    "극복": "어려움이나 한계를 이겨낸 과정을 설명할 때 좋습니다.",
    "자신감": "해냈다는 성취감을 바탕으로 스스로를 믿게 된 마음입니다.",
    "발견": "미처 알지 못했던 자신의 강점이나 가능성을 찾았을 때 씁니다.",
    "감동": "마음이 깊이 움직이고 큰 울림을 받았음을 나타냅니다.",
    "감사": "도움을 준 사람이나 주어진 기회에 고마움을 전할 때 사용합니다.",
    "보람": "노력한 결과가 가치 있고 뿌듯하게 느껴질 때 씁니다.",
    "울림": "마음속에 오래 남는 깊은 여운과 감정을 표현합니다.",
    "온기": "사람들의 따뜻한 배려나 정을 느꼈을 때 활용합니다.",
    "기쁨": "목표를 이루거나 좋은 경험을 했을 때의 밝은 감정입니다.",
    "협력": "여럿이 힘을 합쳐 목표를 이룬 과정을 강조합니다.",
    "소통": "서로의 생각을 나누고 마음을 열었던 경험을 담습니다.",
    "배려": "상대를 먼저 생각하고 아껴준 태도를 표현합니다.",
    "연대": "함께 연결되어 같은 뜻을 품고 나아갔음을 나타냅니다.",
    "나눔": "가진 것이나 배운 것을 기꺼이 베푼 가치를 뜻합니다.",
    "시너지": "함께함으로써 혼자일 때보다 더 큰 효과를 낸 점입니다.",
    "다짐": "앞으로의 행동이나 태도를 굳게 약속할 때 사용합니다.",
    "실천": "배운 내용을 실제 행동으로 옮기겠다는 의지를 보여줍니다.",
    "도전": "새로운 목표를 향해 용기 있게 나아가겠다는 마음입니다.",
    "밑거름": "이번 경험이 미래 발전의 튼튼한 바탕이 됨을 비유합니다.",
    "원동력": "앞으로 나아가게 만드는 힘의 근원을 표현할 때 씁니다.",
    "확신": "자신의 길이나 가치관에 대해 흔들림 없는 믿음을 가졌을 때 씁니다.",
}

ALL_KEYWORDS = list(KEYWORDS_WITH_DESC.keys())


def generate_essay(client, prompt, system_instruction):
    for model_name in ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.7,
                ),
            )
            text = (getattr(response, "text", None) or "").strip()
            if text:
                return text
        except Exception:
            continue
    raise RuntimeError("소감문 생성 모델 호출에 실패했습니다. API 키와 모델 상태를 확인해 주세요.")


st.title("✍️ 교육 소감문 작성 웹앱")
st.caption("교육명과 목표 글자수, 핵심 단어(5~20개)를 고르면 5단계 소감문 흐름에 맞춰 담백하고 진정성 있게 작성해 드립니다.")

api_key = st.secrets.get("gemini_api")
if not api_key:
    st.error("Streamlit Secrets에 gemini_api 키가 없습니다. App settings -> Secrets에 gemini_api = \"발급받은_키\"를 넣어 주세요.")
    st.stop()

client = genai.Client(api_key=api_key)

col_input, col_guide = st.columns([1.4, 1], gap="large")

with col_input:
    st.subheader("1. 기본 정보 및 단어 선택")
    education_name = st.text_input("교육명", placeholder="예: 진로 역량 강화 캠프, 팀 프로젝트 워크숍")
    char_count = st.number_input("목표 글자수 (공백 포함 기준)", min_value=150, max_value=5000, value=800, step=50)
    selected_words = st.multiselect(
        "소감문에 포함할 단어 선택 (최소 5개 ~ 최대 20개)",
        options=ALL_KEYWORDS,
        max_selections=20,
        placeholder="단어를 검색하거나 클릭해서 5~20개를 선택하세요",
    )

    count_color = "green" if 5 <= len(selected_words) <= 20 else "red"
    st.markdown(f"현재 선택된 단어 수: **:{count_color}[{len(selected_words)}개]** (최소 5개, 최대 20개 필요)")

    user_memo = st.text_area(
        "간단 소감 메모 (선택)",
        height=130,
        placeholder="기억에 남는 활동, 함께했던 분위기, 느낀 점이나 남기고 싶은 말을 자유롭게 짧게 적어 주세요.",
    )

    generate_clicked = st.button("소감문 생성하기", type="primary", use_container_width=True)

with col_guide:
    st.subheader("2. 단어 뜻 사전 (30개)")
    with st.expander("전체 30개 단어 의미 보기", expanded=False):
        for word, desc in KEYWORDS_WITH_DESC.items():
            st.markdown(f"- **{word}**: {desc}")

    st.info(
        "**자동 반영되는 5단계 흐름**\n"
        "1. 참여 계기 및 첫인상\n"
        "2. 활동 과정 및 인상 깊었던 순간\n"
        "3. 배운 점 및 깨달음\n"
        "4. 아쉬운 점 및 성찰\n"
        "5. 향후 다짐 및 적용 계획"
    )

if generate_clicked:
    if not education_name.strip():
        st.warning("교육명을 입력해 주세요.")
        st.stop()

    if len(selected_words) < 5:
        st.warning(f"단어를 최소 5개 이상 선택해 주세요. (현재 {len(selected_words)}개 선택됨)")
        st.stop()

    if len(selected_words) > 20:
        st.warning(f"단어는 최대 20개까지만 선택할 수 있습니다. (현재 {len(selected_words)}개 선택됨)")
        st.stop()

    word_details_text = "\n".join(f"- {w}: {KEYWORDS_WITH_DESC[w]}" for w in selected_words)
    memo_text = user_memo.strip() if user_memo.strip() else "별도 메모 없음"

    system_instruction = (
        "당신은 교육·연수·활동 소감문을 작성하는 전문 글쓰기 도우미입니다. "
        "담백하고 진정성 있는 소감문 문체로 작성하고, 별도의 소제목이나 번호 목록 없이 "
        "완성된 한 편의 소감문 본문만 출력하세요."
    )

    prompt = (
        f"'{education_name.strip()}' 교육 소감문을 공백 포함 약 {char_count}자 내외로 작성해 주세요.\n\n"
        f"[반드시 포함할 단어 ({len(selected_words)}개)]\n"
        f"{word_details_text}\n\n"
        "[5단계 흐름]\n"
        "1. 참여 계기 및 첫인상\n"
        "2. 활동 과정 및 인상 깊었던 순간\n"
        "3. 배운 점 및 깨달음\n"
        "4. 아쉬운 점 및 성찰\n"
        "5. 향후 다짐 및 적용 계획\n\n"
        f"[사용자 간단 소감 메모]\n{memo_text}"
    )

    with st.spinner("소감문을 작성하고 있습니다..."):
        try:
            result_text = generate_essay(client, prompt, system_instruction)

            st.divider()
            st.subheader("3. 생성된 소감문")

            with_space_len = len(result_text)
            no_space_len = len("".join(result_text.split()))
            used_words = [w for w in selected_words if w in result_text]
            missing_words = [w for w in selected_words if w not in result_text]

            m1, m2, m3 = st.columns(3)
            m1.metric("글자수 (공백 포함)", f"{with_space_len:,}자")
            m2.metric("글자수 (공백 제외)", f"{no_space_len:,}자")
            m3.metric("선택 단어 반영", f"{len(used_words)} / {len(selected_words)}개")

            if missing_words:
                st.caption("참고: 형태가 변형되어 직접 잡히지 않은 단어 — " + ", ".join(missing_words))

            st.text_area("복사용 본문", value=result_text, height=360)

        except Exception as e:
            st.error(f"소감문 생성 중 오류가 발생했습니다: {e}")
