# 재활 운동 기록 대시보드 - 메인 Streamlit UI

import streamlit as st

from utils.analysis import (
    category_summary,
    compare_with_previous,
    exercise_summary,
    monthly_by_category,
    monthly_summary,
    session_by_exercise,
    weekly_summary,
)
from utils.charts import (
    CATEGORY_ORDER,
    SERIES_COLORS,
    category_bar_chart,
    category_donut_chart,
    exercise_trend_chart,
    monthly_category_chart,
    weekly_trend_chart,
)
from utils.category import add_category
from utils.parser import get_sample_csv, load_csv
from utils.report import PROVIDER_NAMES, build_summary, generate_report

st.set_page_config(page_title="재활 운동 기록 대시보드", page_icon="🏃", layout="wide")
st.title("🏃 재활 운동 기록 대시보드")
st.caption("교육용 프로젝트입니다. 의학적 진단이나 처방을 대신하지 않습니다.")

def table_height(rows):
    """표가 잘리지 않도록 행 수에 맞춘 높이(px). 헤더 1줄 + 행당 35px."""
    return (rows + 1) * 35 + 3


def get_ai_setting():
    """secrets.toml에서 사용할 AI와 키를 고른다. Gemini(무료) 키가 있으면 우선 사용.
    결과는 (AI 이름, 키) 형태이고, 키가 하나도 없으면 (None, "")."""
    try:
        for provider, name in [("gemini", "GEMINI_API_KEY"), ("openai", "OPENAI_API_KEY")]:
            key = str(st.secrets.get(name, "")).strip()
            if key:
                return provider, key
    except Exception:  # secrets.toml 파일 자체가 없을 때
        pass
    return None, ""


# 부위별 표에서 함께 쓰는 컬럼 설정
CATEGORY_COLUMNS = {
    "category": "부위",
    "volume": st.column_config.NumberColumn("운동량", format="%d회"),
    "exercises": "운동 종류",
    "share": st.column_config.NumberColumn("비중", format="%.1f%%"),
}

# ── 사이드바: 양식 안내 + 업로드 ──────────────────────────────
with st.sidebar:
    st.header("📂 운동 기록 불러오기")
    uploaded = st.file_uploader("운동 기록 CSV 파일", type="csv")

    with st.expander("CSV 작성 방법", expanded=uploaded is None):
        st.markdown(
            """
- `date` : 운동한 날짜 (예: 2026-11-27)
- `exercise` : 운동 이름 (예: 브릿지)
- `sets` : 세트 수
- `reps` : 세트당 횟수
- `pain` : 운동 후 통증 점수 (0~10)
"""
        )
        st.download_button(
            label="📥 샘플 CSV 다운로드",
            data=get_sample_csv(),
            file_name="rehab_sample.csv",
            mime="text/csv",
            width="stretch",
        )

if uploaded is None:
    st.info("왼쪽에서 운동 기록 CSV를 올려주세요. 처음이라면 샘플 CSV로 먼저 확인해 보세요.")
    st.stop()

# ── 전처리 + 부위 분류 ────────────────────────────────────────
df, error = load_csv(uploaded)
if error:
    st.error(error)
    st.stop()

df = add_category(df)
summary = monthly_summary(df)

# ── 전체 요약 지표 ────────────────────────────────────────────
start, end = df["date"].min(), df["date"].max()
st.markdown(f"**기록 기간** {start:%Y-%m-%d} ~ {end:%Y-%m-%d}")

first_pain, last_pain = summary["pain"].iloc[0], summary["pain"].iloc[-1]
has_trend = len(summary) > 1  # 두 달 이상 기록이 있어야 변화 비교가 의미 있음

col1, col2, col3 = st.columns(3)
col1.metric("운동한 날", f"{df['date'].nunique()}일")
col2.metric("총 운동량", f"{int(df['volume'].sum()):,}회")
col3.metric(
    "최근 달 평균 통증",
    f"{last_pain}점",
    delta=f"{last_pain - first_pain:+.1f}점 (첫 달 대비)" if has_trend else None,
    delta_color="inverse",  # 통증은 줄어드는 것이 좋으므로 감소를 초록색으로
)

tab_month, tab_category, tab_report, tab_data = st.tabs(
    ["📅 월별 분석", "🦴 부위별 분석", "🤖 AI 리포트", "📄 데이터"]
)

# ── 탭 1: 월별 분석 ───────────────────────────────────────────
with tab_month:
    st.subheader("운동량과 통증의 변화")
    st.plotly_chart(weekly_trend_chart(weekly_summary(df)), width="stretch")

    st.divider()

    # 월 선택 → 그 달의 부위별 분류 결과
    months = list(summary["month"])
    month = st.selectbox("자세히 볼 달", months, index=len(months) - 1)
    month_df = df[df["month"] == month]
    row = summary[summary["month"] == month].iloc[0]
    diff = compare_with_previous(summary, month)

    m1, m2, m3 = st.columns(3)
    m1.metric("운동한 날", f"{row['days']}일",
              delta=f"{diff['days']:+d}일" if diff else None)
    m2.metric("총 운동량", f"{int(row['volume']):,}회",
              delta=f"{diff['volume']:+,}회" if diff else None)
    m3.metric("평균 통증", f"{row['pain']}점",
              delta=f"{diff['pain']:+.1f}점" if diff else None,
              delta_color="inverse")
    if diff is None:
        st.caption("첫 달이라 전월 비교가 없습니다.")

    # 마지막 달이 아직 끝나지 않았으면 전월보다 적게 보일 수 있음을 안내
    last_date = month_df["date"].max()
    if month == months[-1] and last_date.day < last_date.days_in_month:
        st.caption(f"⏳ {last_date.month}월은 {last_date.day}일까지의 기록이라 "
                   "전월보다 적게 보일 수 있습니다.")

    month_categories = category_summary(month_df)
    left, right = st.columns(2)
    with left:
        st.dataframe(
            month_categories,
            hide_index=True,
            width="stretch",
            height=table_height(len(month_categories)),
            column_config=CATEGORY_COLUMNS,
        )
    with right:
        st.plotly_chart(category_bar_chart(month_categories), width="stretch")

# ── 탭 2: 부위별 분석 ─────────────────────────────────────────
with tab_category:
    st.subheader("월별 부위별 운동량")
    st.plotly_chart(monthly_category_chart(monthly_by_category(df)), width="stretch")

    st.subheader("전체 기간 부위별 비중")
    all_categories = category_summary(df)
    left, right = st.columns([2, 3])
    with left:
        st.plotly_chart(category_donut_chart(all_categories), width="stretch")
    with right:
        st.dataframe(
            all_categories,
            hide_index=True,
            width="stretch",
            height=table_height(len(all_categories)),
            column_config=CATEGORY_COLUMNS,
        )

    st.divider()

    # 부위 선택 → 그 부위의 운동별 세부 기록
    st.subheader("부위별 세부 운동")
    available = [c for c in CATEGORY_ORDER if c in set(df["category"])]
    category = st.radio("부위 선택", available, horizontal=True)
    category_df = df[df["category"] == category]

    exercises = exercise_summary(category_df)
    st.dataframe(
        exercises,
        hide_index=True,
        width="stretch",
        height=table_height(len(exercises)),
        column_order=["exercise", "days", "volume", "first", "last", "change", "last_date"],
        column_config={
            "exercise": "운동",
            "days": st.column_config.NumberColumn("기록일", format="%d일"),
            "volume": st.column_config.NumberColumn("총 운동량", format="%d회"),
            "first": st.column_config.NumberColumn("첫 기록", format="%d회", help="첫 기록일의 세트×횟수"),
            "last": st.column_config.NumberColumn("최근 기록", format="%d회", help="마지막 기록일의 세트×횟수"),
            "change": st.column_config.NumberColumn("변화", format="%+d회"),
            "last_date": st.column_config.DateColumn("마지막 기록", format="YYYY-MM-DD"),
        },
    )

    # 운동이 너무 많으면 색 구분이 어려우므로 운동량 상위 운동만 그래프로 표시
    top = list(exercises["exercise"].head(len(SERIES_COLORS)))
    st.caption("운동별 1회 운동량(세트×횟수) 변화")
    st.plotly_chart(exercise_trend_chart(session_by_exercise(category_df)[top]), width="stretch")
    if len(exercises) > len(SERIES_COLORS):
        st.caption(f"운동 종류가 많아 운동량 상위 {len(SERIES_COLORS)}개만 그래프에 표시했습니다.")

# ── 탭 3: AI 리포트 (GPT) ─────────────────────────────────────
with tab_report:
    st.subheader("🤖 AI 재활 리포트")
    st.caption("버튼을 누르면 업로드한 기록의 요약 데이터를 AI에 보내 쉬운 말로 된 리포트를 작성합니다.")

    summary_text = build_summary(df)
    with st.expander("AI에게 보낼 요약 데이터 보기"):
        st.caption("원본 기록 전체가 아니라 월별·부위별·운동별 집계 결과만 보냅니다.")
        st.code(summary_text, language=None)

    provider, api_key = get_ai_setting()
    if provider:
        st.caption(f"사용 AI: **{PROVIDER_NAMES[provider]}**")
    else:
        st.info(
            "AI API 키가 설정되지 않아 리포트 작성 버튼이 비활성화되어 있습니다. "
            "`.streamlit/secrets.toml`의 `GEMINI_API_KEY`(무료) 또는 `OPENAI_API_KEY`에 키를 넣으면 사용할 수 있습니다."
        )

    if st.button("📝 리포트 작성", type="primary", disabled=not api_key):
        with st.spinner("AI가 리포트를 작성하고 있습니다..."):
            report, report_error = generate_report(provider, api_key, summary_text)
        if report_error:
            st.error(report_error)
        else:
            # 다른 파일을 올리면 이전 리포트가 보이지 않도록 요약 데이터와 함께 저장
            st.session_state["report"] = {"summary": summary_text, "text": report}

    saved = st.session_state.get("report")
    if saved and saved["summary"] == summary_text:
        with st.container(border=True):
            st.markdown(saved["text"])
        st.caption("AI가 작성한 참고용 요약입니다. 의학적 판단은 담당 치료사·의료진과 상의하세요.")
        st.download_button(
            "📥 리포트 다운로드",
            data=saved["text"].encode("utf-8-sig"),
            file_name="rehab_report.md",
            mime="text/markdown",
        )

# ── 탭 4: 데이터 미리보기 ─────────────────────────────────────
with tab_data:
    st.subheader("데이터 미리보기")
    st.caption(f"전체 {len(df)}행")
    st.dataframe(
        df[["date", "exercise", "category", "sets", "reps", "volume", "pain"]],
        hide_index=True,
        width="stretch",
        height=400,
        column_config={
            "date": st.column_config.DateColumn("날짜", format="YYYY-MM-DD"),
            "exercise": "운동",
            "category": "부위",
            "sets": "세트",
            "reps": "횟수",
            "volume": "운동량",
            "pain": "통증",
        },
    )
