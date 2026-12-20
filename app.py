import csv
import io
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

from bazi_core import BRANCHES, ELS, STEMS, STEM_EL, calculate, mode_info


LS_KEY = "bazi_wealth_day_records"


def load_local_records():
    """由瀏覽器 localStorage 載入回測記錄；未載入完成回傳 None。"""
    from streamlit_js import st_js

    result = st_js(
        f"return localStorage.getItem('{LS_KEY}');", key="ls_load_records"
    )
    if not result:
        return None
    raw = result[0] if isinstance(result, (list, tuple)) else result
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_local_records(records):
    from streamlit_js import st_js

    counter = st.session_state.get("ls_save_counter", 0) + 1
    st.session_state["ls_save_counter"] = counter
    payload = json.dumps(records, ensure_ascii=False)
    st_js(
        f"localStorage.setItem('{LS_KEY}', {json.dumps(payload)}); return true;",
        key=f"ls_save_records_{counter}",
    )


def clear_all_records():
    st.session_state["records"] = {}
    # 換一代 widget key，令下拉框重新建立，避免舊選項被前端狀態還原
    st.session_state["rec_generation"] = st.session_state.get("rec_generation", 0) + 1
    st.session_state["ls_pending_save"] = True
    st.session_state["confirm_clear"] = False


def on_record_change(widget_key, record_key):
    chosen = st.session_state[widget_key]
    records = st.session_state.setdefault("records", {})
    if chosen == "未記錄":
        records.pop(record_key, None)
    else:
        records[record_key] = chosen
    st.session_state["ls_pending_save"] = True

st.set_page_config(page_title="八字旺財日", page_icon="icon.png", layout="centered")
st.markdown(
    "<style>h1{white-space:nowrap;font-size:1.7rem!important}"
    ".stSelectbox div[data-baseweb='select']{font-size:1.05rem}"
    "div[data-testid='stHorizontalBlock']{flex-wrap:nowrap!important;gap:.4rem!important}"
    "div[data-testid='stColumn']{min-width:0!important;flex:1 1 0!important}"
    "div[data-baseweb='popover'] ul{max-height:55vh!important}</style>",
    unsafe_allow_html=True,
)
st.title("八字旺財日")
# 手機上撳下拉框唔好彈鍵盤遮住選項：將 select 入面嘅搜尋輸入框設為唯讀
try:
    from streamlit_js import st_js as _st_js

    _st_js(
        """
        const doc = window.parent.document;
        const fix = () => doc.querySelectorAll("div[data-baseweb='select'] input")
          .forEach(i => { i.readOnly = true; i.setAttribute('inputmode','none'); });
        fix();
        if (!window.parent.__baziSelectFix) {
          window.parent.__baziSelectFix = new MutationObserver(fix);
          window.parent.__baziSelectFix.observe(doc.body, {childList:true, subtree:true});
        }
        return true;
        """,
        key="disable_select_keyboard",
    )
except Exception:
    pass
st.info(
    "**1.** 先到排盤網站查詢八字（輸入農曆或西曆，性別要選正確，會影響大運；姓名可填假名）\n\n"
    "**2.** 之後按照結果輸入：四柱八個字、身旺／身弱、喜用／忌神、現行大運（可不輸入）。\n\n"
    "**3.** 按「計算未來30日旺財日」。"
)
st.link_button(
    "前往排盤網站查詢八字",
    "https://tool-1.techhongce.com/index?user=course",
    use_container_width=True,
)

defaults = ["己", "巳", "丙", "子", "丙", "寅", "甲", "午"]
labels = ["年柱", "月柱", "日柱", "時柱"]
pillars = []
cols = st.columns(4)
for p in range(4):
    with cols[p]:
        st.caption(labels[p])
        pillars.append(st.selectbox(f"{labels[p]}天干", list(STEMS),
                                    index=list(STEMS).index(defaults[p * 2]),
                                    label_visibility="collapsed"))
        pillars.append(st.selectbox(f"{labels[p]}地支", list(BRANCHES),
                                    index=list(BRANCHES).index(defaults[p * 2 + 1]),
                                    label_visibility="collapsed"))

strength = st.pills("身強弱", ["身旺", "身弱", "中和"], default="身旺")
fav = st.pills("喜用神", ELS, selection_mode="multi", default=["土", "金"]) or []
avoid = st.pills("忌神", ELS, selection_mode="multi", default=["火"]) or []

luck_cols = st.columns(2)
luck_stem = luck_cols[0].selectbox("現行大運天干", ["未輸入"] + list(STEMS))
luck_branch = luck_cols[1].selectbox("現行大運地支", ["未輸入"] + list(BRANCHES))
luck = ["" if luck_stem == "未輸入" else luck_stem,
        "" if luck_branch == "未輸入" else luck_branch]

info = mode_info(pillars, strength, fav, avoid)
weight = info["wealth_weight"]
weight_text = str(int(weight)) if weight == int(weight) else str(weight)
st.caption(
    f"日主：**{pillars[4]}{STEM_EL[pillars[4]]}**　模式：{info['label']}\n\n"
    f"原局財星份量：{weight_text}"
    + (f"　大運：{''.join(luck)}" if all(luck) else "　大運未輸入，背景未計算大運")
)

bad = [labels[q] for q in range(4)
       if STEMS.index(pillars[q * 2]) % 2 != BRANCHES.index(pillars[q * 2 + 1]) % 2]
overlap = sorted(set(fav) & set(avoid))
if bad:
    st.error("、".join(bad) + "干支組合不正確，請按照網站結果重新選擇。")
if overlap:
    st.error("、".join(overlap) + "同時選了喜用和忌神，請只保留一邊。")

if st.button("計算未來30日旺財日", type="primary", use_container_width=True,
             disabled=bool(bad or overlap)):
    today = datetime.now(ZoneInfo("Asia/Hong_Kong")).date()
    calc_info, top = calculate(pillars, strength, fav, avoid, luck, today)
    st.session_state["result"] = {
        "today": today, "info": calc_info, "top": top, "pillars": list(pillars),
    }

if "result" in st.session_state:
    result = st.session_state["result"]
    today, top = result["today"], result["top"]
    end = today + timedelta(days=29)
    st.markdown(f"**計算範圍：{today.isoformat()} 至 {end.isoformat()}（30日）**")
    st.caption("下面 Top 5 先按分數選出，再按日期順序排列，方便輸入回測記錄。")
    if top[0]["score"] < 70:
        st.warning("未來30日沒有70分或以上的強旺財日，下面是相對最好的日子。")
    if "records" not in st.session_state:
        loaded = load_local_records()
        if loaded is None:
            st.caption("正在載入本機回測記錄……")
            st.stop()
        st.session_state["records"] = loaded
    records = st.session_state["records"]
    if st.session_state.pop("ls_pending_save", False):
        save_local_records(records)
    week = "一二三四五六日"
    for rank, r in enumerate(sorted(top, key=lambda x: x["date"]), 1):
        with st.container(border=True):
            st.markdown(
                "<div style='display:flex;justify-content:space-between;"
                "align-items:flex-start;gap:8px'>"
                "<div style='font-size:1.05rem;line-height:1.5'>"
                f"<b style='white-space:nowrap'>{rank}. {r['date'].isoformat()}"
                f"（星期{week[r['date'].weekday()]}）</b><br>"
                f"<b>{r['pillar']}日</b>　旺財日</div>"
                "<div style='font-size:1.6rem;font-weight:800;"
                f"white-space:nowrap;text-align:right'>{r['score']}分</div></div>",
                unsafe_allow_html=True,
            )
            st.caption("；".join(r["reasons"]) + f"\n\n旺財時：{r['best_hour']}")
            key = "".join(result["pillars"]) + "|" + r["date"].isoformat()
            options = ["未記錄", "有意外收入", "投資賺", "破財", "無事"]
            current = records.get(key, "未記錄")
            widget_key = f"rec_{st.session_state.get('rec_generation', 0)}_{key}"
            st.selectbox("回測記錄", options,
                         index=options.index(current), key=widget_key,
                         on_change=on_record_change, args=(widget_key, key))
    st.caption(
        "分數是按目前權重試算，不保證有財運；節氣交界當日，流月可能相差數小時。"
        "回測記錄會保存在此裝置的瀏覽器，同一裝置同一瀏覽器再開仍會保留；"
        "換裝置或清除瀏覽器資料便會消失，建議下載備份。"
    )
    if records:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["八字", "日期", "回測記錄"])
        for key, value in sorted(records.items()):
            bazi, day = key.split("|", 1)
            writer.writerow([bazi, day, value])
        st.download_button("下載回測記錄", buf.getvalue().encode("utf-8-sig"),
                           file_name="bazi-wealth-day-records.csv",
                           mime="text/csv", use_container_width=True)

    if records:
        confirm = st.checkbox("確認清除此裝置的全部回測記錄", key="confirm_clear")
        st.button("清除本機回測記錄", disabled=not confirm,
                  use_container_width=True, on_click=clear_all_records)
