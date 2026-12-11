# 재활 운동 기록 대시보드 - 메인 Streamlit UI
# 화면 구성: 업로드 카드 → 핵심 요약 → 숫자 타일 → (주의 알림) → 탭(월별·부위별·AI 리포트·기록)

import streamlit as st

from utils.analysis import (
    category_summary,
    compare_with_previous,
    exercise_summary,
    monthly_by_category,
    monthly_summary,
    pain_jump_weeks,
    session_by_exercise,
    week_label,
    weekly_summary,
)
from utils.category import add_category
from utils.charts import (
    CATEGORY_ORDER,
    CHART_CONFIG,
    SERIES_COLORS,
    category_bar_chart,
    category_donut_chart,
    exercise_trend_chart,
    monthly_category_chart,
    weekly_trend_chart,
)
from utils.parser import get_sample_csv, load_csv
from utils.report import PROVIDER_NAMES, build_summary, generate_report
from utils.style import apply_style, card_header, change_chip, hero, html, notice, tile

st.set_page_config(page_title="재활 운동 기록 대시보드", page_icon="🏃", layout="wide")
apply_style()


def table_height(rows):
    """표가 잘리지 않도록 행 수에 맞춘 높이(px). 헤더 1줄 + 행당 35px."""
    return (rows + 1) * 35 + 3


def chart(fig):
    """차트를 카드 폭에 맞춰 도구 막대 없이 그린다."""
    st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)


def month_name(month, multi_year):
    """'2026-11' → '11월' (기록이 여러 해에 걸치면 '26년 11월')."""
    year, mon = month.split("-")
    return f"{year[2:]}년 {int(mon)}월" if multi_year else f"{int(mon)}월"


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

# ── 상단 바 + 머리말 ──────────────────────────────────────────
html(
    '<div class="topbar"><div class="brand"><span class="mark">R</span>Rehab Log'
    '<span class="sub">재활 운동 기록 대시보드</span></div>'
    '<span class="badge">교육용 · 의학적 진단이 아니에요</span></div>'
)

intro, upload_col = st.columns([7, 5], gap="large")
with intro:
    html(
        '<div class="page-eyebrow">Rehabilitation Dashboard</div>'
        '<div class="page-title">기록을 올리면<br>회복 흐름을 보여 드려요</div>'
        '<div class="page-desc">운동 기록 CSV 하나로 운동량과 통증 변화, 부위별 비중을 정리하고 '
        'AI가 잘한 점과 주의할 점을 짚어 드려요.</div>'
    )

with upload_col:
    with st.container(key="card_upload"):
        card_header("운동 기록 불러오기", "CSV 파일을 끌어다 놓거나 눌러서 골라 주세요.")
        uploaded = st.file_uploader("운동 기록 CSV 파일", type="csv", label_visibility="collapsed")

        with st.expander("CSV는 이렇게 만들어요", expanded=False):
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
                label="샘플 CSV 받기",
                data=get_sample_csv(),
                file_name="rehab_sample.csv",
                mime="text/csv",
                width="stretch",
            )

if uploaded is None:
    with intro:
        html(
            '<div class="features">'
            '<div class="feature"><div class="num">01</div><div class="name">주별 변화</div>'
            '<div class="desc">운동량과 통증이 어떻게 변했는지 그래프로 보여 드려요</div></div>'
            '<div class="feature"><div class="num">02</div><div class="name">부위별 분석</div>'
            '<div class="desc">운동 이름으로 허리·무릎·어깨·목을 자동으로 나눠요</div></div>'
            '<div class="feature"><div class="num">03</div><div class="name">AI 리포트</div>'
            '<div class="desc">잘한 점과 주의할 점, 다음 주 제안을 써 드려요</div></div>'
            "</div>"
        )
    st.stop()

# ── 전처리 + 부위 분류 ────────────────────────────────────────
df, error = load_csv(uploaded)
if error:
    st.error(error)
    st.stop()

df = add_category(df)
summary = monthly_summary(df)
weeks = weekly_summary(df)
jumps = pain_jump_weeks(weeks)

start, end = df["date"].min(), df["date"].max()
first_pain, last_pain = summary["pain"].iloc[0], summary["pain"].iloc[-1]
has_trend = len(summary) > 1  # 두 달 이상 기록이 있어야 변화 비교가 의미 있음
pain_change = round(last_pain - first_pain, 1)

# ── 핵심 요약 패널 ────────────────────────────────────────────
days = df["date"].nunique()
if not has_trend:
    headline, desc = "첫 달 기록이에요", "다음 달 기록이 쌓이면 통증과 운동량 변화를 비교해 드려요."
elif pain_change < 0:
    headline = f'통증이 첫 달보다<br><span class="good">{abs(pain_change)}점 줄었어요</span>'
    desc = f"첫 달 평균 {first_pain}점에서 최근 달 {last_pain}점으로 내려왔어요."
elif pain_change > 0:
    headline = f'통증이 첫 달보다<br><span class="bad">{pain_change}점 늘었어요</span>'
    desc = f"첫 달 평균 {first_pain}점에서 최근 달 {last_pain}점으로 올라갔어요."
else:
    headline, desc = "통증이 첫 달과<br>비슷하게 유지되고 있어요", f"평균 통증 {last_pain}점을 유지하고 있어요."

pain_tone = "good" if pain_change < 0 else "bad" if pain_change > 0 else None
hero(
    f"{start:%Y.%m.%d} — {end:%Y.%m.%d}",
    headline,
    desc,
    [
        ("운동한 날", f"{days}일", f"{len(summary)}개월 동안", None),
        ("총 운동량", f"{int(df['volume'].sum()):,}회", f"하루 평균 {int(df['volume'].sum() / days):,}회", None),
        ("최근 달 평균 통증", f"{last_pain}점",
         f"첫 달 {first_pain}점" if has_trend else None, pain_tone if has_trend else None),
    ],
)

# 통증이 갑자기 오른 주가 있으면 알림
for r in jumps.itertuples():
    change = (r.volume / r.prev_volume - 1) * 100
    volume_text = (f"운동량도 전주보다 {change:.0f}% 늘었던 주예요. " if change >= 10
                   else f"운동량은 전주보다 {abs(change):.0f}% 줄었던 주예요. " if change <= -10
                   else "운동량은 전주와 비슷했어요. ")
    notice(
        f"<b>{week_label(r.week)}</b> 주에 통증이 {r.prev_pain}점 → <b>{r.pain}점</b>으로 올랐어요. "
        f"{volume_text}무리하지 않았는지 확인해 보세요.",
        tag="통증 급등",
    )

tab_month, tab_category, tab_report, tab_data = st.tabs(["월별", "부위별", "AI 리포트", "기록"])

# ── 탭 1: 월별 ────────────────────────────────────────────────
with tab_month:
    with st.container(key="card_weekly"):
        sub = "막대는 주별 운동량, 선은 주별 평균 통증이에요."
        if not jumps.empty:
            sub += " 빨간 막대는 통증이 갑자기 오른 주예요."
        card_header("운동량과 통증의 변화", sub)
        chart(weekly_trend_chart(weeks, highlight_weeks=list(jumps["week"])))

    with st.container(key="card_month"):
        card_header("월별로 자세히 보기")
        months = list(summary["month"])
        multi_year = len({m[:4] for m in months}) > 1
        month = st.segmented_control(
            "자세히 볼 달", months, default=months[-1],
            format_func=lambda m: month_name(m, multi_year), label_visibility="collapsed",
        ) or months[-1]  # 선택을 해제하면 최근 달
        month_df = df[df["month"] == month]
        row = summary[summary["month"] == month].iloc[0]
        diff = compare_with_previous(summary, month)

        # 마지막 달이 아직 끝나지 않았으면 운동 일수·운동량이 전월보다 적게 보이는 게 당연하므로 회색 꼬리표
        last_date = month_df["date"].max()
        partial = month == months[-1] and last_date.day < last_date.days_in_month

        def chip(key, unit, **kw):
            if diff is None:
                return (None,)
            text, tone = change_chip(diff[key], unit, **kw)
            return text, ("neutral" if partial and key != "pain" else tone)

        m1, m2, m3 = st.columns(3)
        with m1:
            tile("운동한 날", f"{row['days']}일", *chip("days", "일"))
        with m2:
            tile("총 운동량", f"{int(row['volume']):,}회", *chip("volume", "회"))
        with m3:
            tile("평균 통증", f"{row['pain']}점",
                 *chip("pain", "점", lower_is_better=True, fmt="{:+.1f}"))

        note = "첫 달이라 전월과 비교하지 않아요." if diff is None else "꼬리표는 전월과 비교한 변화예요."
        if partial:
            note += f" {last_date.month}월은 {last_date.day}일까지의 기록이라 운동량이 적게 보일 수 있어요."
        st.caption(note)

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
            chart(category_bar_chart(month_categories))

# ── 탭 2: 부위별 ──────────────────────────────────────────────
with tab_category:
    left, right = st.columns([3, 2], gap="medium")
    with left, st.container(key="card_monthly_category"):
        card_header("월별 부위별 운동량", "달마다 어떤 부위 운동을 많이 했는지 보여 드려요.")
        pivot = monthly_by_category(df)
        multi_year = len({m[:4] for m in pivot.index}) > 1
        pivot.index = [month_name(m, multi_year) for m in pivot.index]
        chart(monthly_category_chart(pivot))

    with right, st.container(key="card_share"):
        card_header("전체 기간 부위 비중", "전체 운동량 중 각 부위가 차지하는 몫이에요.")
        all_categories = category_summary(df)
        chart(category_donut_chart(all_categories))

    with st.container(key="card_exercise"):
        card_header("운동별 기록", "부위를 고르면 운동마다 1회 운동량(세트×횟수)이 어떻게 늘었는지 보여 드려요.")
        available = [c for c in CATEGORY_ORDER if c in set(df["category"])]
        category = st.segmented_control(
            "부위 선택", available, default=available[0], label_visibility="collapsed",
        ) or available[0]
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
        chart(exercise_trend_chart(session_by_exercise(category_df)[top]))
        if len(exercises) > len(SERIES_COLORS):
            st.caption(f"운동 종류가 많아서 운동량 상위 {len(SERIES_COLORS)}개만 그래프에 보여 드려요.")

# ── 탭 3: AI 리포트 ───────────────────────────────────────────
with tab_report:
    summary_text = build_summary(df)
    provider, api_key = get_ai_setting()

    ai_col, report_col = st.columns([2, 3], gap="medium")
    with ai_col, st.container(key="card_ai"):
        card_header(
            "AI 재활 리포트",
            "기록을 요약해서 AI가 잘한 점, 주의할 점, 다음 주 제안을 써 드려요.",
        )
        if provider:
            st.caption(f"사용 AI · {PROVIDER_NAMES[provider]}")
        else:
            st.info(
                "AI 키가 없어서 지금은 리포트를 받을 수 없어요. "
                "`.streamlit/secrets.toml`의 `GEMINI_API_KEY`(무료)에 키를 넣으면 사용할 수 있어요."
            )

        if st.button("리포트 받기", type="primary", disabled=not api_key, width="stretch"):
            with st.spinner("AI가 기록을 읽고 리포트를 쓰고 있어요..."):
                report, report_error = generate_report(provider, api_key, summary_text)
            if report_error:
                st.error(report_error)
            else:
                # 다른 파일을 올리면 이전 리포트가 보이지 않도록 요약 데이터와 함께 저장
                st.session_state["report"] = {"summary": summary_text, "text": report}

        with st.expander("AI에게 보내는 데이터 보기"):
            st.caption("원본 기록 전체가 아니라 월별·주별·부위별·운동별 집계 결과만 보내요.")
            st.code(summary_text, language=None)

    saved = st.session_state.get("report")
    with report_col, st.container(key="card_report"):
        if not (saved and saved["summary"] == summary_text):
            html('<div class="empty"><div><div class="big">아직 리포트가 없어요</div>'
                 '왼쪽의 <b>리포트 받기</b>를 누르면 여기에 AI 리포트가 나와요.</div></div>')
        else:
            st.markdown(saved["text"])
            st.caption("AI가 쓴 참고용 요약이에요. 의학적 판단은 담당 치료사·의료진과 상의하세요.")
            st.download_button(
                "리포트 저장하기",
                data=saved["text"].encode("utf-8-sig"),
                file_name="rehab_report.md",
                mime="text/markdown",
                width="stretch",
            )

# ── 탭 4: 기록 (데이터 미리보기) ──────────────────────────────
with tab_data:
    with st.container(key="card_data"):
        card_header("전체 기록", f"모두 {len(df)}개 기록이에요.")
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

st.markdown('<div class="footnote">교육용 프로젝트예요. 의학적 진단이나 처방을 대신하지 않아요.</div>',
            unsafe_allow_html=True)
