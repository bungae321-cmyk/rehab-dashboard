# 운동 이름의 키워드로 운동 부위를 분류하는 함수

CATEGORY_KEYWORDS = {
    "허리": ["브릿지", "버드독", "플랭크", "고양이", "데드버그"],
    "무릎": ["스쿼트", "런지", "레그", "스텝"],
    "어깨": ["외회전", "내회전", "밴드", "어깨"],
    "목": ["친턱", "목"],
}

# '목'이 들어가지만 목 운동이 아닌 단어 (예: 발목 펌프 → 목으로 잘못 분류되는 것 방지)
EXCLUDE_WORDS = ["발목", "손목"]


def classify_exercise(exercise):
    """운동 이름에 키워드가 들어 있으면 해당 부위를, 없으면 '기타'를 돌려준다."""
    name = exercise
    for word in EXCLUDE_WORDS:
        name = name.replace(word, "")
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in name:
                return category
    return "기타"


def add_category(df):
    """데이터프레임에 category(운동 부위) 컬럼을 추가한다."""
    df = df.copy()
    df["category"] = df["exercise"].apply(classify_exercise)
    return df
