# 대시보드 차트 함수 (plotly)
# 색 규칙: 부위마다 색을 고정한다. 어느 차트에서든 '허리'는 항상 같은 파란색.

import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 색약 구분 검증을 통과한 팔레트 (순서 고정, '기타'는 회색)
CATEGORY_ORDER = ["허리", "무릎", "어깨", "목", "기타"]
CATEGORY_COLORS = {
    "허리": "#257de0",
    "무릎": "#f47230",
    "어깨": "#00b894",
    "목": "#f2a600",
    "기타": "#9c9c9c",
}
SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
VOLUME_COLOR = "#3B5BDB"
VOLUME_SOFT = "#C5CFF3"   # 강조하지 않는 막대
PAIN_COLOR = "#E03E52"    # 통증과 통증이 급등한 주는 빨간색
GRID_COLOR = "#EEF0F3"
TEXT_COLOR = "#6B7280"
FONT = "Pretendard, -apple-system, sans-serif"

# 차트 위 도구 막대를 숨겨 깔끔하게 (app.py에서 st.plotly_chart(config=CHART_CONFIG))
CHART_CONFIG = {"displayModeBar": False}


def _base_layout(fig, height):
    """모든 차트에 공통으로 쓰는 깔끔한 배경·여백·호버 설정."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin={"t": 30, "b": 10, "l": 10, "r": 10},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.08, "x": 0, "title": None},
        bargap=0.3,
        font={"size": 13, "family": FONT, "color": TEXT_COLOR},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel={"bgcolor": "white", "bordercolor": "#E6E8EC",
                    "font": {"family": FONT, "color": "#111827", "size": 13}},
    )
    fig.update_xaxes(showgrid=False, showline=False)
    fig.update_yaxes(gridcolor=GRID_COLOR, zeroline=False, showline=False)
    return fig


def weekly_trend_chart(weekly, highlight_weeks=()):
    """주별 운동량(막대)과 평균 통증(선)을 같은 날짜 축의 위아래 차트로 보여준다.
    highlight_weeks에 있는 주(통증이 급등한 주)는 빨간 막대로 강조한다."""
    highlight = set(highlight_weeks)
    bar_colors = [PAIN_COLOR if w in highlight else (VOLUME_SOFT if highlight else VOLUME_COLOR)
                  for w in weekly["week"]]
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
        subplot_titles=("주별 운동량 (회)", "주별 평균 통증 (0~10점)"),
    )
    fig.add_trace(
        go.Bar(
            x=weekly["week"], y=weekly["volume"], name="운동량",
            marker={"color": bar_colors, "cornerradius": 4},
            customdata=weekly["days"],
            hovertemplate="%{y:,}회 (%{customdata}일 운동)<extra>운동량</extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=weekly["week"], y=weekly["pain"], name="평균 통증",
            mode="lines+markers",
            line={"color": PAIN_COLOR, "width": 2.5},
            marker={"size": 8, "line": {"color": "white", "width": 2}},
            hovertemplate="%{y}점<extra>평균 통증</extra>",
        ),
        row=2, col=1,
    )
    _base_layout(fig, 460)
    fig.update_layout(showlegend=False)
    fig.update_yaxes(range=[0, 10], dtick=2, row=2, col=1)
    # 눈금을 실제 주 시작일(월요일)에 맞춤. 주가 많으면 몇 주씩 건너뛰어 표시
    step = max(1, -(-len(weekly) // 10))
    fig.update_xaxes(tickvals=list(weekly["week"])[::step], tickformat="%m/%d", row=2, col=1)
    fig.update_annotations(font={"size": 14, "color": "#374151"}, x=0, xanchor="left")
    return fig


def category_bar_chart(category_df):
    """부위별 운동량 가로 막대. 큰 값이 위, 막대 끝에 값 표시."""
    data = category_df.sort_values("volume")
    fig = go.Figure(
        go.Bar(
            x=data["volume"], y=data["category"], orientation="h",
            marker={
                "color": [CATEGORY_COLORS.get(c, "#9c9c9c") for c in data["category"]],
                "cornerradius": 4,
            },
            text=[f"{v:,}회" for v in data["volume"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:,}회<extra></extra>",
        )
    )
    _base_layout(fig, 60 + 38 * len(data))
    fig.update_layout(hovermode="closest", margin={"t": 10, "b": 10, "l": 10, "r": 60})
    fig.update_xaxes(visible=False)
    return fig


def category_donut_chart(category_df):
    """전체 운동량에서 부위별 비중 (도넛)."""
    data = category_df.copy()
    data["order"] = data["category"].map({c: i for i, c in enumerate(CATEGORY_ORDER)})
    data = data.sort_values("order")
    fig = go.Figure(
        go.Pie(
            labels=data["category"], values=data["volume"], hole=0.55, sort=False,
            marker={
                "colors": [CATEGORY_COLORS.get(c, "#9c9c9c") for c in data["category"]],
                "line": {"color": "white", "width": 2},
            },
            texttemplate="%{label}<br>%{percent:.1%}",
            hovertemplate="%{label}: %{value:,}회 (%{percent})<extra></extra>",
        )
    )
    _base_layout(fig, 380)
    fig.update_layout(showlegend=False, hovermode="closest")
    return fig


def monthly_category_chart(pivot):
    """월별 부위별 운동량 누적 막대. 부위 순서와 색은 고정."""
    fig = go.Figure()
    for category in CATEGORY_ORDER:
        if category not in pivot.columns:
            continue
        fig.add_trace(
            go.Bar(
                x=pivot.index, y=pivot[category], name=category,
                marker={
                    "color": CATEGORY_COLORS[category],
                    "line": {"color": "white", "width": 2},
                },
                hovertemplate="%{y:,}회<extra>" + category + "</extra>",
            )
        )
    _base_layout(fig, 380)
    fig.update_layout(barmode="stack", legend={"traceorder": "normal"})
    fig.update_xaxes(type="category")
    return fig


def exercise_trend_chart(pivot):
    """선택한 부위 안에서 운동별 1회 운동량(세트×횟수) 변화. 안 한 날은 선을 이어서 그린다."""
    fig = go.Figure()
    for i, exercise in enumerate(pivot.columns):
        fig.add_trace(
            go.Scatter(
                x=pivot.index, y=pivot[exercise], name=exercise,
                mode="lines+markers", connectgaps=True,
                line={"color": SERIES_COLORS[i], "width": 2},
                marker={"size": 8, "line": {"color": "white", "width": 2}},
                hovertemplate="%{y:,}회<extra>" + exercise + "</extra>",
            )
        )
    _base_layout(fig, 340)
    fig.update_xaxes(tickformat="%m/%d")
    fig.update_yaxes(rangemode="tozero")
    return fig
