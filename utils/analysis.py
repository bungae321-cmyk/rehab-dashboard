# 월별/주별/부위별/운동별 집계 함수 (화면 코드와 계산 코드를 분리)

import pandas as pd


def monthly_summary(df):
    """월별 운동일수, 총 운동량, 평균 통증을 표로 만든다."""
    summary = df.groupby("month").agg(
        days=("date", "nunique"),
        volume=("volume", "sum"),
        pain=("pain", "mean"),
    )
    summary["pain"] = summary["pain"].round(1)
    return summary.reset_index()


def monthly_by_category(df):
    """행=월, 열=부위인 운동량 표를 만든다. (월별 부위별 추이 차트용)"""
    return df.pivot_table(
        index="month", columns="category", values="volume",
        aggfunc="sum", fill_value=0,
    )


def category_summary(df):
    """부위별 운동량, 비중(%), 운동 종류 수를 운동량이 큰 순서로 정리한다."""
    summary = df.groupby("category").agg(
        volume=("volume", "sum"),
        exercises=("exercise", "nunique"),
    )
    summary["share"] = (summary["volume"] / summary["volume"].sum() * 100).round(1)
    return summary.sort_values("volume", ascending=False).reset_index()


def compare_with_previous(summary, month):
    """선택한 달과 전월의 차이(운동량, 평균 통증)를 돌려준다. 전월이 없으면 None."""
    months = list(summary["month"])
    idx = months.index(month)
    if idx == 0:
        return None
    current = summary.iloc[idx]
    previous = summary.iloc[idx - 1]
    return {
        "volume": int(current["volume"] - previous["volume"]),
        "pain": round(float(current["pain"] - previous["pain"]), 1),
        "days": int(current["days"] - previous["days"]),
    }


def daily_summary(df):
    """날짜별 운동량 합계와 통증(하루 한 번 기록이므로 평균)을 만든다."""
    return df.groupby("date").agg(volume=("volume", "sum"), pain=("pain", "mean"))


def weekly_summary(df):
    """주(월요일 시작)별 총 운동량과 평균 통증. 통증은 하루 단위로 먼저 평균을 낸다."""
    daily = daily_summary(df).reset_index()
    daily["week"] = daily["date"] - pd.to_timedelta(daily["date"].dt.weekday, unit="D")
    weekly = daily.groupby("week").agg(
        volume=("volume", "sum"),
        pain=("pain", "mean"),
        days=("date", "nunique"),
    )
    weekly["pain"] = weekly["pain"].round(1)
    return weekly.reset_index()


def exercise_summary(df):
    """운동별 기록일수, 총 운동량, 첫 기록과 최근 기록의 1회 운동량(세트×횟수) 비교."""
    ordered = df.sort_values("date")
    summary = ordered.groupby("exercise").agg(
        days=("date", "nunique"),
        volume=("volume", "sum"),
        first=("volume", "first"),
        last=("volume", "last"),
        last_date=("date", "max"),
    )
    summary["change"] = summary["last"] - summary["first"]
    return summary.sort_values("volume", ascending=False).reset_index()


def session_by_exercise(df):
    """행=날짜, 열=운동인 1회 운동량(세트×횟수) 표. 안 한 날은 비워 둔다(0이 아님)."""
    return df.pivot_table(index="date", columns="exercise", values="volume", aggfunc="sum")


PAIN_JUMP = 1.0  # 전주보다 평균 통증이 이만큼(점) 이상 오르면 '주의 신호'로 표시


def week_label(week_start):
    """주 시작일(월요일)을 '11/16~11/22' 형태로 바꾼다."""
    end = week_start + pd.Timedelta(days=6)
    return f"{week_start:%m/%d}~{end:%m/%d}"


def pain_jump_weeks(weeks):
    """전주보다 평균 통증이 PAIN_JUMP점 이상 오른 주를 찾는다. AI에 맡기지 않고 코드로 계산."""
    prev = weeks.shift(1)
    jump = weeks[(weeks["pain"] - prev["pain"]) >= PAIN_JUMP].copy()
    jump["prev_pain"] = prev.loc[jump.index, "pain"]
    jump["prev_volume"] = prev.loc[jump.index, "volume"].astype(int)
    return jump
