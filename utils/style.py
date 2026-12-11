# 화면 디자인: 넓은 웹 대시보드. 남색 요약 패널 + 얇은 테두리의 흰 카드, 차분한 남색·회색 톤
# 카드는 st.container(key="card_...")로 만들고, 아래 CSS가 'card'로 시작하는 key를 흰 카드로 꾸민다.

import streamlit as st

CSS = """
<style>
/* 전체 폭: 넓은 화면용 대시보드 */
.stMainBlockContainer { max-width: 1280px; padding: 2.2rem 3rem 4rem; }
header[data-testid="stHeader"] { background: transparent; }
body, .stApp { font-feature-settings: "tnum"; }

/* 흰 카드: 얇은 테두리 + 아주 옅은 그림자 */
div[class*="st-key-card"] {
    background: #FFFFFF;
    border: 1px solid #E6E8EC;
    border-radius: 18px;
    padding: 26px 28px 22px;
    box-shadow: 0 1px 2px rgba(17, 24, 39, 0.04), 0 10px 30px -12px rgba(17, 24, 39, 0.08);
}

/* 맨 위 상단 바 */
.topbar { display: flex; justify-content: space-between; align-items: center;
          padding-bottom: 18px; margin-bottom: 26px; border-bottom: 1px solid #E6E8EC; }
.brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 16px;
         color: #111827; letter-spacing: -0.2px; }
.brand .mark { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center;
               background: linear-gradient(135deg, #1E2A4A, #3B5BDB); color: #fff; font-size: 15px; }
.brand .sub { color: #9CA3AF; font-weight: 500; font-size: 14px; margin-left: 4px; }
.badge { font-size: 12.5px; color: #6B7280; border: 1px solid #E6E8EC; background: #fff;
         padding: 6px 12px; border-radius: 999px; }

/* 글자 */
.page-eyebrow { color: #3B5BDB; font-weight: 600; font-size: 13px; letter-spacing: 1.6px;
                text-transform: uppercase; margin-bottom: 12px; }
.page-title { font-size: 40px; font-weight: 700; line-height: 1.25; color: #111827;
              letter-spacing: -1px; margin: 0 0 16px; }
.page-desc { font-size: 16px; color: #6B7280; line-height: 1.7; margin-bottom: 28px; max-width: 520px; }
.card-title { font-size: 17px; font-weight: 700; color: #111827; margin-bottom: 4px; letter-spacing: -0.2px; }
.card-sub { font-size: 14px; color: #6B7280; margin-bottom: 10px; line-height: 1.55; }
[data-testid="stCaptionContainer"] { margin-top: 6px; }
.footnote { font-size: 12.5px; color: #9CA3AF; text-align: center; margin-top: 18px; }

/* 처음 화면 기능 소개 */
.features { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.feature { border: 1px solid #E6E8EC; background: #fff; border-radius: 14px; padding: 18px 18px 16px; }
.feature .num { font-size: 12px; font-weight: 700; color: #3B5BDB; letter-spacing: 1px; }
.feature .name { font-weight: 700; font-size: 15px; margin-top: 10px; color: #111827; }
.feature .desc { font-size: 13px; color: #6B7280; margin-top: 4px; line-height: 1.55; }

/* 핵심 요약 패널 (남색) */
.hero { position: relative; overflow: hidden; display: grid; grid-template-columns: 1.15fr 1fr;
        gap: 40px; align-items: center; padding: 38px 42px; border-radius: 22px; color: #fff;
        background: radial-gradient(120% 140% at 100% 0%, #2D4691 0%, rgba(45,70,145,0) 55%),
                    linear-gradient(135deg, #0E1529 0%, #172241 100%);
        box-shadow: 0 20px 40px -20px rgba(14, 21, 41, 0.55); margin-bottom: 8px; }
.hero-eyebrow { font-size: 12.5px; letter-spacing: 1.6px; text-transform: uppercase;
                color: rgba(255,255,255,0.55); margin-bottom: 14px; }
.hero-title { font-size: 34px; font-weight: 700; line-height: 1.3; letter-spacing: -0.8px; }
.hero-title .good { color: #8FB0FF; }
.hero-title .bad { color: #FF8F9C; }
.hero-desc { margin-top: 14px; font-size: 15px; color: rgba(255,255,255,0.65); line-height: 1.6; }
.hero-stats { display: grid; grid-template-columns: repeat(3, 1fr);
              border-left: 1px solid rgba(255,255,255,0.12); }
.stat { padding: 6px 0 6px 26px; }
.stat + .stat { border-left: 1px solid rgba(255,255,255,0.08); }
.stat-label { font-size: 13px; color: rgba(255,255,255,0.55); margin-bottom: 10px; }
.stat-value { font-size: 30px; font-weight: 700; letter-spacing: -0.6px; }
.stat-sub { font-size: 12.5px; margin-top: 8px; color: rgba(255,255,255,0.5); }
.stat-sub.good { color: #8FB0FF; }
.stat-sub.bad { color: #FF8F9C; }

/* 숫자 타일 (카드 안) */
.tile { border: 1px solid #EEF0F3; background: #FAFBFC; border-radius: 14px; padding: 18px 20px; }
.tile-label { font-size: 13px; color: #6B7280; margin-bottom: 8px; }
.tile-value { font-size: 26px; font-weight: 700; color: #111827; letter-spacing: -0.5px; }
.chip { display: inline-block; margin-left: 10px; vertical-align: 4px; padding: 3px 8px;
        border-radius: 6px; font-size: 12.5px; font-weight: 600; }
.chip.good { background: #EEF2FF; color: #3B5BDB; }
.chip.bad { background: #FDECEE; color: #C9283D; }
.chip.neutral { background: #F1F2F4; color: #6B7280; }

/* 알림 */
.notice { margin-top: 12px; display: flex; gap: 14px; align-items: center; background: #FFFFFF;
          border: 1px solid #F3D3D7; border-left: 4px solid #E03E52; border-radius: 12px;
          padding: 14px 18px; color: #111827; font-size: 14.5px; line-height: 1.55; }
.notice .tag { flex: none; font-size: 12px; font-weight: 700; color: #C9283D; background: #FDECEE;
               padding: 4px 9px; border-radius: 6px; }
.notice b { color: #C9283D; }

/* 탭 → 밑줄형 (접근성 속성 role로 찾아서 Streamlit 버전이 바뀌어도 유지) */
.stTabs [role="tablist"] { gap: 30px; border-bottom: 1px solid #E6E8EC; margin: 18px 0 8px; }
.stTabs [role="tab"] { height: 46px; padding: 0 2px; color: #9CA3AF; background: transparent;
                       border: none !important; border-bottom: 2px solid transparent !important; }
.stTabs [role="tab"] p { font-size: 15px; font-weight: 600; }
.stTabs [role="tab"]:hover { color: #374151; }
.stTabs [role="tab"][aria-selected="true"] { color: #111827; border-bottom-color: #111827 !important; }
.stTabs [role="tab"]::after, .stTabs [role="tablist"]::after,
.stTabs .react-aria-SelectionIndicator { display: none !important; }

/* 버튼 */
.stButton button[kind="primary"] { height: 50px; font-size: 16px; font-weight: 600; border: none;
    background: linear-gradient(135deg, #1E2A4A, #3B5BDB); }
.stButton button[kind="primary"]:hover { filter: brightness(1.1); }
.stDownloadButton button { background: #fff; border: 1px solid #E6E8EC; color: #374151; font-weight: 600; }
.stDownloadButton button:hover { border-color: #3B5BDB; color: #3B5BDB; }

/* 업로드 영역 */
[data-testid="stFileUploaderDropzone"] { background: #FAFBFC; border: 1.5px dashed #CDD2DA;
                                         border-radius: 14px; }

/* 펼침 상자 */
[data-testid="stExpander"] details { border: 1px solid #EEF0F3; background: #FAFBFC; border-radius: 12px; }

/* AI 리포트 */
.empty { display: grid; place-items: center; text-align: center; min-height: 260px; color: #9CA3AF;
         font-size: 14px; line-height: 1.7; }
.empty .big { font-size: 15px; font-weight: 600; color: #374151; margin-bottom: 4px; }
.st-key-card_report h3 { font-size: 17px; margin-top: 18px; padding-bottom: 2px; }
.st-key-card_report [data-testid="stMarkdownContainer"] h3:first-of-type { margin-top: 0; padding-top: 0; }
.st-key-card_report p, .st-key-card_report li { font-size: 15px; line-height: 1.75; }
</style>
"""


def apply_style():
    """페이지에 CSS를 한 번 넣는다."""
    st.markdown(CSS, unsafe_allow_html=True)


def html(text):
    """HTML 조각을 그대로 화면에 넣는다."""
    st.markdown(text, unsafe_allow_html=True)


def card_header(title, sub=None):
    """카드 맨 위 제목과 설명."""
    text = f'<div class="card-title">{title}</div>'
    if sub:
        text += f'<div class="card-sub">{sub}</div>'
    html(text)


def hero(eyebrow, title, desc, stats):
    """남색 요약 패널. stats는 (이름, 값, 보조 문구, 색 good/bad/None) 목록."""
    stat_html = "".join(
        f'<div class="stat"><div class="stat-label">{label}</div><div class="stat-value">{value}</div>'
        f'<div class="stat-sub {tone or ""}">{sub or "&nbsp;"}</div></div>'
        for label, value, sub, tone in stats
    )
    html(
        f'<div class="hero"><div><div class="hero-eyebrow">{eyebrow}</div>'
        f'<div class="hero-title">{title}</div><div class="hero-desc">{desc}</div></div>'
        f'<div class="hero-stats">{stat_html}</div></div>'
    )


def tile(label, value, chip=None, tone="neutral"):
    """숫자 타일. chip은 값 옆 작은 꼬리표(변화량), tone은 good/bad/neutral."""
    chip_html = f'<span class="chip {tone}">{chip}</span>' if chip else ""
    html(f'<div class="tile"><div class="tile-label">{label}</div>'
         f'<div class="tile-value">{value}{chip_html}</div></div>')


def change_chip(value, unit, lower_is_better=False, fmt="{:+,}"):
    """변화량을 꼬리표 글자와 색(tone)으로 바꾼다. 통증처럼 줄어드는 게 좋은 값은 lower_is_better."""
    if value == 0:
        return "변화 없음", "neutral"
    good = (value < 0) if lower_is_better else (value > 0)
    return f"{fmt.format(value)}{unit}", ("good" if good else "bad")


def notice(text, tag="주의"):
    """빨간 줄이 있는 알림."""
    html(f'<div class="notice"><span class="tag">{tag}</span><div>{text}</div></div>')
