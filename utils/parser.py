# 업로드한 CSV를 읽고 검사·변환하는 함수

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = ["date", "exercise", "sets", "reps", "pain"]
SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_rehab.csv"

# 엑셀에서 저장한 한글 CSV는 cp949인 경우가 많아 순서대로 시도한다.
ENCODINGS = ["utf-8-sig", "cp949"]


def get_sample_csv():
    """샘플 CSV를 엑셀에서도 한글이 깨지지 않는 utf-8-sig 바이트로 돌려준다."""
    text = SAMPLE_PATH.read_text(encoding="utf-8-sig")
    return text.encode("utf-8-sig")


def _read_csv(file):
    """여러 인코딩으로 CSV 읽기를 시도한다."""
    for encoding in ENCODINGS:
        try:
            if hasattr(file, "seek"):  # 업로드 파일은 매번 처음부터 다시 읽기
                file.seek(0)
            return pd.read_csv(file, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("csv", b"", 0, 1, "지원하지 않는 인코딩")


def load_csv(file):
    """CSV를 읽어 전처리한다. 결과는 (데이터프레임, 오류 메시지) 형태로 돌려준다."""
    try:
        df = _read_csv(file)
    except pd.errors.EmptyDataError:
        return None, "빈 파일입니다. 샘플 CSV 형식에 맞게 작성해 주세요."
    except (UnicodeDecodeError, pd.errors.ParserError):
        return None, "CSV 파일을 읽을 수 없습니다. 샘플 CSV 형식으로 저장해 주세요."

    # 1. 컬럼 이름 정리(앞뒤 공백 제거, 소문자) 후 필수 컬럼 확인
    df.columns = df.columns.str.strip().str.lower()
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return None, f"필수 컬럼이 없습니다: {', '.join(missing)}"

    # 2. 완전히 빈 행 제거
    df = df[REQUIRED_COLUMNS].dropna(how="all")
    if df.empty:
        return None, "데이터 행이 없습니다."

    # 3. 운동 이름 확인
    df["exercise"] = df["exercise"].astype("string").str.strip()
    if df["exercise"].isna().any() or (df["exercise"] == "").any():
        return None, "운동 이름(exercise)이 비어 있는 행이 있습니다."

    # 4. 날짜를 datetime 형식으로 변환
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if df["date"].isna().any():
        return None, "날짜 형식이 잘못된 행이 있습니다. (예: 2025-09-01)"

    # 5. 숫자 컬럼 변환
    for col in ["sets", "reps", "pain"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any():
            return None, f"{col} 컬럼에 숫자가 아니거나 비어 있는 값이 있습니다."

    # 6. 값 범위 확인
    if (df["sets"] < 0).any() or (df["reps"] < 0).any():
        return None, "세트 또는 횟수에 음수가 있습니다."
    if ((df["pain"] < 0) | (df["pain"] > 10)).any():
        return None, "통증 점수는 0~10 사이여야 합니다."

    # 7. 운동량(세트 × 횟수)과 월 컬럼 추가, 날짜순 정렬
    df["volume"] = df["sets"] * df["reps"]
    df["month"] = df["date"].dt.to_period("M").astype(str)
    df = df.sort_values("date").reset_index(drop=True)

    return df, None
