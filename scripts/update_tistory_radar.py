#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tistory RSS archive + Google/Daum SEO trend collector, deduplicator, and scorer.

Zero external AI API calls — uses Python 3 standard library + free public RSS/Suggest feeds only.
Never modifies any Naver files (index.html, studio.html, live_posts.json, live_tistory_posts.json).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import email.utils
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Set, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import tistory_keyword_catalog as cat  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
DEFAULT_RSS_URL = "https://giraffe-choi.tistory.com/rss"
HTTP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

SCORING_FORMULA_DOC = {
    "trendScore": "0-25점 (구글 자동완성 +8, 다음 자동완성 +8, 동시출현 보너스 +3, 14일 이내 뉴스 +2~4, Google Trends KR +4)",
    "seasonScore": "0-25점 (당월 핵심 시즌 24점, 35일 내 마감임박 25점, 익월 임박 시즌 22점, 활성 시즌 17점, 상시 고수요 15점)",
    "intentScore": "0-20점 (문제해결/연봉·금액 구간 계산/예외·손익/중도해지 등 구체적 롱테일 의도)",
    "cpcScore": "0-20점 (애드센스 금융·보험·세무 예상 CPC 단가 환산)",
    "seoOpportunityScore": "0-10점 (신규 블로그 구글 1페이지 롱테일 경쟁우위·계산표/예외기준 적합도)",
}


def now_kst_from_arg(now_arg: Optional[str]) -> datetime.datetime:
    if now_arg:
        parsed = datetime.date.fromisoformat(now_arg.strip())
        return datetime.datetime(parsed.year, parsed.month, parsed.day, 12, 0, 0, tzinfo=KST)
    return datetime.datetime.now(KST)


def http_get_text(url: str, timeout: int = 7) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": HTTP_UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "ignore")


def parse_rfc_or_iso_date(raw_date: str) -> Optional[datetime.datetime]:
    s = str(raw_date or "").strip()
    if not s:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        return dt.astimezone(KST)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        return dt.astimezone(KST)
    except Exception:
        return None


def parse_tistory_rss_xml(xml_text: str) -> List[Dict[str, Any]]:
    """Parse Tistory RSS XML into clean entity-decoded 2026+ post records."""
    if not xml_text or "<rss" not in xml_text:
        return []
    root = ET.fromstring(xml_text)
    posts: List[Dict[str, Any]] = []
    for it in root.findall("./channel/item"):
        raw_title = it.findtext("title") or ""
        title = cat.decode_html_entities(raw_title)
        link = str(it.findtext("link") or "").strip().split("?")[0].rstrip("/")
        pub_date = str(it.findtext("pubDate") or "").strip()
        cats = [cat.decode_html_entities(c.text) for c in it.findall("category") if c.text]
        desc_raw = it.findtext("description") or ""
        desc_plain = cat.decode_html_entities(re.sub(r"<[^>]+>", " ", desc_raw))

        record: Dict[str, Any] = {
            "url": link,
            "title": title,
            "date": pub_date,
            "category": cats[0] if cats else "",
            "charLen": len(desc_plain),
        }
        if cat.is_legacy_tistory_post(record):
            continue

        record["normKey"] = cat.normalize_key(title)
        record["coreTokens"] = cat.extract_core_tokens(title)
        record["clusters"] = sorted(cat.detect_topic_clusters(title))
        record["source"] = "tistory_rss"
        posts.append(record)
    return posts


KNOWN_CLUSTER_USED_PHOTOS: Dict[str, List[str]] = {
    "mortgage_refinance": [
        "ts_refinance_mortgage_home",
        "mortgage_prepayment_fee_kr",
        "confirmed_date_lease_kr",
    ],
    "newborn_special_loan": [
        "newborn_housing_loan_kr",
    ],
    "auto_insurance_direct": [
        "ts_auto_insurance_direct",
        "parking_cma_bankbook_kr",
    ],
    "silson_gen_compare": [
        "ts_silson_4th_gen_medical",
        "nhis_refund_mobile_kr",
        "deposit_protection_bankbook",
    ],
    "hometax_oneclick_refund": [
        "ts_tax_refund_hometax",
        "ts_yearend_income_calc_2",
    ],
    "retirement_pension_db_dc": [
        "ts_retirement_pension_irp",
    ],
    "pension_savings_irp_900": [
        "ts_retirement_pension_irp",
    ],
    "jeonse_hug_guarantee": [
        "ts_jeonse_hug_guarantee",
    ],
    "mvno_number_porting": [
        "ts_mvno_usim_smartphone",
        "mvno_esim_saving_kr",
    ],
    "us_stock_capital_gain": [
        "ts_us_stock_capital_gain_tax",
        "dividend_stock_calendar_kr",
    ],
    "yearend_dependents": [
        "ts_yearend_family_docs_1",
        "ts_yearend_income_calc_2",
        "ts_yearend_parent_consent_3",
        "ts_yearend_tax_family_2026",
    ],
}


def _normalize_photo_key(raw: Any) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    if s.startswith("cc0:"):
        s = s[4:]
    if "/" in s:
        s = s.rsplit("/", 1)[-1]
    s = re.sub(r"\.(jpg|jpeg|png|webp)$", "", s, flags=re.I)
    return s.strip()


def _infer_photos_for_post(post: Dict[str, Any]) -> List[str]:
    found: List[str] = []
    seen: Set[str] = set()
    for raw in post.get("usedPhotos") or []:
        k = _normalize_photo_key(raw)
        if k and k not in seen:
            seen.add(k)
            found.append(k)
    for cl in post.get("clusters") or []:
        for k in KNOWN_CLUSTER_USED_PHOTOS.get(cl, []):
            if k not in seen:
                seen.add(k)
                found.append(k)
    # Also check catalog heroPhotoKey if post matches a catalog topic
    if not found:
        for item in cat.TISTORY_KEYWORD_CATALOG:
            is_hit, _, _ = cat.match_against_excluded(item, [post])
            if is_hit and item.get("heroPhotoKey"):
                hk = _normalize_photo_key(item.get("heroPhotoKey"))
                if hk and hk not in seen:
                    seen.add(hk)
                    found.append(hk)
                break
    return found


def sanitize_used_photo_entry(entry: Dict[str, Any], default_ts: str = "") -> Optional[Dict[str, Any]]:
    if isinstance(entry, str):
        pk = _normalize_photo_key(entry)
        if not pk:
            return None
        return {
            "photoKey": pk,
            "photoUrl": f"photos/{pk}.jpg",
            "postKeyword": "",
            "postTitle": "",
            "postUrl": "",
            "source": "legacy",
            "recordedAt": default_ts,
        }
    if not isinstance(entry, dict):
        return None
    pk = _normalize_photo_key(entry.get("photoKey") or entry.get("photoUrl") or entry.get("key") or entry.get("url"))
    if not pk:
        return None
    photo_url = str(entry.get("photoUrl") or entry.get("url") or f"photos/{pk}.jpg").strip()
    return {
        "photoKey": pk,
        "photoUrl": photo_url,
        "postKeyword": cat.decode_html_entities(entry.get("postKeyword") or ""),
        "postTitle": cat.decode_html_entities(entry.get("postTitle") or ""),
        "postUrl": str(entry.get("postUrl") or "").strip(),
        "source": str(entry.get("source") or "tistory_rss").strip(),
        "recordedAt": str(entry.get("recordedAt") or default_ts),
    }


def sanitize_post_record(p: Dict[str, Any], default_source: str = "tistory_rss") -> Optional[Dict[str, Any]]:
    title = cat.decode_html_entities(p.get("title") or "")
    url = str(p.get("url") or "").strip().split("?")[0].rstrip("/")
    category = cat.decode_html_entities(p.get("category") or "")
    date_str = str(p.get("date") or "").strip()
    if not title or not url:
        return None
    used_photos_clean: List[str] = []
    for raw_p in p.get("usedPhotos") or []:
        pk = _normalize_photo_key(raw_p)
        if pk and pk not in used_photos_clean:
            used_photos_clean.append(pk)
    rec: Dict[str, Any] = {
        "url": url,
        "title": title,
        "date": date_str,
        "category": category,
        "charLen": int(p.get("charLen") or 0),
        "normKey": cat.normalize_key(title),
        "coreTokens": cat.extract_core_tokens(title),
        "clusters": sorted(cat.detect_topic_clusters(title)),
        "source": p.get("source") or default_source,
        "firstSeenAt": p.get("firstSeenAt") or "",
    }
    if used_photos_clean:
        rec["usedPhotos"] = used_photos_clean
    if cat.is_legacy_tistory_post(rec):
        return None
    return rec


def sanitize_manual_entry(entry: Dict[str, Any], default_ts: str = "") -> Optional[Dict[str, Any]]:
    kw = cat.decode_html_entities(entry.get("keyword") or "")
    if not kw:
        return None
    readable = cat.decode_html_entities(entry.get("readableKeyword") or kw)
    reason = str(entry.get("reason") or "published").strip()
    if reason not in ("published", "deleted"):
        reason = "published"
    title = cat.decode_html_entities(entry.get("title") or "")
    combined = f"{kw} {readable} {title}"
    used_photos_clean: List[str] = []
    for raw_p in entry.get("usedPhotos") or []:
        pk = _normalize_photo_key(raw_p)
        if pk and pk not in used_photos_clean:
            used_photos_clean.append(pk)
    out: Dict[str, Any] = {
        "keyword": kw,
        "readableKeyword": readable,
        "normKey": cat.normalize_key(kw),
        "reason": reason,
        "title": title,
        "coreTokens": cat.extract_core_tokens(combined),
        "clusters": sorted(cat.detect_topic_clusters(combined)),
        "recordedAt": str(entry.get("recordedAt") or default_ts),
    }
    if used_photos_clean:
        out["usedPhotos"] = used_photos_clean
    return out


def _post_sort_key(p: Dict[str, Any]) -> Tuple[float, int]:
    dt = parse_rfc_or_iso_date(p.get("date") or "")
    ts = dt.timestamp() if dt else 0.0
    m = re.search(r"/(\d+)$", str(p.get("url") or ""))
    num = int(m.group(1)) if m else 0
    return (ts, num)


def load_and_update_published_state(
    published_file: str,
    live_tistory_file: str,
    rss_posts_fetched: List[Dict[str, Any]],
    now_kst: datetime.datetime,
    rss_url: str,
    add_excluded: Optional[str] = None,
    exclude_reason: str = "published",
    remove_excluded: Optional[str] = None,
    add_used_photos: Optional[str] = None,
) -> Tuple[Dict[str, Any], bool]:
    """Load published_tistory.json, merge RSS + live seed + CLI manual updates + usedPhotos WITHOUT overwriting history."""
    now_iso = now_kst.isoformat(timespec="seconds")
    existing: Dict[str, Any] = {}
    existed_on_disk = os.path.exists(published_file)
    if existed_on_disk:
        try:
            with open(published_file, "r", encoding="utf-8") as f:
                existing = json.load(f) or {}
        except Exception:
            existing = {}

    rss_by_url: Dict[str, Dict[str, Any]] = {}
    for p in existing.get("rssPosts") or []:
        clean = sanitize_post_record(p, default_source=p.get("source") or "archived")
        if clean:
            rss_by_url[clean["url"]] = clean

    # Read-only seed from live_tistory_posts.json (never modifies live_tistory_posts.json!)
    if live_tistory_file and os.path.exists(live_tistory_file):
        try:
            with open(live_tistory_file, "r", encoding="utf-8") as f:
                live_seed = json.load(f) or {}
            for p in live_seed.get("posts") or []:
                clean = sanitize_post_record(p, default_source="live_seed")
                if clean and clean["url"] not in rss_by_url:
                    clean["firstSeenAt"] = clean["firstSeenAt"] or now_iso
                    rss_by_url[clean["url"]] = clean
        except Exception:
            pass

    # Cumulatively merge newly fetched RSS posts (older archived posts are ALWAYS kept!)
    for p in rss_posts_fetched or []:
        clean = sanitize_post_record(p, default_source="tistory_rss")
        if not clean:
            continue
        prev = rss_by_url.get(clean["url"])
        if prev:
            clean["firstSeenAt"] = prev.get("firstSeenAt") or now_iso
            if prev.get("usedPhotos") and not clean.get("usedPhotos"):
                clean["usedPhotos"] = list(prev["usedPhotos"])
        else:
            clean["firstSeenAt"] = now_iso
        rss_by_url[clean["url"]] = clean

    merged_rss = sorted(rss_by_url.values(), key=_post_sort_key, reverse=True)

    # Manual exclusions ("발행완료" / "삭제")
    manual_by_norm: Dict[str, Dict[str, Any]] = {}
    for e in existing.get("manualExcluded") or []:
        clean_e = sanitize_manual_entry(e, default_ts=now_iso)
        if clean_e and clean_e["normKey"]:
            manual_by_norm[clean_e["normKey"]] = clean_e

    if remove_excluded:
        for raw in str(remove_excluded).split(","):
            rk = cat.normalize_key(raw)
            if rk in manual_by_norm:
                del manual_by_norm[rk]

    cli_used_photo_keys: List[str] = []
    if add_used_photos:
        for raw_pk in str(add_used_photos).split(","):
            pk = _normalize_photo_key(raw_pk)
            if pk and pk not in cli_used_photo_keys:
                cli_used_photo_keys.append(pk)

    if add_excluded:
        for raw in str(add_excluded).split(","):
            kw = cat.decode_html_entities(raw)
            if not kw:
                continue
            entry_payload: Dict[str, Any] = {
                "keyword": kw,
                "readableKeyword": kw,
                "reason": exclude_reason,
                "recordedAt": now_iso,
            }
            if exclude_reason == "published" and cli_used_photo_keys:
                entry_payload["usedPhotos"] = list(cli_used_photo_keys)
            entry = sanitize_manual_entry(entry_payload, default_ts=now_iso)
            if entry and entry["normKey"]:
                manual_by_norm[entry["normKey"]] = entry

    merged_manual = sorted(
        manual_by_norm.values(),
        key=lambda x: str(x.get("recordedAt") or ""),
        reverse=True,
    )

    # Permanent usedPhotos archive (cumulatively preserved across updates & RSS rollovers)
    used_photos_by_key: Dict[str, Dict[str, Any]] = {}
    for up in existing.get("usedPhotos") or []:
        clean_up = sanitize_used_photo_entry(up, default_ts=now_iso)
        if clean_up:
            used_photos_by_key[clean_up["photoKey"]] = clean_up

    # Link RSS-published posts to their used local photos
    for post in merged_rss:
        inferred = _infer_photos_for_post(post)
        if inferred:
            post["usedPhotos"] = inferred
            for pk in inferred:
                if pk not in used_photos_by_key:
                    used_photos_by_key[pk] = {
                        "photoKey": pk,
                        "photoUrl": f"photos/{pk}.jpg",
                        "postKeyword": post.get("normKey") or "",
                        "postTitle": post.get("title") or "",
                        "postUrl": post.get("url") or "",
                        "source": post.get("source") or "tistory_rss",
                        "recordedAt": post.get("firstSeenAt") or now_iso,
                    }

    # Link manual published exclusions to their used local photos
    for man in merged_manual:
        if man.get("reason") != "published":
            continue
        for pk in man.get("usedPhotos") or []:
            npk = _normalize_photo_key(pk)
            if npk and npk not in used_photos_by_key:
                used_photos_by_key[npk] = {
                    "photoKey": npk,
                    "photoUrl": f"photos/{npk}.jpg",
                    "postKeyword": man.get("keyword") or "",
                    "postTitle": man.get("title") or man.get("readableKeyword") or "",
                    "postUrl": "",
                    "source": "manual_published",
                    "recordedAt": man.get("recordedAt") or now_iso,
                }

    # Add explicit CLI --add-used-photos entries
    for pk in cli_used_photo_keys:
        if pk not in used_photos_by_key:
            used_photos_by_key[pk] = {
                "photoKey": pk,
                "photoUrl": f"photos/{pk}.jpg",
                "postKeyword": str(add_excluded or ""),
                "postTitle": "",
                "postUrl": "",
                "source": "cli_published",
                "recordedAt": now_iso,
            }

    merged_used_photos = sorted(
        used_photos_by_key.values(),
        key=lambda x: (str(x.get("recordedAt") or ""), str(x.get("photoKey") or "")),
        reverse=True,
    )

    old_rss_norm = json.dumps(existing.get("rssPosts") or [], ensure_ascii=False, sort_keys=True)
    new_rss_norm = json.dumps(merged_rss, ensure_ascii=False, sort_keys=True)
    old_man_norm = json.dumps(existing.get("manualExcluded") or [], ensure_ascii=False, sort_keys=True)
    new_man_norm = json.dumps(merged_manual, ensure_ascii=False, sort_keys=True)
    old_photo_norm = json.dumps(existing.get("usedPhotos") or [], ensure_ascii=False, sort_keys=True)
    new_photo_norm = json.dumps(merged_used_photos, ensure_ascii=False, sort_keys=True)
    changed = (
        (not existed_on_disk)
        or (old_rss_norm != new_rss_norm)
        or (old_man_norm != new_man_norm)
        or (old_photo_norm != new_photo_norm)
    )

    state = {
        "schemaVersion": 2,
        "blogUrl": "https://giraffe-choi.tistory.com",
        "rssUrl": rss_url,
        "updatedAt": now_iso if changed else (existing.get("updatedAt") or now_iso),
        "rssPosts": merged_rss,
        "manualExcluded": merged_manual,
        "usedPhotos": merged_used_photos,
    }
    return state, changed


def collect_trend_signals(now_kst: datetime.datetime, offline: bool = False) -> Dict[str, Any]:
    """Collect free public search & trend signals from Google Trends KR, Google News KR, Google/Daum Suggest."""
    signals: Dict[str, Any] = {
        "googleTrendsKr": [],
        "googleNewsRecent": [],
        "googleSuggest": [],
        "daumSuggest": [],
        "droppedTrends": [],
        "feedErrors": [],
    }
    if offline:
        return signals

    # 1. Google Trends KR RSS
    try:
        xml_raw = http_get_text("https://trends.google.com/trending/rss?geo=KR", timeout=7)
        root = ET.fromstring(xml_raw)
        for it in root.findall("./channel/item"):
            title = cat.decode_html_entities(it.findtext("title") or "")
            traffic = ""
            for child in it:
                if "approx_traffic" in child.tag and child.text:
                    traffic = child.text.strip()
            if not title:
                continue
            if cat.FINANCE_POLICY_DOMAIN_RE.search(title):
                signals["googleTrendsKr"].append({"term": title, "traffic": traffic})
            else:
                signals["droppedTrends"].append({"term": title, "reason": "금융·세무·보험·절약 비관련 실시간 트렌드"})
    except Exception as e:
        signals["feedErrors"].append(f"google_trends:{e}")

    # 2. Google News KR RSS (<= 14 days recent policy/finance/tax updates)
    news_queries = [
        "연말정산 OR 세액공제 OR 국세청 환급",
        "주택담보대출 대환 OR 실손보험 5세대 OR 자동차보험",
        "청년도약계좌 OR 국민연금 추납 OR 알뜰폰 요금제",
    ]
    seen_news: Set[str] = set()
    for q in news_queries:
        try:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=ko&gl=KR&ceid=KR:ko"
            xml_raw = http_get_text(url, timeout=7)
            root = ET.fromstring(xml_raw)
            for it in root.findall("./channel/item")[:15]:
                title = cat.decode_html_entities(it.findtext("title") or "")
                pub_raw = str(it.findtext("pubDate") or "")
                pub_dt = parse_rfc_or_iso_date(pub_raw)
                if not title or title in seen_news:
                    continue
                age_days = (now_kst.date() - pub_dt.date()).days if pub_dt else 99
                if age_days <= 14:
                    seen_news.add(title)
                    signals["googleNewsRecent"].append(
                        {
                            "title": title,
                            "ageDays": max(0, age_days),
                            "publishedAt": pub_dt.isoformat(timespec="seconds") if pub_dt else "",
                        }
                    )
        except Exception as e:
            signals["feedErrors"].append(f"google_news:{e}")

    # 3. Google Suggest (ko) & Daum Suggest concurrently for current seasonal + core seeds
    seeds = cat.get_seasonal_suggest_seeds(now_kst)
    seen_g: Set[str] = set()
    seen_d: Set[str] = set()

    def _fetch_seed_pair(seed: str) -> Tuple[List[str], List[str], List[str]]:
        g_list: List[str] = []
        d_list: List[str] = []
        errs: List[str] = []
        try:
            g_url = f"https://suggestqueries.google.com/complete/search?client=firefox&hl=ko&q={urllib.parse.quote(seed)}"
            g_data = json.loads(http_get_text(g_url, timeout=5))
            if isinstance(g_data, list) and len(g_data) >= 2 and isinstance(g_data[1], list):
                for item_s in g_data[1]:
                    clean_s = cat.decode_html_entities(item_s)
                    if clean_s:
                        g_list.append(clean_s)
        except Exception as e:
            errs.append(f"google_suggest({seed}):{e}")
        try:
            d_url = f"https://suggest.search.daum.net/sushi/pc/get?q={urllib.parse.quote(seed)}"
            d_data = json.loads(http_get_text(d_url, timeout=5))
            subkeys = d_data.get("subkeys") if isinstance(d_data, dict) else []
            if isinstance(subkeys, list):
                for item_s in subkeys:
                    val = item_s.get("keyword") if isinstance(item_s, dict) else item_s
                    clean_s = cat.decode_html_entities(val)
                    if clean_s:
                        d_list.append(clean_s)
        except Exception as e:
            errs.append(f"daum_suggest({seed}):{e}")
        return g_list, d_list, errs

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for g_list, d_list, errs in pool.map(_fetch_seed_pair, seeds):
            for x in g_list:
                if x not in seen_g:
                    seen_g.add(x)
                    signals["googleSuggest"].append(x)
            for x in d_list:
                if x not in seen_d:
                    seen_d.add(x)
                    signals["daumSuggest"].append(x)
            signals["feedErrors"].extend(errs)

    return signals


def infer_category_and_cpc(text: str) -> Tuple[str, str, str]:
    s = str(text or "")
    if re.search(r"보험|실손|실비|건강검진|피부양자|상한제|내보험찾아줌|운전자", s):
        return "🛡️ 보험·환급", "$2.10", "초고단가 S급"
    if re.search(r"대출|주담대|금리|대환|전세보증|파킹|청약|예금|적금|연금|퇴직연금|irp|주택연금|신용점수|계약갱신", s):
        return "🏦 대출·금융", "$2.05", "초고단가 S급"
    if re.search(r"세금|연말정산|부양가족|인적공제|간소화|소득공제|세액공제|환급|양도|종소세|원클릭|경정청구|배당|isa|기부제|노란우산|부가가치세|자동차세|장려금|월세|의료비", s):
        return "📑 세무·절세", "$1.90", "고단가 A+급"
    return "📱 통신·생활비", "$1.65", "고단가 A급"


def infer_target_and_intent(readable: str, hook: str = "") -> Tuple[str, str, str]:
    """Infer targetAudience, searchIntent, and longtailAngle from concrete query text."""
    s = cat.decode_html_entities(f"{readable} {hook}")
    if re.search(r"중도퇴사|이직|원천징수", s):
        target = "연도 중 이직·퇴사한 직장인"
    elif re.search(r"임금피크제", s):
        target = "임금피크제 앞둔 50대 직장인"
    elif re.search(r"피부양자|임의계속가입", s):
        target = "은퇴자·부모님 부양 직장인"
    elif re.search(r"실손|의료비|상한제", s):
        target = "병원비·실손보험 보유 가입자"
    elif re.search(r"전세|월세|계약갱신|청약", s):
        target = "전월세 세입자·무주택 청년"
    elif re.search(r"프리랜서|노란우산|개인사업자|부가가치세", s):
        target = "3.3% 프리랜서·소상공인"
    elif re.search(r"미국주식|해외주식|ISA|배당|IRP|연금저축", s):
        target = "절세 계좌·해외주식 투자자"
    elif re.search(r"알뜰폰|인터넷|자동차세|에어컨|실업급여", s):
        target = "고정비·생활비 아끼는 실사용자"
    else:
        target = "실제 조건·손익 따지는 금융 수요자"

    if re.search(r"중도해지|16\.5%|해지|추징", s):
        intent = "중도해지·손해방지"
    elif re.search(r"후회|철회|원복|부결|거절|실거주|동의\s*없이", s):
        intent = "예외·후회방지"
    elif re.search(r"탈락|가산세|과소신고|불이익|중복", s):
        intent = "예외·탈락방지"
    elif re.search(r"손익분기|손익|vs|차이|조기수령", s):
        intent = "비교·손익분기"
    elif re.search(r"황금비율|25%|연봉|100만|250만|300만|환급|공제", s):
        intent = "계산·환급"
    else:
        intent = "상황별 대처"

    angle = f"구체적 금액·예외 조건으로 1페이지를 노리는 롱테일 주제({intent})"
    return target, intent, angle


def make_english_slug(kw: str) -> str:
    pairs = [
        ("주택담보대출", "mortgage"), ("대환", "refinance"), ("실손", "silson"),
        ("자동차보험", "auto-insurance"), ("연말정산", "yearend-tax"), ("간소화", "simplify"),
        ("부양가족", "dependent"), ("월세", "monthly-rent"), ("세액공제", "tax-credit"),
        ("소득공제", "income-deduction"), ("퇴직연금", "retirement-pension"), ("국민연금", "national-pension"),
        ("연금저축", "pension-savings"), ("전세보증", "jeonse-guarantee"), ("청년도약계좌", "youth-leap"),
        ("청년주택드림", "youth-dream"), ("미국주식", "us-stock"), ("양도소득세", "capital-gain"),
        ("건강보험", "health-insurance"), ("피부양자", "dependent-health"), ("알뜰폰", "mvno"),
        ("근로장려금", "eitc"), ("자동차세", "car-tax"), ("파킹통장", "parking-account"),
        ("실업급여", "unemployment-benefit"), ("운전자보험", "driver-insurance"), ("임금피크제", "wage-peak"),
        ("임의계속가입", "nhis-voluntary"), ("중도퇴사", "midyear-resign"), ("중도해지", "early-cancel"),
    ]
    parts = [en for kr, en in pairs if kr in kw]
    if not parts:
        h = sum((i + 1) * ord(ch) for i, ch in enumerate(kw)) % 99999
        return f"kr-finance-longtail-{h}"
    return "-".join(parts[:3]) + "-longtail"


_GENERIC_SHARED_TOKENS = {
    "실손보험", "개인사업자", "자동차보험", "신용카드", "주택담보대출", "전세보증보험",
    "연금저축", "건강보험", "국민연금", "퇴직연금", "연말정산", "세액공제", "소득공제", "자동차세",
}


def _token_similarity_hit(cand_tokens: Set[str], cand_clusters: Set[str], query_text: str) -> bool:
    q_clusters = cat.detect_topic_clusters(query_text)
    if cand_clusters and q_clusters:
        return bool(cand_clusters & q_clusters)
    q_tokens = set(cat.extract_core_tokens(query_text))
    if not cand_tokens or not q_tokens:
        return False
    overlap = cand_tokens & q_tokens
    if len(overlap) >= 2:
        return True
    long_overlap = [t for t in overlap if len(t) >= 4 and t not in _GENERIC_SHARED_TOKENS]
    return len(long_overlap) >= 1 and len(q_tokens) <= 2


def match_trend_evidence(item: Dict[str, Any], signals: Dict[str, Any], now_kst: datetime.datetime) -> Dict[str, Any]:
    cand_text = f"{item.get('keyword', '')} {item.get('readableKeyword', '')}"
    cand_tokens = set(cat.extract_core_tokens(cand_text))
    cand_clusters = cat.detect_topic_clusters(cand_text)
    seed_norms = [cat.normalize_key(s) for s in (item.get("suggestSeeds") or []) if cat.normalize_key(s)]

    g_hits = [q for q in signals.get("googleSuggest", []) if _token_similarity_hit(cand_tokens, cand_clusters, q)]
    d_hits = [q for q in signals.get("daumSuggest", []) if _token_similarity_hit(cand_tokens, cand_clusters, q)]
    n_hits = [
        n for n in signals.get("googleNewsRecent", [])
        if len(cand_tokens & set(cat.extract_core_tokens(n.get("title", "")))) >= 2
        or bool(cand_clusters & cat.detect_topic_clusters(n.get("title", "")))
    ]
    t_hits = [
        t for t in signals.get("googleTrendsKr", [])
        if any(tk in t.get("term", "") or t.get("term", "") in cand_text for tk in cand_tokens if len(tk) >= 3)
    ]

    badges: List[str] = []

    def _find_suggest_match(queries: List[str]) -> Optional[str]:
        for q in queries:
            qn = cat.normalize_key(q)
            q_clusters = cat.detect_topic_clusters(q)
            if cand_clusters and q_clusters and not (cand_clusters & q_clusters):
                continue
            if any(sn in qn for sn in seed_norms):
                return q
        for q in queries:
            q_clusters = cat.detect_topic_clusters(q)
            if cand_clusters and q_clusters and not (cand_clusters & q_clusters):
                continue
            if any(len(tk) >= 4 and tk not in _GENERIC_SHARED_TOKENS and tk in q for tk in cand_tokens):
                return q
        return None

    if not g_hits and item.get("source") in ("curated_catalog", "curated_seasonal"):
        m_g = _find_suggest_match(signals.get("googleSuggest", []))
        if m_g:
            g_hits.append(m_g)
    if not d_hits and item.get("source") in ("curated_catalog", "curated_seasonal"):
        m_d = _find_suggest_match(signals.get("daumSuggest", []))
        if m_d:
            d_hits.append(m_d)
    if g_hits:
        badges.append(f"구글 자동완성({g_hits[0]})")
    if d_hits:
        badges.append(f"다음 자동완성({d_hits[0]})")
    if t_hits:
        badges.append(f"Google Trends KR({t_hits[0]['term']})")
    if n_hits:
        badges.append(f"최신뉴스 {len(n_hits)}건")

    return {
        "googleSuggestHits": g_hits[:3],
        "daumSuggestHits": d_hits[:3],
        "newsHits": [n["title"] for n in n_hits[:2]],
        "minNewsAgeDays": min((n.get("ageDays", 99) for n in n_hits), default=99),
        "googleTrendsHits": t_hits[:2],
        "badges": badges,
    }


def synthesize_live_suggest_candidates(
    existing_catalog: List[Dict[str, Any]],
    signals: Dict[str, Any],
    now_kst: datetime.datetime,
    max_discoveries: int = 5,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Promote high-intent long-tail Google+Daum Suggest queries; reject broad head terms."""
    freq_sources: Dict[str, Set[str]] = {}
    raw_by_norm: Dict[str, str] = {}

    for s in signals.get("googleSuggest", []):
        n = cat.normalize_key(s)
        if not n:
            continue
        raw_by_norm.setdefault(n, s)
        freq_sources.setdefault(n, set()).add("google")
    for s in signals.get("daumSuggest", []):
        n = cat.normalize_key(s)
        if not n:
            continue
        raw_by_norm.setdefault(n, s)
        freq_sources.setdefault(n, set()).add("daum")

    catalog_pseudo_excluded = [
        {
            "keyword": c["keyword"],
            "readableKeyword": c.get("readableKeyword", c["keyword"]),
            "title": " ".join(c.get("titles", [])[:1]),
            "normKey": cat.normalize_key(c["keyword"]),
            "coreTokens": cat.extract_core_tokens(f"{c['keyword']} {c.get('readableKeyword', '')}"),
            "clusters": sorted(cat.detect_topic_clusters(c["keyword"])),
        }
        for c in existing_catalog
    ]

    discovered: List[Dict[str, Any]] = []
    dropped_ambig: List[Dict[str, Any]] = []
    dropped_broad: List[Dict[str, Any]] = []

    ordered_norms = sorted(
        freq_sources.keys(),
        key=lambda k: (-len(freq_sources[k]), -len(raw_by_norm[k])),
    )

    for norm in ordered_norms:
        readable = raw_by_norm[norm]
        kw_compact = re.sub(r"\s+", "", readable)
        if len(norm) < 7:
            continue
        if re.search(r"(삼성전자|하이닉스|현대\s*엘리베이터|현대차|포스코|lg\s*전자|셀트리온|카카오\s*배당)", readable, re.I):
            dropped_ambig.append({"keyword": readable, "reason": "단일 개별종목 쿼리(일반 정보성 SEO 제외)", "source": "suggest"})
            continue
        is_bad, bad_reason = cat.check_intent_and_safety(readable)
        if is_bad:
            dropped_ambig.append({"keyword": readable, "reason": bad_reason, "source": "suggest"})
            continue

        is_broad, broad_reason = cat.check_broad_head_keyword(kw_compact, "", readable)
        if is_broad:
            dropped_broad.append({"keyword": readable, "reason": broad_reason, "source": "suggest"})
            continue

        fake_cand = {"keyword": kw_compact, "readableKeyword": readable, "titles": []}
        dup, _, _ = cat.match_against_excluded(fake_cand, catalog_pseudo_excluded)
        if dup:
            continue

        category, cpc_usd, cpc_tier = infer_category_and_cpc(readable)
        target_aud, search_intent, longtail_angle = infer_target_and_intent(readable)
        slug = make_english_slug(kw_compact)
        cur_m = now_kst.month
        cand_obj: Dict[str, Any] = {
            "keyword": kw_compact,
            "readableKeyword": readable,
            "slug": slug,
            "category": category,
            "cpcUsd": cpc_usd,
            "cpcTier": cpc_tier,
            "ctrScore": 95,
            "searchVol": "6,800" if len(freq_sources[norm]) == 2 else "4,200",
            "competition": "낮음 (구글 1페이지 롱테일 실시간 발굴)",
            "compLevel": "low",
            "badge": "구글·다음 롱테일 실수요" if len(freq_sources[norm]) == 2 else "롱테일 자동완성 발굴",
            "targetAudience": target_aud,
            "searchIntent": search_intent,
            "longtailAngle": longtail_angle,
            "intentType": search_intent,
            "isLongtail": True,
            "hook": f"'{readable}' 실제 조건별 계산 예시와 손해 보는 예외 기준, 문제 해결 순서를 정리한 롱테일 초안",
            "heroPhotoKey": "",
            "titles": [
                f"{readable}, 내 소득·상황에서 실제로 얼마 차이 날까? 계산 기준",
                f"{readable} 몰라서 손해 보거나 불리해지는 예외 조건 3가지",
                f"{readable} 비대면 조회·신청 순서와 꼭 확인할 현실 포인트",
                f"{readable} 조건별 유불리 비교, 전환·신청 전 체크 기준",
                f"{readable} 자주 묻는 예외 질문 3가지, 헷갈리는 부분만 정리",
            ],
            "commaTags": f"{kw_compact}, {readable}, {kw_compact}계산, {kw_compact}예외",
            "metaDesc": f"구체적인 검색 의도에 맞춘 {readable} 계산 예시, 불리한 예외 조건 및 실전 대처 순서를 정리했습니다.",
            "adTriggers": [f"{readable} 계산", f"{readable} 예외", "손익 비교"],
            "activeMonths": "all",
            "peakMonths": [cur_m] if re.search(r"연말정산|기부금|미리보기|간소화|자동차세|연납|건강검진|문화누리|부가가치세|임금피크제|퇴사", readable) else [],
            "evergreen": True,
            "source": "live_google_daum_suggest",
        }
        discovered.append(cand_obj)
        catalog_pseudo_excluded.append(
            {
                "keyword": kw_compact,
                "readableKeyword": readable,
                "title": "",
                "normKey": norm,
                "coreTokens": cat.extract_core_tokens(readable),
                "clusters": sorted(cat.detect_topic_clusters(readable)),
            }
        )
        if len(discovered) >= max_discoveries:
            break

    return discovered, dropped_ambig[:20], dropped_broad[:20]


def score_candidate(
    item: Dict[str, Any], evidence: Dict[str, Any], now_kst: datetime.datetime
) -> Tuple[int, Dict[str, int], str]:
    """Transparent 100-point Google/Daum Long-Tail SEO scoring function."""
    # 1. Trend & live search demand (0-25)
    t_score = 0
    g_cnt = len(evidence.get("googleSuggestHits") or [])
    d_cnt = len(evidence.get("daumSuggestHits") or [])
    if g_cnt > 0:
        t_score += 8
    if d_cnt > 0:
        t_score += 8
    if g_cnt > 0 and d_cnt > 0:
        t_score += 3
    min_age = evidence.get("minNewsAgeDays", 99)
    if min_age <= 7:
        t_score += 4
    elif min_age <= 14:
        t_score += 2
    if evidence.get("googleTrendsHits"):
        t_score += 4
    # Offline deterministic baseline boost when zero live feeds ran
    if g_cnt == 0 and d_cnt == 0:
        vol_int = int(re.sub(r"[^0-9]", "", str(item.get("searchVol") or "0")) or "0")
        if vol_int >= 8500 or vol_int >= 120000:
            t_score += 12
        elif vol_int >= 6500 or vol_int >= 90000:
            t_score += 10
        elif vol_int >= 5000:
            t_score += 8
        else:
            t_score += 6
    t_score = min(25, t_score)

    # 2. Seasonality & deadline proximity relative to now_kst (0-25)
    cur_m = now_kst.month
    next_m = (cur_m % 12) + 1
    peak_months = item.get("peakMonths") or []
    active_months = item.get("activeMonths", "all")

    imminent_days: Optional[int] = None
    exp = item.get("expiryMonthDay")
    if exp and len(exp) == 2:
        try:
            dline = datetime.date(now_kst.year, int(exp[0]), int(exp[1]))
            diff = (dline - now_kst.date()).days
            if 0 <= diff <= 35:
                imminent_days = diff
        except ValueError:
            pass

    if imminent_days is not None:
        s_score = 25
        season_label = f"⏰ {exp[0]}/{exp[1]} 마감 D-{imminent_days}"
    elif cur_m in peak_months:
        is_live_synth = item.get("source") == "live_google_daum_suggest"
        s_score = 21 if is_live_synth else 24
        season_label = f"🔥 {cur_m}월 실시간 시즌" if is_live_synth else f"🔥 {cur_m}월 핵심 시즌"
    elif next_m in peak_months:
        s_score = 22
        season_label = f"📅 {next_m}월 시즌 임박"
    elif active_months == "all" or (isinstance(active_months, list) and cur_m in active_months):
        s_score = 15 if item.get("evergreen", True) else 17
        season_label = "📌 상시 롱테일" if item.get("evergreen", True) else f"{cur_m}월 활성"
    else:
        s_score = 6
        season_label = "비수기"

    # 3. Search intent clarity: numeric calculation / exception / disadvantage / refund (0-20)
    kw_full = f"{item.get('readableKeyword', '')} {item.get('hook', '')} {item.get('longtailAngle', '')}"
    intent_score = 12
    if re.search(r"비교|차이|유불리|vs|황금비율|손익분기|손익", kw_full):
        intent_score += 3
    if re.search(r"환급|세액공제|소득공제|계산|절세|줄이|16\.5%|126%|100만|2,000만|300만|250만", kw_full):
        intent_score += 3
    if re.search(r"후회|철회|원복|탈락|부결|거절|추징|감액|예외|불리|불이익|가산세|임금피크제|중도퇴사|임의계속가입", kw_full):
        intent_score += 2
    if g_cnt > 0 and d_cnt > 0:
        intent_score += 1
    intent_score = min(20, intent_score)

    # 4. AdSense CPC value (0-20)
    m_cpc = re.search(r"[\d.]+", str(item.get("cpcUsd") or "1.50"))
    cpc_val = float(m_cpc.group(0)) if m_cpc else 1.50
    cpc_score = max(8, min(20, int(round((cpc_val - 0.5) * 8.5))))

    # 5. Google Page-1 Long-tail SEO opportunity (0-10)
    seo_opp = 6
    if item.get("compLevel") == "low":
        seo_opp += 2
    if not cat.check_broad_head_keyword(item.get("keyword", ""), "", item.get("readableKeyword", ""))[0]:
        seo_opp += 1
    if len(cat.extract_core_tokens(kw_full)) >= 4 or item.get("heroPhotoKey"):
        seo_opp += 1
    seo_opp = min(10, seo_opp)

    total = min(100, t_score + s_score + intent_score + cpc_score + seo_opp)
    breakdown = {
        "trendScore": t_score,
        "seasonScore": s_score,
        "intentScore": intent_score,
        "cpcScore": cpc_score,
        "seoOpportunityScore": seo_opp,
    }
    return total, breakdown, season_label


def run_pipeline(
    rss_url: str = DEFAULT_RSS_URL,
    published_file: str = os.path.join(REPO_DIR, "published_tistory.json"),
    live_tistory_file: str = os.path.join(REPO_DIR, "live_tistory_posts.json"),
    output_file: str = os.path.join(REPO_DIR, "tistory_radar_data.json"),
    add_excluded: Optional[str] = None,
    exclude_reason: str = "published",
    remove_excluded: Optional[str] = None,
    add_used_photos: Optional[str] = None,
    now_arg: Optional[str] = None,
    offline: bool = False,
    rss_xml_override: Optional[str] = None,
    signals_override: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    now_kst = now_kst_from_arg(now_arg)

    # Step 1: Fetch Tistory RSS (unless offline or overridden)
    rss_posts_fetched: List[Dict[str, Any]] = []
    rss_fetch_status = "offline" if offline else "ok"
    if rss_xml_override is not None:
        rss_posts_fetched = parse_tistory_rss_xml(rss_xml_override)
        rss_fetch_status = "override"
    elif not offline:
        try:
            rss_xml = http_get_text(rss_url, timeout=10)
            rss_posts_fetched = parse_tistory_rss_xml(rss_xml)
        except Exception as e:
            rss_fetch_status = f"error:{e}"

    published_state, _ = load_and_update_published_state(
        published_file=published_file,
        live_tistory_file=live_tistory_file,
        rss_posts_fetched=rss_posts_fetched,
        now_kst=now_kst,
        rss_url=rss_url,
        add_excluded=add_excluded,
        exclude_reason=exclude_reason,
        remove_excluded=remove_excluded,
        add_used_photos=add_used_photos,
    )

    with open(published_file, "w", encoding="utf-8") as f:
        json.dump(published_state, f, ensure_ascii=False, indent=2)

    # Combined permanent exclusion list (RSS archived + manual published/deleted)
    excluded_entries: List[Dict[str, Any]] = []
    for p in published_state["rssPosts"]:
        excluded_entries.append(
            {
                "keyword": p["title"],
                "title": p["title"],
                "readableKeyword": p["title"],
                "normKey": p["normKey"],
                "coreTokens": p["coreTokens"],
                "clusters": p["clusters"],
                "source": "rss_archived",
            }
        )
    for m in published_state["manualExcluded"]:
        excluded_entries.append(
            {
                "keyword": m["keyword"],
                "title": m.get("title") or "",
                "readableKeyword": m.get("readableKeyword") or m["keyword"],
                "normKey": m["normKey"],
                "coreTokens": m["coreTokens"],
                "clusters": m["clusters"],
                "source": f"manual:{m['reason']}",
            }
        )

    # Step 2: Collect Google/Daum trends & search suggest signals
    if signals_override is not None:
        signals = signals_override
    else:
        signals = collect_trend_signals(now_kst=now_kst, offline=offline)

    # Step 3: Build combined candidate pool (long-tail 28 + live Suggest discoveries)
    base_catalog = [dict(x) for x in cat.TISTORY_KEYWORD_CATALOG]
    discovered, dropped_suggest_noise, dropped_broad = synthesize_live_suggest_candidates(
        base_catalog, signals, now_kst
    )
    all_candidates = base_catalog + discovered

    # Step 4: Filter & Score
    dropped_audit: Dict[str, List[Dict[str, Any]]] = {
        "alreadyPublishedOrExcluded": [],
        "broadHeadKeywords": list(dropped_broad),
        "staleOrExpired": [],
        "ambiguousOrUnsafe": list(dropped_suggest_noise),
        "duplicateCandidates": [],
        "irrelevantTrends": signals.get("droppedTrends", [])[:15],
    }

    surviving: List[Dict[str, Any]] = []
    accepted_pseudo_excluded: List[Dict[str, Any]] = []

    prelim_scored: List[Dict[str, Any]] = []
    for cand in all_candidates:
        is_excl, match_type, matched_ref = cat.match_against_excluded(cand, excluded_entries)
        if is_excl:
            dropped_audit["alreadyPublishedOrExcluded"].append(
                {
                    "keyword": cand["keyword"],
                    "readableKeyword": cand.get("readableKeyword", cand["keyword"]),
                    "matchType": match_type,
                    "matchedRef": matched_ref,
                }
            )
            continue

        is_broad, broad_reason = cat.check_broad_head_keyword(
            cand.get("keyword", ""), cand.get("hook", ""), cand.get("readableKeyword", "")
        )
        if is_broad:
            dropped_audit["broadHeadKeywords"].append(
                {
                    "keyword": cand["keyword"],
                    "readableKeyword": cand.get("readableKeyword", cand["keyword"]),
                    "reason": broad_reason,
                }
            )
            continue

        is_stale, stale_reason = cat.check_stale_issue(cand, now_kst)
        if is_stale:
            dropped_audit["staleOrExpired"].append(
                {
                    "keyword": cand["keyword"],
                    "readableKeyword": cand.get("readableKeyword", cand["keyword"]),
                    "reason": stale_reason,
                }
            )
            continue

        is_bad, bad_reason = cat.check_intent_and_safety(
            cand.get("readableKeyword") or cand["keyword"], cand.get("hook", "")
        )
        if is_bad:
            dropped_audit["ambiguousOrUnsafe"].append(
                {
                    "keyword": cand["keyword"],
                    "readableKeyword": cand.get("readableKeyword", cand["keyword"]),
                    "reason": bad_reason,
                }
            )
            continue

        evidence = match_trend_evidence(cand, signals, now_kst)
        total_score, breakdown, season_label = score_candidate(cand, evidence, now_kst)

        item_out = dict(cand)
        if not item_out.get("targetAudience") or not item_out.get("searchIntent"):
            t_aud, s_int, lt_ang = infer_target_and_intent(
                item_out.get("readableKeyword") or item_out.get("keyword", ""),
                item_out.get("hook", ""),
            )
            item_out.setdefault("targetAudience", t_aud)
            item_out.setdefault("searchIntent", s_int)
            item_out.setdefault("longtailAngle", lt_ang)
        item_out["isLongtail"] = True
        item_out["seoScore"] = total_score
        item_out["scoreBreakdown"] = breakdown
        item_out["seasonLabel"] = season_label
        item_out["trendEvidence"] = evidence.get("badges", [])
        prelim_scored.append(item_out)

    prelim_scored.sort(
        key=lambda x: (
            -int(x.get("seoScore", 0)),
            0 if x.get("source") in ("curated_catalog", "curated_seasonal") else 1,
            -int((x.get("scoreBreakdown") or {}).get("seasonScore", 0)),
            -float(re.search(r"[\d.]+", str(x.get("cpcUsd", "1.5"))).group(0)),
            -int(re.sub(r"[^0-9]", "", str(x.get("searchVol", "0"))) or "0"),
        )
    )

    for cand in prelim_scored:
        is_dup, dup_type, dup_ref = cat.match_against_excluded(cand, accepted_pseudo_excluded)
        if is_dup:
            dropped_audit["duplicateCandidates"].append(
                {
                    "keyword": cand["keyword"],
                    "matchType": dup_type,
                    "matchedRef": dup_ref,
                }
            )
            continue
        accepted_pseudo_excluded.append(
            {
                "keyword": cand["keyword"],
                "readableKeyword": cand.get("readableKeyword", cand["keyword"]),
                "title": (cand.get("titles") or [""])[0],
                "normKey": cat.normalize_key(cand["keyword"]),
                "coreTokens": cat.extract_core_tokens(f"{cand['keyword']} {cand.get('readableKeyword', '')}"),
                "clusters": sorted(cat.detect_topic_clusters(cand["keyword"])),
            }
        )
        surviving.append(cand)

    final_keywords = surviving[:32]
    for idx, item in enumerate(final_keywords, 1):
        item["rank"] = idx

    used_photo_keys = sorted(
        {
            str(u.get("photoKey") or "").strip()
            for u in (published_state.get("usedPhotos") or [])
            if str(u.get("photoKey") or "").strip()
        }
    )

    radar_payload = {
        "schemaVersion": 2,
        "longtailMode": True,
        "recommendedPace": "1일 1포스팅 (주 4~5개 고품질 발행)",
        "generatedAt": now_kst.isoformat(timespec="seconds"),
        "nowKstDate": now_kst.date().isoformat(),
        "seasonWindow": f"{now_kst.year}년 {now_kst.month}월~{(now_kst.month % 12) + 1}월 구글 1페이지 롱테일 윈도우",
        "rssUrl": rss_url,
        "rssFetchStatus": rss_fetch_status,
        "externalAiApiUsed": False,
        "scoringFormula": SCORING_FORMULA_DOC,
        "excludedCount": {
            "rssArchived": len(published_state["rssPosts"]),
            "manualExcluded": len(published_state["manualExcluded"]),
            "total": len(excluded_entries),
            "usedPhotosArchived": len(used_photo_keys),
        },
        "usedPhotosSummary": {
            "count": len(used_photo_keys),
            "photoKeys": used_photo_keys,
        },
        "sourcesSummary": {
            "googleTrendsKrFinanceCount": len(signals.get("googleTrendsKr", [])),
            "googleNewsRecentCount": len(signals.get("googleNewsRecent", [])),
            "googleSuggestCount": len(signals.get("googleSuggest", [])),
            "daumSuggestCount": len(signals.get("daumSuggest", [])),
            "liveDiscoveredKept": sum(1 for x in final_keywords if x.get("source") == "live_google_daum_suggest"),
            "feedErrors": signals.get("feedErrors", []),
        },
        "keywords": final_keywords,
        "droppedAudit": dropped_audit,
    }

    def _semantic_snapshot(p: Dict[str, Any]) -> str:
        da = p.get("droppedAudit") or {}
        return json.dumps(
            {
                "longtailMode": p.get("longtailMode", False),
                "keywords": p.get("keywords") or [],
                "excludedCount": p.get("excludedCount") or {},
                "usedPhotosSummary": p.get("usedPhotosSummary") or {},
                "seasonWindow": p.get("seasonWindow") or "",
                "alreadyPublishedOrExcluded": da.get("alreadyPublishedOrExcluded") or [],
                "broadHeadKeywords": da.get("broadHeadKeywords") or [],
                "staleOrExpired": da.get("staleOrExpired") or [],
            },
            ensure_ascii=False,
            sort_keys=True,
        )

    should_write_output = True
    if os.path.exists(output_file):
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                prev_payload = json.load(f) or {}
            if _semantic_snapshot(prev_payload) == _semantic_snapshot(radar_payload):
                radar_payload["generatedAt"] = prev_payload.get("generatedAt") or radar_payload["generatedAt"]
                should_write_output = False
        except Exception:
            should_write_output = True

    if should_write_output:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(radar_payload, f, ensure_ascii=False, indent=2)

    return radar_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Update Tistory RSS archive and Google/Daum SEO keyword radar.")
    parser.add_argument("--rss-url", default=os.environ.get("TISTORY_RSS_URL", DEFAULT_RSS_URL))
    parser.add_argument("--published-file", default=os.path.join(REPO_DIR, "published_tistory.json"))
    parser.add_argument("--live-tistory-file", default=os.path.join(REPO_DIR, "live_tistory_posts.json"))
    parser.add_argument("--output-file", default=os.path.join(REPO_DIR, "tistory_radar_data.json"))
    parser.add_argument("--add-excluded", default=None, help="Comma-separated keywords to permanently exclude")
    parser.add_argument("--exclude-reason", choices=("published", "deleted"), default="published")
    parser.add_argument("--remove-excluded", default=None, help="Comma-separated keywords to un-exclude")
    parser.add_argument("--add-used-photos", default=None, help="Comma-separated photo keys/filenames to permanently block")
    parser.add_argument("--now", default=None, help="Override KST date (YYYY-MM-DD) for deterministic testing")
    parser.add_argument("--offline", action="store_true", help="Skip network requests")
    args = parser.parse_args()

    payload = run_pipeline(
        rss_url=args.rss_url,
        published_file=args.published_file,
        live_tistory_file=args.live_tistory_file,
        output_file=args.output_file,
        add_excluded=args.add_excluded,
        exclude_reason=args.exclude_reason,
        remove_excluded=args.remove_excluded,
        add_used_photos=args.add_used_photos,
        now_arg=args.now,
        offline=args.offline,
    )

    print(
        f"[update_tistory_radar] excluded={payload['excludedCount']['total']} "
        f"(rss={payload['excludedCount']['rssArchived']}, manual={payload['excludedCount']['manualExcluded']}, "
        f"usedPhotos={payload['excludedCount']['usedPhotosArchived']}) | "
        f"kept={len(payload['keywords'])} | dropped_excl={len(payload['droppedAudit']['alreadyPublishedOrExcluded'])}"
    )
    for kw in payload["keywords"][:8]:
        print(
            f"  #{kw['rank']:2d} [{kw['seoScore']:3d}점] {kw.get('readableKeyword') or kw['keyword']} "
            f"| {kw.get('seasonLabel')} | {', '.join(kw.get('trendEvidence') or ['카탈로그 기본'])}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
