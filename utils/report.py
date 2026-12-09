# AI(Gemini 또는 GPT)로 재활 운동 요약 리포트를 만드는 함수

from google import genai
from google.genai import errors as gemini_errors
from google.genai import types as gemini_types
import pandas as pd
from openai import (
    APIConnectionError,
    AuthenticationError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)

from utils.analysis import (
    category_summary,
    exercise_summary,
    monthly_summary,
    weekly_summary,
)

OPENAI_MODEL = "gpt-4.1-mini"
GEMINI_MODEL = "gemini-3.5-flash-lite"  # 빠른 응답(약 3초). 2.5 계열은 신규 사용자 제공 종료

PROVIDER_NAMES = {"gemini": "Google Gemini (무료)", "openai": "OpenAI GPT"}

PAIN_JUMP = 1.0  # 전주보다 평균 통증이 이만큼(점) 이상 오르면 '주의 신호'로 표시

INSTRUCTIONS = """너는 재활 운동 기록을 쉬운 한국어로 정리해 주는 도우미야.
- 아래 데이터에 있는 숫자만 근거로 써. 데이터에 없는 내용은 지어내지 마.
- 진단, 병명 추정, 치료 처방은 하지 마.
- 운동 때문에 통증이 줄었다처럼 원인과 결과를 단정하지 말고, '함께 나타났다'처럼 사실만 써.
- 'N일간'은 날짜가 아니라 운동한 날의 수(일수)야.
- [월별], [주의 신호] 같은 데이터 제목은 리포트에 그대로 쓰지 말고 자연스러운 말로 풀어 써.
- [주의 신호]에 적힌 주가 있으면 '주의할 점'에서 그 기간과 숫자(통증·운동량 변화)를 꼭 짚어 줘.
- 통증이 늘었거나 높은 시기가 있으면 무리하지 말고 담당 치료사나 의료진과 상의하라고 안내해.
- '다음 주 제안'에는 데이터에 근거한 구체적인 제안을 2가지 써.
- 아래 형식으로, 전체 600자 안팎으로 써.

### 한 줄 요약
### 잘한 점
### 주의할 점
### 다음 주 제안"""


def _week_label(week_start):
    end = week_start + pd.Timedelta(days=6)
    return f"{week_start:%m/%d}~{end:%m/%d}"


def pain_jump_weeks(weeks):
    """전주보다 평균 통증이 PAIN_JUMP점 이상 오른 주를 찾는다. AI에 맡기지 않고 코드로 계산."""
    prev = weeks.shift(1)
    jump = weeks[(weeks["pain"] - prev["pain"]) >= PAIN_JUMP].copy()
    jump["prev_pain"] = prev.loc[jump.index, "pain"]
    jump["prev_volume"] = prev.loc[jump.index, "volume"]
    return jump


def build_summary(df):
    """AI에게 보낼 요약 데이터(텍스트)를 만든다. 원본 전체가 아니라 집계 결과만 보낸다."""
    weeks = weekly_summary(df)
    jumps = pain_jump_weeks(weeks)
    months = monthly_summary(df)
    categories = category_summary(df)
    exercises = exercise_summary(df)

    lines = [
        f"기록 기간: {df['date'].min():%Y-%m-%d} ~ {df['date'].max():%Y-%m-%d}",
        f"운동한 날: 총 {df['date'].nunique()}일간, 총 운동량: {int(df['volume'].sum())}회",
        "",
        "[월별] 월 | 운동 일수 | 총 운동량 | 평균 통증(0~10)",
    ]
    lines += [
        f"{r.month} | {r.days}일간 | {r.volume}회 | {r.pain}점" for r in months.itertuples()
    ]
    lines += ["", "[주별] 주 | 운동 일수 | 총 운동량 | 평균 통증(0~10)"]
    lines += [
        f"{_week_label(r.week)} | {r.days}일간 | {r.volume}회 | {r.pain}점"
        for r in weeks.itertuples()
    ]
    lines += ["", f"[주의 신호] 전주보다 평균 통증이 {PAIN_JUMP:g}점 이상 오른 주"]
    if jumps.empty:
        lines.append("없음")
    lines += [
        f"{_week_label(r.week)}: 통증 {r.prev_pain}점 → {r.pain}점, "
        f"운동량 {int(r.prev_volume)}회 → {r.volume}회 ({(r.volume / r.prev_volume - 1) * 100:+.0f}%)"
        for r in jumps.itertuples()
    ]
    lines += ["", "[부위별] 부위 | 운동량 | 비중"]
    lines += [
        f"{r.category} | {r.volume}회 | {r.share}%" for r in categories.itertuples()
    ]
    lines += ["", "[운동별] 운동 | 기록 일수 | 첫 기록 1회 운동량 → 최근 1회 운동량"]
    lines += [
        f"{r.exercise} | {r.days}일간 | {r.first}회 → {r.last}회" for r in exercises.itertuples()
    ]
    return "\n".join(lines)


def generate_report(provider, api_key, summary):
    """선택한 AI에 요약 데이터를 보내 리포트를 받는다. 결과는 (리포트, 오류 메시지) 형태."""
    if provider == "gemini":
        return _gemini_report(api_key, summary)
    return _openai_report(api_key, summary)


def _gemini_report(api_key, summary):
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=summary,
            config=gemini_types.GenerateContentConfig(
                system_instruction=INSTRUCTIONS,
                max_output_tokens=4096,  # 생각(thinking)에 쓰는 토큰까지 포함한 여유분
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
            max_output_tokens=1200,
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
