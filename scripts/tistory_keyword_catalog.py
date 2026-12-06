# -*- coding: utf-8 -*-
"""Google/Daum SEO keyword catalog, synonym normalization, deduplication & filter rules for Tistory."""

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
    r"종합소득세|양도소득세|부가가치세|에너지캐시백|개인사업자|중도상환수수료|"
    r"근로장려금|자녀장려금|내보험찾아줌|숨은보험금|휴면예금찾아줌|어카운트인포|"
    r"건강보험료|건강보험|피부양자|대환대출|갈아타기|디딤돌대출|버팀목대출|"
    r"신생아특례|실손보험|실비보험|다이렉트|비교견적|손익분기점|세액공제|소득공제|"
    r"인적공제|부양가족|연말정산|간소화서비스|간소화|퇴직연금|연금저축|국민연금|"
    r"주택연금|미국주식|해외주식|손익통산|중개형isa|기후동행카드|기초생활|"
    r"알뜰폰|번호이동|요금제|자급제|파킹통장|예금자보호|배당기준일|배당주|"
    r"자동차세|위택스|이택스|경정청구|원클릭|국세청|홈택스|손택스|"
    r"운전자보험|변호사선임비용|실업급여|구직급여|신용점수|의료비|교육비|월세|"
    r"인터넷|재약정|주담대|차보험|건보료|종소세|양도세|부가세|휴면예금|"
    r"세대별|1세대|2세대|3세대|4세대|5세대|확정급여형|확정기여형|db형|dc형|irp|isa|hug|kcb|나이스|k패스|"
    r"신생아|특례|디딤돌|버팀목|주행거리|마일리지|보험다모아|중도해지|기여금|추납|조기수령|"
    r"체크카드|황금비율|연납|전환율|인상|환급금|환급|대출|보험|연금|유심|esim)"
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
    """Identify canonical Tistory subtopic clusters so natural-language titles match exact topics."""
    s = normalize_key(text)
    toks = set(extract_core_tokens(text))
    clusters: Set[str] = set()

    if ("주택담보대출" in s or "주담대" in s or "주택담보대출" in toks) and (
        "대환" in s or "갈아타" in s or "대환" in toks
    ):
        clusters.add("mortgage_refinance")
    if "실손" in s and (
        "세대" in s or "전환" in s or "4세대" in s or "5세대" in s or "갈아타" in s
    ):
        clusters.add("silson_gen_compare")
    if "신생아" in s and ("특례" in s or "디딤돌" in s or "버팀목" in s):
        clusters.add("newborn_special_loan")
    if ("자동차보험" in s or "차보험" in s) and ("다이렉트" in s or "비교견적" in s or "보험다모아" in s):
        clusters.add("auto_insurance_direct")
    if ("원클릭" in s and ("환급" in s or "국세청" in s or "홈택스" in s)) or (
        "경정청구" in s and "환급" in s
    ):
        clusters.add("hometax_oneclick_refund")
    if "퇴직연금" in s and ("db형" in s or "dc형" in s or "확정급여" in s or "확정기여" in s):
        clusters.add("retirement_pension_db_dc")
    if "전세보증" in s and ("hug" in s or "hf" in s or "sgi" in s or "가입" in s or "126" in s):
        clusters.add("jeonse_hug_insurance")
    if "중개형" in s and "isa" in s:
        clusters.add("brokerage_isa")
    if "노란우산" in s:
        clusters.add("yellow_umbrella")
    if "주택연금" in s and ("수령액" in s or "가입" in s or "공시가" in s):
        clusters.add("housing_pension")
    if ("미국주식" in s or "해외주식" in s) and ("양도" in s or "손익통산" in s or "250" in s):
        clusters.add("us_stock_capital_gain_tax")
    if "청년주택드림" in s:
        clusters.add("youth_dream_subscription")
    if "본인부담상한제" in s or ("건강보험" in s and "환급" in s):
        clusters.add("nhis_refund_cap")
    if "건강보험" in s and "피부양자" in s:
        clusters.add("nhis_dependent")
    if "연말정산" in s and ("부양가족" in s or "인적공제" in s):
        clusters.add("yearend_dependent")
    if "연말정산" in s and ("간소화" in s or ("환급금" in s and "부양가족" not in s and "인적공제" not in s)):
        clusters.add("yearend_simplify_refund")
    if "알뜰폰" in s and ("번호이동" in s or "요금제" in s or "유심" in s or "셀프개통" in s):
        clusters.add("mvno_porting")
    if "내일배움카드" in s:
        clusters.add("naeilbaeum_card")
    if "파킹통장" in s or ("cma" in s and "예금자보호" in s):
        clusters.add("parking_cma")
    if "고향사랑기부" in s:
        clusters.add("hometown_donation")
    if "계약갱신청구권" in s or ("전월세" in s and "5" in s and "인상" in s):
        clusters.add("lease_renewal_5pct")
    if "배당주" in s or "배당기준일" in s or "배당락일" in s:
        clusters.add("dividend_ex_date")
    if "자동차세" in s and ("연납" in s or "위택스" in s):
        clusters.add("car_tax_prepay")
    if "내보험찾아줌" in s or "숨은보험금" in s:
        clusters.add("hidden_insurance_zoom")
    if "휴면예금" in s or "어카운트인포" in s:
        clusters.add("dormant_deposit")
    if "부가가치세" in s or ("부가세" in s and ("개인사업자" in s or "매입세액" in s)):
        clusters.add("business_vat")
    if "인터넷" in s and ("약정" in s or "재약정" in s or "사은품" in s):
        clusters.add("internet_renewal")
    if "신용점수" in s or ("kcb" in s and "나이스" in s):
        clusters.add("credit_score_kcb_nice")
    if "근로장려금" in s or "자녀장려금" in s:
        clusters.add("eitc_ctc")
    if "에너지캐시백" in s:
        clusters.add("kepco_cashback")
    if ("연금저축" in s or ("irp" in s and ("900" in s or "세액공제" in s))) and "퇴직연금dc" not in s and "db형" not in s:
        clusters.add("pension_savings_irp_900")
    if "월세" in s and ("세액공제" in s or "소득공제" in s or "월세공제" in s or ("연말정산" in s and ("공제" in s or "환급" in s))):
        clusters.add("monthly_rent_tax_credit")
    if "국민연금" in s and ("추납" in s or "조기수령" in s or "수령액" in s):
        clusters.add("national_pension_strategy")
    if "청년도약계좌" in s:
        clusters.add("youth_leap_account")
    if ("월세" not in s) and (("신용카드" in s or "카드공제" in s or ("연말정산" in s and "현금영수증" in s)) and ("소득공제" in s or "체크카드" in s or "황금비율" in s or "카드공제" in s or "한도" in s or ("연말정산" in s and "공제" in s))):
        clusters.add("card_deduction_ratio")
    if "의료비" in s and ("세액공제" in s or "의료비공제" in s or ("연말정산" in s and "공제" in s)):
        clusters.add("medical_tax_credit")
    if "운전자보험" in s and ("변호사선임" in s or "형사합의" in s or "비교" in s):
        clusters.add("driver_insurance")
    if "실업급여" in s or "구직급여" in s:
        clusters.add("unemployment_benefit")
    if "국가건강검진" in s or ("건강검진" in s and ("마감" in s or "대상" in s or "짝수" in s or "이월" in s)):
        clusters.add("national_health_checkup")
    if "문화누리카드" in s:
        clusters.add("munhwanuri_card")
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
    r"종합소득세|양도소득세|부가가치세|경정청구|환급|연금|퇴직연금|irp|isa|청약|청년|"
    r"전세|월세|임대차|보증보험|알뜰폰|요금제|통신비|인터넷|약정|배움카드|장려금|"
    r"기부제|노란우산|파킹통장|예금자보호|신용점수|건강보험|피부양자|상한제|"
    r"에너지캐시백|전기요금|배당|적금|예금|실업급여|건강검진|문화누리|다자녀|출산|육아|지원금)"
)

HIGH_INTENT_ACTION_RE = re.compile(
    r"(조건|자격|기준|비교|견적|차이|계산|한도|율|금리|방법|절차|신청|조회|"
    r"환급|감면|절세|공제|면제|할인|주의|실수|탈락|부결|연장|전환|해지|인상|"
    r"대환|갈아타기|손익통산|손익분기|연납|추납|조기수령|마감|소멸|이월)"
)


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
    """Return seasonal + high-CPC query seeds for live Google/Daum Suggest discovery."""
    m = now_kst.month
    seasonal_map: Dict[int, List[str]] = {
        11: ["연말정산", "연금저축 세액공제", "미국주식 양도세", "고향사랑기부제", "국가건강검진"],
        12: ["연말정산", "연말정산 미리보기", "연말정산 부양가족", "미국주식 양도세", "연금저축 세액공제", "고향사랑기부제", "자동차세 연납", "배당기준일", "건강검진 마감", "문화누리카드"],
        1: ["자동차세 연납", "연말정산 간소화", "연말정산 월세", "부가가치세 신고", "청년도약계좌"],
        2: ["연말정산 환급", "월세 세액공제", "청년주택드림", "자동차세 연납"],
        3: ["배당주 배당기준일", "자동차보험 다이렉트", "건강보험료 환급", "ISA 계좌"],
        4: ["종합소득세 신고", "근로장려금 신청", "자동차보험 비교견적", "전세보증보험"],
        5: ["종합소득세 환급", "근로장려금", "경정청구", "노란우산공제"],
        6: ["자동차세 연납", "하반기 근로장려금", "건강보험 피부양자", "파킹통장 금리"],
        7: ["부가가치세 신고", "에너지캐시백", "실손보험 전환", "전세보증보험"],
        8: ["근로장려금 지급", "주택연금 가입조건", "신용점수 올리는법", "알뜰폰 요금제"],
        9: ["자동차세 연납", "청년도약계좌", "신생아 특례대출", "실업급여 신청"],
        10: ["연말정산 미리보기", "국세청 원클릭 환급", "국민연금 추납", "인터넷 재약정"],
    }
    evergreen_core = [
        "주택담보대출 대환",
        "실손보험 5세대",
        "건강보험 피부양자",
        "중개형 ISA",
        "파킹통장 금리",
        "알뜰폰 요금제",
        "월세 세액공제",
        "국민연금 추납",
        "청년도약계좌",
        "운전자보험",
    ]
    seen: Set[str] = set()
    seeds: List[str] = []
    next_m = (m % 12) + 1
    for candidate in seasonal_map.get(m, []) + seasonal_map.get(next_m, [])[:3] + evergreen_core:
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


# Seasonal / lifecycle rules for all 28 base topics
BASE_TOPIC_SEASONAL_META: Dict[str, Dict[str, Any]] = {
    "주택담보대출대환대출조건": {
        "readableKeyword": "주택담보대출 갈아타기 조건",
        "activeMonths": "all",
        "peakMonths": [1, 2, 3, 9, 10, 11],
        "evergreen": True,
        "intentType": "계산·비교형",
        "suggestSeeds": ["주택담보대출 대환", "주담대 갈아타기"],
    },
    "실손보험세대별차이4세대전환": {
        "readableKeyword": "실손보험 세대별 차이와 전환 기준",
        "activeMonths": "all",
        "peakMonths": [1, 5, 6, 11, 12],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["실손보험 5세대", "실손보험 전환"],
    },
    "신생아특례디딤돌버팀목대출": {
        "readableKeyword": "신생아 특례 디딤돌·버팀목 대출",
        "activeMonths": "all",
        "peakMonths": [1, 2, 3, 9, 10],
        "evergreen": True,
        "intentType": "자격·한도형",
        "suggestSeeds": ["신생아 특례대출"],
    },
    "자동차보험다이렉트비교견적": {
        "readableKeyword": "다이렉트 자동차보험 비교견적",
        "activeMonths": "all",
        "peakMonths": [3, 4, 9, 10, 12],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["자동차보험 다이렉트"],
    },
    "국세청원클릭환급경정청구": {
        "readableKeyword": "국세청 원클릭 환급 및 경정청구",
        "activeMonths": "all",
        "peakMonths": [3, 4, 5, 6, 11, 12],
        "evergreen": True,
        "intentType": "환급·신청형",
        "suggestSeeds": ["국세청 원클릭 환급", "경정청구"],
    },
    "퇴직연금DC형DB형차이IRP": {
        "readableKeyword": "퇴직연금 DB형·DC형 차이와 IRP",
        "activeMonths": "all",
        "peakMonths": [1, 2, 11, 12],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["퇴직연금 DB DC"],
    },
    "전세보증보험가입조건HUG": {
        "readableKeyword": "전세보증보험(HUG·HF·SGI) 가입 조건",
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9],
        "evergreen": True,
        "intentType": "자격·계산형",
        "suggestSeeds": ["전세보증보험 가입조건"],
    },
    "중개형ISA계좌세제혜택": {
        "readableKeyword": "중개형 ISA 계좌 절세 혜택",
        "activeMonths": "all",
        "peakMonths": [1, 3, 11, 12],
        "evergreen": True,
        "intentType": "비교·절세형",
        "suggestSeeds": ["중개형 ISA"],
    },
    "노란우산공제소득공제한도": {
        "readableKeyword": "노란우산공제 소득공제 한도",
        "activeMonths": "all",
        "peakMonths": [1, 4, 5, 11, 12],
        "evergreen": True,
        "intentType": "계산·절세형",
        "suggestSeeds": ["노란우산공제"],
    },
    "주택연금수령액계산가입조건": {
        "readableKeyword": "주택연금 수령액 계산과 가입 조건",
        "activeMonths": "all",
        "peakMonths": [3, 6, 9],
        "evergreen": True,
        "intentType": "자격·계산형",
        "suggestSeeds": ["주택연금 수령액"],
    },
    "미국주식양도소득세손익통산": {
        "readableKeyword": "미국주식 양도소득세 손익통산",
        "activeMonths": "all",
        "peakMonths": [5, 11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "intentType": "계산·절세형",
        "suggestSeeds": ["미국주식 양도세", "미국주식 손익통산"],
    },
    "청년주택드림청약통장전환": {
        "readableKeyword": "청년주택드림청약통장 전환 조건",
        "activeMonths": "all",
        "peakMonths": [1, 2, 3, 9, 10],
        "evergreen": True,
        "intentType": "자격·신청형",
        "suggestSeeds": ["청년주택드림청약통장"],
    },
    "건강보험료환급금본인부담상한제": {
        "readableKeyword": "건강보험료 환급금과 본인부담상한제",
        "activeMonths": "all",
        "peakMonths": [8, 9],
        "evergreen": True,
        "intentType": "환급·조회형",
        "suggestSeeds": ["건강보험료 환급금", "본인부담상한제"],
    },
    "연말정산부양가족인적공제기준": {
        "readableKeyword": "연말정산 부양가족 인적공제 기준",
        "activeMonths": [10, 11, 12, 1, 2, 5],
        "peakMonths": [11, 12, 1],
        "evergreen": True,
        "intentType": "자격·문제해결형",
        "suggestSeeds": ["연말정산 부양가족", "연말정산 인적공제"],
    },
    "알뜰폰번호이동요금제비교": {
        "readableKeyword": "알뜰폰 번호이동 요금제 비교",
        "activeMonths": "all",
        "peakMonths": [3, 9],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["알뜰폰 요금제", "알뜰폰 번호이동"],
    },
    "국민내일배움카드국비지원신청": {
        "readableKeyword": "국민내일배움카드 국비지원 신청",
        "activeMonths": "all",
        "peakMonths": [2, 3, 9],
        "evergreen": True,
        "intentType": "자격·신청형",
        "suggestSeeds": ["국민내일배움카드"],
    },
    "파킹통장금리비교예금자보호": {
        "readableKeyword": "파킹통장 금리 비교와 예금자보호",
        "activeMonths": "all",
        "peakMonths": [1, 6],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["파킹통장 금리"],
    },
    "고향사랑기부제10만원세액공제": {
        "readableKeyword": "고향사랑기부제 세액공제와 답례품",
        "activeMonths": [10, 11, 12, 1],
        "peakMonths": [11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "intentType": "계산·절세형",
        "suggestSeeds": ["고향사랑기부제"],
    },
    "계약갱신청구권5%인상계산법": {
        "readableKeyword": "계약갱신청구권 5% 인상 계산법",
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9, 10],
        "evergreen": True,
        "intentType": "계산·문제해결형",
        "suggestSeeds": ["계약갱신청구권"],
    },
    "배당주연말배당기준일확인법": {
        "readableKeyword": "배당주 배당기준일 확인 방법",
        "activeMonths": [11, 12, 1, 2, 3],
        "peakMonths": [12, 2, 3],
        "evergreen": True,
        "intentType": "조회·문제해결형",
        "suggestSeeds": ["배당주 배당기준일", "배당기준일"],
    },
    "자동차세연납신청할인율위택스": {
        "readableKeyword": "자동차세 연납 신청과 할인율",
        "activeMonths": [12, 1, 3, 6, 9],
        "peakMonths": [1],
        "evergreen": True,
        "intentType": "신청·계산형",
        "suggestSeeds": ["자동차세 연납"],
    },
    "숨은보험금찾기내보험찾아줌": {
        "readableKeyword": "내보험찾아줌 숨은보험금 찾기",
        "activeMonths": "all",
        "peakMonths": [4, 8],
        "evergreen": True,
        "intentType": "환급·조회형",
        "suggestSeeds": ["숨은보험금 찾기"],
    },
    "휴면예금찾아줌어카운트인포": {
        "readableKeyword": "어카운트인포 휴면예금 조회",
        "activeMonths": "all",
        "peakMonths": [5, 10],
        "evergreen": True,
        "intentType": "환급·조회형",
        "suggestSeeds": ["휴면예금 찾아줌"],
    },
    "개인사업자부가가치세절세체크": {
        "readableKeyword": "개인사업자 부가가치세 절세 기준",
        "activeMonths": [12, 1, 6, 7],
        "peakMonths": [1, 7],
        "evergreen": True,
        "intentType": "절세·문제해결형",
        "suggestSeeds": ["부가가치세 신고"],
    },
    "인터넷약정만기재약정이동비교": {
        "readableKeyword": "인터넷 약정 만기 재약정·이동 비교",
        "activeMonths": "all",
        "peakMonths": [2, 3, 8, 9],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["인터넷 약정 만기"],
    },
    "신용점수올리는법KCB나이스차이": {
        "readableKeyword": "신용점수 올리는 법(KCB·나이스 차이)",
        "activeMonths": "all",
        "peakMonths": [3, 9],
        "evergreen": True,
        "intentType": "문제해결형",
        "suggestSeeds": ["신용점수 올리는법"],
    },
    "근로장려금반기정기신청자격": {
        "readableKeyword": "근로장려금 반기·정기 신청 자격",
        "activeMonths": [3, 4, 5, 8, 9, 12],
        "peakMonths": [5, 9],
        "evergreen": True,
        "intentType": "자격·신청형",
        "suggestSeeds": ["근로장려금"],
    },
    "전기요금한전에너지캐시백신청": {
        "readableKeyword": "한전 에너지캐시백 전기요금 할인 신청",
        "activeMonths": "all",
        "peakMonths": [6, 7, 8, 1],
        "intentType": "신청·절약형",
        "suggestSeeds": ["에너지캐시백"],
    },
}


# 14 High-CPC Seasonal & Evergreen Google/Daum SEO Additions (zero Naver overlap / Tistory tailored)
SEASONAL_EXPANSION_ITEMS: List[Dict[str, Any]] = [
    {
        "keyword": "연말정산간소화서비스환급금조회",
        "readableKeyword": "연말정산 간소화 서비스와 환급금 조회",
        "slug": "yearend-tax-simplify-refund-lookup",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.10",
        "cpcTier": "초고단가 S급",
        "ctrScore": 98,
        "searchVol": "195,000",
        "badge": "1월 간소화 오픈 · 빠진 영수증 체크",
        "hook": "홈택스 연말정산 간소화 서비스에서 자동 조회되지 않는 안경비·월세·기부금 누락 항목을 챙겨 환급금을 키우는 순서",
        "heroPhotoKey": "ts_tax_refund_hometax",
        "titles": [
            "연말정산 간소화 서비스 열리기 전 미리 확인할 누락 영수증 5가지",
            "연말정산 환급금 조회하는 법, 마이너스(-) vs 플러스(+) 차이 쉽게 보기",
            "홈택스 간소화에 안 뜨는 안경구입비·월세·취학전 학원비 직접 챙기기",
            "연말정산 미리보기로 12월 말까지 카드 사용 비율 맞추는 계산법",
            "간소화 일괄제공 서비스 동의할 때 놓치기 쉬운 주의사항 3가지",
        ],
        "commaTags": "연말정산간소화, 연말정산환급금조회, 홈택스간소화, 연말정산누락영수증, 월세세액공제, 연말정산미리보기",
        "metaDesc": "연말정산 간소화 서비스 오픈 전후로 직접 챙겨야 할 누락 영수증과 환급금 조회·미리보기 활용 순서를 정리했습니다.",
        "adTriggers": ["연말정산 환급금 조회", "홈택스 간소화", "세금 환급 계산기", "소득공제 체크"],
        "activeMonths": [11, 12, 1, 2],
        "peakMonths": [12, 1],
        "evergreen": True,
        "intentType": "환급·조회형",
        "suggestSeeds": ["연말정산 간소화", "연말정산 환급금"],
    },
    {
        "keyword": "연금저축펀드IRP세액공제900만원",
        "readableKeyword": "연금저축펀드와 IRP 900만 원 세액공제",
        "slug": "pension-savings-irp-900-tax-credit",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.35",
        "cpcTier": "초고단가 S급",
        "ctrScore": 97,
        "searchVol": "126,000",
        "badge": "12월 31일 납입 마감 · 최대 148.5만 환급",
        "hook": "총급여 5,500만 원 기준 16.5%·13.2% 환급액 차이와 연금저축 600만 + IRP 300만 원 황금 배분·중도해지 손실 기준",
        "heroPhotoKey": "ts_retirement_pension_irp",
        "titles": [
            "연금저축펀드·IRP 세액공제 900만 원 채우면 실제로 얼마 돌려받을까?",
            "12월 31일 전 납입 마감! 연금저축 600만 + IRP 300만 배분이 유리한 이유",
            "연봉 5,500만 원 기준으로 갈리는 16.5% vs 13.2% 세액공제 환급액 비교",
            "세액공제 받은 연금저축·IRP 중도해지하면 기타소득세 16.5% 주의할 점",
            "세액공제 한도 넘게 넣은 추가 납입금은 나중에 세금 없이 뺄 수 있을까?",
        ],
        "commaTags": "연금저축펀드, IRP세액공제, 연금계좌900만원, 148만5천원환급, 연말정산연금공제, 연금계좌중도해지",
        "metaDesc": "12월 말 마감 전 챙겨야 할 연금저축펀드·IRP 합산 900만 원 세액공제 한도와 소득 구간별 실제 환급액을 정리했습니다.",
        "adTriggers": ["연금저축펀드 계좌개설", "개인형 IRP 수수료", "세액공제 계산", "연금ETF 투자"],
        "activeMonths": "all",
        "peakMonths": [11, 12, 1],
        "expiryMonthDay": (12, 31),
        "evergreen": True,
        "intentType": "계산·절세형",
        "suggestSeeds": ["연금저축 세액공제", "IRP 900만원"],
    },
    {
        "keyword": "월세세액공제조건현금영수증신청",
        "readableKeyword": "월세 세액공제 조건과 현금영수증 신청",
        "slug": "monthly-rent-tax-credit-conditions-2026",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.95",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "118,000",
        "badge": "총급여 8천만·연 1천만 한도 · 최대 17% 공제",
        "hook": "무주택 세대주·전입신고 요건부터 집주인 동의 없이 홈택스 월세 현금영수증으로 공제받는 절차와 경정청구 방법",
        "heroPhotoKey": "ts_jeonse_hug_guarantee",
        "titles": [
            "월세 세액공제 조건 정리, 총급여 8천만 원 이하라면 연 최대 170만 원 환급",
            "집주인 눈치 안 보고 홈택스에서 월세 현금영수증 3분 만에 신청하는 법",
            "월세 세액공제 vs 신용카드(현금영수증) 소득공제, 내 연봉엔 뭐가 더 클까?",
            "고시원·주거용 오피스텔도 월세 세액공제 될까? 전입신고와 계약서 기준",
            "이사 나와서 뒤늦게 알게 된 지난 5년 치 월세 경정청구로 돌려받는 방법",
        ],
        "commaTags": "월세세액공제, 월세현금영수증, 홈택스주택임차료, 무주택세대주공제, 월세경정청구, 연말정산월세",
        "metaDesc": "총급여 8,000만 원·연 1,000만 원 한도 월세 세액공제 요건과 집주인 동의 없이 신청하는 홈택스 현금영수증 절차를 정리했습니다.",
        "adTriggers": ["월세 세액공제", "주택임차료 현금영수증", "전월세 보증금", "연말정산 환급"],
        "activeMonths": "all",
        "peakMonths": [12, 1, 2, 5],
        "evergreen": True,
        "intentType": "자격·신청형",
        "suggestSeeds": ["월세 세액공제", "연말정산 월세"],
    },
    {
        "keyword": "건강보험피부양자자격조건탈락",
        "readableKeyword": "건강보험 피부양자 자격 조건과 탈락 예방",
        "slug": "nhis-dependent-qualification-income-limit",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$1.80",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "134,000",
        "badge": "연소득 2천만·재산과표 5.4억 · 사업자 주의",
        "hook": "직장인 부모님·배우자 피부양자 등록 시 연 소득 2,000만 원·금융소득 1,000만 원(원)·사업자등록 기준과 지역가입자 전환 예방법",
        "heroPhotoKey": "ts_silson_4th_gen_medical",
        "titles": [
            "건강보험 피부양자 자격 조건, 연소득 2,000만 원 넘으면 언제 탈락할까?",
            "금융소득 1,000만 원과 사업소득 1원만 있어도 피부양자 박탈되는 이유",
            "부모님 집(재산세 과세표준 5.4억~9억) 때문에 피부양자에서 떨어지는 기준",
            "해외주식 양도차익·퇴직소득·국민연금 중 건보료 피부양자에 들어가는 소득 구분",
            "피부양자 자격 상실 통지서 받았을 때 이의신청·임의계속가입으로 건보료 줄이기",
        ],
        "commaTags": "건강보험피부양자, 피부양자자격조건, 피부양자탈락기준, 지역가입자전환, 금융소득건보료, 임의계속가입",
        "metaDesc": "건강보험 피부양자 소득 2,000만 원·재산과표 5.4억 원 기준과 사업소득·이자배당 때문에 탈락하기 쉬운 예외 기준을 정리했습니다.",
        "adTriggers": ["건강보험료 계산", "임의계속가입", "피부양자 등록", "노후 의료비"],
        "activeMonths": "all",
        "peakMonths": [5, 11],
        "evergreen": True,
        "intentType": "자격·문제해결형",
        "suggestSeeds": ["건강보험 피부양자"],
    },
    {
        "keyword": "국민연금추납예상수령액조기수령",
        "readableKeyword": "국민연금 추납과 조기수령·연기수령 손익",
        "slug": "national-pension-additional-payment-vs-early",
        "category": "🏦 대출·금융",
        "cpcUsd": "$1.90",
        "cpcTier": "고단가 A+급",
        "ctrScore": 95,
        "searchVol": "104,000",
        "badge": "연 6% 감액 vs 연 7.2% 증액 · 건보료 주의",
        "hook": "국민연금 내 곁에 국민연금 예상수령액 조회부터 경력단절 기간 추후납부 이득 구간, 조기수령 vs 정상·연기수령 손익분기 나이 계산",
        "heroPhotoKey": "ts_retirement_pension_irp",
        "titles": [
            "국민연금 추납(추후납부), 지금 목돈 내고 나중에 두 배로 받는 손익 계산",
            "국민연금 조기수령(연 6% 감액) vs 연기수령(연 7.2% 증액) 몇 살부터 유리할까?",
            "내 곁에 국민연금 앱으로 1분 만에 예상수령액·납부 기간 조회하는 순서",
            "국민연금 많이 받으면 건강보험 피부양자 탈락할 수 있을까? 수령액 기준 확인",
            "소득 활동 있으면 연금이 깎이는 재직자 노령연금 감액 구간 미리 체크하기",
        ],
        "commaTags": "국민연금추납, 국민연금예상수령액, 국민연금조기수령, 국민연금연기수령, 내곁에국민연금, 노령연금",
        "metaDesc": "국민연금 예상수령액 조회 방법과 추후납부·조기수령(연 6% 감액)·연기수령(연 7.2% 증액) 중 내 상황에 유리한 선택 기준을 정리했습니다.",
        "adTriggers": ["국민연금 수령액 계산", "은퇴 노후연금", "주택연금 비교", "퇴직연금 IRP"],
        "activeMonths": "all",
        "peakMonths": [3, 6, 9],
        "evergreen": True,
        "intentType": "계산·비교형",
        "suggestSeeds": ["국민연금 추납", "국민연금 조기수령"],
    },
    {
        "keyword": "청년도약계좌기여금중도해지조건",
        "readableKeyword": "청년도약계좌 정부기여금과 특별중도해지",
        "slug": "youth-leap-account-government-grant-cancel",
        "category": "🏦 대출·금융",
        "cpcUsd": "$1.80",
        "cpcTier": "고단가 A+급",
        "ctrScore": 94,
        "searchVol": "96,400",
        "badge": "3년 유지 비과세 · 특별중도해지 사유",
        "hook": "만 19~34세 청년도약계좌 소득별 정부기여금 매칭 비율, 3년 이상 유지 시 비과세 혜택, 결혼·생애최초 주택구입 특별중도해지 기준",
        "heroPhotoKey": "ts_refinance_mortgage_home",
        "titles": [
            "청년도약계좌 3년만 채워도 비과세·기여금 60% 인정! 중도해지 전 볼 기준",
            "결혼·출산·첫 집 살 때 손해 없이 깨는 청년도약계좌 특별중도해지 서류",
            "청년도약계좌 급한 돈 필요할 때 해지 대신 적금담보대출·일부인출 활용법",
            "개인소득별 정부기여금 월 최대 매칭액과 5년 만기 수령액 비교",
            "청년도약계좌 가구원 소득 기준(중위소득 250%) 심사에서 탈락하는 흔한 이유",
        ],
        "commaTags": "청년도약계좌, 청년도약계좌중도해지, 특별중도해지, 청년도약계좌기여금, 청년자산형성, 비과세적금",
        "metaDesc": "청년도약계좌 정부기여금 매칭 한도와 3년 이상 유지 비과세 규정, 손해 없이 해지하는 특별중도해지 사유 및 부분인출 기준을 정리했습니다.",
        "adTriggers": ["청년 비과세 적금", "예금자보호 고금리", "생애최초 주택대출", "ISA 계좌 비교"],
        "activeMonths": "all",
        "peakMonths": [1, 7],
        "evergreen": True,
        "intentType": "자격·문제해결형",
        "suggestSeeds": ["청년도약계좌"],
    },
    {
        "keyword": "신용카드소득공제황금비율체크카드",
        "readableKeyword": "신용카드·체크카드 소득공제 황금비율",
        "slug": "credit-debit-card-tax-deduction-ratio",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.75",
        "cpcTier": "고단가 A+급",
        "ctrScore": 96,
        "searchVol": "112,000",
        "badge": "총급여 25% 문턱 · 15% vs 30% 전략",
        "hook": "총급여 25% 초과분부터 적용되는 카드 공제 구조와 신용(15%)·체크/현금영수증(30%)·대중교통/전통시장 추가 공제 활용법",
        "heroPhotoKey": "ts_yearend_income_calc_2",
        "titles": [
            "신용카드 vs 체크카드 소득공제 황금비율, 연봉의 25%가 중요한 진짜 이유",
            "12월에 체크카드만 쓴다고 무조건 세금이 줄어들까? 공제 한도 초과 점검법",
            "대중교통·전통시장·도서공연비·체육시설 카드 결제 추가 한도 챙기는 기준",
            "의료비나 학원비를 카드로 결제하면 카드 공제와 중복으로 받을 수 있을까?",
            "맞벌이 부부 카드 사용액, 연봉 높은 쪽 vs 낮은 쪽 어디서 쓰는 게 유리할까?",
        ],
        "commaTags": "신용카드소득공제, 체크카드소득공제, 연봉25퍼센트기준, 연말정산카드황금비율, 현금영수증공제, 맞벌이카드전략",
        "metaDesc": "연봉 25% 문턱 기준에 따른 신용카드(15%)와 체크카드·현금영수증(30%) 소득공제 배분 공식 및 맞벌이 유리 전략을 정리했습니다.",
        "adTriggers": ["신용카드 추천", "체크카드 캐시백", "연말정산 소득공제", "절세 카드"],
        "activeMonths": [10, 11, 12, 1, 2],
        "peakMonths": [11, 12, 1],
        "evergreen": True,
        "intentType": "계산·비교형",
        "suggestSeeds": ["신용카드 소득공제", "체크카드 연말정산"],
    },
    {
        "keyword": "의료비세액공제실손보험차감기준",
        "readableKeyword": "의료비 세액공제와 실손보험 수령액 차감",
        "slug": "medical-expense-tax-credit-silson-deduct",
        "category": "📑 세무·절세",
        "cpcUsd": "$1.85",
        "cpcTier": "고단가 A+급",
        "ctrScore": 95,
        "searchVol": "94,000",
        "badge": "총급여 3% 초과 · 실손 수령분 제외 필수",
        "hook": "총급여 3% 초과 의료비 15% 공제 계산법과 실손보험금 수령액 반드시 빼야 가산세를 피하는 기준, 맞벌이 몰아주기 팁",
        "heroPhotoKey": "ts_silson_4th_gen_medical",
        "titles": [
            "의료비 세액공제 받을 때 실손보험 받은 돈 안 빼면 가산세 나오는 이유",
            "연봉의 3% 넘어야 시작되는 의료비 세액공제, 맞벌이는 누구에게 몰아줄까?",
            "시력교정 안경·콘택트렌즈(50만 원)·산후조리원·치과 임플란트 공제 가능 범위",
            "연말정산 때 작년에 받은 실손보험금 조회하고 자동으로 제외하는 순서",
            "소득 있는 부모님이나 성인 자녀 병원비도 내가 냈으면 공제될까? 예외 확인",
        ],
        "commaTags": "의료비세액공제, 실손보험금차감, 연말정산의료비, 총급여3퍼센트, 안경구입비공제, 산후조리원세액공제",
        "metaDesc": "총급여 3% 초과분 15% 의료비 세액공제 계산 시 실손의료보험 수령액 차감 의무와 안경·치과·산후조리원 공제 범위를 정리했습니다.",
        "adTriggers": ["실손보험 청구", "치과 보철 비용", "연말정산 환급", "의료비 공제"],
        "activeMonths": [11, 12, 1, 2],
        "peakMonths": [12, 1],
        "evergreen": True,
        "intentType": "계산·문제해결형",
        "suggestSeeds": ["의료비 세액공제"],
    },
    {
        "keyword": "운전자보험변호사선임비용비교",
        "readableKeyword": "운전자보험 변호사선임비용·특약 비교",
        "slug": "driver-insurance-lawyer-fee-coverage-compare",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$2.25",
        "cpcTier": "초고단가 S급",
        "ctrScore": 94,
        "searchVol": "82,500",
        "badge": "자동차보험 vs 별도 · 경찰조사 단계 보장",
        "hook": "자동차보험과 역할이 다른 형사책임(교통사고처리지원금·변호사선임비용·벌금) 특약 적정 한도와 중복가입 주의사항",
        "heroPhotoKey": "ts_auto_insurance_direct",
        "titles": [
            "운전자보험 꼭 따로 들어야 할까? 자동차보험 법률비용 특약과 실제 차이 비교",
            "운전자보험 변호사선임비용 특약 볼 때 '경찰조사 단계' 포함 여부가 중요한 이유",
            "월 1만 원대 vs 3만 원대 운전자보험, 적립보험료·불필요한 상해 특약 빼는 법",
            "교통사고처리지원금(형사합의금)과 벌금 한도, 너무 오래된 구증권 점검 기준",
            "부부 운전이나 영업용 차량일 때 운전자보험 중복 가입 주의사항 3가지",
        ],
        "commaTags": "운전자보험, 변호사선임비용, 교통사고처리지원금, 자동차보험특약차이, 형사합의금특약, 운전자보험비교",
        "metaDesc": "자동차보험과 다른 운전자보험 형사책임(변호사선임비용·형사합의금·벌금) 핵심 3대 특약과 불필요한 보험료를 줄이는 비교 기준을 정리했습니다.",
        "adTriggers": ["운전자보험 비교", "다이렉트 운전자보험", "자동차보험 특약", "교통사고 합의금"],
        "activeMonths": "all",
        "peakMonths": [3, 4, 9, 10],
        "evergreen": True,
        "intentType": "비교형",
        "suggestSeeds": ["운전자보험"],
    },
    {
        "keyword": "실업급여구직급여신청조건모의계산",
        "readableKeyword": "실업급여(구직급여) 신청 조건과 모의계산",
        "slug": "unemployment-benefit-eligibility-calculator",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.65",
        "cpcTier": "고단가 A급",
        "ctrScore": 95,
        "searchVol": "168,000",
        "badge": "피보험단위기간 180일 · 상하한액 확인",
        "hook": "퇴직 전 18개월 내 피보험단위기간 180일 계산 착오(주휴일 포함 7~8개월)와 자발적 퇴사 예외 사유, 고용24 신청 순서",
        "heroPhotoKey": "ts_tax_refund_hometax",
        "titles": [
            "실업급여 180일은 6개월 근무가 아닙니다! 피보험단위기간 계산할 때 흔한 착오",
            "자발적 퇴사(이직)여도 실업급여(구직급여) 인정되는 예외 사유 5가지",
            "내 월급과 근속기간으로 계산하는 실업급여 1일 상한액·하한액 및 지급 일수",
            "퇴사 후 고용24 수급자격 신청부터 1차 실업인정 교육까지 4단계 순서",
            "실업급여 받는 중 단기 알바·소득 발생 시 미신고 불이익 막는 기준",
        ],
        "commaTags": "실업급여조건, 구직급여모의계산, 피보험단위기간180일, 자발적퇴사실업급여, 고용24신청, 실업인정",
        "metaDesc": "실업급여 피보험단위기간 180일 정확한 계산법과 자발적 퇴사 인정 예외 사유, 1일 수급액 및 고용24 온라인 신청 순서를 정리했습니다.",
        "adTriggers": ["실업급여 계산기", "내일배움카드 국비지원", "퇴직금 세금", "고용24 구직등록"],
        "activeMonths": "all",
        "peakMonths": [2, 3, 7],
        "evergreen": True,
        "intentType": "자격·계산형",
        "suggestSeeds": ["실업급여 신청"],
    },
    {
        "keyword": "국가건강검진연말마감짝수년생조회",
        "readableKeyword": "국가건강검진 연말 마감 짝수년생 조회",
        "slug": "national-health-checkup-yearend-lookup",
        "category": "🛡️ 보험·환급",
        "cpcUsd": "$1.60",
        "cpcTier": "고단가 A급",
        "ctrScore": 94,
        "searchVol": "116,000",
        "badge": "12월 31일 마감 · 내년 이월신청 가능",
        "hook": "짝수년도·홀수년도 출생 대상자 공단 조회 방법과 12월 예약이 다 찼을 때 다음 해로 이월 연장 신청하는 공식 절차",
        "heroPhotoKey": "ts_silson_4th_gen_medical",
        "titles": [
            "국가건강검진 12월 말까지 못 받으면 과태료 나올까? 직장인·지역가입자 차이",
            "올해 국가건강검진 대상자 조회와 내 근처 검진 지정병원 1분 만에 찾기",
            "12월 병원 예약이 꽉 찼을 때 건강보험공단 전산에서 내년도 이월 신청하는 법",
            "무료 기본검진 항목 외에 나잇대별(20·30·40·50대) 추가되는 암·만성질환 항목",
            "비수면 vs 수면 내시경 선택할 때 본인부담 비용과 실손보험 청구 여부",
        ],
        "commaTags": "국가건강검진대상자조회, 건강검진연말마감, 건강검진이월신청, 짝수년생건강검진, 공단건강검진예약",
        "metaDesc": "국가건강검진 대상자 무료 조회 방법과 연말 예약 마감 시 다음 해로 연장하는 공단 이월 신청 절차를 정리했습니다.",
        "adTriggers": ["건강검진 병원 예약", "종합건강검진 비용", "실손보험 보장", "건보공단 조회"],
        "activeMonths": [10, 11, 12],
        "peakMonths": [11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": False,
        "intentType": "조회·신청형",
        "suggestSeeds": ["건강검진 마감", "국가건강검진"],
    },
    {
        "keyword": "문화누리카드잔액조회연말소멸",
        "readableKeyword": "문화누리카드 잔액 조회와 연말 소멸 전 사용처",
        "slug": "munhwanuri-card-balance-year-end-use",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.40",
        "cpcTier": "고단가 A급",
        "ctrScore": 93,
        "searchVol": "98,000",
        "badge": "12월 31일 전액 소멸 · 온라인·교통 사용",
        "hook": "12월 31일 밤 12시가 지나면 남은 지원금이 자동 소멸되는 문화누리카드 잔액 조회와 영화·도서·교통·온라인 실속 사용처",
        "heroPhotoKey": "ts_mvno_usim_smartphone",
        "titles": [
            "문화누리카드 잔액 12월 31일 지나면 0원! 남은 금액 알차게 쓰는 온라인 사용처",
            "문화누리카드 잔액조회 1분 방법과 본인 부담금 1원 이상 충전 합산 결제 팁",
            "KTX·고속버스·시외버스·도서·OTT까지 몰라서 못 쓰는 문화누리카드 가맹점",
            "가족 여러 장의 문화누리카드 잔액을 한 장에 합산해 큰 결제 한 번에 하기",
            "문화누리카드 내년 자동 재충전 대상자 조건과 탈락했을 때 재신청 기준",
        ],
        "commaTags": "문화누리카드잔액조회, 문화누리카드사용처, 문화누리카드소멸, 문화누리카드합산, 자동재충전",
        "metaDesc": "12월 31일 자동 소멸 전 확인해야 할 문화누리카드 잔액 조회와 온라인·교통·도서 알뜰 사용처 및 가족 합산 결제 방법을 정리했습니다.",
        "adTriggers": ["문화누리카드 가맹점", "정부 바우처 지원금", "통신 생활비 절약"],
        "activeMonths": [10, 11, 12],
        "peakMonths": [11, 12],
        "expiryMonthDay": (12, 31),
        "evergreen": False,
        "intentType": "조회·문제해결형",
        "suggestSeeds": ["문화누리카드"],
    },
    {
        "keyword": "종합소득세정기신고5월환급방법",
        "readableKeyword": "5월 종합소득세 정기신고와 프리랜서 환급",
        "slug": "comprehensive-income-tax-may-refund",
        "category": "📑 세무·절세",
        "cpcUsd": "$2.15",
        "cpcTier": "초고단가 S급",
        "ctrScore": 96,
        "searchVol": "172,000",
        "badge": "5월 정기신고 시즌 · 모두채움 환급",
        "hook": "프리랜서 3.3% 원천징수 환급 대상자가 홈택스 모두채움 신고서로 수수료 없이 단순경비율 정산·환급받는 순서",
        "heroPhotoKey": "ts_tax_refund_hometax",
        "titles": [
            "5월 종합소득세 정기신고 모두채움 안내문 받았을 때 1분 만에 환급받는 법",
            "3.3% 프리랜서·투잡 직장인 종합소득세 단순경비율 vs 기준경비율 차이 비교",
            "종합소득세 신고 안 하면 가산세(무신고 20%) 폭탄 피하는 기한 내 절차",
        ],
        "commaTags": "종합소득세정기신고, 5월종소세환급, 모두채움신고서, 프리랜서3.3환급, 단순경비율",
        "metaDesc": "매년 5월 종합소득세 정기신고 기간에 확인해야 할 모두채움 환급 절차와 단순경비율 적용 기준을 정리했습니다.",
        "adTriggers": ["종합소득세 신고 대행", "프리랜서 환급 조회", "세무 기장 비교"],
        "activeMonths": [4, 5],
        "peakMonths": [5],
        "expiryMonthDay": (5, 31),
        "evergreen": False,
        "intentType": "환급·신청형",
        "suggestSeeds": ["종합소득세 신고", "종합소득세 환급"],
    },
    {
        "keyword": "여름철에어컨전기요금누진세절약",
        "readableKeyword": "여름철 에어컨 전기요금 누진세 할인·계산법",
        "slug": "summer-aircon-electricity-progressive-rate-calc",
        "category": "📱 통신·생활비",
        "cpcUsd": "$1.45",
        "cpcTier": "고단가 A급",
        "ctrScore": 94,
        "searchVol": "144,000",
        "badge": "7~8월 하계 누진제 완화 · 한전 요금 계산",
        "hook": "7~8월 하계 주택용 전기요금 누진 구간 완화 기준과 인버터 에어컨 연속 가동 vs 껐다 켜기 실제 전력량 계산 비교",
        "heroPhotoKey": "ts_mvno_usim_smartphone",
        "titles": [
            "여름철 에어컨 전기요금 누진세 1·2·3단계 요금표와 실제 요금 계산법",
            "인버터 에어컨 껐다 켜기 vs 제습·강풍 유지, 누진 구간 넘기지 않는 기준",
            "여름철 한전 복지할인·대가족 할인과 에너지캐시백 중복 절감 신청 방법",
        ],
        "commaTags": "에어컨전기요금계산, 여름철전기세누진제, 인버터에어컨절전, 하계누진제완화, 한전전기요금할인",
        "metaDesc": "7~8월 하계 전기요금 누진 구간 완화 기준과 에어컨 가동 방식에 따른 요금 차이, 한전 할인 제도를 정리했습니다.",
        "adTriggers": ["에어컨 절전 모드", "전기요금 계산기", "에너지캐시백 신청"],
        "activeMonths": [6, 7, 8],
        "peakMonths": [7, 8],
        "expiryMonthDay": (8, 31),
        "evergreen": False,
        "intentType": "계산·절약형",
        "suggestSeeds": ["에어컨 전기요금", "전기요금 누진세"],
    },
]


def build_tistory_keyword_catalog(base_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Combine the 28 curated base KB topics with seasonal expansion topics cleanly."""
    catalog: List[Dict[str, Any]] = []
    seen_norms: Set[str] = set()

    for raw in base_items:
        kw = str(raw.get("keyword") or "").strip()
        norm = normalize_key(kw)
        if not norm or norm in seen_norms:
            continue
        seen_norms.add(norm)
        smeta = BASE_TOPIC_SEASONAL_META.get(kw, {})
        titles = [_humanize_title_clean(t) for t in (raw.get("titles") or [])]
        readable = smeta.get("readableKeyword") or raw.get("readableKeyword") or kw
        if not titles:
            titles = [
                f"{readable}, 나도 대상일까? 조건부터 신청까지 쉽게 정리",
                f"{readable} 진행 전 꼭 확인할 3가지 (모르면 손해)",
                f"{readable} 온라인 신청 방법과 준비 서류 순서대로 따라하기",
                f"{readable} 조건별로 유리한 경우와 불리한 경우 비교",
                f"{readable} 자주 묻는 질문 3가지, 헷갈리는 부분만 골라서",
            ]
        entry = {
            "keyword": kw,
            "readableKeyword": readable,
            "slug": raw.get("slug") or "",
            "category": raw.get("category") or "🏦 대출·금융",
            "cpcUsd": raw.get("cpcUsd") or "$1.70",
            "cpcTier": raw.get("cpcTier") or "고단가 A급",
            "ctrScore": raw.get("ctrScore") or 93,
            "searchVol": raw.get("searchVol") or "75,000",
            "competition": raw.get("competition") or "낮음 (구글·다음 SEO 공략)",
            "compLevel": raw.get("compLevel") or "low",
            "badge": raw.get("badge") or "",
            "hook": decode_html_entities(raw.get("hook") or ""),
            "heroPhotoKey": raw.get("heroPhotoKey") or "",
            "titles": titles,
            "commaTags": raw.get("commaTags") or f"{kw}, {kw}조건, {kw}신청방법, {kw}비교",
            "metaDesc": decode_html_entities(raw.get("metaDesc") or raw.get("hook") or ""),
            "adTriggers": raw.get("adTriggers") or [f"{readable} 비교", f"{readable} 조건", "비대면 신청"],
            "activeMonths": smeta.get("activeMonths", "all"),
            "peakMonths": smeta.get("peakMonths", [1, 3, 6, 9, 12]),
            "expiryMonthDay": smeta.get("expiryMonthDay"),
            "evergreen": smeta.get("evergreen", True),
            "intentType": smeta.get("intentType", "비교·자격형"),
            "suggestSeeds": smeta.get("suggestSeeds", [readable[:10]]),
            "source": "curated_catalog",
        }
        catalog.append(entry)

    for exp in SEASONAL_EXPANSION_ITEMS:
        kw = str(exp.get("keyword") or "").strip()
        norm = normalize_key(kw)
        if not norm or norm in seen_norms:
            continue
        seen_norms.add(norm)
        entry = dict(exp)
        entry.setdefault("competition", "낮음 (시즌·고단가 SEO)")
        entry.setdefault("compLevel", "low")
        entry.setdefault("source", "curated_seasonal")
        catalog.append(entry)

    return catalog


BASE_28_TOPICS = [
  {
    "rank": 1,
    "keyword": "주택담보대출대환대출조건",
    "slug": "mortgage-refinance-fee-comparison",
    "category": "🏦 대출·금융",
    "cpcUsd": "$2.85",
    "cpcScore": 99,
    "cpcTier": "초고단가 S급",
    "ctrScore": 98,
    "badge": "중도상환수수료 0.6%대 인하",
    "searchVol": "94,200",
    "competition": "낮음 (구글 스니펫 공략)",
    "compLevel": "low",
    "adTriggers": [
      "주택담보대출 금리비교",
      "비대면 대환대출 한도조회",
      "중도상환수수료 계산기",
      "고정금리 갈아타기",
      "DSR 한도 산정"
    ],
    "hook": "은행권 주담대 중도상환수수료율 평균 1.4%→0.56~0.65% 인하 반영! 비대면 대환대출 인프라 1분 금리 비교 및 손익분기점 금리차 계산 공식",
    "heroPhotoKey": "ts_refinance_mortgage_home",
    "titles": [
      "주택담보대출 갈아타기 조건, 중도상환수수료 인하 후 손익분기점 따져보는 법",
      "아파트 주담대 대환 전 꼭 볼 숫자, 금리 0.5%p 낮출 때 실제 아끼는 이자 계산",
      "비대면 주택담보대출 갈아타기 4단계 순서와 스트레스 DSR 한도 주의할 점",
      "고정금리·변동금리 대환 타이밍, 3년 경과 수수료 면제일과 부대비용 비교",
      "주택담보대출 대환 심사가 막히는 흔한 이유 3가지와 조회 전 체크 포인트"
    ],
    "commaTags": "주택담보대출대환대출조건, 주담대갈아타기, 중도상환수수료계산, 비대면대환대출, 아파트담보대출금리비교, 고정금리변동금리, 스트레스DSR, 대출이자절감, 금융위원회대환대출, 부동산금융가이드",
    "metaDesc": "주택담보대출 대환대출 조건과 은행권 중도상환수수료율(0.56~0.65%) 인하 기준을 바탕으로 갈아타기 전 손익분기점 금리차 계산법과 비대면 신청 순서를 정리했습니다."
  },
  {
    "rank": 2,
    "keyword": "실손보험세대별차이4세대전환",
    "slug": "silson-insurance-generation-comparison",
    "category": "🛡️ 보험·환급",
    "cpcUsd": "$2.60",
    "cpcScore": 98,
    "cpcTier": "초고단가 S급",
    "ctrScore": 97,
    "badge": "1~5세대 비교 · 전환 50% 할인",
    "searchVol": "88,600",
    "competition": "낮음 (세대 비교표 강세)",
    "compLevel": "low",
    "adTriggers": [
      "실손의료보험 비교견적",
      "5세대 실손 전환 50% 할인",
      "비급여 도수치료 한도",
      "실손24 간편청구",
      "보험료 갱신 부담 줄이기"
    ],
    "hook": "1·2·3·4세대부터 2026년 출시 5세대 실손보험까지 자기부담금·비급여 한도 비교! 1·2세대 전환 시 3년간 보험료 50% 할인 혜택과 병원 이용량별 유불리 계산",
    "heroPhotoKey": "ts_silson_4th_gen_medical",
    "titles": [
      "실손보험 세대별 차이 쉽게 비교, 1·2세대 유지할까 4·5세대로 갈아탈까?",
      "2026년 5세대 실손보험 출시 후 달라진 점과 3년간 보험료 50% 전환 할인 조건",
      "실손의료보험 갱신 보험료가 부담될 때, 병원 이용 횟수로 따져보는 전환 손익분기점",
      "4·5세대 실손 전환 전 꼭 확인할 비급여 자기부담금·할증 기준과 6개월 내 철회 방법",
      "실손24 앱 무서류 간편 청구부터 세대별 보장 범위 차이까지 가입자 체크 포인트"
    ],
    "commaTags": "실손보험세대별차이, 5세대실손보험, 4세대실손보험전환, 실손전환50퍼센트할인, 실손보험갱신보험료, 1세대실손유지, 비급여자기부담금, 실손24청구, 의료실비비교, 손해보험협회공시",
    "metaDesc": "1·2·3·4세대와 2026년 출시된 5세대 실손보험의 급여·비급여 자기부담금 비율, 1·2세대 전환 시 3년간 50% 할인 제도, 병원비 지출액별 전환 유불리를 비교합니다."
  },
  {
    "rank": 3,
    "keyword": "신생아특례디딤돌버팀목대출",
    "slug": "newborn-special-housing-loan-guide",
    "category": "🏦 대출·금융",
    "cpcUsd": "$2.45",
    "cpcScore": 97,
    "cpcTier": "초고단가 S급",
    "ctrScore": 97,
    "badge": "맞벌이 2억 완화 · 저금리 대환",
    "searchVol": "79,400",
    "competition": "낮음 (정책금융 니치)",
    "compLevel": "low",
    "adTriggers": [
      "신생아 특례 구입자금대출",
      "버팀목 전세대출 한도",
      "기금e든든 자격조회",
      "기존 주담대 특례 대환",
      "순자산 가액 심사기준"
    ],
    "hook": "출산·입양 2년 내 가구 대상 구입자금 최대 4억 원·전세자금 최대 2.4~3억 원 저금리 지원! 맞벌이 연소득 2억 완화 기준과 기존 주담대 대환 순서",
    "heroPhotoKey": "newborn_housing_loan_kr",
    "titles": [
      "신생아 특례 디딤돌·버팀목 대출 자격 조건, 맞벌이 소득 기준과 한도 쉽게 정리",
      "출산 가구 저금리 내 집 마련! 신생아 특례대출 구입 한도(4억)와 기존 주담대 대환 방법",
      "기금e든든 신생아 특례대출 사후 자산심사에서 가산금리 피하는 순자산 계산법",
      "신생아 특례 매매(디딤돌)와 전세(버팀목) 한도·금리·추가 출산 연장 혜택 비교",
      "주택도시기금 신생아 특례대출 서류 준비부터 수탁은행 실행까지 4단계 진행 순서"
    ],
    "commaTags": "신생아특례대출조건, 신생아특례디딤돌대출, 신생아특례버팀목전세, 기금e든든신청, 출산가구주담대대환, 맞벌이소득2억기준, 순자산심사기준, 내집마련정책대출, 신혼출산금융지원, 저금리주택대출",
    "metaDesc": "출산 후 2년 이내 가구를 위한 신생아 특례 디딤돌(최대 4억) 및 버팀목 전세대출의 소득 요건(1.3억·맞벌이 2억), 순자산 기준, 기금e든든 신청 순서를 정리했습니다."
  },
  {
    "rank": 4,
    "keyword": "자동차보험다이렉트비교견적",
    "slug": "direct-auto-insurance-discount-riders",
    "category": "🛡️ 보험·환급",
    "cpcUsd": "$2.40",
    "cpcScore": 98,
    "cpcTier": "초고단가 S급",
    "ctrScore": 99,
    "badge": "오프라인 대비 평균 15~18% 절감",
    "searchVol": "142,000",
    "competition": "보통 (세부 특약 키워드 우위)",
    "compLevel": "mid",
    "adTriggers": [
      "다이렉트 자동차보험료 계산",
      "마일리지 주행거리 환급",
      "티맵 안전운전 할인특약",
      "자녀할인 블랙박스 특약",
      "보험다모아 비교조회"
    ],
    "hook": "설계사 수수료 없는 다이렉트 기본 할인(15~18%) + 주행거리 마일리지 환급 + 안전운전 점수(UBI)·첨단안전장치·자녀 특약 중복 세팅 요령",
    "heroPhotoKey": "ts_auto_insurance_direct",
    "titles": [
      "다이렉트 자동차보험 비교견적 내는 법, 전화 없이 보험다모아로 아끼는 현실 팁",
      "자동차보험 갱신 전 꼭 챙길 할인 특약, 주행거리 환급과 티맵 안전운전 점수 비교",
      "자동차보험료 아끼면서 보장은 든든하게! 자동차상해·대물 10억·물적할증 200만 원 세팅",
      "배우자·자녀 운전 경력 인정 등록부터 첨단안전장치 할인까지 놓치기 쉬운 항목들",
      "자동차보험 여러 곳 비교견적 조회하면 신용점수에 영향 있을까? 갱신 전 궁금증 정리"
    ],
    "commaTags": "자동차보험다이렉트비교견적, 다이렉트자동차보험갱신, 마일리지특약환급, 안전운전점수할인, 보험다모아자동차보험, 물적사고할증기준, 자동차보험경력인정, 자녀할인특약, 첨단안전장치할인, 차량유지비절약",
    "metaDesc": "다이렉트 자동차보험 비교견적 시 설계사 채널 대비 보험료를 줄이는 원리와 주행거리 마일리지, 안전운전 점수, 자동차상해·대물 10억 실전 담보 세팅법을 안내합니다."
  },
  {
    "rank": 5,
    "keyword": "국세청원클릭환급경정청구",
    "slug": "hometax-oneclick-5year-tax-refund",
    "category": "📑 세무·절세",
    "cpcUsd": "$2.35",
    "cpcScore": 97,
    "cpcTier": "초고단가 S급",
    "ctrScore": 98,
    "badge": "최근 5년 치 수수료 0원 환급",
    "searchVol": "118,400",
    "competition": "낮음 (공식 무료환급 블루오션)",
    "compLevel": "low",
    "adTriggers": [
      "종합소득세 5년 환급금 조회",
      "홈택스 원클릭 세금환급",
      "프리랜서 3.3% 기한후신고",
      "경정청구 수수료 무료",
      "부당공제 가산세 예방"
    ],
    "hook": "민간 세무앱 수수료(10~20%) 없이 국세청 홈택스 '원클릭 환급 신고'로 최근 5년 치 누락된 종합소득세·원천징수 환급금을 무료로 돌려받는 방법",
    "heroPhotoKey": "ts_tax_refund_hometax",
    "titles": [
      "국세청 원클릭 환급 신고 방법: 최근 5년 치 종합소득세 수수료 0원 조회 및 신청 절차",
      "민간 환급 플랫폼 수수료(10~20%) vs 홈택스 원클릭 무료 환급 비교 및 경정청구 기준",
      "3.3% 프리랜서·N잡러·퇴사자 놓친 세금 찾기: 기한후신고와 경정청구 차이점 분석",
      "세금 환급 신청 시 과다·중복 공제로 인한 가산세 폭탄 막는 사전 검증 3원칙",
      "홈택스·손택스 원클릭 세금환급 입금 소요 기간 및 지방소득세 자동 환급 확인법"
    ],
    "commaTags": "국세청원클릭환급, 종합소득세경정청구, 5년치세금환급조회, 홈택스원클릭신고, 프리랜서3.3환급, 기한후신고방법, 세금환급수수료무료, 지방소득세환급, 부양가족중복공제주의, 절세환급가이드",
    "metaDesc": "국세청 홈택스 원클릭 환급 신고 서비스를 이용해 수수료 0원으로 최대 5년 치 종합소득세 미수령 환급금을 조회·신청하는 4단계 절차와 과다공제 가산세 주의사항을 정리했습니다."
  },
  {
    "rank": 6,
    "keyword": "퇴직연금DC형DB형차이IRP",
    "slug": "retirement-pension-db-dc-irp-tax",
    "category": "🏦 대출·금융",
    "cpcUsd": "$2.25",
    "cpcScore": 96,
    "cpcTier": "초고단가 S급",
    "ctrScore": 96,
    "badge": "임금상승률 vs 운용수익률 공식",
    "searchVol": "82,300",
    "competition": "낮음 (금융 장문 SEO 강세)",
    "compLevel": "low",
    "adTriggers": [
      "개인형 IRP 수수료 무료 증권사",
      "퇴직연금 실물이전 비교",
      "연금저축 IRP 세액공제 900만",
      "퇴직소득세 30% 감면",
      "TDF ETF 포트폴리오"
    ],
    "hook": "DB형(확정급여) vs DC형(확정기여) 임금상승률 손익분기점 비교표와 퇴직연금 실물이전 제도·개인형 IRP 연 900만 원(최대 148.5만 원) 세액공제 전략",
    "heroPhotoKey": "ts_retirement_pension_irp",
    "titles": [
      "퇴직연금 DB형 DC형 차이 완벽 정리: 내 연봉 인상률에 따른 유불리 전환 기준표",
      "개인형 IRP 세액공제 연 900만 원 한도 계산법 및 퇴직금 연금 수령 시 절세율(30~40%)",
      "퇴직연금 실물이전(갈아타기) 제도 활용법: 은행·증권사 운용관리수수료 및 ETF 비교",
      "DB형에서 DC형 전환 전 반드시 확인해야 할 비가역성 원칙과 임금피크제 대비 전략",
      "연금저축펀드 600만 원 + IRP 300만 원 황금 배분 공식 및 중도인출 예외 사유 정리"
    ],
    "commaTags": "퇴직연금DB형DC형차이, 개인형IRP세액공제, 퇴직연금실물이전, 연금저축펀드비교, 임금피크제퇴직연금, 퇴직소득세절세, IRP운용수수료면제, 연말정산연금계좌, 노후자산관리, 금융감독원통합연금포털",
    "metaDesc": "퇴직연금 DB형(확정급여형)과 DC형(확정기여형)의 수익 구조를 임금상승률 기준으로 비교하고, 개인형 IRP 세액공제 한도(900만원)와 실물이전 활용 전략을 상세히 안내합니다."
  },
  {
    "rank": 7,
    "keyword": "전세보증보험가입조건HUG",
    "slug": "hug-hf-sgi-jeonse-deposit-insurance",
    "category": "🏦 대출·금융",
    "cpcUsd": "$2.15",
    "cpcScore": 95,
    "cpcTier": "초고단가 S급",
    "ctrScore": 96,
    "badge": "공시가격 126% 룰 · 3대 기관 비교",
    "searchVol": "96,500",
    "competition": "낮음 (법정 산식 스니펫)",
    "compLevel": "low",
    "adTriggers": [
      "전세보증금반환보증 보험료 계산",
      "HUG HF SGI 가입조건 비교",
      "보증료 지자체 최대 30만 지원",
      "안심전세앱 시세조회",
      "임대차 확정일자 대항력"
    ],
    "hook": "HUG(주택도시보증공사)·HF(한국주택금융공사)·SGI(서울보증) 3대 보증기관 가입 요건 비교! 공시가격 140%×전세가율 90%(=126%) 산식 및 지자체 보증료 환급",
    "heroPhotoKey": "ts_jeonse_hug_guarantee",
    "titles": [
      "전세보증보험 가입조건 총정리: HUG·HF·SGI 3대 보증기관 한도·보증료율 비교표",
      "빌라·아파트 전세보증보험 126% 기준 계산법: 공시가격과 선순위 채권 확인 공식",
      "전세보증금반환보증 신청 기한(계약기간 1/2 경과 전) 및 거절 사유 4가지 사전 점검",
      "전세보증보험 보증료 최대 30만 원 지원사업(청년·신혼·전연령) 정부24 환급 신청법",
      "계약서 작성 시 '보증보험 가입 불가 시 계약 무효·반환' 필수 특약 문구 작성 가이드"
    ],
    "commaTags": "전세보증보험가입조건, HUG전세보증금반환보증, HF전세지킴보증, SGI전세금보장신용보험, 공시가격126퍼센트계산, 전세보증료지원사업, 전세사기예방특약, 대항력확정일자, 안심전세앱, 임대차보증금보호",
    "metaDesc": "HUG·HF·SGI 3대 전세보증보험 가입 조건과 보증 한도, 공시가격 126%(140%×90%) 계산 산식, 신청 기한, 지자체 보증료 최대 30만원 지원금 신청 방법을 비교 정리했습니다."
  },
  {
    "rank": 8,
    "keyword": "중개형ISA계좌세제혜택",
    "slug": "brokerage-isa-account-tax-exemption",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.95",
    "cpcScore": 94,
    "cpcTier": "고단가 A+급",
    "ctrScore": 95,
    "badge": "손익통산 비과세 + 9.9% 분리과세",
    "searchVol": "91,000",
    "competition": "낮음 (절세 시뮬레이션)",
    "compLevel": "low",
    "adTriggers": [
      "중개형 ISA 수수료 우대 증권사",
      "서민형 ISA 비과세 한도",
      "국내상장 해외ETF 절세",
      "ISA 만기 연금저축 전환",
      "배당소득세 15.4% 면제"
    ],
    "hook": "일반 계좌 15.4% 배당·매매차익 과세 vs 중개형 ISA 손익통산 순이익 비과세 및 초과분 9.9% 분리과세! 3년 의무가입 후 연금계좌 이전 추가 세액공제(최대 300만 원)",
    "heroPhotoKey": "us_stock_tax_saving_kr",
    "titles": [
      "중개형 ISA 계좌 세제혜택 완벽 분석: 손익통산 비과세 한도와 9.9% 분리과세 계산법",
      "국내 상장 미국 S&P500·나스닥 ETF 투자 시 일반 계좌 vs 중개형 ISA 세금 비교표",
      "서민형·일반형 ISA 가입 자격 기준 및 금융소득종합과세 대상자 개설 제한 주의사항",
      "ISA 3년 만기 자금 연금저축·IRP 전환 시 최대 300만 원 추가 세액공제 활용 전략",
      "중개형 ISA 계좌 개설 전 증권사 수수료 비교 및 원금 납입 한도 내 중도인출 규정"
    ],
    "commaTags": "중개형ISA계좌세제혜택, 서민형ISA가입조건, ISA손익통산계산, 9.9분리과세, 국내상장해외ETF절세, ISA만기연금전환, 배당주절세계좌, 증권사ISA비교, 금융소득절세, 재테크필수통장",
    "metaDesc": "중개형 ISA 계좌의 손익통산 비과세 구조와 초과 수익 9.9% 저율 분리과세 혜택을 일반 주식계좌(15.4%)와 비교하고, 3년 만기 후 연금계좌 전환 세액공제 전략을 설명합니다."
  },
  {
    "rank": 9,
    "keyword": "노란우산공제소득공제한도",
    "slug": "yellow-umbrella-deduction-6million",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.90",
    "cpcScore": 93,
    "cpcTier": "고단가 A+급",
    "ctrScore": 94,
    "badge": "사업소득 구간별 최대 600만 공제",
    "searchVol": "68,400",
    "competition": "낮음 (자영업·프리랜서 타겟)",
    "compLevel": "low",
    "adTriggers": [
      "노란우산공제 절세 계산기",
      "소상공인 희망장려금 지원",
      "개인사업자 종합소득세 절세",
      "압류방지 공제금 복리이자",
      "프리랜서 노란우산 가입조건"
    ],
    "hook": "개인사업자·프리랜서 과세표준 구간별 연 최대 600만 원 소득공제(최대 절세 효과 수백만 원) + 지자체 월 1~3만 원 희망장려금 + 법정 압류방지 및 연복리 적립",
    "heroPhotoKey": "yellow_umbrella_tax",
    "titles": [
      "노란우산공제 소득공제 한도 계산표: 사업소득 구간별 연 최대 600만 원 절세 효과",
      "개인사업자·3.3% 프리랜서 노란우산공제 가입 조건 및 지자체 희망장려금 신청 방법",
      "노란우산공제 임의해약 시 기타소득세(16.5%) 원금 손실 주의! 폐업 공제금 수령 기준",
      "소상공인 노란우산공제 월 부금액 설정 전략과 무담보 공제계약 대출·압류방지 혜택",
      "종합소득세 신고 전 노란우산공제 일시납·선납 활용법 및 4단계 비대면 가입 절차"
    ],
    "commaTags": "노란우산공제소득공제한도, 소상공인노란우산혜택, 지자체희망장려금, 개인사업자종소세절세, 프리랜서노란우산가입, 노란우산중도해지세금, 폐업퇴직금마련, 중소기업중앙회공제, 압류방지통장, 사업자세금줄이기",
    "metaDesc": "개인사업자와 소상공인을 위한 노란우산공제의 과세표준 구간별 소득공제 한도(최대 600만원)와 절세 금액, 지자체 희망장려금 신청, 임의해지 시 세금 주의사항을 정리했습니다."
  },
  {
    "rank": 10,
    "keyword": "주택연금수령액계산가입조건",
    "slug": "hf-reverse-mortgage-monthly-payout",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.85",
    "cpcScore": 93,
    "cpcTier": "고단가 A+급",
    "ctrScore": 94,
    "badge": "부부 중 1명 만 55세 · 공시가 12억",
    "searchVol": "64,900",
    "competition": "낮음 (은퇴금융 고체류)",
    "compLevel": "low",
    "adTriggers": [
      "한국주택금융공사 예상연금 조회",
      "우대형 주택연금 20% 증액",
      "공시가격 12억 주택연금",
      "종신지급방식 정액형 비교",
      "부모님 노후연금 설계"
    ],
    "hook": "부부 중 1인 만 55세 이상·공시가격 합산 12억 원 이하 가입 가능! 연령·주택가격별 월 예상 수령액 구조와 우대형 주택연금(최대 20% 증액)·사후 정산 원칙",
    "heroPhotoKey": "housing_pension_home_kr",
    "titles": [
      "주택연금 수령액 계산 및 가입 조건: 공시가격 12억 기준 연령별 월 지급금 비교표",
      "한국주택금융공사(HF) 일반 주택연금 vs 우대형 주택연금(최대 20% 증액) 자격 분석",
      "주택연금 가입 후 집값이 오르거나 떨어지면 어떻게 될까? 사후 정산 및 상속 규정",
      "다주택자·주거용 오피스텔 주택연금 가입 가능 여부와 선순위 주담대 상환형 활용법",
      "HF 홈페이지 예상연금 조회부터 보증서 발급까지 주택연금 신청 4단계 가이드"
    ],
    "commaTags": "주택연금수령액계산, 주택연금가입조건, 한국주택금융공사주택연금, 공시가격12억기준, 우대형주택연금자격, 주택연금단점상속, 노후은퇴자금설계, 주담대상환용주택연금, 만55세연금신청, 부동산연금화가이드",
    "metaDesc": "한국주택금융공사(HF) 주택연금의 가입 연령(만 55세 이상), 공시가격 12억원 기준, 주택 가격 및 나이별 월 수령액 산정 구조와 우대형 증액·상속 정산 원칙을 안내합니다."
  },
  {
    "rank": 11,
    "keyword": "미국주식양도소득세손익통산",
    "slug": "us-stock-capital-gains-tax-250m",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.80",
    "cpcScore": 92,
    "cpcTier": "고단가 A+급",
    "ctrScore": 95,
    "badge": "연 250만 기본공제 · 결제일 T+1 주의",
    "searchVol": "103,500",
    "competition": "낮음 (연말·5월 시즌 폭발)",
    "compLevel": "low",
    "adTriggers": [
      "해외주식 양도세 무료 대행 증권사",
      "미국주식 손익통산 절세매도",
      "배우자 증여 이월과세 기준",
      "선입선출 이동평균법 차이",
      "양도소득금액 피부양자 탈락"
    ],
    "hook": "해외주식 연간 순수익 250만 원 기본공제 초과분 22% 과세! 12월 말 결제일(미국 T+1 기준) 마감일 확인법, 평가손실 종목 손익통산 매도, 증권사 무료 신고대행 활용",
    "heroPhotoKey": "ts_us_stock_capital_gain_tax",
    "titles": [
      "미국주식 양도소득세 250만 원 절세 공식: 연말 손익통산 매도 및 결제일(T+1) 기준표",
      "해외주식 양도소득세 22% 계산법: 증권사별 선입선출법 vs 이동평균법 세액 차이 비교",
      "미국주식 수익 실현 시 건강보험 피부양자 및 연말정산 부양가족 공제 탈락 기준 주의",
      "5월 해외주식 양도소득세 확정신고 방법: 증권사 무료 신고대행 vs 홈택스 직접 합산",
      "배우자 증여 공제(6억 원) 활용한 해외주식 절세 시 1년 보유 의무(이월과세) 체크리스트"
    ],
    "commaTags": "미국주식양도소득세, 해외주식손익통산, 양도세250만원공제, 미국주식결제일기준, 선입선출이동평균법, 해외주식양도세신고대행, 부양가족인적공제양도소득, 배우자주식증여절세, 서학개미세금가이드, 홈택스양도세신고",
    "metaDesc": "미국주식 등 해외주식 양도소득세 연간 250만원 기본공제와 초과분 22% 세율 계산법, 12월 말 T+1 결제일 기준 손익통산 매도 전략, 부양가족 공제 탈락 주의점을 정리했습니다."
  },
  {
    "rank": 12,
    "keyword": "청년주택드림청약통장전환",
    "slug": "youth-housing-dream-subscription-45",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.70",
    "cpcScore": 91,
    "cpcTier": "고단가 A급",
    "ctrScore": 94,
    "badge": "최고 연 4.5% · 비과세 + 소득공제",
    "searchVol": "76,200",
    "competition": "낮음 (청년 금융 고전환)",
    "compLevel": "low",
    "adTriggers": [
      "청년주택드림청약통장 전환 서류",
      "주택청약 연말정산 소득공제 300만",
      "청년주택드림대출 2.2% 연계",
      "무주택 세대주 비과세 신청",
      "수탁은행 모바일 전환"
    ],
    "hook": "만 19~34세(연소득 5천만 원 이하 무주택자) 최고 연 4.5% 금리 + 이자소득 500만 원 비과세 + 연 300만 원 한도 40% 소득공제! 기존 일반 청약통장 납입횟수 승계 전환법",
    "heroPhotoKey": "deposit_protection_bankbook",
    "titles": [
      "청년주택드림청약통장 전환 조건 및 혜택: 최고 연 4.5% 금리·비과세·소득공제 총정리",
      "기존 일반 주택청약 vs 청년주택드림청약통장 비교: 가입 기간·납입 인정회차 승계 기준",
      "청약 당첨 후 최저 연 2.2% 청년주택드림대출 연계 조건(1년 가입·1천만원 납입) 분석",
      "청년주택드림청약통장 전환 시 직전연도 소득확인증명서 발급 및 비과세 신청 주의사항",
      "수탁은행 모바일 앱 비대면 전환 신청부터 월 최대 100만 원 납입 활용 4단계 가이드"
    ],
    "commaTags": "청년주택드림청약통장전환, 청년청약통장금리4.5, 주택청약소득공제300만, 청년주택드림대출조건, 소득확인증명서발급, 청약통장납입횟수승계, 이자소득비과세500만, 무주택청년통장, 내집마련청약전략, 주택도시기금청약",
    "metaDesc": "만 19~34세 무주택 청년을 위한 청년주택드림청약통장의 전환 자격(소득 5천만원 이하), 최고 연 4.5% 금리, 비과세·소득공제 혜택, 기존 통장 회차 승계 절차를 정리했습니다."
  },
  {
    "rank": 13,
    "keyword": "건강보험료환급금본인부담상한제",
    "slug": "nhis-health-insurance-refund-cap",
    "category": "🛡️ 보험·환급",
    "cpcUsd": "$1.65",
    "cpcScore": 91,
    "cpcTier": "고단가 A급",
    "ctrScore": 96,
    "badge": "3년 소멸시효 · 공단 공식 무료조회",
    "searchVol": "109,200",
    "competition": "낮음 (환급 행동의도 최상)",
    "compLevel": "low",
    "adTriggers": [
      "국민건강보험공단 환급금 조회",
      "본인부담상한액 초과금 지급신청",
      "The건강보험 모바일 환급",
      "실손보험 본인부담상한제 공제",
      "과오납 보험료 계좌입금"
    ],
    "hook": "과오납 건강보험료 환급금과 연간 급여 의료비 상한 초과액을 돌려주는 본인부담상한제 환급금! 3년 소멸시효 전 The건강보험 앱 1분 조회 및 실손보험 중복 청구 주의점",
    "heroPhotoKey": "nhis_refund_mobile_kr",
    "titles": [
      "건강보험료 환급금 및 본인부담상한제 조회 방법: 3년 소멸 전 계좌 입금 신청 절차",
      "본인부담상한제 소득분위별 상한액 기준표와 비급여 제외 급여 항목 산정 방식 분석",
      "본인부담상한제 환급금 수령 시 실손의료보험 보험금 감액·환수 기준 필수 주의사항",
      "공단 사칭 스미싱 문자 구별법 및 정부24·The건강보험 공식 비대면 신청 4단계",
      "퇴사·이직·피부양자 자격 변동 후 발생하는 건강보험료 정산 과오납 환급 체크리스트"
    ],
    "commaTags": "건강보험료환급금조회, 본인부담상한제기준, 국민건강보험공단환급금, The건강보험앱신청, 의료비본인부담상한액, 실손보험본인부담상한제, 건보료과오납환급, 건강보험소멸시효3년, 병원비환급제도, 정부24미환급금찾기",
    "metaDesc": "국민건강보험공단의 건강보험료 과오납 환급금과 본인부담상한제 초과금의 대상 기준, 3년 소멸시효, The건강보험 비대면 입금 신청 절차 및 실손보험 중복 주의사항을 안내합니다."
  },
  {
    "rank": 14,
    "keyword": "연말정산부양가족인적공제기준",
    "slug": "2026-yearend-tax-dependent-deduction-guide",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.85",
    "cpcScore": 93,
    "cpcTier": "고단가 A+급",
    "ctrScore": 98,
    "badge": "2026 귀속 개정 · 소득금액 100만 룰",
    "searchVol": "148,600",
    "competition": "낮음 (2026 개정세법 스니펫)",
    "compLevel": "low",
    "adTriggers": [
      "연말정산 환급금 계산기",
      "개인형 IRP 세액공제 900만",
      "부모님 별거 부양가족 등록",
      "자녀세액공제 25만 55만",
      "경정청구 세금환급"
    ],
    "hook": "2026년 귀속 연말정산 부양가족 1인당 150만 원 기본공제 출생연도 기준(1966년 이전·2006년 이후) + 소득금액 100만 원 판정표 + 바뀐 자녀세액공제·카드한도 총정리",
    "heroPhotoKey": "ts_yearend_family_docs_1",
    "titles": [
      "2026년 귀속 연말정산 부양가족 인적공제 기준, 부모님·자녀 나이와 소득금액 100만 원 쉽게 따져보기",
      "따로 사는 부모님 연말정산 부양가족 등록 조건, 기초연금·국민연금 소득 기준과 동의 방법",
      "연말정산 부양가족 소득금액 100만 원과 총급여 500만 원 차이, 가산세 피하는 현실 체크 포인트",
      "올해 달라진 자녀세액공제 금액(25·55·95만 원)과 기본공제 탈락해도 챙기는 의료비·교육비",
      "홈택스·손택스 부모님 부양가족 간소화 자료제공 동의 방법과 세법상 장애인 추가공제 팁"
    ],
    "commaTags": "연말정산부양가족인적공제기준, 2026년귀속연말정산, 부양가족소득금액100만원, 부모님연말정산공제조건, 총급여500만원기준, 자녀세액공제2026, 경로우대추가공제, 간소화자료제공동의, 맞벌이부양가족몰아주기, 연말정산가산세예방",
    "metaDesc": "2026년 귀속 연말정산 부양가족 인적공제(1인당 150만원) 출생연도 기준과 연간 소득금액 100만원(근로소득만 총급여 500만원) 판정표, 달라진 자녀세액공제·카드 한도를 정리했습니다."
  },
  {
    "rank": 15,
    "keyword": "알뜰폰번호이동요금제비교",
    "slug": "mvno-self-usim-plan-comparison",
    "category": "📱 통신·생활비",
    "cpcUsd": "$1.55",
    "cpcScore": 90,
    "cpcTier": "고단가 A급",
    "ctrScore": 96,
    "badge": "동일 통신3사 망 · 월 3~4만 원 절감",
    "searchVol": "98,700",
    "competition": "낮음 (평생할인 vs 프로모션)",
    "compLevel": "low",
    "adTriggers": [
      "알뜰폰 허브 요금제 비교",
      "모두의요금제 무제한 특가",
      "편의점 원칩 셀프개통",
      "인터넷 알뜰폰 결합할인",
      "선택약정 위약금 조회"
    ],
    "hook": "SKT·KT·LGU+ 동일 통화품질 그대로 월 1~2만 원대 무제한! 7개월 한시 프로모션 vs 평생 할인 요금제 비교법 및 편의점 유심 5분 셀프개통 절차",
    "heroPhotoKey": "ts_mvno_usim_smartphone",
    "titles": [
      "알뜰폰 번호이동 요금제 비교 기준: 통신 3사 망 품질 차이와 평생할인 vs 특가 선택법",
      "편의점 유심 구매 후 5분 만에 끝내는 알뜰폰 셀프개통 4단계 및 번호이동 가능 시간",
      "알뜰폰 갈아타기 전 필수 체크! 기존 통신사 선택약정 할인반환금·인터넷 결합 유지 조건",
      "데이터 무제한(QOS 1Mbps·3Mbps·5Mbps) 속도별 유튜브·내비게이션 실사용 체감 비교표",
      "금융 인증·교통카드(NFC 유심)·소액결제까지 알뜰폰 개통 시 놓치기 쉬운 주의사항"
    ],
    "commaTags": "알뜰폰번호이동방법, 알뜰폰요금제비교, 알뜰폰셀프개통순서, 데이터무제한QOS속도, NFC유심교통카드, 알뜰폰인터넷결합할인, 통신비절약방법, 알뜰폰허브조회, 평생할인요금제, 자급제알뜰폰조합",
    "metaDesc": "통신 3사 망을 그대로 사용하는 알뜰폰 번호이동 요금제의 데이터 속도(1~5Mbps)별 비교표, 프로모션 기간 확인법, 기존 위약금 점검 및 5분 셀프개통 순서를 안내합니다."
  },
  {
    "rank": 16,
    "keyword": "국민내일배움카드국비지원신청",
    "slug": "hrd-naeilbaeum-card-training-grant",
    "category": "📱 통신·생활비",
    "cpcUsd": "$1.45",
    "cpcScore": 89,
    "cpcTier": "고단가 A급",
    "ctrScore": 94,
    "badge": "5년간 300~500만 원 훈련비 지원",
    "searchVol": "86,100",
    "competition": "낮음 (직장인·구직자 스테디)",
    "compLevel": "low",
    "adTriggers": [
      "고용24 국민내일배움카드 발급",
      "K-디지털 기초역량훈련",
      "국비지원 자격증 과정 조회",
      "훈련장려금 월 최대 11.6만",
      "재직자 국비지원 자부담률"
    ],
    "hook": "구직자·재직자·자영업자·대학생(3학년~) 5년간 기본 300만~최대 500만 원 국비 훈련비 지원! 고용24 온라인 발급 절차 및 훈련장려금 수령 요건",
    "heroPhotoKey": "res_naeil_card_app",
    "titles": [
      "국민내일배움카드 국비지원 신청 자격 총정리: 재직자·대학생 발급 기준 및 지원 한도",
      "고용24 국민내일배움카드 온라인 발급 4단계 절차 및 농협·신한 제휴카드 선택 기준",
      "내일배움카드 발급 제외 대상(공무원·고소득자 기준)과 수강 포기 시 패널티 차감 주의점",
      "국비지원 훈련비 자기부담률 계산법 및 월 최대 11만 6천 원 훈련장려금 수령 조건",
      "K-디지털 기초역량훈련 추가 50만 원 한도 활용법 및 유망 자격증 과정 검색 가이드"
    ],
    "commaTags": "국민내일배움카드신청, 국비지원자격증과정, 고용24내일배움카드, 직장인내일배움카드조건, 훈련장려금수령조건, K디지털기초역량훈련, 대학생내일배움카드, 직업훈련포털사용법, 자기계발지원금, 국비교육자부담률",
    "metaDesc": "고용24에서 신청하는 국민내일배움카드의 발급 자격(재직자·구직자·졸업까지 2년 이내 대학생), 5년간 300~500만원 지원 한도, 훈련장려금 조건 및 수강 패널티 주의사항을 정리했습니다."
  },
  {
    "keyword": "파킹통장금리비교예금자보호",
    "slug": "parking-account-cma-rate-comparison",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.75",
    "cpcTier": "고단가 A급",
    "badge": "예금자보호 1억 · 일복리 비교",
    "searchVol": "84,200",
    "hook": "예금자보호한도 1억 원 상향 적용 기준 시중·저축은행 파킹통장 vs 증권사 발행어음·RP형 CMA 금리 및 세후 이자 비교"
  },
  {
    "keyword": "고향사랑기부제10만원세액공제",
    "slug": "hometown-love-donation-tax-credit",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.45",
    "cpcTier": "고단가 A급",
    "badge": "10만 전액환급 · 20만 구간 44% 공제",
    "searchVol": "92,100",
    "hook": "연말정산 10만 원 기부 시 100% 전액 세액공제 + 2026년 확대된 10만 초과~20만 원 이하 44% 세액공제 및 30% 지역 답례품 수령 계산법"
  },
  {
    "keyword": "계약갱신청구권5%인상계산법",
    "slug": "lease-renewal-right-5percent-calc",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.55",
    "cpcTier": "고단가 A급",
    "badge": "만기 6~2개월 전 · 전환율 산식",
    "searchVol": "89,400",
    "hook": "주택임대차보호법 만기 6개월~2개월 전 문자 통보 효력 기준과 보증금·월세 5% 상한 및 법정 전월세전환율 계산표"
  },
  {
    "keyword": "배당주연말배당기준일확인법",
    "slug": "dividend-ex-date-lookup-seibro",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.75",
    "cpcTier": "고단가 A+급",
    "badge": "벚꽃배당 기업 조회 · 세이브로",
    "searchVol": "77,800",
    "hook": "12월 말 결산 배당 vs 내년 2~4월 이사회 정관 변경(선배당액 확정 후배당기준일) 기업 세이브로 구분 조회법"
  },
  {
    "keyword": "자동차세연납신청할인율위택스",
    "slug": "car-tax-annual-prepayment-wetax",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.50",
    "cpcTier": "고단가 A급",
    "badge": "1월 연납 공제 · 중도 매각 환급",
    "searchVol": "114,000",
    "hook": "위택스·이택스 1월 자동차세 연납 일시납부 세액공제율 계산과 카드사 무이자 혜택, 연도 중 폐차·매도 시 일할 환급 절차"
  },
  {
    "keyword": "숨은보험금찾기내보험찾아줌",
    "slug": "find-hidden-insurance-cont-or-kr",
    "category": "🛡️ 보험·환급",
    "cpcUsd": "$2.20",
    "cpcTier": "초고단가 S급",
    "badge": "중도·만기·휴면보험금 통합청구",
    "searchVol": "105,600",
    "hook": "생명·손해보험협회 내보험찾아줌(Zoom) 1분 통합조회로 잠자고 있는 중도배당·만기·휴면보험금 이자 구조 확인 후 청구"
  },
  {
    "keyword": "휴면예금찾아줌어카운트인포",
    "slug": "dormant-deposit-accountinfo-lookup",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.80",
    "cpcTier": "고단가 A+급",
    "badge": "장기 미사용 계좌 잔액 원클릭 이전",
    "searchVol": "99,300",
    "hook": "서민금융진흥원 휴면예금찾아줌 및 금융결제원 계좌정보통합관리(어카운트인포) 1년 이상 미사용 소액 계좌 잔액 회수"
  },
  {
    "keyword": "개인사업자부가가치세절세체크",
    "slug": "vat-deduction-checklist-business",
    "category": "📑 세무·절세",
    "cpcUsd": "$2.10",
    "cpcTier": "초고단가 S급",
    "badge": "매입세액 공제 vs 불공제 구분",
    "searchVol": "73,500",
    "hook": "일반과세자·간이과세자 부가가치세 신고 전 사업용 신용카드 홈택스 등록 및 차량·접대비 매입세액 불공제 구분 기준"
  },
  {
    "keyword": "인터넷약정만기재약정이동비교",
    "slug": "internet-tv-contract-renewal-guide",
    "category": "📱 통신·생활비",
    "cpcUsd": "$2.50",
    "cpcTier": "초고단가 S급",
    "badge": "3년 약정 만기 · 경품고시제 기준",
    "searchVol": "81,900",
    "hook": "초고속 인터넷·IPTV 3년 약정 만료 후 방치 시 손해! 통신사 이동 현금 사은품(경품고시제 상한) vs 기존 재약정 요금할인 손익 비교"
  },
  {
    "keyword": "신용점수올리는법KCB나이스차이",
    "slug": "raise-credit-score-kcb-nice-rules",
    "category": "🏦 대출·금융",
    "cpcUsd": "$1.95",
    "cpcTier": "고단가 A+급",
    "badge": "신용카드 한도소진율 30~50% 공식",
    "searchVol": "95,200",
    "hook": "대출 심사 직전 KCB(올크레딧)와 NICE(나이스지키미) 평가 가중치 차이 분석 및 비금융정보 등록·한도소진율 관리법"
  },
  {
    "keyword": "근로장려금반기정기신청자격",
    "slug": "eitc-eligibility-income-asset-limit",
    "category": "📑 세무·절세",
    "cpcUsd": "$1.60",
    "cpcTier": "고단가 A급",
    "badge": "단독·홑벌이·맞벌이 재산 2.4억 미만",
    "searchVol": "138,000",
    "hook": "국세청 근로·자녀장려금 가구 유형별 총소득 기준금액과 가구원 합산 재산 2억 4천만 원 미만(부채 미차감) 감액 구간 계산"
  },
  {
    "keyword": "전기요금한전에너지캐시백신청",
    "slug": "kepco-energy-cashback-discount-calc",
    "category": "📱 통신·생활비",
    "cpcUsd": "$1.35",
    "cpcTier": "고단가 A급",
    "badge": "절감률별 kWh당 최대 100원 차감",
    "searchVol": "88,100",
    "hook": "한국전력공사 주택용 에너지캐시백 직전 2개년 동월 평균 대비 3% 이상 절감 시 다음 달 전기요금 자동 차감 신청법"
  }
]

TISTORY_KEYWORD_CATALOG = build_tistory_keyword_catalog(BASE_28_TOPICS)
