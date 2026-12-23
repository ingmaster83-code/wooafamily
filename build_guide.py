"""절약 가이드(/guide/)와 데이터 분석(/report/) 섹션 생성. build.py 에서 ctx(공통 헬퍼)를 받아 호출한다."""
import json
import os
import statistics
from collections import Counter, defaultdict

from guide_more import MORE, REPORT_NOTES
from guide_text import GUIDES, GROUPS

DATA_ORDER = ["~1gb", "1-5gb", "5-10gb", "10-30gb", "30gb+", "unlimited"]
NETS = ["SKT", "KT", "LGU+"]
NET_NAME = {"SKT": "SKT망", "KT": "KT망", "LGU+": "LG U+망"}


def med(v):
    return int(statistics.median(v)) if v else None


def won(v):
    return "-" if v is None else f"{v:,}원"


def pct(a, b):
    return round(a / b * 100, 1) if b else 0


def table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows)
    return f'<div class="tscroll"><table class="gt"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def bars(items, unit=""):
    top = max((v for _, v in items), default=1) or 1
    return '<div class="gbars">' + "".join(
        f'<div class="gbar"><span>{k}</span><i style="--w:{v / top * 100:.1f}%"></i><b>{v:,}{unit}</b></div>' for k, v in items) + "</div>"


def eff(p):
    return p["price_after"] if p["price_after"] is not None else p["price_now"]


def plan_reports(plans, labels, asof):
    n = len(plans)
    period = [p for p in plans if p["discount_type"] == "period" and p["price_after"] is not None and p["discount_months"]]
    life = [p for p in plans if p["discount_type"] == "lifetime"]
    flat = [p for p in plans if p["discount_type"] == "none"]
    out = []

    jumps = [p["price_after"] - p["price_now"] for p in period]
    months = Counter(p["discount_months"] for p in period)
    double = sum(1 for p in period if p["price_after"] >= max(p["price_now"], 1) * 2)
    jb = [("1만원 미만", sum(1 for j in jumps if j < 10000)), ("1~2만원", sum(1 for j in jumps if 10000 <= j < 20000)),
          ("2~3만원", sum(1 for j in jumps if 20000 <= j < 30000)), ("3만원 이상", sum(1 for j in jumps if j >= 30000))]
    first = [p["price_now"] for p in period]
    after = [p["price_after"] for p in period]
    out.append(dict(
        slug="period-discount", title="기간 할인 알뜰폰, 할인이 끝나면 얼마나 오를까",
        desc="알뜰폰 기간 할인 요금제의 할인 개월 수와 할인 종료 후 인상 폭을 전체 요금제 기준으로 집계했습니다.",
        lead=f"확인한 요금제 {n:,}개 가운데 기간 할인 요금제는 <b>{len(period):,}개({pct(len(period), n)}%)</b>입니다. "
             f"할인 중 월 요금 중간값은 {won(med(first))}, 할인이 끝난 뒤 중간값은 <b>{won(med(after))}</b>입니다.",
        body="<h2>할인이 끝나면 오르는 금액</h2>" + bars(jb, "개")
             + f"<p>인상 폭의 중간값은 월 {won(med(jumps))}입니다. 할인 후 요금이 할인 중 요금의 두 배 이상이 되는 요금제가 {double:,}개({pct(double, len(period))}%)입니다.</p>"
             + "<h2>할인 기간은 몇 개월이 많을까</h2>" + table(["할인 기간", "요금제 수", "비율"], [[f"{m}개월", f"{c:,}", f"{pct(c, len(period))}%"] for m, c in months.most_common(8)])
             + "<h2>이렇게 활용하세요</h2><ul><li>개통한 날 할인 종료 한 달 전 날짜를 달력에 적어 두세요.</li>"
               "<li>갈아탈 생각이 없다면 <a href=\"/phone/discount/lifetime/\">평생 할인 요금제</a>와 12개월 총액으로 비교하세요.</li>"
               "<li><a href=\"/phone/calculator/\">절약 계산기</a>는 할인 종료 뒤 요금까지 반영해 1년 총액을 계산합니다.</li></ul>"))

    rows = []
    for k in DATA_ORDER:
        g = [p for p in plans if p["_cat"].get("data") == k]
        if not g:
            continue
        rows.append([labels["data"][k], f"{len(g):,}", won(med([eff(p) for p in g])),
                     won(med([eff(p) for p in g if p["discount_type"] == "lifetime"])),
                     won(med([p["price_now"] for p in g if p["discount_type"] == "period"]))])
    out.append(dict(
        slug="price-by-data", title="데이터 용량별 알뜰폰 요금, 얼마가 적당한 가격일까",
        desc="데이터 제공량 구간별 알뜰폰 요금제의 장기 월 요금, 평생 할인 요금, 기간 할인 중 요금의 중간값을 비교합니다.",
        lead="내가 보는 요금제가 비싼지 싼지는 <b>같은 데이터 구간의 중간값</b>과 비교하면 알 수 있습니다. 중간값은 요금 순으로 세웠을 때 가운데에 있는 값입니다.",
        body="<h2>구간별 중간값</h2>" + table(["데이터", "요금제 수", "장기 월 요금", "평생 할인", "기간 할인 중"], rows)
             + "<h2>읽는 법</h2><p>'장기 월 요금'은 기간 할인이 끝난 뒤의 요금(평생 할인은 지금 요금)입니다. '기간 할인 중' 요금이 훨씬 낮아 보여도 할인 기간이 지나면 장기 월 요금 수준으로 올라갑니다.</p>"
               "<p>데이터 구간을 한 단계 낮추면 얼마나 줄어드는지 위 표에서 확인해 보세요. 실제 사용량을 모른다면 <a href=\"/guide/data-usage/\">데이터 사용량 확인법</a>부터 보시기 바랍니다.</p>"))

    nrows, brow = [], []
    for k in NETS:
        g = [p for p in plans if p["network"] == k]
        nrows.append([NET_NAME[k], f"{len(g):,}", won(med([eff(p) for p in g])), f"{sum(1 for p in g if p['discount_type'] == 'lifetime'):,}",
                      f"{len(set(p['carrier'] for p in g))}곳"])
    for d in DATA_ORDER:
        brow.append([labels["data"][d]] + [won(med([eff(p) for p in plans if p["network"] == k and p["_cat"].get("data") == d])) for k in NETS])
    out.append(dict(
        slug="by-network", title="SKT·KT·LG U+ 망별 알뜰폰 요금 비교",
        desc="알뜰폰 요금제를 통신망별로 나눠 요금제 수, 장기 월 요금 중간값, 평생 할인 수를 비교합니다.",
        lead=f"요금제가 가장 많은 망은 <b>{NET_NAME[Counter(p['network'] for p in plans).most_common(1)[0][0]]}</b>입니다. 같은 알뜰폰 회사도 망마다 요금이 다를 수 있습니다.",
        body="<h2>망별 요약</h2>" + table(["통신망", "요금제 수", "장기 월 요금 중간값", "평생 할인", "사업자"], nrows)
             + "<h2>데이터 구간 × 통신망 (장기 월 요금 중간값)</h2>" + table(["데이터"] + [NET_NAME[k] for k in NETS], brow)
             + "<h2>망을 고르는 기준</h2><p>알뜰폰은 통신 3사의 망을 빌려 쓰므로 커버리지는 해당 망을 따라갑니다. 집, 직장, 자주 가는 지하 공간에서 지금 쓰는 통신사의 신호가 어떤지 떠올려 보세요. "
               "지금 신호가 만족스럽다면 같은 망의 알뜰폰을 고르는 것이 가장 안전합니다.</p>"))

    cr = defaultdict(list)
    for p in plans:
        cr[p["carrier"]].append(p)
    top = sorted(cr.items(), key=lambda x: -len(x[1]))[:15]
    out.append(dict(
        slug="by-carrier", title="알뜰폰 회사별 요금제 구성 한눈에 보기",
        desc="요금제가 많은 알뜰폰 회사 15곳의 요금제 수, 평생 할인 비중, 장기 월 요금 중간값을 정리했습니다.",
        lead=f"지금 확인되는 알뜰폰 사업자는 {len(cr)}곳이며, 회사마다 기간 할인 중심인지 평생 할인 중심인지 구성이 다릅니다.",
        body="<h2>요금제가 많은 15곳</h2>" + table(["회사", "요금제 수", "평생 할인 비중", "기간 할인 비중", "장기 월 요금 중간값"],
             [[c, f"{len(g):,}", f"{pct(sum(1 for p in g if p['discount_type'] == 'lifetime'), len(g))}%",
               f"{pct(sum(1 for p in g if p['discount_type'] == 'period'), len(g))}%", won(med([eff(p) for p in g]))] for c, g in top])
             + "<h2>표를 볼 때</h2><p>요금제 수가 많다고 더 좋은 회사는 아닙니다. 중간값은 구성에 따라 달라지므로 내가 필요한 데이터 구간에서 개별 요금제를 비교하세요. "
               "고객센터 연결 방식, 셀프 개통 지원, 유심 비용도 함께 확인하는 것이 좋습니다. 전체 목록은 <a href=\"/phone/carrier/\">통신사별 요금제</a>에서 볼 수 있습니다.</p>"))
    for r in out:
        r["basis"] = f"알뜰폰 요금제 {n:,}개 · {asof} 확인 기준 (기간 할인 {len(period):,} / 평생 할인 {len(life):,} / 정가 {len(flat):,})"
    return out


def deal_report(here):
    fp = os.path.join(here, "data", "deals.json")
    if not os.path.exists(fp):
        return None
    deals = [d for d in json.load(open(fp, encoding="utf-8")) if d["list_price"] and "(종료)" not in d["name"] and not d["name"].startswith("종료)")]
    if not deals:
        return None
    asof = max(d["fetched_at"] for d in deals)[:10]
    stores = Counter(d["store"] for d in deals)
    promos = ["1+1", "2+1", "3+1"]
    rows = []
    for s, c in stores.most_common():
        g = [d for d in deals if d["store"] == s]
        k = Counter(d["promo"] for d in g)
        rows.append([s, f"{c:,}"] + [f"{k.get(x, 0):,}" for x in promos] + [f"{c - sum(k.get(x, 0) for x in promos):,}"])
    price = []
    for lo, hi, name in [(0, 1500, "1,500원 미만"), (1500, 3000, "1,500~3,000원"), (3000, 6000, "3,000~6,000원"), (6000, 10 ** 9, "6,000원 이상")]:
        g = [d for d in deals if lo <= d["list_price"] < hi]
        price.append([name, f"{len(g):,}", f"{sum(1 for d in g if d['promo'] == '1+1'):,}", f"{pct(sum(1 for d in g if d['promo'] == '1+1'), len(g))}%"])
    total = Counter(d["promo"] for d in deals)
    return dict(
        slug="convenience-deals", title="편의점·마트 행사 분석 — 1+1과 2+1은 얼마나 될까",
        desc="수집한 편의점·마트 행사 상품을 매장별, 행사 유형별, 가격대별로 집계했습니다.",
        lead=f"지금 확인되는 행사 상품 {len(deals):,}개 중 1+1은 <b>{total.get('1+1', 0):,}개</b>, 2+1은 <b>{total.get('2+1', 0):,}개</b>입니다.",
        basis=f"행사 상품 {len(deals):,}개 · {asof} 확인 기준",
        body="<h2>매장별 행사 구성</h2>" + table(["매장", "전체", "1+1", "2+1", "3+1", "그 외"], rows)
             + "<h2>가격대별 1+1 비중</h2>" + table(["정가", "행사 상품", "1+1", "1+1 비중"], price)
             + "<h2>활용 팁</h2><p>1+1은 개당 가격이 절반, 2+1은 약 33% 할인입니다. 다만 평소에 사지 않던 물건을 행사 때문에 사면 지출이 늘어납니다. "
               "<a href=\"/guide/one-plus-one/\">1+1·2+1 계산법</a>과 <a href=\"/deal/\">행사 상품 검색</a>을 함께 보세요.</p>")


def build_guides(ctx):
    esc, C, write = ctx["esc"], ctx["C"], ctx["write"]
    head, header, footer, crumbs = ctx["head"], ctx["header"], ctx["footer"], ctx["crumbs"]
    stamp, ymd = ctx["stamp"], ctx["ymd"]

    def page(path, title, desc, trail, inner, active, ld_extra=None):
        cr, ld = crumbs(trail)
        lds = [ld] + (ld_extra or [])
        write(path, head(f"{title} | {C.SITE_NAME}", desc, path, lds) + header(active)
              + f'<main class="wrap narrow">{cr}{inner}</main>' + footer(stamp))

    def art_ld(title, desc, path, date):
        return {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
                "dateModified": date, "mainEntityOfPage": C.DOMAIN + path, "author": {"@type": "Organization", "name": C.SITE_NAME}}

    def cards(items):
        return '<div class="gcards">' + "".join(
            f'<a class="gcard" href="{u}"><b>{esc(t)}</b><span>{esc(d)}</span></a>' for u, t, d in items) + "</div>"

    # 가이드
    by = {g["slug"]: g for g in GUIDES}
    inner = '<h1 class="ph">절약 가이드</h1><p class="muted">요금제를 고르기 전에, 장바구니를 채우기 전에 알아 두면 좋은 내용을 정리했습니다.</p>'
    for key, name in GROUPS:
        inner += f'<h2 class="sh">{name}</h2>' + cards([(f"/guide/{g['slug']}/", g["title"], g["desc"]) for g in GUIDES if g["group"] == key])
    page("/guide/", "절약 가이드 — 알뜰폰·장보기", "알뜰폰 갈아타기, 데이터 사용량, 편의점 행사 계산까지 생활비 절약 가이드 모음",
         [("/", "홈"), (None, "절약 가이드")], inner, "guide")
    for g in GUIDES:
        path = f"/guide/{g['slug']}/"
        rel = [x for x in GUIDES if x["group"] == g["group"] and x["slug"] != g["slug"]][:4]
        faq = "".join(f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in g["faq"])
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]}
        inner = (f'<h1 class="ph">{esc(g["title"])}</h1><p class="muted">최종 수정 {g["date"]}</p>'
                 f'<article class="card prose garticle">{g["body"]}{MORE.get(g["slug"], "")}</article>{ctx.get("extra", {}).get(g["slug"], "")}'
                 f'<section class="card prose"><h2>자주 묻는 질문</h2>{faq}</section>'
                 f'<h2 class="sh">이어서 보기</h2>{cards([(f"/guide/{x['slug']}/", x["title"], x["desc"]) for x in rel])}')
        page(path, g["title"], g["desc"], [("/", "홈"), ("/guide/", "절약 가이드"), (None, g["title"])], inner, "guide",
             [art_ld(g["title"], g["desc"], path, g["date"]), faq_ld])
    assert len(by) == len(GUIDES)

    # 데이터 분석
    reports = plan_reports(ctx["plans"], ctx["labels"], ymd)
    d = deal_report(ctx["HERE"])
    if d:
        reports.append(d)
    inner = ('<h1 class="ph">데이터 분석</h1><p class="muted">우아패밀리가 수집한 요금제·행사 정보를 직접 집계했습니다. 데이터가 갱신되면 수치도 함께 바뀝니다.</p>'
             + cards([(f"/report/{r['slug']}/", r["title"], r["desc"]) for r in reports]))
    page("/report/", "생활비 데이터 분석", "알뜰폰 요금제와 편의점·마트 행사를 데이터로 분석했습니다",
         [("/", "홈"), (None, "데이터 분석")], inner, "report")
    for r in reports:
        path = f"/report/{r['slug']}/"
        inner = (f'<h1 class="ph">{esc(r["title"])}</h1><p class="muted">{r["basis"]}</p>'
                 f'<article class="card prose garticle"><p>{r["lead"]}</p>{r["body"]}{REPORT_NOTES.get(r["slug"], "")}'
                 f'<p class="fine">수집 범위에 포함된 상품만 집계한 값으로, 전체 시장 통계와 다를 수 있습니다.</p></article>'
                 f'<h2 class="sh">다른 분석</h2>{cards([(f"/report/{x['slug']}/", x["title"], x["desc"]) for x in reports if x is not r])}')
        page(path, r["title"], r["desc"], [("/", "홈"), ("/report/", "데이터 분석"), (None, r["title"])], inner, "report",
             [art_ld(r["title"], r["desc"], path, ymd)])


def home_section(esc):
    def cards(items):
        return '<div class="gcards">' + "".join(
            f'<a class="gcard" href="{u}"><b>{esc(t)}</b><span>{esc(d)}</span></a>' for u, t, d in items) + "</div>"

    picks = ["switch-steps", "period-discount", "data-usage", "unlocked-phone", "one-plus-one", "fixed-costs"]
    by = {g["slug"]: g for g in GUIDES}
    reps = [("/report/period-discount/", "할인이 끝나면 얼마나 오를까", "기간 할인 요금제의 인상 폭 집계"),
            ("/report/price-by-data/", "데이터 용량별 적정 요금", "구간별 월 요금 중간값"),
            ("/report/by-network/", "통신망별 요금 비교", "SKT·KT·LG U+ 알뜰폰"),
            ("/report/convenience-deals/", "편의점 행사 분석", "1+1·2+1 구성")]
    return ('<section><h2 class="sh">데이터로 보는 생활비</h2>' + cards(reps) + '</section><section><h2 class="sh">절약 가이드</h2>'
            + cards([(f"/guide/{s}/", by[s]["title"], by[s]["desc"]) for s in picks])
            + '<p class="more"><a href="/guide/">가이드 전체 보기 →</a></p></section>')
