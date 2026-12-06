# -*- coding: utf-8 -*-
"""Google/Daum Long-Tail SEO keyword catalog, broad-head rejection filter,
synonym normalization, deduplication & filter rules for Tistory.
"""

from __future__ import annotations

import datetime
import html
import re
from typing import Any, Dict, List, Optional, Set, Tuple

LEGACY_DIARY_SLUGS_RE = re.compile(r"tistory\.com/([1-9]|[12]\d|3[0-8])(?:[/?#]|$)", re.I)
LEGACY_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
LEGACY_TITLES_EXACT = {
    "교근",
    "아쿠아픽",
    "피자헛",
    "치악산",
    "필리핀",
    "달",
    "thepiano",
    "cozyvillacoffee",
    "에드센스pin번호",
}


def decode_html_entities(text: Any) -> str:
    """Decode single- and double-escaped HTML entities (&amp;middot; -> &middot; -> ·)."""
    s = str(text or "")
    for _ in range(3):
        unescaped = html.unescape(s)
        if unescaped == s:
            break
        s = unescaped
    return re.sub(r"[\s\u00a0\ufe0f\u200d]+", " ", s).strip()


def normalize_key(text: Any) -> str:
    decoded = decode_html_entities(text).lower()
    return re.sub(r"[^가-힣a-z0-9]", "", decoded)


def is_legacy_tistory_post(post: Optional[Dict[str, Any]]) -> bool:
    if not post:
        return True
    url = str(post.get("url") or "").strip()
    title = decode_html_entities(post.get("title") or "")
    date_str = str(post.get("date") or "")
    category = decode_html_entities(post.get("category") or "")

    if not url or not title:
        return True
    if "naver.com" in url.lower():
        return True
    if LEGACY_DIARY_SLUGS_RE.search(url):
        return True
    if any(yr in date_str for yr in LEGACY_YEARS):
        return True
    if "일상" in category:
        return True
    t_norm = normalize_key(title)
    if any(
        t_norm == lt or "교근" in t_norm or "피자헛" in t_norm
        for lt in LEGACY_TITLES_EXACT
    ):
        return True
    return False


# Longer compound patterns listed first so greedy tokenization splits cleanly.
COMPOUND_SPLITTER_RE = re.compile(
    r"(주택담보대출|전세보증금반환보증|국민내일배움카드|전세보증보험|자동차보험|"
    r"실손의료보험|신용카드소득공제|본인부담상한제|고향사랑기부제|계약갱신청구권|"
    r"노란우산공제|청년주택드림|청약통장|청년도약계좌|국가건강검진|문화누리카드|"
    r"임의계속가입|원천징수영수증|특별중도해지|전월세전환율|납입인정회차|"
    r"종합소득세|양도소득세|부가가치세|에너지캐시백|개인사업자|중도상환수수료|"
    r"근로장려금|자녀장려금|내보험찾아줌|숨은보험금|휴면예금찾아줌|어카운트인포|"
    r"단순경비율|기준경비율|기타소득세|경찰조사|임금피크제|자발적퇴사|현금영수증|"
    r"건강보험료|건강보험|피부양자|대환대출|갈아타기|디딤돌대출|버팀목대출|"
    r"신생아특례|실손보험|실비보험|다이렉트|비교견적|손익분기점|세액공제|소득공제|"
    r"인적공제|부양가족|연말정산|간소화서비스|간소화|퇴직연금|연금저축|국민연금|"
    r"주택연금|미국주식|해외주식|손익통산|중개형isa|기후동행카드|기초생활|"
    r"알뜰폰|번호이동|요금제|자급제|파킹통장|예금자보호|배당기준일|배당주|"
    r"자동차세|위택스|이택스|경정청구|원클릭|국세청|홈택스|손택스|중도퇴사|프로모션|"
    r"운전자보험|변호사선임비용|실업급여|구직급여|신용점수|의료비|교육비|월세|"
    r"인터넷|재약정|주담대|차보험|건보료|종소세|양도세|부가세|휴면예금|누진세|"
    r"세대별|1세대|2세대|3세대|4세대|5세대|확정급여형|확정기여형|db형|dc형|irp|isa|hug|kcb|나이스|k패스|"
    r"신생아|특례|디딤돌|버팀목|주행거리|마일리지|보험다모아|중도해지|기여금|추납|조기수령|"
    r"체크카드|황금비율|연납|전환율|인상|환급금|환급|대출|보험|연금|유심|esim|집주인|철회|후회)"
)

SYNONYM_MAP: Dict[str, str] = {
    "주담대": "주택담보대출",
    "아파트담보대출": "주택담보대출",
    "갈아타기": "대환",
    "갈아탈까": "대환",
    "갈아타": "대환",
    "대환대출": "대환",
    "대환": "대환",
    "차보험": "자동차보험",
    "자차": "자동차보험",
    "실손의료보험": "실손보험",
    "실비보험": "실손보험",
    "실비": "실손보험",
    "건보료": "건강보험",
    "건강보험료": "건강보험",
    "종소세": "종합소득세",
    "양도세": "양도소득세",
    "부가세": "부가가치세",
    "내일배움카드": "국민내일배움카드",
    "신용등급": "신용점수",
    "전세보증금반환보증": "전세보증보험",
    "전세반환보증": "전세보증보험",
    "고향사랑": "고향사랑기부제",
    "확정급여형": "db형",
    "확정기여형": "dc형",
    "중개형isa": "중개형",
    "연말정산간소화서비스": "간소화",
    "간소화서비스": "간소화",
    "어플": "앱",
    "어카운트인포": "어카운트인포",
    "원클릭환급": "원클릭",
    "미리계산": "미리보기",
    "미리계산해보기": "미리보기",
}

JOSA_SUFFIX_RE = re.compile(
    r"(?:에서|으로|부터|까지|처럼|보다|라고|이란|이나|이랑|에게|한테|은|는|을|를|의|와|과|로|에|도|만)$"
)

STOPWORDS: Set[str] = {
    "조건", "자격", "방법", "비교", "정리", "총정리", "기준", "조회", "신청",
    "쉽게", "최신", "가이드", "체크", "포인트", "팁", "법", "후", "전",
    "할까", "하는", "내는", "따져보는", "따져보기", "확인", "절차", "추천",
    "2020", "2021", "2022", "2023", "2024", "2025", "2026", "2027",
    "및", "내", "위한", "한눈에", "실전", "완벽", "핵심", "표", "기준표",
    "유불리", "차이", "혜택", "할인", "인하", "수수료", "한도", "대상",
    "무료", "온라인", "비대면", "모바일", "간편", "공식", "최근", "최대",
    "평균", "알아보기", "신고", "계산", "계산법", "확인법", "할인율", "전환",
    "현실", "전화", "없이", "따른", "연봉", "맞벌이", "소득", "년", "치",
    "월", "연", "만", "원", "억", "퍼센트", "이상", "이하", "미만", "초과",
    "유지", "유지할까", "어떻게", "언제", "왜", "뭐", "이유", "주의사항", "필수",
    "아끼", "따져보", "인상", "률에",
    "vs", "손익", "실제", "환급", "손해", "생기는", "예외", "대응", "대처",
    "후회", "철회", "경우", "안하면", "하면", "불리", "불이익", "주의",
    "기한", "시점", "여부", "사유", "구간", "기준", "금액", "비율",
}


def extract_core_tokens(text: Any) -> List[str]:
    decoded = decode_html_entities(text).lower()
    cleaned = re.sub(r"[^가-힣a-z0-9\s]", " ", decoded)
    raw_chunks = cleaned.split()
    tokens: Set[str] = set()
    for chunk in raw_chunks:
        split_str = COMPOUND_SPLITTER_RE.sub(r" \1 ", chunk)
        for piece in split_str.split():
            if len(piece) >= 3:
                piece = JOSA_SUFFIX_RE.sub("", piece)
            piece = SYNONYM_MAP.get(piece, piece)
            if not piece or piece in STOPWORDS:
                continue
            if piece.isdigit():
                continue
            if len(piece) >= 2:
                tokens.add(piece)
    return sorted(tokens)


def detect_topic_clusters(text: Any) -> Set[str]:
    """Identify canonical Tistory subtopic clusters so published posts exclude duplicates,
    while allowing distinct long-tail exception/scenario follow-up guides.
    """
    s = normalize_key(text)
    toks = set(extract_core_tokens(text))
    clusters: Set[str] = set()

    # Already-published RSS clusters (/39 ~ /45)
    if ("주택담보대출" in s or "주담대" in s or "주택담보대출" in toks) and (
        "대환" in s or "갈아타" in s or "대환" in toks
    ):
        clusters.add("mortgage_refinance")

    # Separate silson 6-month withdrawal regret guide from broad /42 comparison
    if "실손" in s and ("후회" in s or "철회" in s or "원복" in s):
        clusters.add("silson_switch_regret_revert")
    elif "실손" in s and (
        "세대" in s or "전환" in s or "4세대" in s or "5세대" in s or "갈아타" in s
    ) and "차감" not in s:
        clusters.add("silson_gen_compare")

    if "신생아" in s and ("특례" in s or "디딤돌" in s or "버팀목" in s):
        clusters.add("newborn_special_loan")

    if ("자동차보험" in s or "차보험" in s) and ("다이렉트" in s or "비교견적" in s or "보험다모아" in s):
        clusters.add("auto_insurance_direct")

    if ("원클릭" in s and ("환급" in s or "국세청" in s or "홈택스" in s)) or (
        "경정청구" in s and "환급" in s and "월세" not in s and "퇴사" not in s
    ):
        clusters.add("hometax_oneclick_refund")

    # Separate wage-peak DC timing guide from broad /44 DB vs DC comparison
    if "임금피크제" in s and ("dc" in s or "퇴직" in s):
        clusters.add("wage_peak_dc_switch")
    elif "퇴직연금" in s and ("db형" in s or "dc형" in s or "확정급여" in s or "확정기여" in s):
        clusters.add("retirement_pension_db_dc")

    # Separate IRP early termination tax refund & ISA 3-year maturity transfer from broad /45
    if "irp" in s and ("중도해지" in s or "미공제" in s or "165" in s or "기타소득세" in s):
        clusters.add("irp_early_termination_tax")
    elif "isa" in s and ("3년만기" in s or "만기" in s or "연금저축전환" in s or "300만원" in s):
        clusters.add("isa_maturity_pension_transfer")
    elif ("연금저축" in s or ("irp" in s and ("900" in s or "세액공제" in s))) and "퇴직연금dc" not in s and "db형" not in s:
        clusters.add("pension_savings_irp_900")

    # Long-tail problem-solving subtopic clusters
    if "전세보증" in s and ("126" in s or "거절" in s or "부결" in s):
        clusters.add("jeonse_126_reject_plan")
    elif "전세보증" in s and ("hug" in s or "hf" in s or "sgi" in s or "가입" in s):
        clusters.add("jeonse_hug_insurance")

    if "중개형" in s and "isa" in s and "isa_maturity_pension_transfer" not in clusters:
        clusters.add("brokerage_isa")
    if "노란우산" in s:
        clusters.add("yellow_umbrella")
    if "주택연금" in s and ("수령액" in s or "가입" in s or "공시가" in s or "12억" in s):
        clusters.add("housing_pension")
    if ("미국주식" in s or "해외주식" in s) and ("양도" in s or "손익통산" in s or "250" in s):
        clusters.add("us_stock_capital_gain_tax")
    if "청년주택드림" in s:
        clusters.add("youth_dream_subscription")
    if "본인부담상한제" in s or ("건강보험" in s and "환급" in s):
        clusters.add("nhis_refund_cap")
    if "건강보험" in s and "피부양자" in s:
        clusters.add("nhis_dependent")
    if "임의계속가입" in s and ("건강보험" in s or "건보료" in s or "퇴직" in s):
        clusters.add("nhis_voluntary_continuation")
    if "연말정산" in s and ("부양가족" in s or "인적공제" in s or ("부모님" in s and "소득" in s)):
        clusters.add("yearend_dependent")
    if "중도퇴사" in s or ("이직" in s and "원천징수" in s and "연말정산" in s):
        clusters.add("midyear_resign_yearend_tax")
    if "연말정산" in s and ("간소화" in s or ("환급금" in s and "부양가족" not in s and "인적공제" not in s and "퇴사" not in s)):
        clusters.add("yearend_simplify_refund")
    if "알뜰폰" in s and ("프로모션" in s or "번호이동" in s or "유지기간" in s or "유심" in s):
        clusters.add("mvno_promo_trap")
    if "고향사랑기부" in s:
        clusters.add("hometown_donation")
    if "계약갱신청구권" in s or ("전월세" in s and "5" in s and "인상" in s):
        clusters.add("lease_renewal_5pct")
    if "자동차세" in s and ("연납" in s or "위택스" in s):
        clusters.add("car_tax_prepay")
    if "인터넷" in s and ("약정" in s or "재약정" in s or "위약금" in s or "사은품" in s):
        clusters.add("internet_bundle_break_even")
    if "월세" in s and ("세액공제" in s or "소득공제" in s or "월세공제" in s or "현금영수증" in s):
        clusters.add("monthly_rent_tax_credit")
    if "국민연금" in s and ("조기수령" in s or "추납" in s or "감액" in s):
        clusters.add("nps_early_breakeven")
    if "청년도약계좌" in s:
        clusters.add("youth_leap_special_cancel")
    if ("월세" not in s) and (("신용카드" in s or "체크카드" in s or "황금비율" in s) and ("소득공제" in s or "연봉" in s or "25" in s)):
        clusters.add("card_deduction_ratio")
    if "의료비" in s and ("세액공제" in s or "실손" in s or "차감" in s):
        clusters.add("medical_tax_credit")
    if "운전자보험" in s and ("변호사선임" in s or "경찰조사" in s or "중복가입" in s):
        clusters.add("driver_police_stage")
    if "실업급여" in s or "구직급여" in s:
        clusters.add("unemployment_benefit")
    if "단순경비율" in s and "기준경비율" in s:
        clusters.add("freelancer_expense_rate_may")
    if ("에어컨" in s or "전기요금" in s) and ("누진" in s or "450kwh" in s or "여름" in s):
        clusters.add("ac_tier3_450kwh_summer")

    return clusters


def match_against_excluded(
    candidate: Dict[str, Any], excluded_entries: List[Dict[str, Any]]
) -> Tuple[bool, str, str]:
    """Check 4-layer semantic overlap between candidate keyword/titles and excluded history."""
    cand_kw = candidate.get("keyword") or ""
    cand_norm = normalize_key(cand_kw)
    cand_readable = candidate.get("readableKeyword") or cand_kw
    cand_title_norms = [normalize_key(t) for t in (candidate.get("titles") or []) if t]
    cand_text = f"{cand_readable} {cand_kw}"
    cand_tokens = set(extract_core_tokens(cand_text))
    cand_clusters = detect_topic_clusters(cand_text)

    for entry in excluded_entries:
        ex_kw = decode_html_entities(entry.get("keyword") or "")
        ex_title = decode_html_entities(entry.get("title") or "")
        ex_readable = decode_html_entities(entry.get("readableKeyword") or ex_title or ex_kw)
        ex_norm_kw = normalize_key(entry.get("normKey") or ex_kw)
        ex_norm_title = normalize_key(ex_title or ex_kw)

        # Layer 1: Exact or long substring key match
        if ex_norm_kw and cand_norm:
            if ex_norm_kw == cand_norm:
                return True, "exact_key", ex_readable or ex_kw
            if min(len(ex_norm_kw), len(cand_norm)) >= 7 and (
                ex_norm_kw in cand_norm or cand_norm in ex_norm_kw
            ):
                return True, "substring_key", ex_readable or ex_kw
        if ex_norm_title and cand_norm and len(cand_norm) >= 7 and cand_norm in ex_norm_title:
            return True, "title_contains_kw", ex_readable or ex_title

        # Layer 2: Candidate generated titles vs excluded post title
        if ex_norm_title:
            for c_tn in cand_title_norms:
                if not c_tn:
                    continue
                if c_tn == ex_norm_title or (
                    min(len(c_tn), len(ex_norm_title)) >= 14
                    and c_tn[:14] == ex_norm_title[:14]
                ):
                    return True, "title_match", ex_readable or ex_title

        # Layer 3: Canonical subtopic cluster match
        ex_clusters = set(entry.get("clusters") or [])
        if not ex_clusters:
            ex_clusters = detect_topic_clusters(f"{ex_title} {ex_kw} {ex_readable}")
        shared_clusters = cand_clusters & ex_clusters
        if shared_clusters:
            return True, f"cluster:{sorted(shared_clusters)[0]}", ex_readable or ex_title or ex_kw

        # Layer 4: Order-independent synonym-normalized core token overlap
        ex_tokens = set(entry.get("coreTokens") or [])
        if not ex_tokens:
            ex_tokens = set(extract_core_tokens(f"{ex_title} {ex_kw} {ex_readable}"))
        overlap = cand_tokens & ex_tokens
        min_len = min(len(cand_tokens), len(ex_tokens))
        if min_len >= 2 and (len(overlap) >= 3 or (len(overlap) >= 2 and len(overlap) / min_len >= 0.65)):
            return True, f"token_overlap:{','.join(sorted(overlap))}", ex_readable or ex_title or ex_kw

    return False, "", ""


def check_stale_issue(item: Dict[str, Any], now_kst: datetime.datetime) -> Tuple[bool, str]:
    """Drop past-year references or expired seasonal deadlines (>14 days elapsed)."""
    kw_text = f"{item.get('keyword', '')} {item.get('readableKeyword', '')} {item.get('hook', '')}"
    cur_yr = now_kst.year

    # Explicit older years (2020..2025) without current/next year context
    years_found = [int(y) for y in re.findall(r"(20[2-3]\d)", kw_text)]
    if years_found:
        max_yr = max(years_found)
        if max_yr < cur_yr and "기존" not in kw_text and "비교" not in kw_text:
            return True, f"지난 연도({max_yr}) 이슈"

    if not item.get("evergreen", True):
        active_months = item.get("activeMonths")
        exp = item.get("expiryMonthDay")
        if exp and len(exp) == 2:
            exp_m, exp_d = int(exp[0]), int(exp[1])
            exp_year = cur_yr - 1 if (now_kst.month <= 2 and exp_m == 12) else cur_yr
            try:
                deadline = datetime.date(exp_year, exp_m, exp_d)
                elapsed = (now_kst.date() - deadline).days
                if elapsed > 14 and (
                    not isinstance(active_months, list) or now_kst.month not in active_months
                ):
                    return True, f"시즌 마감일({exp_m}/{exp_d}) 경과 {elapsed}일"
            except ValueError:
                pass
        elif isinstance(active_months, list) and active_months:
            if now_kst.month not in active_months and ((now_kst.month % 12) + 1) not in active_months:
                return True, f"비활성 시즌(현재 {now_kst.month}월)"

    pub_date_str = str(item.get("trendPublishedAt") or "").strip()
    if pub_date_str:
        try:
            pub_dt = datetime.datetime.fromisoformat(pub_date_str.replace("Z", "+00:00"))
            age_days = (now_kst.date() - pub_dt.date()).days
            if age_days > 30:
                return True, f"오래된 단발 뉴스({age_days}일 경과)"
        except Exception:
            pass

    return False, ""


AMBIGUOUS_KW_PATTERNS = [
    r"영어로", r"뜻$", r"나무위키", r"디시", r"인스티즈", r"갤러리", r"짤",
    r"웹툰", r"드라마", r"영화추천", r"영화결말", r"출연진", r"스포일러", r"콘서트", r"티켓팅",
    r"아이돌", r"열애설", r"결혼설", r"이혼설", r"사망", r"날씨", r"운세", r"사주", r"타로",
    r"야구", r"축구", r"경기결과", r"주가전망", r"주가$", r"코인시세",
    r"고객센터\s*전화번호$", r"로그인$", r"홈페이지$",
]
AMBIGUOUS_RE = re.compile("|".join(AMBIGUOUS_KW_PATTERNS))
UNSAFE_ADSENSE_RE = re.compile(
    r"토렌트|크랙\s*다운로드|무료\s*다시보기|사설\s*토토|카지노\s*사이트|불법\s*도박|19금|성인용품|살인사건|자살"
)

FINANCE_POLICY_DOMAIN_RE = re.compile(
    r"(대출|주담대|금리|보험|실손|자동차세|세금|세액공제|소득공제|연말정산|부양가족|"
    r"종합소득세|양도소득세|양도세|미국주식|해외주식|부가가치세|경정청구|환급|연금|퇴직연금|퇴직금|irp|isa|청약|청년|"
    r"전세|월세|임대차|보증보험|알뜰폰|요금제|통신비|인터넷|약정|배움카드|장려금|"
    r"기부제|노란우산|파킹통장|예금자보호|신용점수|건강보험|피부양자|상한제|"
    r"임의계속가입|에너지캐시백|전기요금|누진세|배당|적금|예금|실업급여|건강검진|문화누리|"
    r"다자녀|출산|육아|지원금|원천징수|프리랜서|임금피크제)"
)

HIGH_INTENT_ACTION_RE = re.compile(
    r"(조건|자격|기준|비교|견적|차이|계산|한도|율|금리|방법|절차|신청|조회|"
    r"환급|감면|절세|공제|면제|할인|주의|실수|탈락|부결|거절|연장|전환|해지|인상|"
    r"대환|갈아타기|손익통산|손익분기|손익|손해|불이익|추징|감액|철회|원복|후회|예외|"
    r"위약금|대처|대응|폭탄|연납|추납|조기수령|마감|소멸|이월|유지기간|차감|가산세|"
    r"안\s*하면|안하면|안\s*내면|기한|초과|미만)"
)

# Concrete long-tail specificity filter (reject broad head queries where new blogs cannot rank Page 1)
LONGTAIL_SPECIFICITY_RE = re.compile(
    r"(\d+\s*(?:만\s*원|만|억|%|퍼센트|개월|년|일|세|분위|kwh|cc|원|시간|배)|"
    r"임금피크제|중도\s*퇴사|이직자|중도\s*해지|특별\s*중도\s*해지|부분\s*인출|"
    r"후회|철회|원복|탈락|부결|거절|초과|미만|가산세|추징|환수|중복\s*(?:차감|가입)|"
    r"집주인|동의\s*없이|실거주|자발적\s*퇴사|황금\s*비율|손익\s*분기|손익\s*통산|손익|"
    r"조기\s*수령|연기\s*수령|미공제|임의\s*계속\s*가입|경찰\s*조사|단순\s*경비율|기준\s*경비율|"
    r"연봉별|소득\s*구간|구간별|프로모션\s*종료|결합\s*할인|중도\s*매도|중도\s*매각|"
    r"3년\s*만기|연금저축\s*전환|6개월\s*내|원천징수\s*영수증|합산\s*안|불이익|"
    r"납입\s*인정\s*회차|손해\s*여부|기존\s*청약\s*전환|손해\s*계산|"
    r"안\s*하면|안하면|안\s*빼면|차감\s*기준|실손\s*(?:수령액|차감)|유지\s*기간|위약금|피하는|요금\s*폭탄|누진세|대처|대응)"
)


def check_broad_head_keyword(
    keyword: str, hook: str = "", readable: str = ""
) -> Tuple[bool, str]:
    """Reject overly broad head finance queries lacking concrete condition/number/situation cues."""
    target_text = decode_html_entities(f"{readable} {keyword}".strip())
    norm = normalize_key(target_text)
    if not norm:
        return True, "키워드 누락"
    if LONGTAIL_SPECIFICITY_RE.search(target_text) or LONGTAIL_SPECIFICITY_RE.search(norm):
        return False, ""
    return True, "대형 포괄 키워드 (구글 1페이지 공략 불리 · 구체적 조건/상황 롱테일 필요)"


def check_intent_and_safety(keyword: str, hook: str = "") -> Tuple[bool, str]:
    """Reject vague single nouns, off-topic entertainment trends, and AdSense-risky patterns."""
    kw_clean = decode_html_entities(keyword)
    text = decode_html_entities(f"{keyword} {hook}")
    norm = normalize_key(kw_clean)
    if len(norm) < 5:
        return True, "키워드 길이 과소(검색 의도 모호)"
    if UNSAFE_ADSENSE_RE.search(text):
        return True, "애드센스 정책 제한·위험 패턴"
    if AMBIGUOUS_RE.search(kw_clean):
        return True, "비정보성·단발잡음 키워드"
    if not FINANCE_POLICY_DOMAIN_RE.search(text):
        return True, "고단가 수익형 도메인(금융·보험·세무·생활절약) 무관"
    if not HIGH_INTENT_ACTION_RE.search(text):
        return True, "검색 의도(조건·비교·계산·환급·신청) 불명확"
    return False, ""


def get_seasonal_suggest_seeds(now_kst: datetime.datetime) -> List[str]:
    """Return concrete long-tail Suggest seeds aligned with the upcoming season."""
    m = now_kst.month
    seasonal_map: Dict[int, List[str]] = {
        11: [
            "연말정산 부모님",
            "신용카드 체크카드 비율",
            "미국주식 양도세",
            "고향사랑기부제 20만원",
            "건강보험 피부양자 탈락",
        ],
        12: [
            "연말정산 부모님 소득",
            "연말정산 월세 집주인",
            "중도퇴사자 연말정산",
            "미국주식 양도세 250만원",
            "고향사랑기부제 10만원 초과",
            "의료비 세액공제 실손",
            "ISA 연금저축 전환",
            "IRP 중도해지",
            "임의계속가입",
            "자동차세 연납 환급",
        ],
        1: [
            "연말정산 월세 현금영수증 집주인",
            "중도퇴사자 연말정산 합산",
            "자동차세 1월 연납 할인율",
            "신용카드 체크카드 황금비율",
            "임금피크제 퇴직연금 DC 전환",
        ],
        2: [
            "중도퇴사자 연말정산 5월",
            "월세 세액공제 경정청구",
            "계약갱신청구권 5% 전환율",
            "청년주택드림청약통장 전환 회차",
        ],
        3: [
            "퇴직 후 건강보험 임의계속가입 기한",
            "임금피크제 퇴직연금 DC형",
            "알뜰폰 프로모션 종료 후",
            "인터넷 약정 만기 위약금",
        ],
        4: [
            "프리랜서 종합소득세 단순경비율",
            "실손보험 4세대 전환 철회",
            "건강보험 피부양자 소득 2000만원",
            "전세보증보험 126% 거절",
        ],
        5: [
            "프리랜서 종합소득세 기준경비율",
            "중도퇴사자 5월 종합소득세",
            "노란우산공제 중도해지 세금",
            "건강보험 피부양자 탈락 기준",
        ],
        6: [
            "에어컨 누진세 450kWh",
            "자동차세 6월 연납",
            "국민연금 조기수령 감액",
            "운전자보험 경찰조사 단계",
        ],
        7: [
            "여름 에어컨 누진세 요금 계산",
            "청년도약계좌 특별중도해지",
            "4세대 실손보험 전환 철회",
            "전세보증보험 공시가 126%",
        ],
        8: [
            "에어컨 전기요금 누진세",
            "본인부담상한제 실손보험 차감",
            "주택연금 공시가 12억 초과",
            "알뜰폰 프로모션 유지기간",
        ],
        9: [
            "실업급여 자발적 퇴사 예외",
            "임금피크제 DC형 전환 시점",
            "계약갱신청구권 집주인 실거주",
            "청년도약계좌 중도해지 추징",
        ],
        10: [
            "신용카드 체크카드 소득공제 25%",
            "연말정산 부양가족 소득 100만원",
            "미국주식 양도세 250만원",
            "IRP 중도해지 미공제 환급",
        ],
    }
    evergreen_longtail = [
        "IRP 중도해지 세금 16.5%",
        "임금피크제 퇴직금 DC형",
        "4세대 실손 전환 후회 철회",
        "건강보험 피부양자 2000만원",
        "청년도약계좌 특별중도해지",
        "국민연금 조기수령 손익분기",
        "전세보증보험 126% 거절",
        "실업급여 자발적 퇴사 예외",
        "알뜰폰 프로모션 종료",
        "운전자보험 변호사선임 경찰조사",
    ]
    seen: Set[str] = set()
    seeds: List[str] = []
    next_m = (m % 12) + 1
    for candidate in seasonal_map.get(m, []) + seasonal_map.get(next_m, [])[:3] + evergreen_longtail:
        k = candidate.strip()
        if k and k not in seen:
            seen.add(k)
            seeds.append(k)
    return seeds[:18]


def _humanize_title_clean(title: str) -> str:
    t = decode_html_entities(title)
    t = re.sub(r"\s*(총정리|완벽\s*비교|완벽\s*정리|완벽\s*분석|완벽\s*가이드)\s*:", ",", t)
    t = re.sub(r"\s*(총정리|완벽\s*정리|완벽\s*비교|완벽\s*분석)", " 쉽게 정리", t)
    t = re.sub(r"\s*체크리스트", " 체크 포인트", t)
    return re.sub(r"\s{2,}", " ", t).strip()


# 28 Concrete Long-Tail Problem-Solving Topics (26 active in winter + 2 off-season seasonal checks)
LONGTAIL_28_TOPICS: List[Dict[str, Any]] = [
    # ---------- 📑 세무·절세 (10) ----------
    {
        "rank": 1,
        "keyword": "연말정산부모님인적공제소득100만원연금계산",
        "readableKeyword": "연말정산 부모님 인적공제(소득 100만 원·국민연금 계산)",
        "slug": "yearend-parent-income-100m-pension-calc",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.25",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "8,400",
        "badge": "만 60세·연소득금액 100만 원 경계선",
        "targetAudience": "부모님 부양 직장인·맞벌이 부부",
        "searchIntent": "예외·탈락방지",
        "longtailAngle": "국민연금 월 수령액·비과세/사적연금 합산으로 부당공제 가산세를 막는 계산 기준",
        "hook": "따로 사는 부모님 국민연금·퇴직연금·일용근로 알바 중 어디까지 '연간 소득금액 100만 원 이하'에 들어가는지 실제 금액별 탈락 경계선 계산",
        "heroPhotoKey": "ts_yearend_family_docs_1",
        "titles": [
            "부모님 국민연금 월 얼마부터 연말정산 부양가족 인적공제 탈락할까?",
            "연간 소득금액 100만 원 vs 총수입 혼동 주의! 따로 사는 부모님 공제 예외 기준",
            "부모님 주택연금·기초연금·사적연금 수령 시 부양가족 공제 가능 여부 계산",
            "형제·자매가 부모님 인적공제 중복 등록했다가 추징당하는 실수 피하는 법",
            "별거 부모님 손택스 간소화 자료제공 동의 3분 완료와 경로우대 100만 원 추가공제",
        ],
        "commaTags": "연말정산부모님인적공제, 부양가족소득100만원, 국민연금과세기준, 경로우대추가공제, 부모님부양가족탈락, 손택스자료제공동의",
        "metaDesc": "연말정산 부모님 인적공제(1인당 150만 원+경로우대 100만 원) 적용 시 국민연금 과세분·기초연금·총급여 500만 원 기준과 부당공제 가산세 예방법을 계산 예시로 정리했습니다.",
        "adTriggers": ["부양가족 소득금액 계산", "경로우대 추가공제", "연말정산 가산세 예방", "손택스 자료제공"],
        "activeMonths": [10, 11, 12, 1, 2, 5],
        "peakMonths": [11, 12, 1],
        "evergreen": True,
        "suggestSeeds": ["연말정산 부모님 소득", "부양가족 소득 100만원"],
    },
    {
        "rank": 2,
        "keyword": "연말정산월세세액공제집주인동의없이현금영수증신청",
        "readableKeyword": "월세 세액공제 집주인 동의 없이 현금영수증 신청",
        "slug": "yearend-rent-tax-credit-no-landlord-consent",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.05",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "9,200",
        "badge": "총급여 8천만 이하 · 집주인 동의 불필요",
        "targetAudience": "총급여 8천만 이하 무주택 월세 직장인",
        "searchIntent": "예외·신청절차",
        "longtailAngle": "특약 거부하는 집주인 눈치 안 보고 홈택스 현금영수증으로 공제·이사 후 경정청구하는 법",
        "hook": "총급여 8,000만 원 이하 무주택자가 임대인 동의 없이 홈택스 주택임차료 현금영수증으로 15~17% 세액공제받는 순서와 소득 8천 초과 시 대안 비교",
        "heroPhotoKey": "monthly_rent_tax_credit_kr",
        "titles": [
            "집주인 동의 없어도 되는 월세 세액공제, 홈택스 현금영수증 신청 후 불이익 없을까?",
            "총급여 5,500만·8,000만 원 구간별 월세 세액공제 실제 환급액 비교(17% vs 15%)",
            "월세 세액공제 vs 현금영수증 소득공제, 연봉 8천만 원 초과자는 어떻게 해야 유리할까?",
            "임대인이 '월세 공제 금지' 특약 넣었어도 효력 있을까? 이사 후 5년 내 경정청구",
            "고시원·주거용 오피스텔·부모님 집 월세는 공제될까? 전입신고일 예외 기준",
        ],
        "commaTags": "월세세액공제집주인동의, 주택임차료현금영수증, 총급여8천만원월세, 월세경정청구5년, 무주택월세공제, 오피스텔월세세액공제",
        "metaDesc": "임대인 동의 없이 신청하는 홈택스 월세 현금영수증 절차와 총급여 5,500만·8,000만 원 구간별 환급액(17%·15%), 이사 후 5년 내 경정청구 전략을 정리했습니다.",
        "adTriggers": ["월세 현금영수증 신고", "무주택 월세 환급", "월세 경정청구", "총급여 8천만 공제"],
        "activeMonths": "all",
        "peakMonths": [12, 1, 2, 5],
        "evergreen": True,
        "suggestSeeds": ["월세 세액공제 집주인 동의", "월세 현금영수증 신청"],
    },
    {
        "rank": 3,
        "keyword": "신용카드체크카드소득공제연봉별황금비율계산",
        "readableKeyword": "신용·체크카드 소득공제 연봉별 황금비율(25% 초과)",
        "slug": "credit-debit-card-deduction-salary-ratio",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.85",
        "cpcTier": "고단가 A+급",
        "ctrScore": 97,
        "searchVol": "7,600",
        "badge": "총급여 25% 문턱 · 15% vs 30% 배분",
        "targetAudience": "연말정산 앞둔 직장인·맞벌이 가구",
        "searchIntent": "계산·환급",
        "longtailAngle": "총급여 4천·6천·8천만 원별 카드 공제 손익분기 금액과 맞벌이 몰아주기 계산",
        "hook": "총급여의 25%까지는 혜택 큰 신용카드로, 초과분부터 공제율 30% 체크·현금영수증으로 전환하는 연봉 구간별 실제 절세 계산표",
        "heroPhotoKey": "yearend_card_deduction_kr",
        "titles": [
            "연봉 4천·6천·8천만 원별 신용카드·체크카드 25% 황금비율 실제 금액 계산표",
            "12월에 체크카드만 쓴다고 세금 더 돌려받을까? 공제 한도 300만 원 초과 시 주의할 점",
            "맞벌이 부부 카드 사용액, 연봉 높은 쪽 vs 낮은 쪽 누가 긁어야 환급액이 클까?",
            "의료비·자동차 구입비·통신비를 카드로 내면 소득공제 제외되는 항목 구분법",
            "대중교통·전통시장·도서공연·체육시설 추가 한도 300만 원까지 알뜰히 채우는 순서",
        ],
        "commaTags": "신용카드소득공제황금비율, 연봉25퍼센트계산, 체크카드30퍼센트, 맞벌이카드몰아주기, 카드공제한도초과, 연말정산카드전략",
        "metaDesc": "연봉 4,000만~8,000만 원대별 25% 사용 문턱 계산부터 신용카드(15%)·체크카드(30%) 공제 한도 초과 판단, 맞벌이 몰아주기 손익을 구체적 수치로 정리했습니다.",
        "adTriggers": ["체크카드 소득공제", "연말정산 카드 황금비율", "맞벌이 절세 전략", "카드 한도 계산"],
        "activeMonths": [10, 11, 12, 1, 2],
        "peakMonths": [11, 12, 1],
        "evergreen": True,
        "suggestSeeds": ["신용카드 체크카드 비율", "연봉 25% 카드공제"],
    },
    {
        "rank": 4,
        "keyword": "의료비세액공제실손보험수령액차감누락가산세기준",
        "readableKeyword": "의료비 세액공제 실손보험 수령액 차감 누락 가산세 기준",
        "slug": "medical-credit-silson-deduction-penalty-rule",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.95",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "6,800",
        "badge": "총급여 3% 초과 · 실손 차감 누락 시 추징",
        "targetAudience": "실손보험금 수령한 직장인·맞벌이 가족",
        "searchIntent": "예외·탈락방지",
        "longtailAngle": "실손보험금 받은 병원비를 공제에서 빼지 않았을 때 과소신고 가산세·해 지급 시 귀속연도 처리",
        "hook": "총급여 3% 초과분 15% 의료비 세액공제 시 실손보험 수령액을 안 빼면 붙는 가산세(10%+납부지연)와 작년에 내고 올해 받은 실손보험금 정정 기준",
        "heroPhotoKey": "yearend_card_deduction_kr",
        "titles": [
            "의료비 세액공제에서 실손보험 수령액 안 빼면 붙는 가산세와 홈택스 자동 조회법",
            "작년 병원비를 올해 실손보험으로 돌려받았을 때, 연말정산 수정신고는 언제 해야 할까?",
            "총급여 3% 미달로 공제 0원인 사람과 맞벌이 의료비 몰아주기 최적 기준",
            "소득 있는 부모님·배우자 병원비도 내가 결제했다면 공제되는 예외 규정 3가지",
            "시력교정 안경(50만 원)·산후조리원·난임시술·임플란트 영수증 누락 챙기기",
        ],
        "commaTags": "의료비세액공제실손차감, 실손보험수령액누락가산세, 총급여3퍼센트의료비, 맞벌이의료비몰아주기, 연말정산수정신고, 안경구입비공제",
        "metaDesc": "의료비 세액공제 시 실손보험금 차감 누락으로 인한 부당공제 가산세 방지법과 연도 불일치 수령 처리, 맞벌이 몰아주기 계산 기준을 정리했습니다.",
        "adTriggers": ["의료비 실손 차감", "연말정산 가산세", "맞벌이 의료비", "안경비 세액공제"],
        "activeMonths": [11, 12, 1, 2, 5],
        "peakMonths": [12, 1],
        "evergreen": True,
        "suggestSeeds": ["의료비 세액공제 실손보험", "실손보험 수령액 차감"],
    },
    {
        "rank": 5,
        "keyword": "미국주식양도소득세250만원손익통산연말매도마감일",
        "readableKeyword": "미국주식 양도세 250만 원 손익통산 연말 매도 마감일(T+1)",
        "slug": "us-stock-tax-250m-loss-harvest-deadline",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.20",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "9,500",
        "badge": "12/31 결제 마감 · 미국 T+1일 결제 적용",
        "targetAudience": "해외주식 수익 250만 원 초과 투자자",
        "searchIntent": "계산·절세전략",
        "longtailAngle": "한국 시간 기준 12월 마지막 매도 체결 시한과 손실 종목 매도-재매수 22% 절세액 계산",
        "hook": "미국주식 T+1일 결제 주기 적용 시 12월 31일 안에 체결되어야 하는 정확한 매도 마감일과 250만 원 기본공제·손실 상계 22% 절세 금액 계산",
        "heroPhotoKey": "ts_us_stock_capital_gain_tax",
        "titles": [
            "미국주식 양도세 250만 원 공제 맞추는 12월 마지막 매도일(한국시간·T+1 결제)",
            "수익 1,000만 원 + 손실 종목 -400만 원 손익통산하면 5월 세금 얼마 줄어들까?",
            "양도세 아끼려다 배보다 배꼽? 손절 후 재매수 시 환전·거래수수료 손익분기 계산",
            "증권사 두 곳에 계좌 나눠 쓸 때 양도소득세 250만 원 공제 한 번만 받는 주의사항",
            "연간 250만 원 미만 수익인데도 5월 홈택스 양도세 확정신고를 해야 유리한 경우",
        ],
        "commaTags": "미국주식양도세마감일, 해외주식250만원공제, 미국주식손익통산, 해외주식T1결제, 양도세22퍼센트절세, 해외주식5월신고",
        "metaDesc": "미국주식 T+1 결제일 기준 12월 연내 결제 마감 시한과 손익통산 매도·재매수 절세 금액(22%) 및 수수료 손익분기 계산을 구체적 금액 예시로 정리했습니다.",
        "adTriggers": ["해외주식 양도세 계산", "미국주식 손익통산", "증권사 수수료 비교", "해외주식 절세"],
        "activeMonths": "all",
        "peakMonths": [5, 11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "suggestSeeds": ["미국주식 양도세 250만원", "해외주식 연말 매도일"],
    },
    {
        "rank": 6,
        "keyword": "중도퇴사자이직자연말정산원천징수영수증합산안하면불이익",
        "readableKeyword": "중도퇴사자·이직자 연말정산 원천징수영수증 합산 안 하면 생기는 불이익",
        "slug": "midyear-resign-jobchange-yearend-tax-penalty",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.95",
        "cpcTier": "고단가 A+급",
        "ctrScore": 97,
        "searchVol": "7,900",
        "badge": "퇴사 후 미취업 vs 이직 합산 누락 주의",
        "targetAudience": "연도 중 이직·퇴사한 직장인",
        "searchIntent": "상황별 대처",
        "longtailAngle": "전 직장 원천징수영수증 제출 거부/누락 시 이중 기본공제 가산세와 5월 종합소득세 대처",
        "hook": "올해 퇴사 후 쉬고 있거나 다른 회사로 옮긴 직장인이 전 직장 근로소득원천징수영수증을 합산하지 않아 세금 추징·무신고 가산세를 맞는 유형과 해결법",
        "heroPhotoKey": "ts_yearend_income_calc_2",
        "titles": [
            "올해 이직했는데 전 직장 원천징수영수증 안 내면 어떻게 될까? 5월 가산세 주의",
            "중도퇴사 후 재취업 안 한 백수 상태라면 연말정산 환급금은 언제 어떻게 받을까?",
            "이직한 새 회사에 전 직장 연봉·퇴사 사유 알리기 싫을 때 5월 종소세 합산 신고 요령",
            "전 직장이 폐업하거나 연락 두절일 때 홈택스에서 원천징수영수증 직접 뽑는 순서",
            "퇴사 기간 중 낸 월세·보험료·카드값은 연말정산 공제에서 왜 빠질까? 근로기간 제한 기준",
        ],
        "commaTags": "중도퇴사자연말정산, 이직자원천징수영수증, 전직장합산신고, 5월종합소득세이직, 퇴사기간카드공제, 근로소득원천징수영수증조회",
        "metaDesc": "중도퇴사자·이직자가 전 직장 원천징수영수증 합산을 누락했을 때 발생하는 기본공제 중복 추징 문제와 5월 홈택스 합산·미취업자 환급 방법을 정리했습니다.",
        "adTriggers": ["이직자 연말정산", "중도퇴사자 세금환급", "원천징수영수증 발급", "5월 합산신고"],
        "activeMonths": "all",
        "peakMonths": [12, 1, 2, 5],
        "evergreen": True,
        "suggestSeeds": ["중도퇴사자 연말정산", "이직자 원천징수영수증"],
    },
    {
        "rank": 7,
        "keyword": "고향사랑기부제10만원초과기부시연봉별환급손익계산",
        "readableKeyword": "고향사랑기부제 10만 원 vs 20만 원 연봉별 실제 손익 계산",
        "slug": "hometown-donation-100k-200k-salary-calc",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.60",
        "cpcTier": "고단가 A급",
        "ctrScore": 96,
        "searchVol": "6,400",
        "badge": "12/31 마감 · 결정세액 0원 시 0원 환급 주의",
        "targetAudience": "연말 세액공제 찾는 직장인(결정세액 확인)",
        "searchIntent": "계산·환급",
        "longtailAngle": "10만 원(100%) vs 20만 원(44% 적용 구간) 실제 순수 이득 및 결정세액 부족자 주의 기준",
        "hook": "연말정산 마감 전 고향사랑기부제 10만 원(100% 공제+3만 답례품)과 10만 초과~20만 원(44% 공제) 구간별 실제 환급 손익 및 결정세액 0원자 불리 조건",
        "heroPhotoKey": "ts_yearend_parent_consent_3",
        "titles": [
            "고향사랑기부제 10만 원 vs 20만 원, 실제 내 통장 순이익 얼마 차이 날까?",
            "고향사랑기부금 냈는데 환급금 0원인 사람 특징! 결정세액 10만 원 미만 확인법",
            "주민등록상 거주지에는 기부 금지! 직장·고향 헷갈려 취소되는 실수 피하기",
            "12월 31일 몇 시까지 결제해야 올해분 인정될까? 포인트·답례품 유효기간 기준",
            "결정세액 이미 다 채운 신입사원·저연봉자가 고향사랑기부 대신 챙길 항목",
        ],
        "commaTags": "고향사랑기부제20만원, 고향사랑기부제44퍼센트, 결정세액부족주의, 10만원세액공제, 고향사랑e음마감, 연말정산결정세액",
        "metaDesc": "고향사랑기부제 10만 원 전액 공제와 20만 원(초과분 44% 특례) 구간의 실제 손익 계산 및 결정세액이 적어 오히려 손해 보는 경우를 수치로 정리했습니다.",
        "adTriggers": ["고향사랑기부제 세액공제", "결정세액 조회", "연말정산 추가 환급", "고향사랑e음 신청"],
        "activeMonths": [10, 11, 12, 1],
        "peakMonths": [11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "suggestSeeds": ["고향사랑기부제 20만원", "고향사랑기부제 손익"],
    },
    {
        "rank": 8,
        "keyword": "중개형ISA3년만기연금저축전환300만원추가세액공제조건",
        "readableKeyword": "중개형 ISA 3년 만기 연금저축 전환(300만 원 추가 세액공제)",
        "slug": "isa-3year-maturity-pension-transfer-300m",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.10",
        "cpcTier": "초고단가 S급",
        "ctrScore": 97,
        "searchVol": "7,100",
        "badge": "만기 60일 이내 · 기존 900만 한도 + 300만 추가",
        "targetAudience": "ISA 3년 만기 도래자·연금 추가 공제 희망자",
        "searchIntent": "계산·절세전략",
        "longtailAngle": "만기 해지일로부터 60일 시한과 전환액 10%(최대 300만) 추가 16.5% 환급 vs 손실 종목 처리",
        "hook": "중개형 ISA 의무가입 3년 만기 후 60일 이내 연금저축·IRP로 이체 시 전환금의 10%(최대 300만 원) 추가 세액공제로 49.5만 원 더 돌려받는 조건",
        "heroPhotoKey": "dividend_stock_calendar_kr",
        "titles": [
            "ISA 3년 만기 후 60일 내 연금저축 전환하면 최대 49.5만 원 더 환급받는 계산법",
            "ISA 만기 해지 vs 연장(풍차돌리기), 연금 900만 원 이미 채운 사람에게 유리한 선택",
            "ISA 전환 시 주의할 점: 원금 2,000만 원 vs 3,000만 원 중 얼마를 옮겨야 딱 맞을까?",
            "ISA 계좌 안에 손실 난 ETF·배당주가 섞여 있을 때 만기 정산 손익통산 체크포인트",
            "만기 해지 60일 넘기면 추가 공제 0원! 증권사 앱에서 비대면 전환 신청하는 순서",
        ],
        "commaTags": "ISA만기연금전환, ISA300만원추가세액공제, ISA3년만기60일, ISA연금저축이체, 49만5천원환급, 중개형ISA풍차돌리기",
        "metaDesc": "중개형 ISA 3년 만기 해지 후 60일 이내 연금계좌 전환 시 추가 세액공제(전환액 10%, 최대 300만 원) 계산과 만기 연장 vs 전환 유불리를 정리했습니다.",
        "adTriggers": ["ISA 만기 전환", "연금저축 300만 추가공제", "중개형 ISA 비과세", "연금계좌 이체"],
        "activeMonths": "all",
        "peakMonths": [11, 12, 1, 3],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "suggestSeeds": ["ISA 연금저축 전환 300만원", "ISA 3년 만기"],
    },
    {
        "rank": 9,
        "keyword": "노란우산공제폐업외중도해지기타소득세165%손해계산",
        "readableKeyword": "노란우산공제 폐업 외 중도해지 기타소득세 16.5% 손해 계산",
        "slug": "yellow-umbrella-early-cancel-165-tax-calc",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.15",
        "cpcTier": "초고단가 S급",
        "ctrScore": 95,
        "searchVol": "4,300",
        "badge": "일반해지 시 16.5% 원천징수 · 공제대출 대안",
        "targetAudience": "소상공인·자영업자·프리랜서 사업자",
        "searchIntent": "중도해지·손해방지",
        "longtailAngle": "소득공제율 15~24% 구간별 해지 손익 비교 및 폐업·사망 외 해지 시 세금 폭탄 피하기",
        "hook": "노란우산공제를 폐업·노령 사유가 아닌 일반 임의해지로 깰 때 기존 소득공제분 전체에 붙는 기타소득세 16.5%와 해지 대신 무이자·저리 공제대출 활용 기준",
        "heroPhotoKey": "yellow_umbrella_tax",
        "titles": [
            "노란우산공제 폐업 아닌데 중도해지하면 원금까지 세금 16.5% 떼이는 이유 계산",
            "과세표준 1,400만~8,800만 원 자영업자별 노란우산 소득공제 vs 해지세금 손익표",
            "급전 필요할 때 노란우산공제 깨지 말고 해약환급금 내 공제대출로 버티는 게 이득인 경우",
            "과거에 소득공제 안 받고 납입한 금액이 있다면 해지할 때 세금 면제받는 절차",
            "간이과세자·프리랜서(3.3%)가 노란우산공제 가입 전 꼭 확인할 실효세율 기준",
        ],
        "commaTags": "노란우산공제중도해지, 노란우산기타소득세16.5, 소기업소상공인해지세금, 노란우산공제대출, 사업자소득공제손익, 폐업외해지불이익",
        "metaDesc": "노란우산공제 임의해지 시 부과되는 기타소득세 16.5% 실제 손익 계산과 해지 대신 활용하는 계약대출·공제사유 인정 조건을 정리했습니다.",
        "adTriggers": ["노란우산공제 해지 세금", "개인사업자 소득공제", "노란우산 약관대출", "소상공인 절세"],
        "activeMonths": "all",
        "peakMonths": [12, 1, 5],
        "evergreen": True,
        "suggestSeeds": ["노란우산공제 중도해지", "노란우산 기타소득세"],
    },
    {
        "rank": 10,
        "keyword": "프리랜서종합소득세5월단순경비율기준경비율세금차이",
        "readableKeyword": "프리랜서 5월 종합소득세 단순경비율 vs 기준경비율 세금 차이",
        "slug": "freelancer-may-income-tax-expense-rate-diff",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.20",
        "cpcTier": "초고단가 S급",
        "ctrScore": 96,
        "searchVol": "8,100",
        "badge": "5월 종소세 시즌 · 직전년 수입 2,400~3,600만 기준",
        "targetAudience": "3.3% 프리랜서·유튜버·투잡 사업자",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "신규/직전년 수입 기준선 초과로 기준경비율 전환 시 세부담 급증 계산과 간편장부 전환점",
        "hook": "5월 종합소득세 신고 시 직전 연도 수입 2,400만 원(또는 당해 7,500만 원) 기준에 따라 단순경비율에서 기준경비율로 바뀔 때 세금 차이와 간편장부 선택 손익",
        "heroPhotoKey": "ts_yearend_tax_family_2026",
        "titles": [
            "프리랜서 수입 2,400만·3,600만 원 넘으면 단순경비율에서 기준경비율로 바뀌는 세금 차이",
            "모두채움 안내문대로만 신고했다가 오히려 손해 보는 경우 vs 간편장부 쓰면 환급받는 경우",
            "원천징수 3.3% 떼인 프리랜서가 5월에 환급 대신 추가 납부(토해내는) 기준선 계산",
            "직장인 투잡·배달 알바 소득 300만 원 이하 vs 초과 시 종합소득세 합산 기준",
            "5월 종합소득세 무신고 가산세 20% 막고 수수료 없이 홈택스에서 직접 신고하는 순서",
        ],
        "commaTags": "프리랜서단순경비율기준경비율, 5월종합소득세차이, 3.3프리랜서환급계산, 모두채움간편장부, 투잡종합소득세합산",
        "metaDesc": "5월 종합소득세 신고 시 단순경비율과 기준경비율 적용 수입 한도, 3.3% 원천징수 실제 환급·추납 금액 차이 및 간편장부 유리 구간을 정리했습니다.",
        "adTriggers": ["프리랜서 종합소득세", "단순경비율 기준경비율", "3.3% 세금 환급", "간편장부 신고"],
        "activeMonths": [4, 5],
        "peakMonths": [5],
        "expiryMonthDay": (5, 31),
        "evergreen": False,
        "suggestSeeds": ["프리랜서 단순경비율", "기준경비율 세금"],
    },
    # ---------- 🏦 대출·금융 (8) ----------
    {
        "rank": 11,
        "keyword": "IRP중도해지기타소득세165%미공제납입금환급",
        "readableKeyword": "IRP 중도해지 기타소득세 16.5%와 미공제 납입금 환급법",
        "slug": "irp-early-cancel-165-tax-nondeducted-refund",
        "category": "🏦 대출·금융",
        "cpcUsd": "$2.45",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "7,800",
        "badge": "세액공제 안 받은 금액 16.5% 비과세 환급",
        "targetAudience": "급전 필요·IRP 해지 고민 가입자",
        "searchIntent": "중도해지·손해방지",
        "longtailAngle": "해지 시 원금·수익 전액에 16.5% 부과되는 함정과 미공제 원금 세금 돌려받는 방법",
        "hook": "개인형 IRP 중도해지 시 세액공제 받은 납입액+운용수익에 붙는 16.5% 기타소득세 손실 계산과 공제 한도 초과·미공제분 과세제외확인서 제출 환급법",
        "heroPhotoKey": "nps_retro_pay_pension_kr",
        "titles": [
            "IRP 중도해지하면 원금까지 16.5% 세금 떼인다? 공제 안 받은 돈 지키는 방법",
            "연봉 5,500만 이하 16.5% 공제받았다 해지할 때와 초과자(13.2%) 손해액 실제 비교",
            "퇴직금 들어있는 IRP 계좌 깨지 않고 부득이한 사유(무주택 전세·요양) 인출 쓰는 법",
            "이미 해지했는데 미공제 납입금까지 16.5% 떼였다면 홈택스 과세제외확인서 신청",
            "IRP 일부 인출 불가 vs 연금저축펀드 미공제금 무세금 인출 구조 차이 비교",
        ],
        "commaTags": "IRP중도해지세금, IRP기타소득세16.5, 미공제납입금확인서, 퇴직금IRP일부인출, 연금계좌해지불이익, IRP무주택전세인출",
        "metaDesc": "IRP 계좌 중도해지 시 부과되는 16.5% 기타소득세의 실제 손실 계산과 세액공제 받지 않은 납입금 세금 면제(과세제외확인서) 절차, 부득이한 인출 조건을 정리했습니다.",
        "adTriggers": ["IRP 중도해지 세금", "과세제외확인서 발급", "연금저축 일부인출", "퇴직금 IRP 운용"],
        "activeMonths": "all",
        "peakMonths": [11, 12, 1, 2],
        "evergreen": True,
        "suggestSeeds": ["IRP 중도해지 세금", "IRP 미공제 납입금"],
    },
    {
        "rank": 12,
        "keyword": "임금피크제직전DC형전환시점퇴직금손해계산기준",
        "readableKeyword": "임금피크제 직전 DC형 전환 시점과 퇴직금 손해 계산 기준",
        "slug": "wage-peak-dc-conversion-timing-calc",
        "category": "🏦 대출·금융",
        "cpcUsd": "$2.35",
        "cpcTier": "초고단가 S급",
        "ctrScore": 97,
        "searchVol": "5,900",
        "badge": "피크 진입 전 12월 전환 필수 · 억 단위 차이",
        "targetAudience": "임금피크제 1~2년 앞둔 50대 직장인",
        "searchIntent": "상황별 대처",
        "longtailAngle": "DB형(퇴직 직전 3개월 평균임금×근속연수) 유지 시 급여 삭감에 따른 퇴직금 감소액 계산",
        "hook": "임금피크제로 연봉이 10~30% 깎이기 시작하면 DB형 퇴직금이 통째로 줄어드는 구조 계산과 급여 삭감 전 DC형으로 전환해야 하는 정확한 시점 기준",
        "heroPhotoKey": "housing_pension_home_kr",
        "titles": [
            "임금피크제 들어가는데 DB형 그대로 두면 퇴직금 수천만 원 줄어드는 계산 이유",
            "임금피크제 직전 DC형 전환, 언제 신청해야 마지막 최고 급여 3개월 평균이 반영될까?",
            "회사 규정에 임금피크 DC 전환 시 12개월이 아닌 1년 전 기준 적용되는 예외 체크법",
            "근속 20년·연봉 8천만 원 기준, 임금피크 20% 삭감 시 DB 유지 vs DC 전환 수령액 표",
            "DC형으로 옮긴 뒤 퇴직금 원금 까먹지 않는 만기매칭채권·TDF 안정 배분 기준",
        ],
        "commaTags": "임금피크제DC형전환, 임금피크제퇴직금손해, DB형DC형전환시점, 퇴직금3개월평균임금, 50대퇴직연금전략, 임금피크제퇴직연금",
        "metaDesc": "임금피크제 적용 직전 DB형에서 DC형으로 전환하지 않았을 때 발생하는 퇴직금 손실 계산표와 전환 최적 시점, 전환 후 퇴직금 안전 운용 기준을 정리했습니다.",
        "adTriggers": ["임금피크제 퇴직금 계산", "DC형 퇴직연금 전환", "50대 은퇴자산 관리", "IRP 퇴직소득세"],
        "activeMonths": "all",
        "peakMonths": [11, 12, 1, 3],
        "evergreen": True,
        "suggestSeeds": ["임금피크제 DC형 전환", "임금피크제 퇴직금"],
    },
    {
        "rank": 13,
        "keyword": "청년도약계좌특별중도해지사유vs일반해지비과세추징손익",
        "readableKeyword": "청년도약계좌 특별중도해지 사유 vs 일반해지(3년 유지 비과세)",
        "slug": "youth-leap-special-cancel-vs-general-loss",
        "category": "🏦 대출·금융",
        "cpcUsd": "$1.95",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "7,400",
        "badge": "3년 채우면 비과세·기여금 60% · 3년 미만 주의",
        "targetAudience": "결혼·이직·주택 매수 앞둔 청년도약 가입자",
        "searchIntent": "중도해지·손해방지",
        "longtailAngle": "가입 3년 전후 해지 시 정부기여금 환수·이자소득세 15.4% 추징액 비교와 특별중도해지 서류",
        "hook": "청년도약계좌를 3년 미만 일반 해지할 때 돌려줘야 하는 정부기여금·15.4% 세금과 결혼·출산·생애최초 주택구입 특별중도해지 인정 서류·적금담보대출 대안 비교",
        "heroPhotoKey": "parental_benefit_nursery_kr",
        "titles": [
            "청년도약계좌 3년 미만 vs 3년 이상 일반해지, 정부기여금·이자 얼마 차이 날까?",
            "결혼·출산·생애최초 내 집 마련으로 손해 없이 깨는 특별중도해지 사유와 서류",
            "이직이나 자발적 퇴사도 청년도약계좌 특별중도해지 대상이 될까? 인정 범위 확인",
            "급전 500만~1,000만 원 필요할 때 해지 대신 적금담보대출·일부인출이 유리한 이유",
            "가입 중간에 연봉 오르거나 가구 분리되면 월 정부기여금 액수는 어떻게 바뀔까?",
        ],
        "commaTags": "청년도약계좌특별중도해지, 청년도약계좌3년해지, 청년도약계좌추징, 적금담보대출비교, 생애최초중도해지, 비과세해지사유",
        "metaDesc": "청년도약계좌 3년 미만·이상 해지 시 정부기여금과 비과세 유지 기준, 결혼·생애최초 등 특별중도해지 인정 사유와 적금담보대출 손익을 비교했습니다.",
        "adTriggers": ["청년도약계좌 중도해지", "예금적금 담보대출", "청년 비과세 적금", "생애최초 주택자금"],
        "activeMonths": "all",
        "peakMonths": [1, 6, 7],
        "evergreen": True,
        "suggestSeeds": ["청년도약계좌 특별중도해지", "청년도약계좌 3년 해지"],
    },
    {
        "rank": 14,
        "keyword": "국민연금조기수령30%감액vs정상수령손익분기나이계산",
        "readableKeyword": "국민연금 조기수령(30% 감액) vs 정상수령 손익분기 나이 계산",
        "slug": "nps-early-pension-30pct-cut-breakeven-age",
        "category": "🏦 대출·금융",
        "cpcUsd": "$2.00",
        "cpcTier": "초고단가 S급",
        "ctrScore": 96,
        "searchVol": "6,900",
        "badge": "5년 당기면 30% 평생 감액 · 건보 피부양자 변수",
        "targetAudience": "만 58~63세 조기노령연금 고민 은퇴자",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "월 100만 원 기준 5년 조기(70만 원) vs 정상(100만 원) 누적액 역전 나이(약 76~77세)와 건보료 변수",
        "hook": "국민연금을 1년 일찍 받을 때마다 6%(최대 5년 30%) 영구 감액될 때 정상수령과 누적 총액이 같아지는 손익분기 나이 및 건강보험 피부양자 기준 계산",
        "heroPhotoKey": "nps_retro_pay_pension_kr",
        "titles": [
            "국민연금 5년 조기수령(30% 감액) vs 정상수령, 몇 살 넘게 살아야 본전 역전될까?",
            "건보료 피부양자 유지 때문에 일부러 국민연금 조기수령하는 사람이 유리한 실제 기준",
            "조기수령 신청 후 다시 일자리 구해 월 소득 생기면 연금 지급이 정지되는 금액선",
            "내 곁에 국민연금 앱에서 조기·정상·연기(연 7.2% 증액) 수령액 1분 비교하기",
            "국민연금 조기수령 후 취소(반납·가입 연장)가 가능한 예외 조건과 1회 제한 기준",
        ],
        "commaTags": "국민연금조기수령손익분기, 조기노령연금30감액, 국민연금정상수령나이, 국민연금피부양자탈락, 재직자연금정지, 국민연금연기수령",
        "metaDesc": "국민연금 최대 5년 조기수령 시(30% 감액) 누적 수령액이 정상수령에 추월당하는 손익분기 나이 계산표와 건보료 피부양자·취업 정지 기준을 정리했습니다.",
        "adTriggers": ["국민연금 조기수령 계산", "은퇴 노후연금 비교", "국민연금 피부양자", "연기수령 장단점"],
        "activeMonths": "all",
        "peakMonths": [3, 6, 9],
        "evergreen": True,
        "suggestSeeds": ["국민연금 조기수령 손익", "국민연금 30% 감액"],
    },
    {
        "rank": 15,
        "keyword": "전세보증보험HUG공시가126%초과거절시보증금반환대처",
        "readableKeyword": "전세보증보험(HUG) 공시가 126% 초과 거절 시 대처·특약",
        "slug": "hug-jeonse-126pct-rejection-protection-guide",
        "category": "🏦 대출·금융",
        "cpcUsd": "$2.55",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "7,300",
        "badge": "빌라·신축 126% 부결 속출 · 감정평가 예외",
        "targetAudience": "빌라·오피스텔·신축 전세 세입자",
        "searchIntent": "예외·부결대처",
        "longtailAngle": "공시가격 126% 계산에서 탈락할 때 HUG 이의신청·보증금 일부 월세 전환(반전세)·특약 보호법",
        "hook": "전세보증보험 HUG 가입 심사에서 공시가격×126% 초과로 가입 거절(부결) 나왔을 때 감정평가 인정 예외, 보증금 조정(반전세 전환), 계약금 반환 특약 실전 대처",
        "heroPhotoKey": "ts_jeonse_hug_guarantee",
        "titles": [
            "전세보증보험 공시가 126% 초과로 거절됐을 때, 계약 파기 없이 해결하는 현실 방법 3가지",
            "빌라 전세 HUG 부결 막으려면? 공시가 부족할 때 감정평가 신청 예외 조건과 비용",
            "기존 전세 재계약인데 집값 떨어져 126% 넘었을 때 보증금 감액·반전세 전환 계산",
            "전세보증보험 가입 안 될 때 계약금 전액 돌려받는 임대차계약서 필수 특약 문구",
            "HUG(126%) 거절됐다면 HF(한국주택금융공사)·SGI(서울보증) 조건으로 통과 가능할까?",
        ],
        "commaTags": "전세보증보험126초과거절, HUG가입부결대처, 공시가격126감정평가, 전세반전세전환계산, 전세보증보험특약문구, 전세갱신보증거절",
        "metaDesc": "전세보증보험 공시가격 126% 기준 초과로 HUG 가입 거절이 날 때의 보증금 감액 계산, 감정평가 이의신청, 계약금 반환 특약 및 HF·SGI 대안 비교를 정리했습니다.",
        "adTriggers": ["전세보증보험 126% 계산", "HUG 보증 거절 대처", "전세자금대출 연장", "전세사기 예방 특약"],
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9, 12],
        "evergreen": True,
        "suggestSeeds": ["전세보증보험 126% 거절", "전세보증보험 공시가 126"],
    },
    {
        "rank": 16,
        "keyword": "계약갱신청구권전월세5%인상전환율계산과집주인실거주거절대응",
        "readableKeyword": "계약갱신청구권 5% 인상·전환율 계산 & 집주인 실거주 거절 대응",
        "slug": "lease-renewal-5pct-conversion-landlord-livein",
        "category": "🏦 대출·금융",
        "cpcUsd": "$1.80",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "6,600",
        "badge": "만기 6~2개월 전 통보 · 실거주 위반 손해배상",
        "targetAudience": "전월세 만기 6개월 앞둔 임차인",
        "searchIntent": "계산·예외대처",
        "longtailAngle": "전세→반전세 5% 상한 계산식과 집주인 실거주 이유로 쫓겨난 뒤 허위 입주 확인 시 배상청구",
        "hook": "계약갱신청구권 행사 시 보증금을 월세로 바꿀 때 적용되는 5% 상한 + 법정 전월세전환율 계산법과 집주인 '실거주' 갱신 거절 시 세입자 확인·손해배상 청구 기준",
        "heroPhotoKey": "monthly_rent_tax_credit_kr",
        "titles": [
            "전세 만기 때 보증금 5% 인상 대신 월세로 올릴 때 법정 전월세전환율 실제 계산표",
            "집주인이 '직접 들어와 살겠다'며 갱신청구 거절했을 때, 나중에 허위 실거주 잡는 법",
            "만기 6개월~2개월 전 문자·카톡으로 계약갱신청구권 보낼 때 꼭 넣어야 할 문장",
            "갱신청구권 써서 2년 연장한 세입자가 중간에 이사 가고 싶을 때 3개월 해지 효력",
            "임대인이 세입자에게 보증금 5% 인상 외에 장기수선충당금·관리비를 떠넘길 때 대처",
        ],
        "commaTags": "계약갱신청구권실거주거절, 전월세전환율5퍼센트계산, 갱신청구중도해지3개월, 허위실거주손해배상, 전세만기통보기간",
        "metaDesc": "계약갱신청구권 보증금·월세 5% 상한 전환율 계산 예시와 임대인 실거주 거절 후 허위 입주 여부 확정일자 열람 및 손해배상 청구 절차를 정리했습니다.",
        "adTriggers": ["전월세 전환율 계산기", "계약갱신청구권 거절", "임대차 분쟁조정", "전세대출 연장"],
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9, 10],
        "evergreen": True,
        "suggestSeeds": ["계약갱신청구권 실거주", "전월세전환율 5% 계산"],
    },
    {
        "rank": 17,
        "keyword": "주택연금공시가12억초과가입예외와집값상승시상속손익계산",
        "readableKeyword": "주택연금 공시가 12억 초과 가입·집값 상승 시 상속 손익 계산",
        "slug": "housing-pension-over-12b-inheritance-calc",
        "category": "🏦 대출·금융",
        "cpcUsd": "$2.25",
        "cpcTier": "초고단가 S급",
        "ctrScore": 94,
        "searchVol": "4,500",
        "badge": "부부 1인 만 55세 · 사후 차액 자녀 상속",
        "targetAudience": "노후 월 생활비·집 상속 고민 55~75세 부모 세대",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "공시가 12억 초과 시 우대형 vs 일반형 제외 기준 및 집값 상승·하락 시 자녀 정산 손익",
        "hook": "주택연금 가입 시 공시가격 12억 원 기준(다주택 합산 12억·실거주 예외)과 가입 후 집값이 오르거나 떨어졌을 때 자녀에게 상속되는 정산 금액 계산",
        "heroPhotoKey": "housing_pension_home_kr",
        "titles": [
            "주택연금 가입하면 집 뺏기는 걸까? 집값 상승·하락 시 자녀 상속 정산금 실제 계산",
            "공시가 12억 초과 주택·다주택자(합산 12억 이내)가 주택연금 가입하는 예외 조건",
            "만 60세·65세·70세 나이별 집값 5억·9억 기준 주택연금 월 수령액 비교표",
            "주택연금 가입 후 재건축·이사·요양원 입소하면 지급이 중단될까? 실거주 예외 규정",
            "일반 주택연금 vs 2.5억 미만 기초연금 수급자 우대형(월 20% 더 받는 조건) 차이",
        ],
        "commaTags": "주택연금공시가12억, 주택연금상속손익, 다주택자주택연금, 주택연금수령액나이별, 주택연금실거주예외",
        "metaDesc": "주택연금 가입 후 집값 변동 시 자녀 상속 차액 정산 구조와 공시가 12억 초과·다주택 예외 요건, 나이·주택가격별 월 수령액 계산을 정리했습니다.",
        "adTriggers": ["주택연금 수령액 계산기", "은퇴 노후 월세연금", "상속 증여 절세", "역모기지 비교"],
        "activeMonths": "all",
        "peakMonths": [3, 6, 9],
        "evergreen": True,
        "suggestSeeds": ["주택연금 상속 손해", "주택연금 공시가 12억"],
    },
    {
        "rank": 18,
        "keyword": "청년주택드림청약통장기존청약전환시납입인정회차손해여부",
        "readableKeyword": "청년주택드림청약통장 기존 통장 전환 시 납입 인정회차 손해 여부",
        "slug": "youth-dream-subscription-transfer-history-check",
        "category": "🏦 대출·금융",
        "cpcUsd": "$1.90",
        "cpcTier": "고단가 A+급",
        "ctrScore": 95,
        "searchVol": "5,200",
        "badge": "기존 기간·금액·회차 그대로 승계 vs 순위 주의",
        "targetAudience": "기존 청약저축 보유 만 19~34세 무주택 청년",
        "searchIntent": "예외·후회방지",
        "longtailAngle": "기존 통장 해지 vs 전환 가입 시 청약가점·국민주택 납입횟수(25만 상향) 유불리 계산",
        "hook": "기존 주택청약종합저축을 청년주택드림청약통장으로 전환할 때 납입기간·회차 승계 범위와 해지 후 재가입하면 손해 보는 청약 가점·소득공제 추징 기준",
        "heroPhotoKey": "parental_benefit_nursery_kr",
        "titles": [
            "기존 청약통장을 청년주택드림으로 전환하면 납입 회차·가입기간 사라질까? 승계 기준",
            "절대 해지 후 재가입하면 안 되는 이유! 직전 연도 청약 소득공제 300만 원 추징 주의",
            "연봉 5,000만 원 이하·무주택 청년이 청년주택드림 4.5% 이자+비과세 받는 조건 계산",
            "청년주택드림청약통장 전환 후 1년 이상 유지해야 가능한 최저 2.2% 분양 대출 요건",
            "월 납입 인정한도 25만 원 상향 이후, 기존 10만 원 납입자 증액 타이밍 손익",
        ],
        "commaTags": "청년주택드림전환납입회차, 청약통장전환손해, 청약소득공제추징, 월25만원납입인정, 청년주택드림비과세조건",
        "metaDesc": "기존 청약통장을 청년주택드림청약통장으로 전환할 때 가입기간·납입횟수 승계 원칙과 해지 재가입 시 소득공제 추징 불이익, 월 25만 원 인정 기준을 정리했습니다.",
        "adTriggers": ["청년주택드림 전환 조건", "청약통장 월 25만원", "청약 소득공제 추징", "무주택 청약대출"],
        "activeMonths": "all",
        "peakMonths": [1, 2, 3, 9, 10],
        "evergreen": True,
        "suggestSeeds": ["청년주택드림 전환 회차", "청약통장 전환 손해"],
    },
    # ---------- 🛡️ 보험·환급 (5) ----------
    {
        "rank": 19,
        "keyword": "4세대실손전환후후회하는경우와6개월내철회조건",
        "readableKeyword": "4·5세대 실손 전환 후 후회하는 경우와 6개월 내 철회(원복) 조건",
        "slug": "silson-switch-regret-and-6month-cancel-rule",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.65",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "7,700",
        "badge": "무사고 시 전환 후 6개월 내 구실손 원복 가능",
        "targetAudience": "1~3세대 실손 전환 고민·전환 직후 가입자",
        "searchIntent": "예외·후회방지",
        "longtailAngle": "전환 후 비급여 할증 폭탄을 맞는 병원비 구간과 계약전환 청약철회(원상회복) 조건",
        "hook": "1·2세대 실손보험을 4·5세대로 갈아탄 뒤 후회하기 쉬운 비급여 300만 원 할증 구간 계산과 전환일로부터 6개월 이내 보험금 미청구 시 원래 세대로 되돌리는 계약전환 철회 조건",
        "heroPhotoKey": "ts_yearend_tax_family_2026",
        "titles": [
            "4세대·5세대 실손으로 갈아탄 뒤 후회하는 대표 3유형과 6개월 내 원래 세대 원복 조건",
            "3년간 50% 할인받아도 오히려 손해? 연간 비급여 도수치료·MRI별 보험료 할증 계산표",
            "실손 계약전환 철회(원복) 신청할 때 중간에 보험금 1만 원이라도 청구했으면 막히는 이유",
            "타 보험사로 갈아탄 신규 가입 vs 같은 회사 내 계약전환, 철회 가능 기간 차이",
            "40·50대 기왕력·만성질환 있을 때 실손 전환 전 꼭 확인할 자기부담금 체감 비교",
        ],
        "commaTags": "4세대실손전환후회, 실손전환6개월철회, 구실손원복조건, 실손비급여할증300만원, 실손계약전환철회, 1세대실손유지불리",
        "metaDesc": "1~3세대 실손보험을 4·5세대로 전환한 뒤 후회하기 쉬운 비급여 할증 구간 계산과 6개월 내 계약전환 철회(원복) 인정 요건을 구체적 사례로 정리했습니다.",
        "adTriggers": ["실손보험 계약전환 철회", "비급여 3배 할증 계산", "구실손 원상복구", "실손24 청구"],
        "activeMonths": "all",
        "peakMonths": [1, 5, 6, 11, 12],
        "evergreen": True,
        "suggestSeeds": ["실손 전환 철회 6개월", "4세대 실손 후회"],
    },
    {
        "rank": 20,
        "keyword": "건강보험피부양자탈락기준소득2000만원재산54억예외계산",
        "readableKeyword": "건보 피부양자 탈락 기준(소득 2,000만·재산 5.4억 예외 계산)",
        "slug": "nhis-dependent-drop-income-20m-asset-540m",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.10",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "9,800",
        "badge": "사업자등록 1원·금융소득 1,000만 초과 주의",
        "targetAudience": "직장인 부모·은퇴자·배우자 피부양자",
        "searchIntent": "예외·탈락방지",
        "longtailAngle": "이자배당 1,001만 원일 때 전액 합산되는 절벽 기준과 사업자등록 시 1원 소득 박탈 예외",
        "hook": "건강보험 피부양자 유지 조건 중 가장 많이 걸리는 연 소득 2,000만 원, 금융소득(이자·배당) 1,000만 원 초과 시 전액 합산 함정, 재산세 과표 5.4~9억 소득 1,000만 기준 계산",
        "heroPhotoKey": "res_naeil_card_app",
        "titles": [
            "이자·배당 1,000만 원 vs 1,001만 원, 1만 원 차이로 피부양자 바로 탈락하는 건보료 함정",
            "재산세 과세표준 5.4억~9억 원 집 가진 부모님이 피부양자 유지하려면 연 소득 얼마 이하?",
            "사업자등록증만 내고 매출 0원 vs 1원 차이, 프리랜서·임대사업자 피부양자 박탈 조건",
            "국민연금·사적연금·퇴직금·해외주식 양도소득 중 건보료 소득 합산되는 항목 콕 집기",
            "갑자기 피부양자 자격 상실 통지서 날아왔을 때 해촉증명서·폐업신고로 조정받는 법",
        ],
        "commaTags": "건강보험피부양자탈락, 피부양자소득2000만원, 이자배당1000만원합산, 재산과표5.4억기준, 건보료해촉증명서, 지역가입자보험료계산",
        "metaDesc": "건강보험 피부양자 자격 박탈의 핵심인 연 소득 2,000만·금융소득 1,000만 원 초과 전액합산 규정, 재산과표 5.4억~9억 조건, 해촉증명서 조정 방법을 정리했습니다.",
        "adTriggers": ["피부양자 자격 탈락", "금융소득 건보료 계산", "해촉증명서 제출", "지역가입자 전환"],
        "activeMonths": "all",
        "peakMonths": [5, 11, 12],
        "evergreen": True,
        "suggestSeeds": ["피부양자 소득 2000만원", "피부양자 재산 5.4억"],
    },
    {
        "rank": 21,
        "keyword": "퇴직후건강보험임의계속가입신청기한과지역가입자보험료비교",
        "readableKeyword": "퇴직 후 건강보험 임의계속가입 신청 기한과 지역가입자 비교",
        "slug": "post-retirement-nhis-voluntary-deadline-compare",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.05",
        "cpcTier": "초고단가 S급",
        "ctrScore": 97,
        "searchVol": "7,400",
        "badge": "최초 지역건보료 납부기한 +2개월 내 신청 · 36개월 유지",
        "targetAudience": "퇴사 예정·최근 퇴직한 유주택·자동차 보유자",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "고지일이 아닌 '최초 고지 납부기한+2개월' 신청 마감과 집·차 재산 점수별 절감액 비교",
        "hook": "퇴직 후 지역가입자 건보료가 집·자동차 때문에 폭등할 때 최대 36개월간 직전 직장 건보료 수준만 내는 임의계속가입 제도 신청 마감 기한과 유리/불리 계산표",
        "heroPhotoKey": "res_naeil_card_form",
        "titles": [
            "퇴직 후 건강보험 임의계속가입, 신청 기한은 고지일이 아닙니다(최초 납부기한+2개월)",
            "무주택·월세 퇴직자는 오히려 임의계속가입하면 손해? 재산별 지역건보료 실제 비교표",
            "퇴직 전 18개월 동안 한 회사 아니어도 합산 1년(365일) 이상이면 신청 가능한 예외 조건",
            "가족을 건강보험 피부양자로 올릴 수 없는 상황에서 임의계속가입 36개월 활용법",
            "임의계속가입 중에 다시 취업하거나 소득이 줄었을 때 중도 해지·지역 전환 요령",
        ],
        "commaTags": "건강보험임의계속가입, 퇴직후임의계속가입기한, 임의계속가입지역가입자비교, 퇴사건보료폭탄방지, 36개월임의계속가입",
        "metaDesc": "퇴직 후 건강보험 임의계속가입의 정확한 신청 마감 기한(최초 지역고지서 납부기한+2개월), 재산 유무별 지역건보료 유불리 계산표, 중도 해지 방법을 정리했습니다.",
        "adTriggers": ["임의계속가입 신청 기한", "퇴직 후 건강보험료", "지역가입자 계산기", "피부양자 조건"],
        "activeMonths": "all",
        "peakMonths": [12, 1, 2, 3],
        "evergreen": True,
        "suggestSeeds": ["임의계속가입 신청기한", "퇴직 후 임의계속가입"],
    },
    {
        "rank": 22,
        "keyword": "건강보험본인부담상한제소득분위별환급액과실손보험중복차감주의",
        "readableKeyword": "본인부담상한제 소득분위별 환급액과 실손보험 중복 차감 주의",
        "slug": "nhis-copay-cap-income-bracket-silson-overlap",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.00",
        "cpcTier": "초고단가 S급",
        "ctrScore": 96,
        "searchVol": "5,800",
        "badge": "소득 1분위 87만~10분위 808만 · 실손 부지급 주의",
        "targetAudience": "입원·고액 수술로 병원비 많이 쓴 가정",
        "searchIntent": "예외·중복주의",
        "longtailAngle": "소득 1~10분위별 연간 본인부담 상한액과 3세대·4·5세대 실손보험사의 환급금 차감 분쟁 기준",
        "hook": "국민건강보험 본인부담상한제 소득 1~10분위별 상한금액 초과 시 환급 구조와 실손보험 가입자가 공단 환급금을 보험사에 먼저 공제·환수당하는 약관 차이 계산",
        "heroPhotoKey": "costco_membership_card_kr",
        "titles": [
            "본인부담상한제 환급금, 내 소득분위별 상한선(87만~808만 원)과 실제 받는 금액 계산",
            "건강보험에서 병원비 돌려받았는데 실손보험사가 그만큼 깎고 지급하는 이유(약관 차이)",
            "요양병원 120일 초과 입원 시 상한액이 따로 오르는 예외 기준과 사전급여 vs 사후환급",
            "비급여(도수·로봇수술·특실 차액)는 본인부담상한제에서 전액 제외되는 계산 함정",
            "The건강보험 앱·보조금24에서 3년 소멸시효 지나기 전에 미신청 환급금 계좌 등록하기",
        ],
        "commaTags": "본인부담상한제소득분위, 본인부담상한제실손보험, 건보료환급금계산, 비급여상한제제외, 3세대실손상한제차감",
        "metaDesc": "건강보험 본인부담상한제의 소득 1~10분위별 상한 금액과 실손보험 약관(1세대 vs 2~5세대)에 따른 환급금 차감 여부, 3년 소멸시효 신청법을 정리했습니다.",
        "adTriggers": ["본인부담상한제 환급", "실손보험 부지급 분쟁", "고액 병원비 지원", "The건강보험 조회"],
        "activeMonths": "all",
        "peakMonths": [8, 9],
        "evergreen": True,
        "suggestSeeds": ["본인부담상한제 실손보험", "본인부담상한제 소득분위"],
    },
    {
        "rank": 23,
        "keyword": "운전자보험변호사선임비용경찰조사단계특약중복가입불리조건",
        "readableKeyword": "운전자보험 변호사선임비용 경찰조사 단계 특약·중복가입 불리 조건",
        "slug": "driver-insurance-police-stage-overlap-trap",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.30",
        "cpcTier": "초고단가 S급",
        "ctrScore": 95,
        "searchVol": "4,900",
        "badge": "경찰조사 포함 여부 · 실손비례보상 중복 주의",
        "targetAudience": "자동차보험 외 운전자보험 고민·보유 운전자",
        "searchIntent": "예외·중복주의",
        "longtailAngle": "구속/약식기소만 보장하는 구증권 vs 경찰조사 불송치 단계 보장 신증권 및 2개 가입 시 비례보상 손해",
        "hook": "운전자보험 변호사선임비용 특약에서 '경찰조사(불송치·불기소)' 단계 포함 여부가 중요한 이유와 자동차보험 법률특약+운전자보험 2개 들었을 때 중복 지급 안 되는 비례보상 계산",
        "heroPhotoKey": "onnuri_market_pay",
        "titles": [
            "운전자보험 변호사선임비용 특약, '경찰조사 단계' 빠져 있으면 정작 합의할 때 0원 나오는 이유",
            "자동차보험 법률비용 특약 있는데 운전자보험 또 들면? 2배 못 받는 실손비례보상 계산",
            "운전자보험 자기부담금 50% vs 0% 및 선지급 50%·사후정산 약관 차이 확인법",
            "월 1만 원대 순수보장형 vs 3만 원대 적립보험료 끼워팔기 뺄 때 아끼는 연간 보험료",
            "스쿨존·12대 중과실 사고 시 형사합의금(교통사고처리지원금) 공탁금 활용 주의사항",
        ],
        "commaTags": "운전자보험경찰조사단계, 변호사선임비용비례보상, 운전자보험중복가입, 자차법률특약차이, 형사합의금선지급",
        "metaDesc": "운전자보험 변호사선임비용 특약의 경찰조사 단계 포함 기준, 중복 가입 시 비례보상으로 보험료만 낭비되는 손해 구조, 선지급 약관 비교를 정리했습니다.",
        "adTriggers": ["운전자보험 변호사비용", "경찰조사 특약 비교", "운전자보험 리모델링", "형사합의금 한도"],
        "activeMonths": "all",
        "peakMonths": [3, 4, 9, 10],
        "evergreen": True,
        "suggestSeeds": ["운전자보험 경찰조사", "변호사선임비용 중복"],
    },
    # ---------- 📱 통신·생활비 (5) ----------
    {
        "rank": 24,
        "keyword": "실업급여자발적퇴사예외인정사유와주40시간기준일액모의계산",
        "readableKeyword": "실업급여 자발적 퇴사 예외 인정 사유 & 주 40시간 기준 일액 계산",
        "slug": "unemployment-voluntary-quit-exception-calc",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.80",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "9,100",
        "badge": "왕복 3시간 출퇴근·임금체불·180일 주휴일 함정",
        "targetAudience": "이직·퇴사 고민 중이거나 최근 퇴직한 직장인",
        "searchIntent": "계산·예외인정",
        "longtailAngle": "자발적 퇴사 예외 5대 조건(증빙 서류 포함)과 월급 250~500만 원 주 40시간 1일 수급액 상하한 계산",
        "hook": "개인 사정으로 먼저 그만둔 자발적 퇴사자도 출퇴근 왕복 3시간 이상·임금체불 2개월 이상 등 예외 사유로 실업급여 인정받는 증빙 서류와 1일 구직급여 상·하한액 계산",
        "heroPhotoKey": "res_naeil_card_app",
        "titles": [
            "스스로 사표 냈어도 실업급여 받는 자발적 퇴사 예외 사유 5가지와 필수 증빙 서류",
            "6개월 다녔는데 탈락? 피보험단위기간 180일(주휴일 포함 7~8개월) 실제 일수 계산법",
            "월급 250만·350만·500만 원 직장인의 실업급여 1일 수급액과 총 지급 일수 계산표",
            "질병·간병 퇴사 시 '소속 회사 병가·휴직 불가 확인서'가 빠지면 수급 거절되는 이유",
            "실업급여 받는 도중 알바·일용직·강사 수입 1원이라도 생겼을 때 부정수급 막는 신고 기준",
        ],
        "commaTags": "실업급여자발적퇴사예외, 피보험단위기간180일계산, 출퇴근왕복3시간실업급여, 질병퇴사확인서, 실업급여1일상한액",
        "metaDesc": "자발적 퇴사 실업급여 예외 인정 조건(출퇴근 3시간, 임금체불, 질병·휴직불가)과 필수 증빙, 주 40시간 기준 1일 구직급여 모의계산 및 부정수급 예방법을 정리했습니다.",
        "adTriggers": ["실업급여 자발적퇴사", "구직급여 일액 계산", "내일배움카드 직업훈련", "고용24 수급자격"],
        "activeMonths": "all",
        "peakMonths": [2, 3, 7],
        "evergreen": True,
        "suggestSeeds": ["실업급여 자발적 퇴사", "실업급여 180일 계산"],
    },
    {
        "rank": 25,
        "keyword": "알뜰폰번호이동프로모션종료후요금폭탄피하는유지기간계산",
        "readableKeyword": "알뜰폰 번호이동 프로모션 종료 후 요금 폭탄 피하는 유지기간 계산",
        "slug": "mvno-promo-end-bill-shock-retention-calc",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.65",
        "cpcTier": "고단가 A급",
        "ctrScore": 95,
        "searchVol": "6,200",
        "badge": "7개월 0원→4만원 전환 함정 · 90일 재이동 제한",
        "targetAudience": "알뜰폰 갈아타기·프로모션 만료 앞둔 가입자",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "7개월 특가 vs 평생할인 총 24개월 납부액 비교 및 중립기관 번이 제한(90일) 계산",
        "hook": "알뜰폰 월 0~5천 원 프로모션 기간(6~7개월) 종료 후 정상가 3~4만 원대로 자동 전환되는 요금 폭탄을 막는 총 납부액 계산표와 번호이동 90일 제한 예외 해제 신청법",
        "heroPhotoKey": "ts_mvno_usim_smartphone",
        "titles": [
            "알뜰폰 '7개월 월 1천 원' vs '평생 월 1.5만 원', 2년 총요금 계산하면 어느 쪽이 더 쌀까?",
            "프로모션 끝난 날 번호이동 하려다 '90일 개통 제한' 걸렸을 때 중립기관 예외 해제 3분법",
            "기존 3사 약정 남았는데 위약금 내고 알뜰폰 넘어가도 이득인 손익분기 계산 기준",
            "가족 결합 할인·인터넷 묶음 빠져 오히려 손해 보는 4인 가족 알뜰폰 이동 주의 유형",
            "유심비·개통비 아끼며 편의점 NFC 유심·eSIM으로 셀프개통 5분 만에 끝내는 순서",
        ],
        "commaTags": "알뜰폰프로모션종료, 알뜰폰90일번호이동제한, 중립기관신청방법, 평생할인vs프로모션계산, 알뜰폰위약금손익, 가족결합알뜰폰손해",
        "metaDesc": "알뜰폰 프로모션 기간 종료 후 정상가 전환 손해 방지 계산과 번호이동 90일 제한(중립기관) 해제 방법, 기존 가족결합 할인과의 실제 손익 비교를 정리했습니다.",
        "adTriggers": ["알뜰폰 프로모션 요금제", "번호이동 중립기관", "자급제 eSIM 비교", "통신비 고정지출 절약"],
        "activeMonths": "all",
        "peakMonths": [3, 9],
        "evergreen": True,
        "suggestSeeds": ["알뜰폰 프로모션 종료", "알뜰폰 번호이동 90일"],
    },
    {
        "rank": 26,
        "keyword": "인터넷3년약정만기재약정vs통신사이동위약금현금사은품손익",
        "readableKeyword": "인터넷 3년 약정 만기 재약정 vs 통신사 이동(위약금·사은품 손익)",
        "slug": "internet-3year-renewal-vs-switch-cashback-calc",
        "category": "📱 통신·생활비",
        "cpcUsd": "$2.55",
        "cpcTier": "초고단가 S급",
        "ctrScore": 97,
        "searchVol": "7,100",
        "badge": "만기 방치 0원 손해 · 휴대폰 결합 위약금 주의",
        "targetAudience": "인터넷·IPTV 약정 3년 만료 예정 가구",
        "searchIntent": "비교·손익분기",
        "longtailAngle": "재약정 해지방어 요금할인 vs 타사 이동 현금 40~47만 원 실제 36개월 체감 월요금 계산",
        "hook": "초고속 인터넷 3년 약정이 끝났을 때 기존 통신사 재약정(해지방어)과 타사 이동(경품고시제 사은품)의 3년 총액 손익 비교 및 휴대폰 가족결합 깨졌을 때 불리 조건",
        "heroPhotoKey": "mvno_esim_saving_kr",
        "titles": [
            "인터넷 3년 약정 만기 때 재약정(해지방어) vs 통신사 이동, 36개월 실제 총요금 계산표",
            "현금 사은품 45만 원 받으려다 오히려 손해! 휴대폰 결합 할인 깨지는 가구 체크 기준",
            "약정 2년 남았는데 중도 해지 위약금(할인반환금) 얼마 이상이면 만기까지 버텨야 이득?",
            "기존 통신사 고객센터 해지 부서(해지방어팀)에서 상품권·요금할인 최대로 끌어내는 타이밍",
            "경품고시제 상한 초과 사은품·1년 뒤 지원금 지급 약속하는 불법 스미싱 업체 거르기",
        ],
        "commaTags": "인터넷3년약정만기, 인터넷재약정해지방어, 인터넷이동사은품손익, 가족결합위약금계산, 경품고시제상한, 인터넷할인반환금",
        "metaDesc": "인터넷·TV 3년 약정 만료 후 기존 재약정과 통신사 이동의 36개월 실제 월 체감 비용 비교, 휴대폰 결합 할인 손실 계산, 해지방어 최적 타이밍을 정리했습니다.",
        "adTriggers": ["인터넷 가입 사은품 비교", "인터넷 약정 재약정", "결합할인 비교", "위약금 대납 주의"],
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9],
        "evergreen": True,
        "suggestSeeds": ["인터넷 3년 약정 재약정", "인터넷 해지방어 사은품"],
    },
    {
        "rank": 27,
        "keyword": "자동차세1월연납할인율vs파킹통장금리실제손익과중도매도환급",
        "readableKeyword": "자동차세 1월 연납 공제율 vs 파킹통장 금리 손익·중도매도 환급",
        "slug": "car-tax-january-prepay-vs-parking-rate-refund",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.65",
        "cpcTier": "고단가 A급",
        "ctrScore": 96,
        "searchVol": "8,300",
        "badge": "1월 연납 실효 4.58% 공제 · 카드사 할부·환급",
        "targetAudience": "자차 보유 직장인·연도 중 차량 매도 계획자",
        "searchIntent": "계산·환급",
        "longtailAngle": "세액공제율 5%(2~12월분 4.58%) vs 파킹통장 세후 금리 손익 비교와 차 매도 시 자동 환급",
        "hook": "자동차세 1월 연납 시 2~12월분에 5% 공제(연간 기준 약 4.58%)를 받을 때 세후 파킹통장 이자와 실제 금액 차이 계산 및 차를 중간에 팔아도 일할 환급받는 방법",
        "heroPhotoKey": "onnuri_market_pay",
        "titles": [
            "자동차세 1월 연납 할인 4.58%, 세후 파킹통장에 넣어두는 것보다 얼마나 이득일까?",
            "1,600cc·2,000cc·2,500cc·전기차 배기량별 1월 연납 실제 절감 금액 비교표",
            "연납으로 1년 치 다 냈는데 6월에 차 팔거나 폐차하면 남은 세금 어떻게 돌려받을까?",
            "1월 연납 놓쳤다면 3월·6월·9월 신청 시 줄어드는 공제율과 카드사 무이자·캐시백 비교",
            "작년에 연납했는데 올해 고지서 안 날아왔거나 차량 변경 시 자동 승계 안 되는 예외",
        ],
        "commaTags": "자동차세1월연납할인율, 자동차세연납파킹통장, 자동차세중도매도환급, 위택스자동차세연납, 배기량별자동차세, 전기차자동차세",
        "metaDesc": "자동차세 1월 연납 실효 공제율(약 4.58%)과 파킹통장 세후 금리 간 실제 수익 비교, 배기량별 절감액, 차량 중도 매도·폐차 시 일할 환급 신청법을 정리했습니다.",
        "adTriggers": ["자동차세 연납 계산", "위택스 자동차세 카드", "파킹통장 세후 금리", "차량 유지비 절감"],
        "activeMonths": [12, 1, 3, 6, 9],
        "peakMonths": [12, 1],
        "evergreen": True,
        "suggestSeeds": ["자동차세 1월 연납 할인율", "자동차세 연납 중도매도 환급"],
    },
    {
        "rank": 28,
        "keyword": "여름철에어컨전기요금누진세450kWh구간돌파시요금폭탄계산",
        "readableKeyword": "여름철 에어컨 전기요금 누진세 450kWh 돌파 시 요금 계산",
        "slug": "summer-ac-450kwh-tier3-electricity-calc",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.45",
        "cpcTier": "고단가 A급",
        "ctrScore": 94,
        "searchVol": "6,900",
        "badge": "7~8월 하계 300/450kWh 완화 · 3단계 307원 급등",
        "targetAudience": "여름철 에어컨 전기요금 걱정 3~4인 가구",
        "searchIntent": "계산·절약전략",
        "longtailAngle": "하계 누진 완화(1구간 ~300kWh, 2구간 ~450kWh) 초과 시 요금 급등 계산 및 에너지캐시백 절감",
        "hook": "7~8월 하계 누진제 완화 구간(300kWh·450kWh)을 넘어 3단계(kWh당 약 307원대)에 진입할 때 전기세 급등 폭 계산과 한전 에너지캐시백·대가족 할인 병행 방법",
        "heroPhotoKey": "costco_membership_card_kr",
        "titles": [
            "여름철 전기요금 450kWh 넘기면 요금 폭탄? 하계 누진 1·2·3단계 실제 요금표",
            "인버터 에어컨 26도 연속 가동 vs 정속형 껐다 켜기, 하루 8시간 전기세 차이 계산",
            "월 사용량 440kWh vs 550kWh 가구별 예상 청구 금액과 누진 구간 조절 요령",
            "제습 모드 vs 냉방 모드, 오히려 전기요금이 더 많이 나오는 습한 날 예외 상황",
            "한전 에너지캐시백+출산·다자녀 복지할인 중복 신청으로 여름 전기세 줄이는 순서",
        ],
        "commaTags": "여름철누진세450kwh, 에어컨전기요금3단계계산, 하계누진제완화, 인버터에어컨전기세, 한전에너지캐시백",
        "metaDesc": "7~8월 하계 전기요금 누진 1·2·3단계(300kWh·450kWh) 구간별 실제 요금표와 인버터·정속형 운전 비용 비교, 한전 할인 중복 적용 방법을 정리했습니다.",
        "adTriggers": ["전기요금 누진세 계산", "한전 에너지캐시백", "에어컨 절전 기준", "여름 생활비 절약"],
        "activeMonths": [6, 7, 8],
        "peakMonths": [7, 8],
        "expiryMonthDay": (8, 31),
        "evergreen": False,
        "suggestSeeds": ["에어컨 누진세 450kwh", "여름철 전기요금 3단계"],
    },
]

# Backward-compatibility references kept cleanly on top of the long-tail catalog
BASE_TOPIC_SEASONAL_META: Dict[str, Dict[str, Any]] = {
    item["keyword"]: {
        "readableKeyword": item["readableKeyword"],
        "activeMonths": item.get("activeMonths", "all"),
        "peakMonths": item.get("peakMonths", []),
        "expiryMonthDay": item.get("expiryMonthDay"),
        "evergreen": item.get("evergreen", True),
        "intentType": item.get("searchIntent", "계산·절세"),
        "targetAudience": item.get("targetAudience", ""),
        "searchIntent": item.get("searchIntent", "계산·절세"),
        "longtailAngle": item.get("longtailAngle", ""),
        "suggestSeeds": item.get("suggestSeeds", []),
    }
    for item in LONGTAIL_28_TOPICS
}

SEASONAL_EXPANSION_ITEMS: List[Dict[str, Any]] = []


def build_tistory_keyword_catalog(base_items: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Build the validated Google Page-1 long-tail financial keyword catalog."""
    items_src = base_items if base_items is not None else LONGTAIL_28_TOPICS
    catalog: List[Dict[str, Any]] = []
    seen_norms: Set[str] = set()

    for raw in items_src:
        kw = str(raw.get("keyword") or "").strip()
        norm = normalize_key(kw)
        if not norm or norm in seen_norms:
            continue
        seen_norms.add(norm)
        readable = decode_html_entities(raw.get("readableKeyword") or kw)
        titles = [_humanize_title_clean(t) for t in (raw.get("titles") or [])]
        entry = {
            "keyword": kw,
            "readableKeyword": readable,
            "slug": raw.get("slug") or "",
            "category": raw.get("category") or "📑 세무·절세",
            "cpcUsd": raw.get("cpcUsd") or "$1.85",
            "cpcTier": raw.get("cpcTier") or "고단가 A+급",
            "ctrScore": raw.get("ctrScore") or 95,
            "searchVol": raw.get("searchVol") or "5,500",
            "competition": "낮음 (구글 1페이지 롱테일 공략)",
            "compLevel": "low",
            "badge": decode_html_entities(raw.get("badge") or ""),
            "targetAudience": decode_html_entities(raw.get("targetAudience") or "금융·절세 실사용자"),
            "searchIntent": decode_html_entities(raw.get("searchIntent") or "계산·예외"),
            "longtailAngle": decode_html_entities(raw.get("longtailAngle") or ""),
            "intentType": decode_html_entities(raw.get("searchIntent") or "계산·예외"),
            "isLongtail": True,
            "hook": decode_html_entities(raw.get("hook") or ""),
            "heroPhotoKey": raw.get("heroPhotoKey") or "",
            "titles": titles,
            "commaTags": raw.get("commaTags") or f"{kw}, {kw}조건, {kw}계산, {kw}예외",
            "metaDesc": decode_html_entities(raw.get("metaDesc") or raw.get("hook") or ""),
            "adTriggers": raw.get("adTriggers") or [f"{readable} 계산", f"{readable} 예외", "비대면 조회"],
            "activeMonths": raw.get("activeMonths", "all"),
            "peakMonths": raw.get("peakMonths", [11, 12, 1]),
            "expiryMonthDay": raw.get("expiryMonthDay"),
            "evergreen": raw.get("evergreen", True),
            "suggestSeeds": raw.get("suggestSeeds", [readable[:14]]),
            "source": "curated_seasonal" if not raw.get("evergreen", True) else "curated_catalog",
        }
        catalog.append(entry)

    return catalog


BASE_28_TOPICS = LONGTAIL_28_TOPICS
TISTORY_KEYWORD_CATALOG = build_tistory_keyword_catalog(LONGTAIL_28_TOPICS)
