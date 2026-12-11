# AI(Gemini 또는 GPT)로 재활 운동 요약 리포트를 만드는 함수

import re

from google import genai
from google.genai import errors as gemini_errors
from google.genai import types as gemini_types
from openai import (
    APIConnectionError,
    AuthenticationError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)

from utils.analysis import (
    PAIN_JUMP,
    category_summary,
    exercise_summary,
    monthly_summary,
    pain_jump_weeks,
    week_label,
    weekly_summary,
)

OPENAI_MODEL = "gpt-4.1-mini"
GEMINI_MODEL = "gemini-3.5-flash-lite"  # 빠른 응답(약 3초). 2.5 계열은 신규 사용자 제공 종료

PROVIDER_NAMES = {"gemini": "Google Gemini (무료)", "openai": "OpenAI GPT"}

INSTRUCTIONS = """너는 재활 운동 기록을 분석해 체계적인 리포트를 쓰는 도우미야.
읽는 사람은 재활 중인 일반인이야. 전문적이되 쉽게, 친근한 해요체(~했어요, ~해 보세요)로 써.

[지켜야 할 것]
- 아래 데이터에 있는 숫자만 근거로 써. 데이터에 없는 내용은 지어내지 말고, 새로 계산하지 말고 [핵심 수치]의 값을 그대로 써.
- 진단, 병명 추정, 치료 처방은 하지 마.
- '운동 때문에 통증이 줄었다'처럼 원인과 결과를 단정하지 말고 '함께 나타났다', '같은 시기에'처럼 사실만 써. '몸이 적응했다', '회복됐다'처럼 몸 상태를 해석하지 마.
- 'N일간'은 날짜가 아니라 운동한 날의 수(일수)야.
- [월별], [핵심 수치] 같은 데이터 제목은 리포트에 그대로 쓰지 말고 자연스러운 말로 풀어 써.
- 마지막 달이 '진행 중'이고 그 달 운동 일수·운동량이 전월보다 적을 때만, 기록 기간이 짧아서라고 설명하고 줄었다고 평가하지 마. 전월보다 많으면 그런 설명은 하지 마.
- [주의 신호]에 적힌 주가 있으면 '주의할 점'에서 그 기간과 숫자(통증·운동량 변화)를 꼭 짚어 줘.
- 통증이 늘었거나 높은 시기가 있으면 무리하지 말고 담당 치료사나 의료진과 상의하라고 안내해.
- 각 분석 섹션은 '무엇이 보이는지(숫자)'와 '그게 무슨 뜻인지(해석)'를 함께 써.
- 숫자는 굵게(**4.3점**) 표시해서 눈에 잘 띄게 해.

[형식] 인사말 없이 바로 '### 한눈에 보는 결론'으로 시작해. 아래 제목과 순서를 그대로 지키고, 전체 1,500~2,000자로 써.

### 한눈에 보는 결론
핵심 발견 3가지를 글머리표(-)로. 각 줄에 숫자를 하나 이상 넣어.

### 1. 통증 변화
월별 평균 통증 흐름, 첫 달과 최근 달의 차이, 통증이 가장 높았던 주와 가장 낮았던 주를 짚어 줘. 3~4문장.

### 2. 운동량과 꾸준함
월별 운동 일수와 운동량 흐름, 주당 평균 운동 일수를 바탕으로 꾸준함을 평가해 줘. 3~4문장.

### 3. 부위별 균형
부위별 비중을 짚고, 한쪽에 치우쳐 있다면 그 점을 사실 그대로 알려 줘. 2~3문장.

### 4. 운동별 성장
1회 운동량이 가장 많이 늘어난 운동 3개를 '| 운동 | 첫 기록 | 최근 기록 | 변화 |' 마크다운 표로 보여 주고, 아래에 1~2문장으로 해석해 줘.

### 5. 주의할 점
주의 신호가 있으면 그 주를 구체적으로, 없으면 통증이 비교적 높았던 시기를 짚어 줘. 2~3문장.

### 6. 다음 주 실천 계획
데이터에 근거한 구체적인 제안 3가지를 번호 목록으로. 각 제안에 '왜 그런지' 근거 숫자를 함께 써."""


def _month(m):
    """'2026-09' → '2026년 9월'"""
    year, mon = m.split("-")
    return f"{year}년 {int(mon)}월"


def build_summary(df):
    """AI에게 보낼 요약 데이터(텍스트)를 만든다. 원본 전체가 아니라 집계 결과만 보낸다."""
    weeks = weekly_summary(df)
    jumps = pain_jump_weeks(weeks)
    months = monthly_summary(df)
    categories = category_summary(df)
    exercises = exercise_summary(df)

    start, end = df["date"].min(), df["date"].max()
    days = df["date"].nunique()
    n_weeks = len(weeks)
    high, low = weeks.loc[weeks["pain"].idxmax()], weeks.loc[weeks["pain"].idxmin()]
    first, last = months.iloc[0], months.iloc[-1]
    in_progress = end.day < end.days_in_month

    lines = [
        f"기록 기간: {start:%Y-%m-%d} ~ {end:%Y-%m-%d}",
        f"운동한 날: 총 {days}일간, 총 운동량: {int(df['volume'].sum()):,}회",
        "",
        "[핵심 수치]",
        f"첫 달({_month(first.month)}) 평균 통증 {first.pain}점 → 최근 달({_month(last.month)}) {last.pain}점 "
        f"({last.pain - first.pain:+.1f}점)",
        f"통증이 가장 높았던 주: {week_label(high.week)} ({high.pain}점)",
        f"통증이 가장 낮았던 주: {week_label(low.week)} ({low.pain}점)",
        f"주당 평균 운동 일수: {days / n_weeks:.1f}일 (총 {n_weeks}주)",
        f"하루 평균 운동량: {int(df['volume'].sum() / days):,}회",
        f"마지막 달({_month(last.month)}): " + (f"진행 중 ({end.day}일까지 기록)" if in_progress else "완료"),
        "",
        "[월별] 월 | 운동 일수 | 총 운동량 | 평균 통증(0~10)",
    ]
    lines += [
        f"{_month(r.month)} | {r.days}일간 | {r.volume:,}회 | {r.pain}점" for r in months.itertuples()
    ]
    lines += ["", "[주별] 주 | 운동 일수 | 총 운동량 | 평균 통증(0~10)"]
    lines += [
        f"{week_label(r.week)} | {r.days}일간 | {r.volume:,}회 | {r.pain}점"
        for r in weeks.itertuples()
    ]
    lines += ["", f"[주의 신호] 전주보다 평균 통증이 {PAIN_JUMP:g}점 이상 오른 주"]
    if jumps.empty:
        lines.append("없음")
    lines += [
        f"{week_label(r.week)}: 통증 {r.prev_pain}점 → {r.pain}점, "
        f"운동량 {r.prev_volume:,}회 → {r.volume:,}회 ({(r.volume / r.prev_volume - 1) * 100:+.0f}%)"
        for r in jumps.itertuples()
    ]
    lines += ["", "[부위별] 부위 | 운동량 | 비중"]
    lines += [
        f"{r.category} | {r.volume:,}회 | {r.share}%" for r in categories.itertuples()
    ]
    lines += ["", "[운동별] 운동 | 부위 | 기록 일수 | 첫 기록 1회 운동량 → 최근 1회 운동량 (변화)"]
    part = df.groupby("exercise")["category"].first()
    growth = exercises.assign(rate=(exercises["last"] / exercises["first"] - 1) * 100)
    growth = growth.sort_values("rate", ascending=False)
    lines += [
        f"{r.exercise} | {part[r.exercise]} | {r.days}일간 | {r.first}회 → {r.last}회 ({r.rate:+.0f}%)"
        for r in growth.itertuples()
    ]
    return "\n".join(lines)


# 리포트 섹션 제목. AI가 제목 글자를 가끔 틀리게 써서(예: '주의할 정') 번호로 찾아 바로잡는다.
SECTION_TITLES = {
    "1": "1. 통증 변화",
    "2": "2. 운동량과 꾸준함",
    "3": "3. 부위별 균형",
    "4": "4. 운동별 성장",
    "5": "5. 주의할 점",
    "6": "6. 다음 주 실천 계획",
}


def _fix_headings(text):
    """'### 5. 주의할 땐' 같은 제목을 정해진 제목으로 바꾼다."""
    return re.sub(r"^#{2,4}\s*(\d)\.[^\n]*$",
                  lambda m: "### " + SECTION_TITLES.get(m.group(1), m.group(0).lstrip("# ")),
                  text, flags=re.MULTILINE)


def generate_report(provider, api_key, summary):
    """선택한 AI에 요약 데이터를 보내 리포트를 받는다. 결과는 (리포트, 오류 메시지) 형태."""
    if provider == "gemini":
        report, error = _gemini_report(api_key, summary)
    else:
        report, error = _openai_report(api_key, summary)
    return (_fix_headings(report) if report else report), error


def _gemini_report(api_key, summary):
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=summary,
            config=gemini_types.GenerateContentConfig(
                system_instruction=INSTRUCTIONS,
                max_output_tokens=8192,  # 생각(thinking)에 쓰는 토큰까지 포함한 여유분
            ),
        )
        if not response.text:
            return None, "Gemini가 빈 응답을 보냈습니다. 잠시 후 다시 시도해 주세요."
        return response.text, None
    except gemini_errors.ClientError as e:
        if e.code == 400 and "API key" in str(e):
            return None, "Gemini API 키가 올바르지 않습니다. secrets.toml의 GEMINI_API_KEY를 확인해 주세요."
        if e.code == 429:
            return None, "Gemini 무료 사용량을 잠시 초과했습니다. 1분 정도 뒤에 다시 눌러 주세요."
        if e.code == 403:
            return None, "이 키로 Gemini를 사용할 권한이 없습니다. AI Studio에서 키를 다시 확인해 주세요."
        return None, f"Gemini 요청 오류({e.code}): {e.message}"
    except gemini_errors.ServerError:
        return None, "Gemini 서버가 혼잡합니다. 잠시 후 다시 시도해 주세요."
    except Exception as e:  # 네트워크 끊김 등
        return None, f"Gemini에 연결하지 못했습니다: {type(e).__name__}"


def _openai_report(api_key, summary):
    try:
        client = OpenAI(api_key=api_key, timeout=60)
        response = client.responses.create(
            model=OPENAI_MODEL,
            instructions=INSTRUCTIONS,
            input=summary,
            max_output_tokens=3000,
        )
        return response.output_text, None
    except AuthenticationError:
        return None, "API 키가 올바르지 않습니다. secrets.toml의 OPENAI_API_KEY를 확인해 주세요."
    except RateLimitError:
        return None, "사용 한도를 넘었거나 크레딧이 없습니다. OpenAI 결제 상태를 확인해 주세요."
    except APIConnectionError:
        return None, "OpenAI 서버에 연결하지 못했습니다. 인터넷 연결을 확인해 주세요."
    except OpenAIError as e:
        return None, f"리포트를 만들지 못했습니다: {e}"
