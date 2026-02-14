import os
from datetime import datetime

import pandas as pd
import streamlit as st


# ---------- App Config ----------
st.set_page_config(
    page_title="ワンコンシェルジュ",
    page_icon="🐶",
    layout="wide",
)


# ---------- Style ----------
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #f6fbff 0%, #eef6ff 100%);
    }
    .main-title {
        font-size: 2rem;
        font-weight: 800;
        color: #11365e;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        color: #2f5f8f;
        margin-bottom: 1.2rem;
    }
    .log-card {
        background: #ffffff;
        border: 1px solid #d7e8fb;
        border-left: 6px solid #7cb8ff;
        border-radius: 12px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.7rem;
        box-shadow: 0 2px 8px rgba(18, 55, 95, 0.08);
    }
    .cat-badge {
        display: inline-block;
        background: #e8f3ff;
        color: #13406d;
        border-radius: 999px;
        padding: 0.15rem 0.6rem;
        font-size: 0.8rem;
        font-weight: 700;
        margin-right: 0.5rem;
    }
    .meta {
        color: #466a8f;
        font-size: 0.85rem;
    }
    .advice-box {
        background: #ffffff;
        border: 1px solid #cfe6ff;
        border-radius: 12px;
        padding: 0.9rem 1rem;
        margin-top: 0.8rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Constants ----------
CATEGORIES = ["散歩", "食事", "排泄", "違和感", "知的刺激"]
CSV_PATH = os.path.join(os.path.dirname(__file__), "wanconcierge_logs.csv")


# ---------- Data Helpers ----------
def init_state() -> None:
    if "logs" not in st.session_state:
        st.session_state.logs = load_logs_from_csv()


def load_logs_from_csv() -> list[dict]:
    if not os.path.exists(CSV_PATH):
        return []

    try:
        df = pd.read_csv(CSV_PATH)
        if df.empty:
            return []

        expected = ["time", "recorder", "category", "content", "stim_minutes", "satisfaction"]
        for col in expected:
            if col not in df.columns:
                df[col] = None

        df = df.fillna("")
        records = df.to_dict("records")

        # 文字列 -> 数値の整形
        for row in records:
            row["stim_minutes"] = int(row["stim_minutes"]) if str(row["stim_minutes"]).strip().isdigit() else 0
            row["satisfaction"] = int(row["satisfaction"]) if str(row["satisfaction"]).strip().isdigit() else 0
        return records
    except Exception:
        return []


def save_logs_to_csv() -> None:
    df = pd.DataFrame(st.session_state.logs)
    if df.empty:
        df = pd.DataFrame(columns=["time", "recorder", "category", "content", "stim_minutes", "satisfaction"])
    df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")


def logs_df() -> pd.DataFrame:
    if not st.session_state.logs:
        return pd.DataFrame(columns=["time", "recorder", "category", "content", "stim_minutes", "satisfaction"])

    df = pd.DataFrame(st.session_state.logs)
    df["dt"] = pd.to_datetime(df["time"], errors="coerce")
    df = df.sort_values("dt", ascending=False)
    return df


# ---------- Demo Advice ----------
def generate_demo_advice(df: pd.DataFrame) -> list[str]:
    advice = []

    if df.empty:
        return ["まだ記録がありません。まずは今日の様子を1件入力してみましょう。"]

    today = datetime.now().date()
    today_df = df[df["dt"].dt.date == today]

    if today_df.empty:
        advice.append("今日はまだログがありません。散歩か食事から記録を始めると振り返りやすいです。")
        return advice

    stim_today = today_df[today_df["category"] == "知的刺激"]
    discomfort_today = today_df[today_df["category"] == "違和感"]
    walk_today = today_df[today_df["category"] == "散歩"]

    if stim_today.empty:
        advice.append("今日は知的刺激が足りないようです。短時間のノーズワークを1回入れてみましょう。")
    else:
        total_min = int(stim_today["stim_minutes"].fillna(0).sum())
        sat_avg = stim_today["satisfaction"].replace(0, pd.NA).dropna().astype(float)
        if total_min < 15:
            advice.append("知的刺激の合計時間が短めです。あと10〜15分を目安に追加すると良さそうです。")
        if not sat_avg.empty and sat_avg.mean() <= 2.5:
            advice.append("満足度が低めです。難易度を少し下げて『成功で終わる』構成を試してください。")

    if discomfort_today.shape[0] >= 2:
        advice.append("違和感ログが複数あります。獣医さんモードで時系列を確認し、必要なら受診メモにしてください。")

    if walk_today.empty:
        advice.append("散歩ログがまだありません。短い散歩でも記録しておくと体調との関連が見えやすいです。")

    if not advice:
        advice.append("記録バランスは良好です。この調子で継続しましょう。")

    return advice


# ---------- UI Parts ----------
def render_header() -> None:
    st.markdown('<div class="main-title">🐶 ワンコンシェルジュ（プロトタイプ）</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">犬の飼育記録を家族で共有し、分析と獣医相談に活かすための支援ツール</div>', unsafe_allow_html=True)


def render_advice(df: pd.DataFrame) -> None:
    st.markdown("### AIアドバイス（デモ）")
    advice = generate_demo_advice(df)
    st.markdown('<div class="advice-box">', unsafe_allow_html=True)
    for msg in advice:
        st.markdown(f"- {msg}")
    st.markdown("</div>", unsafe_allow_html=True)


def page_family_log(df: pd.DataFrame) -> None:
    st.subheader("家族ログ入力")

    with st.form("log_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([1.2, 1, 1])
        with c1:
            log_time = st.datetime_input("時刻", value=datetime.now(), format="YYYY/MM/DD HH:mm")
        with c2:
            recorder = st.text_input("記録者名", placeholder="例: ママ")
        with c3:
            category = st.selectbox("カテゴリ", CATEGORIES)

        content = st.text_area("内容", placeholder="例: 夕方の散歩30分、途中で少し疲れ気味")

        c4, c5 = st.columns(2)
        with c4:
            stim_minutes = st.number_input(
                "知的刺激の実施時間（分）",
                min_value=0,
                max_value=180,
                value=0,
                step=5,
                help="知的刺激カテゴリ以外は0のままでOK",
            )
        with c5:
            satisfaction = st.slider(
                "満足度（飽きる前にやめられたか）",
                min_value=1,
                max_value=5,
                value=3,
                help="知的刺激カテゴリ時に主に使用",
            )

        submitted = st.form_submit_button("記録を追加")

    if submitted:
        if recorder.strip() == "" or content.strip() == "":
            st.error("記録者名と内容は必須です。")
        else:
            row = {
                "time": log_time.strftime("%Y-%m-%d %H:%M"),
                "recorder": recorder.strip(),
                "category": category,
                "content": content.strip(),
                "stim_minutes": int(stim_minutes) if category == "知的刺激" else 0,
                "satisfaction": int(satisfaction) if category == "知的刺激" else 0,
            }
            st.session_state.logs.append(row)
            save_logs_to_csv()
            st.success("ログを記録しました。")
            df = logs_df()

    st.markdown("### 看護記録式タイムライン")
    if df.empty:
        st.info("まだログがありません。上のフォームから記録してください。")
    else:
        for _, r in df.iterrows():
            sat_text = f" / 満足度: {int(r['satisfaction'])}" if r["category"] == "知的刺激" and int(r["satisfaction"]) > 0 else ""
            stim_text = f" / 時間: {int(r['stim_minutes'])}分" if r["category"] == "知的刺激" and int(r["stim_minutes"]) > 0 else ""

            st.markdown(
                f"""
                <div class="log-card">
                    <div>
                        <span class="cat-badge">{r['category']}</span>
                        <span class="meta">{r['time']} / 記録者: {r['recorder']}{stim_text}{sat_text}</span>
                    </div>
                    <div style="margin-top:0.35rem;">{r['content']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    render_advice(df)


def page_analysis(df: pd.DataFrame) -> None:
    st.subheader("分析グラフ")

    if df.empty:
        st.info("ログがまだないため分析できません。")
        render_advice(df)
        return

    stim = df[df["category"] == "知的刺激"].copy()
    if stim.empty:
        st.warning("知的刺激の記録がありません。家族ログ入力から追加してください。")
        render_advice(df)
        return

    stim["date"] = stim["dt"].dt.date

    daily = (
        stim.groupby("date", as_index=False)
        .agg(
            実施時間分=("stim_minutes", "sum"),
            満足度平均=("satisfaction", "mean"),
            件数=("category", "count"),
        )
        .sort_values("date")
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 日別・実施時間（分）")
        st.bar_chart(daily.set_index("date")["実施時間分"])
    with c2:
        st.markdown("#### 日別・満足度平均")
        st.line_chart(daily.set_index("date")["満足度平均"])

    st.markdown("#### 知的刺激ログ一覧")
    show = stim[["time", "recorder", "content", "stim_minutes", "satisfaction"]].rename(
        columns={
            "time": "時刻",
            "recorder": "記録者",
            "content": "内容",
            "stim_minutes": "実施時間(分)",
            "satisfaction": "満足度",
        }
    )
    st.dataframe(show, use_container_width=True)

    render_advice(df)


def page_vet_mode(df: pd.DataFrame) -> None:
    st.subheader("獣医さんモード（違和感ログ抽出）")

    if df.empty:
        st.info("ログがありません。")
        render_advice(df)
        return

    vet_df = df[df["category"] == "違和感"].copy().sort_values("dt")
    if vet_df.empty:
        st.info("違和感カテゴリの記録はまだありません。")
    else:
        st.caption("時系列（古い順）で表示")
        for _, r in vet_df.iterrows():
            st.markdown(
                f"""
                <div class="log-card" style="border-left-color:#ff9b9b;">
                    <div class="meta">{r['time']} / 記録者: {r['recorder']}</div>
                    <div style="margin-top:0.35rem;"><b>違和感内容:</b> {r['content']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("#### 獣医相談用テーブル")
        show = vet_df[["time", "recorder", "content"]].rename(
            columns={"time": "時刻", "recorder": "記録者", "content": "違和感内容"}
        )
        st.dataframe(show, use_container_width=True)

    render_advice(df)


# ---------- Main ----------
init_state()
render_header()

with st.sidebar:
    st.markdown("## メニュー")
    page = st.radio(
        "画面切替",
        ["家族ログ入力", "分析グラフ", "獣医さんモード"],
        index=0,
    )

    st.markdown("---")
    if st.button("ログをCSVへ保存", use_container_width=True):
        save_logs_to_csv()
        st.success("保存しました")

    if st.button("全ログ削除", type="secondary", use_container_width=True):
        st.session_state.logs = []
        save_logs_to_csv()
        st.warning("ログを削除しました")


df_now = logs_df()

if page == "家族ログ入力":
    page_family_log(df_now)
elif page == "分析グラフ":
    page_analysis(df_now)
else:
    page_vet_mode(df_now)
