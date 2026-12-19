"""八字旺財日計分核心（由 in-chat 試版移植，權重暫定）。"""
import math
from datetime import date, datetime, timedelta, timezone

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ELS = ["木", "火", "土", "金", "水"]
STEM_EL = dict(zip(STEMS, ["木","木","火","火","土","土","金","金","水","水"]))
HIDDEN = {"子":"癸","丑":"己癸辛","寅":"甲丙戊","卯":"乙","辰":"戊乙癸","巳":"丙庚戊",
          "午":"丁己","未":"己丁乙","申":"庚壬戊","酉":"辛","戌":"戊辛丁","亥":"壬甲"}
COMBINE = dict(zip("子丑寅亥卯戌辰酉巳申午未", "丑子亥寅戌卯酉辰申巳未午"))
CLASH = dict(zip("子午丑未寅申卯酉辰戌巳亥", "午子未丑申寅酉卯戌辰亥巳"))
HARM = dict(zip("子未丑午寅巳卯辰申亥酉戌", "未子午丑巳寅辰卯亥申戌酉"))
PAIRS = dict(zip("甲己乙庚丙辛丁壬戊癸", "己甲庚乙辛丙壬丁癸戊"))

def god(day_stem, stem):
    d, s = ELS.index(STEM_EL[day_stem]), ELS.index(STEM_EL[stem])
    same = STEMS.index(day_stem) % 2 == STEMS.index(stem) % 2
    rel = (s - d) % 5
    return [["比肩","劫財"],["食神","傷官"],["偏財","正財"],["七殺","正官"],["偏印","正印"]][rel][0 if same else 1]

def el_of_god(day_stem, g):
    off = {"比肩":0,"劫財":0,"食神":1,"傷官":1,"偏財":2,"正財":2,"七殺":3,"正官":3,"偏印":4,"正印":4}[g]
    return ELS[(ELS.index(STEM_EL[day_stem]) + off) % 5]

def day_pillar(d):
    idx = (2 + (d - date(1990, 1, 1)).days) % 60
    return STEMS[idx % 10], BRANCHES[idx % 12], idx

def solar_lon(d):
    dt = datetime(d.year, d.month, d.day, 12, tzinfo=timezone.utc)
    jd = dt.timestamp() / 86400 + 2440587.5
    n = jd - 2451545.0
    L = (280.460 + 0.9856474 * n) % 360
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lon = L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g)
    return lon % 360

def month_year_pillar(d):
    lon = solar_lon(d)
    ranges = [(315,"寅"),(345,"卯"),(15,"辰"),(45,"巳"),(75,"午"),(105,"未"),
              (135,"申"),(165,"酉"),(195,"戌"),(225,"亥"),(255,"子"),(285,"丑")]
    mb = "丑"
    for a, bname in ranges:
        b = (a + 30) % 360
        if (a <= lon < b) if a < b else (lon >= a or lon < b):
            mb = bname; break
    y = d.year
    if d.month == 1 or (d.month == 2 and 285 < lon < 315):
        y -= 1
    y_idx = (y - 4) % 60
    y_stem, y_branch = STEMS[y_idx % 10], BRANCHES[y_idx % 12]
    yin_stem = {"甲":"丙","己":"丙","乙":"戊","庚":"戊","丙":"庚","辛":"庚",
                "丁":"壬","壬":"壬","戊":"甲","癸":"甲"}[y_stem]
    order = "寅卯辰巳午未申酉戌亥子丑"
    m_stem = STEMS[(STEMS.index(yin_stem) + order.index(mb)) % 10]
    return (y_stem, y_branch), (m_stem, mb)

def punish(a, b):
    if a == b: return False
    return any(a in grp and b in grp for grp in ("寅巳申", "丑戌未")) or {a, b} == {"子", "卯"}

def empty_branches(day_stem, day_branch):
    idx = next(i for i in range(60) if STEMS[i % 10] == day_stem and BRANCHES[i % 12] == day_branch)
    seen = {BRANCHES[j % 12] for j in range(idx // 10 * 10, idx // 10 * 10 + 10)}
    return [b for b in BRANCHES if b not in seen]

def mode_info(pillars, strength, fav, avoid):
    day_stem = pillars[4]
    wealth_el = el_of_god(day_stem, "偏財")
    weight = 0.0
    for i in (0, 2, 4, 6):
        if god(day_stem, pillars[i]) in ("偏財", "正財"): weight += 2
    for i in (1, 3, 5, 7):
        for j, h in enumerate(HIDDEN[pillars[i]]):
            if god(day_stem, h) in ("偏財", "正財"): weight += [1.5, 1, 0.5][j]
    if wealth_el in fav:
        mode, label = "A", "旺財日模式（偏財屬喜用）"
    elif wealth_el in avoid and strength == "身弱":
        mode, label = "B", "旺財日模式（身弱忌財，用印比幫身）"
    else:
        mode, label = "G", "旺財日模式（偏財喜忌未明／身旺忌財，待定）"
    return {"mode": mode, "label": label, "wealth_el": wealth_el, "wealth_weight": weight}

def bg_score(stem, scale, mode, day_stem, fav, avoid):
    g = god(day_stem, stem)
    if mode == "A":
        pts = {"偏財":8,"正財":6,"傷官":4,"食神":4,"比肩":-5,"劫財":-5}.get(g, 0)
    elif mode == "B":
        pts = {"正印":8,"偏印":7,"比肩":8,"劫財":6,"偏財":-8,"正財":-6,"食神":-3,"傷官":-3}.get(g, 0)
    else:
        pts = 6 if STEM_EL[stem] in fav else (-6 if STEM_EL[stem] in avoid else 0)
    return math.floor(pts * scale + 0.5)

def score_day(d, pillars, fav, avoid, luck, info):
    day_stem, day_branch = pillars[4], pillars[5]
    stem, branch, _ = day_pillar(d)
    g = god(day_stem, stem)
    (y_stem, y_branch), (m_stem, m_branch) = month_year_pillar(d)
    score, reasons = 0, []
    def add(pts, why):
        nonlocal score
        if pts:
            score += pts
            reasons.append(f"{why} {'+' if pts > 0 else ''}{pts}")
    hidden = list(HIDDEN[branch])
    if info["mode"] == "A":
        add({"偏財":40,"正財":25,"傷官":20,"食神":16,"比肩":-15,"劫財":-15}.get(
            g, -5 if STEM_EL[stem] in avoid else 0), f"{stem}{g}透干")
        w = []
        for j, h in enumerate(hidden):
            hg = god(day_stem, h)
            if hg == "偏財": w.append(([25,15,8][j], f"{branch}藏{h}偏財"))
            if hg == "正財": w.append(([18,10,5][j], f"{branch}藏{h}正財"))
        if w: add(*max(w))
        for j, h in enumerate(hidden):
            hg = god(day_stem, h)
            if hg in ("食神", "傷官") and g not in ("食神", "傷官"):
                add([10,6,3][j], f"{branch}藏{h}{hg}生財"); break
        if PAIRS[day_stem] == stem and g in ("偏財", "正財"):
            add(8, f"{day_stem}{stem}合財")
        for j, h in enumerate(hidden):
            hg = god(day_stem, h)
            if hg in ("比肩", "劫財") and g not in ("比肩", "劫財"):
                add(-[8,5,3][j], f"{branch}藏{h}{hg}"); break
    elif info["mode"] == "B":
        add({"正印":35,"偏印":28,"比肩":32,"劫財":22,"偏財":-20,"正財":-15,
             "食神":-5,"傷官":-5,"七殺":5,"正官":5}.get(g, 0), f"{stem}{g}透干")
        sup = []
        for j, h in enumerate(hidden):
            hg, base = god(day_stem, h), [25,15,8][j]
            if hg in ("正印", "比肩"): sup.append((base, f"{branch}藏{h}{hg}幫身"))
            if hg in ("偏印", "劫財"): sup.append((math.floor(base * 0.8 + 0.5), f"{branch}藏{h}{hg}幫身"))
        if sup: add(*max(sup))
        has_wealth = any(god(day_stem, h) in ("偏財", "正財") for h in hidden)
        if has_wealth: add(10, f"{branch}藏財星可取")
        if g in ("正印", "偏印", "比肩", "劫財") and has_wealth:
            add(10, "印比透干＋財星藏支組合")
    else:
        add(30 if STEM_EL[stem] in fav else (-15 if STEM_EL[stem] in avoid else 0),
            f"{stem}{g}透干（{STEM_EL[stem]}）")
        best, why = 0, ""
        for j, h in enumerate(hidden):
            pts = [20,12,6][j] if STEM_EL[h] in fav else (-[10,6,3][j] if STEM_EL[h] in avoid else 0)
            if abs(pts) > abs(best): best, why = pts, f"{branch}藏{h}{god(day_stem, h)}"
        if best: add(best, why)
    natal = [pillars[1], pillars[3], pillars[5], pillars[7], m_branch]
    for triad, el in [("申子辰","水"),("亥卯未","木"),("寅午戌","火"),("巳酉丑","金")]:
        if branch not in triad or el not in fav: continue
        have = sum(1 for b in triad if b != branch and b in natal)
        if have == 2: add(12, f"{triad}三合{el}局")
        elif have == 1: add(8, f"半合{el}局")
    add(bg_score(m_stem, 1, info["mode"], day_stem, fav, avoid), f"流月{m_stem}{m_branch}")
    add(bg_score(y_stem, 1, info["mode"], day_stem, fav, avoid), f"流年{y_stem}{y_branch}")
    if luck[0] and luck[1]:
        add(bg_score(luck[0], 0.8, info["mode"], day_stem, fav, avoid), f"大運{luck[0]}{luck[1]}")
    if CLASH[day_branch] == branch: add(-12, f"{branch}沖日支{day_branch}")
    if COMBINE[day_branch] == branch: add(5, f"{branch}合日支{day_branch}")
    if punish(day_branch, branch) or HARM[day_branch] == branch:
        add(-6, f"{branch}刑害日支{day_branch}")
    if branch in empty_branches(day_stem, day_branch): add(-10, f"{branch}落空亡")
    return {"date": d, "score": max(0, min(100, score)), "pillar": stem + branch, "reasons": reasons}

def best_hour(d, pillars, fav, avoid, info):
    day_stem, day_branch = pillars[4], pillars[5]
    dp_stem, _, _ = day_pillar(d)
    zi = {"甲":"甲","己":"甲","乙":"丙","庚":"丙","丙":"戊","辛":"戊",
          "丁":"庚","壬":"庚","戊":"壬","癸":"壬"}[dp_stem]
    base, out = STEMS.index(zi), []
    for i, br in enumerate(BRANCHES):
        hs = STEMS[(base + i) % 10]
        g, s = god(day_stem, hs), 0
        if info["mode"] == "A":
            s = {"偏財":35,"正財":18,"傷官":15,"食神":12,"比肩":-10,"劫財":-10}.get(g, 0)
        elif info["mode"] == "B":
            s = {"正印":35,"偏印":28,"比肩":32,"劫財":22,"偏財":-15,"正財":-10}.get(g, 0)
        else:
            s = 25 if STEM_EL[hs] in fav else (-10 if STEM_EL[hs] in avoid else 0)
        for j, h in enumerate(HIDDEN[br]):
            hg = god(day_stem, h)
            if info["mode"] == "A":
                if hg == "偏財": s += [18,10,5][j]
                if hg == "正財": s += [14,8,4][j]
            elif info["mode"] == "B":
                if hg in ("正印", "比肩"): s += [18,10,5][j]
                if hg in ("偏印", "劫財"): s += [14,8,4][j]
                if hg in ("偏財", "正財"): s += 6
            elif STEM_EL[h] in fav:
                s += [14,8,4][j]
        if CLASH[day_branch] == br: s -= 8
        if COMBINE[day_branch] == br: s += 4
        if punish(day_branch, br) or HARM[day_branch] == br: s -= 6
        if br in empty_branches(day_stem, day_branch): s -= 6
        start = (23 + 2 * i) % 24
        out.append((s, f"{hs}{br}時 {start:02d}:00-{(start + 2) % 24:02d}:00"))
    return max(out)[1]

def calculate(pillars, strength, fav, avoid, luck, today):
    info = mode_info(pillars, strength, fav, avoid)
    rows = [score_day(today + timedelta(days=i), pillars, fav, avoid, luck, info) for i in range(30)]
    rows.sort(key=lambda r: (-r["score"], r["date"]))
    top = rows[:5]
    for r in top:
        r["best_hour"] = best_hour(r["date"], pillars, fav, avoid, info)
    return info, top
