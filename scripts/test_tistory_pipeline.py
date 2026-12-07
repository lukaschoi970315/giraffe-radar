#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Comprehensive verification suite for Tistory RSS archiving, permanent exclusion,
Google/Daum SEO scoring, tistory.html runtime behavior, and Naver non-interference.
"""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import tistory_keyword_catalog as cat  # noqa: E402
import update_tistory_radar as radar  # noqa: E402


SAMPLE_RSS_39_44 = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>기린이야기</title>
    <link>https://giraffe-choi.tistory.com/</link>
    <item>
      <title>퇴직연금 DB형 DC형 차이, 내 연봉 인상률에 따른 유불리 전환 기준표</title>
      <link>https://giraffe-choi.tistory.com/44</link>
      <category>대출·금융</category>
      <pubDate>Sun, 6 Dec 2026 14:34:15 +0900</pubDate>
      <description>퇴직연금 DB형과 DC형 비교 안내</description>
    </item>
    <item>
      <title>국세청 원클릭 환급 신고 방법: 최근 5년 치 종합소득세 수수료 0원 조회 및 신청 절차</title>
      <link>https://giraffe-choi.tistory.com/43</link>
      <category>세무·절세</category>
      <pubDate>Sat, 5 Dec 2026 13:30:48 +0900</pubDate>
      <description>국세청 원클릭 환급 방법</description>
    </item>
    <item>
      <title>실손보험 세대별 차이 쉽게 비교, 1&amp;middot;2세대 유지할까 4&amp;middot;5세대로 갈아탈까?</title>
      <link>https://giraffe-choi.tistory.com/42</link>
      <category>보험&amp;middot;환급</category>
      <pubDate>Fri, 4 Dec 2026 23:30:54 +0900</pubDate>
      <description>실손보험 세대별 차이</description>
    </item>
    <item>
      <title>다이렉트 자동차보험 비교견적 내는 법, 전화 없이 보험다모아로 아끼는 현실 팁</title>
      <link>https://giraffe-choi.tistory.com/41</link>
      <category>보험·환급</category>
      <pubDate>Fri, 4 Dec 2026 18:13:50 +0900</pubDate>
      <description>다이렉트 자동차보험</description>
    </item>
    <item>
      <title>신생아 특례 디딤돌&amp;middot;버팀목 대출 자격 조건, 맞벌이 소득 기준과 한도 쉽게 정리</title>
      <link>https://giraffe-choi.tistory.com/40</link>
      <category>대출&amp;middot;금융</category>
      <pubDate>Thu, 3 Dec 2026 13:05:59 +0900</pubDate>
      <description>신생아 특례 디딤돌 대출</description>
    </item>
    <item>
      <title>주택담보대출 갈아타기 조건, 중도상환수수료 인하 후 손익분기점 따져보는 법</title>
      <link>https://giraffe-choi.tistory.com/39</link>
      <category>대출·금융</category>
      <pubDate>Thu, 3 Dec 2026 00:15:42 +0900</pubDate>
      <description>주택담보대출 갈아타기</description>
    </item>
    <item>
      <title>The piano</title>
      <link>https://giraffe-choi.tistory.com/37</link>
      <category>기린의 일상</category>
      <pubDate>Sat, 10 Apr 2021 22:38:25 +0900</pubDate>
      <description>카페 후기</description>
    </item>
  </channel>
</rss>
"""

SAMPLE_RSS_ROLLED_45 = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>기린이야기</title>
    <link>https://giraffe-choi.tistory.com/</link>
    <item>
      <title>중개형 ISA 계좌 세제혜택, 손익통산 비과세와 9.9% 분리과세 계산법</title>
      <link>https://giraffe-choi.tistory.com/45</link>
      <category>세무·절세</category>
      <pubDate>Mon, 7 Dec 2026 10:15:00 +0900</pubDate>
      <description>중개형 ISA 계좌 비과세</description>
    </item>
  </channel>
</rss>
"""


class TistoryPipelineTests(unittest.TestCase):
    def test_html_entity_decoding(self):
        self.assertEqual(
            cat.decode_html_entities("신생아 특례 디딤돌&middot;버팀목 &amp;middot; &quot;기준&quot;"),
            '신생아 특례 디딤돌·버팀목 · "기준"',
        )
        parsed = radar.parse_tistory_rss_xml(SAMPLE_RSS_39_44)
        urls = [p["url"] for p in parsed]
        self.assertEqual(len(parsed), 6)
        self.assertNotIn("https://giraffe-choi.tistory.com/37", urls)
        titles_by_url = {p["url"]: p["title"] for p in parsed}
        self.assertIn("1·2세대", titles_by_url["https://giraffe-choi.tistory.com/42"])
        self.assertNotIn("&middot;", titles_by_url["https://giraffe-choi.tistory.com/40"])
        self.assertNotIn("&middot;", titles_by_url["https://giraffe-choi.tistory.com/42"])

    def test_rss_exclusion_and_rollover_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            pub_path = os.path.join(tmp, "published_tistory.json")
            out_path = os.path.join(tmp, "tistory_radar_data.json")
            payload1 = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            kept_kws_1 = {k["keyword"] for k in payload1["keywords"]}
            published_6 = {
                "주택담보대출대환대출조건",
                "실손보험세대별차이4세대전환",
                "신생아특례디딤돌버팀목대출",
                "자동차보험다이렉트비교견적",
                "국세청원클릭환급경정청구",
                "퇴직연금DC형DB형차이IRP",
            }
            self.assertTrue(kept_kws_1.isdisjoint(published_6), f"Published slipped through: {kept_kws_1 & published_6}")
            # Distinct long-tail follow-up guides MUST NOT be falsely blocked by /42, /44, /45
            self.assertIn("IRP중도해지기타소득세165%미공제납입금환급", kept_kws_1)
            self.assertIn("4세대실손전환후후회하는경우와6개월내철회조건", kept_kws_1)
            self.assertIn("임금피크제직전DC형전환시점퇴직금손해계산기준", kept_kws_1)

            # Simulate RSS rollover: feed now returns ONLY /45 (39~44 scrolled off feed limit)
            payload2 = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                now_arg="2026-12-07",
                offline=True,
                rss_xml_override=SAMPLE_RSS_ROLLED_45,
            )
            with open(pub_path, encoding="utf-8") as f:
                pub_saved = json.load(f)
            saved_urls = {p["url"] for p in pub_saved["rssPosts"]}
            for post_id in range(39, 46):
                self.assertIn(f"https://giraffe-choi.tistory.com/{post_id}", saved_urls)

            kept_kws_2 = {k["keyword"] for k in payload2["keywords"]}
            self.assertTrue(kept_kws_2.isdisjoint(published_6 | {"중개형ISA계좌세제혜택"}))

    def test_manual_exclusion_and_similar_variant_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            pub_path = os.path.join(tmp, "published_tistory.json")
            out_path = os.path.join(tmp, "tistory_radar_data.json")
            radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                add_excluded="연말정산부모님인적공제소득100만원연금계산",
                exclude_reason="published",
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            # Add a second deleted item + inject similar live Suggest variants & broad head terms
            signals = {
                "googleTrendsKr": [],
                "googleNewsRecent": [],
                "googleSuggest": [
                    "연말정산 부모님 인적공제 요건",
                    "알뜰폰 프로모션 종료 후 요금 폭탄",
                    "연말정산 영어로",
                    "토렌트 무료 다운로드",
                    "실손보험 세대별 차이",
                    "퇴직연금 DB형 DC형 차이",
                    "연말정산 미리보기 12월 카드공제 25% 초과",
                ],
                "daumSuggest": [
                    "연말정산 부모님 소득금액 100만원 기준",
                    "알뜰폰 번호이동 90일 유지기간",
                    "연말정산 미리보기 12월 카드공제 25% 초과",
                    "실손보험 세대별 차이",
                ],
                "droppedTrends": [],
                "feedErrors": [],
            }
            payload = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                add_excluded="알뜰폰번호이동프로모션종료후요금폭탄피하는유지기간계산",
                exclude_reason="deleted",
                now_arg="2026-12-06",
                offline=False,
                rss_xml_override=SAMPLE_RSS_39_44,
                signals_override=signals,
            )
            kept_kws = {k["keyword"] for k in payload["keywords"]}
            self.assertNotIn("연말정산부모님인적공제소득100만원연금계산", kept_kws)
            self.assertNotIn("알뜰폰번호이동프로모션종료후요금폭탄피하는유지기간계산", kept_kws)
            for k in kept_kws:
                self.assertFalse("부모님" in k and "인적공제" in k, f"Lookalike slipped through: {k}")
                self.assertFalse("알뜰폰" in k and "프로모션" in k, f"Lookalike slipped through: {k}")
            # Concrete long-tail cross-platform discovery should survive
            self.assertTrue(any("미리보기" in k and "25%" in k for k in kept_kws), f"Longtail discovery missing: {kept_kws}")
            # Broad head queries should be in droppedAudit.broadHeadKeywords
            broad_kws = {x["keyword"] for x in payload["droppedAudit"].get("broadHeadKeywords", [])}
            self.assertIn("실손보험 세대별 차이", broad_kws)
            self.assertIn("퇴직연금 DB형 DC형 차이", broad_kws)
            # Ambiguous/unsafe queries should be in droppedAudit.ambiguousOrUnsafe
            ambig_kws = {x["keyword"] for x in payload["droppedAudit"]["ambiguousOrUnsafe"]}
            self.assertIn("연말정산 영어로", ambig_kws)
            self.assertIn("토렌트 무료 다운로드", ambig_kws)

    def test_stale_and_seasonality_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            pub_path = os.path.join(tmp, "published_tistory.json")
            out_path = os.path.join(tmp, "tistory_radar_data.json")
            dec_now = datetime.datetime(2026, 12, 6, 12, 0, tzinfo=radar.KST)
            self.assertTrue(cat.check_stale_issue({"keyword": "2024년연말정산변경", "evergreen": True}, dec_now)[0])
            self.assertTrue(cat.check_intent_and_safety("아이돌 열애설")[0])
            self.assertTrue(cat.check_intent_and_safety("연말정산 영어로")[0])

            payload_dec = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            stale_kws = {x["keyword"] for x in payload_dec["droppedAudit"]["staleOrExpired"]}
            self.assertIn("프리랜서종합소득세5월단순경비율기준경비율세금차이", stale_kws)
            self.assertIn("여름철에어컨전기요금누진세450kWh구간돌파시요금폭탄계산", stale_kws)

            # In May 2026, May freelancer long-tail topic MUST become active and NOT stale!
            payload_may = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                now_arg="2026-05-10",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            may_kept = {k["keyword"] for k in payload_may["keywords"]}
            self.assertIn("프리랜서종합소득세5월단순경비율기준경비율세금차이", may_kept)

    def test_tistory_html_headless_runtime_and_entity_fix(self):
        node_test = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync('REPOSITORY_TISTORY_HTML', 'utf8');
const scripts = [...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);

const domNodes = new Map();
function makeNode(id = '') {
  const n = {
    id,
    innerHTML: '',
    textContent: '',
    value: '',
    checked: false,
    disabled: false,
    className: '',
    style: {},
    dataset: {},
    classList: {
      _set: new Set(),
      add(c) { this._set.add(c); },
      remove(c) { this._set.delete(c); },
      toggle(c, f) { if (f === undefined) { this._set.has(c) ? this._set.delete(c) : this._set.add(c); } else if (f) this._set.add(c); else this._set.delete(c); },
      contains(c) { return this._set.has(c); }
    },
    addEventListener() {},
    scrollIntoView() {},
    select() {},
    focus() {},
    click() {}
  };
  return n;
}
const ids = [
  'sidebar-kw-list','sidebar-fresh-count','sidebar-excluded-count','sidebar-restore-btn','sidebar-seed-input',
  'nav-current-kw','writer-active-kw','writer-active-cpc','writer-active-cat','writer-active-target','writer-active-intent','writer-naver-status',
  'personal-note-input','preview-h1-title','blog-preview-wrapper','adsense-safety-live-banner',
  'titles-container','seo-meta-container','tistory-photo-dock','cluster-next-box','quick-seed-row',
  'radar-grid','radar-search-input','radar-sort-select','schedule-start-input','schedule-interval-select',
  'schedule-queue-list','sim-visitors','sim-pv','sim-rpm','sim-result-bar','top-sync-pill',
  'conv-naver-count','conv-naver-list','ts-font-select','status-badge','toast-popup','btn-toggle-human-guides',
  'radar-season-badge','hist-rss-count','hist-manual-count','hist-rss-list','hist-manual-list',
  'hist-gh-pat','excluded-history-modal','set-ts-post-title','set-ts-post-url','my-ts-links-list',
  'discovered-cpc-box','discovered-cpc-grid','discovery-seed-input','discovery-cat-select'
];
for (const id of ids) domNodes.set(id, makeNode(id));

const store = {};
const ctx = {
  console,
  setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
  localStorage: {
    getItem: k => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: k => { delete store[k]; }
  },
  navigator: { clipboard: { writeText: async () => {} }, userAgent: 'node' },
  location: { search: '', href: 'https://lukaschoi970315.github.io/giraffe-radar/tistory.html', hostname: 'lukaschoi970315.github.io' },
  fetch: async () => ({ ok: false, json: async () => ({}), text: async () => '' }),
  URLSearchParams, Date, Math, JSON, Promise, Blob: function () {}, ClipboardItem: function () {},
  URL: { createObjectURL: () => 'blob:x' },
  Image: function () { return makeNode(); }, FileReader: function () {}
};
ctx.window = ctx;
ctx.document = {
  readyState: 'complete',
  hidden: false,
  getElementById: id => domNodes.get(id) || null,
  querySelector: () => null,
  querySelectorAll: () => [],
  createElement: () => makeNode(),
  addEventListener() {},
  body: makeNode('body'),
  head: makeNode('head'),
  execCommand: () => true
};
vm.createContext(ctx);
for (const s of scripts) vm.runInContext(s, ctx);

// 1. Check entity decoding helper
assert.strictEqual(ctx.decodeHtmlEntities('신생아 특례 디딤돌&middot;버팀목'), '신생아 특례 디딤돌·버팀목');
assert.strictEqual(ctx.decodeHtmlEntities('1&amp;middot;2세대'), '1·2세대');

// 2. Assert initial currentItem & all rendered UI queues exclude /39~/44
const pub6 = ['주택담보대출대환대출조건','실손보험세대별차이4세대전환','신생아특례디딤돌버팀목대출','자동차보험다이렉트비교견적','국세청원클릭환급경정청구','퇴직연금DC형DB형차이IRP'];
const initKw = vm.runInContext('currentItem && currentItem.keyword', ctx);
assert(initKw && !pub6.includes(initKw), 'Initial keyword must not be already published: ' + initKw);

const sbHtml = domNodes.get('sidebar-kw-list').innerHTML;
const chipHtml = domNodes.get('quick-seed-row').innerHTML;
ctx.renderRadarGrid();
const radarHtml = domNodes.get('radar-grid').innerHTML;
ctx.renderTistorySchedule();
const schedHtml = domNodes.get('schedule-queue-list').innerHTML;

for (const k of pub6) {
  assert(!sbHtml.includes(k), 'Sidebar leaked published key: ' + k);
  assert(!chipHtml.includes(k), 'Quick chip leaked published key: ' + k);
  assert(!radarHtml.includes(k), 'Radar leaked published key: ' + k);
  assert(!schedHtml.includes(k), 'Schedule leaked published key: ' + k);
}
assert(!sbHtml.includes('&middot;') && !radarHtml.includes('&amp;middot;'), 'Raw entity leaked in UI');

// 3. Assert adding internal link (myPosts) immediately excludes matching long-tail topic & decodes title
domNodes.get('set-ts-post-title').value = '월세 세액공제 조건과 현금영수증&middot;경정청구 방법';
domNodes.get('set-ts-post-url').value = 'https://giraffe-choi.tistory.com/46';
ctx.addMyTistoryInternalLink();
assert.strictEqual(ctx.isTistoryExcluded('연말정산월세세액공제집주인동의없이현금영수증신청'), true, 'Internal link topic must be excluded');
assert(!domNodes.get('sidebar-kw-list').innerHTML.includes('연말정산월세세액공제집주인동의없이현금영수증신청'));
assert(!domNodes.get('my-ts-links-list').innerHTML.includes('&amp;middot;') && !domNodes.get('my-ts-links-list').innerHTML.includes('영수증&middot;'));

// 4. Assert manual delete persists across fresh RUNTIME_RADAR_DATA reloads and blocks similar lookalikes
ctx.markTistoryExcluded('자동차세1월연납할인율vs파킹통장금리실제손익과중도매도환급', 'deleted');
assert.strictEqual(ctx.isTistoryExcluded('자동차세1월연납할인율vs파킹통장금리실제손익과중도매도환급'), true);
assert.strictEqual(ctx.isTistoryExcluded('자동차세 1월 연납 할인율 비교'), true);
vm.runInContext("RUNTIME_RADAR_DATA = JSON.parse(JSON.stringify(RUNTIME_RADAR_DATA)); refreshAllQueuesAfterExclusion();", ctx);
assert(!domNodes.get('sidebar-kw-list').innerHTML.includes('자동차세1월연납할인율vs파킹통장금리실제손익과중도매도환급'));
assert(!domNodes.get('radar-grid').innerHTML.includes('자동차세1월연납할인율vs파킹통장금리실제손익과중도매도환급'));

// 5. Assert internal links box HTML decodes entities even if myPosts held encoded title
domNodes.get('set-ts-post-title').value = '실손보험 세대별 1&amp;middot;2세대 vs 4&amp;middot;5세대';
domNodes.get('set-ts-post-url').value = 'https://giraffe-choi.tistory.com/47';
ctx.addMyTistoryInternalLink();
const boxHtml = vm.runInContext("buildTistoryInternalLinksBoxHtml({keyword:'건강보험피부양자탈락기준소득2000만원재산54억예외계산', category:'🛡️ 보험·환급'})", ctx);
assert(boxHtml.includes('1·2세대') && !boxHtml.includes('&amp;middot;') && !boxHtml.includes('1&middot;2'), 'Internal links box HTML leaked entity: ' + boxHtml);

console.log('NODE_TISTORY_RUNTIME_OK initKw=' + initKw);
""".replace("REPOSITORY_TISTORY_HTML", os.path.join(REPO_DIR, "tistory.html"))

        proc = subprocess.run(["node", "-e", node_test], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=f"Node runtime test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("NODE_TISTORY_RUNTIME_OK", proc.stdout)

    def test_naver_files_untouched_and_zero_external_ai_api(self):
        naver_files = [
            "index.html",
            "studio.html",
            "live_posts.json",
            "live_tistory_posts.json",
            ".github/workflows/sync-naver-blog.yml",
        ]
        proc = subprocess.run(
            ["git", "diff", "--name-only", "HEAD", "--", *naver_files],
            cwd=REPO_DIR,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(proc.stdout.strip(), "", f"Naver files were modified: {proc.stdout}")

        with open(os.path.join(REPO_DIR, ".github/workflows/sync-tistory-radar.yml"), encoding="utf-8") as f:
            wf = f.read()
        self.assertIn("cron: '0 23,11 * * *'", wf)
        self.assertNotIn("0 */3 * * *", wf)
        self.assertIn("workflow_dispatch:", wf)
        self.assertIn("https://giraffe-choi.tistory.com/rss", wf)
        with open(os.path.join(REPO_DIR, "tistory_radar_data.json"), encoding="utf-8") as f:
            radar_json = json.load(f)
        self.assertFalse(radar_json.get("externalAiApiUsed", True))
        self.assertTrue(radar_json.get("longtailMode", False))

    def test_photo_zero_duplication_swap_and_persistence(self):
        # 1. Python persistence of usedPhotos across RSS rollover and CLI --add-used-photos
        with tempfile.TemporaryDirectory() as tmpdir:
            pub_file = os.path.join(tmpdir, "published_tistory.json")
            out_file = os.path.join(tmpdir, "tistory_radar_data.json")
            empty_live = os.path.join(tmpdir, "empty_live.json")
            with open(empty_live, "w", encoding="utf-8") as f:
                json.dump({"posts": []}, f)

            radar.run_pipeline(
                published_file=pub_file,
                live_tistory_file=empty_live,
                output_file=out_file,
                add_excluded="중개형ISA계좌세제혜택",
                exclude_reason="published",
                add_used_photos="photos/ts_yearend_family_docs_1.jpg,ts_yearend_parent_consent_3",
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            with open(pub_file, encoding="utf-8") as f:
                pub_data = json.load(f)
            used_keys = {u["photoKey"] for u in pub_data.get("usedPhotos", [])}
            self.assertIn("ts_refinance_mortgage_home", used_keys)
            self.assertIn("ts_yearend_family_docs_1", used_keys)
            self.assertIn("ts_yearend_parent_consent_3", used_keys)

            # Simulate RSS rollover (empty RSS) — usedPhotos must remain permanently archived
            radar.run_pipeline(
                published_file=pub_file,
                live_tistory_file=empty_live,
                output_file=out_file,
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override="<rss><channel></channel></rss>",
            )
            with open(pub_file, encoding="utf-8") as f:
                pub_after = json.load(f)
            used_after = {u["photoKey"] for u in pub_after.get("usedPhotos", [])}
            self.assertTrue(used_keys.issubset(used_after), "usedPhotos lost after RSS rollover!")

        # 2. Headless Node VM verification on tistory.html: 3-tier dedupe + swap + shortage + reload persistence
        node_test = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync('REPOSITORY_TISTORY_HTML', 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const mainScript = scripts[scripts.length - 1];

function bootVm(initialStorage = {}) {
  const domNodes = new Map();
  function makeNode(id) {
    return {
      id,
      innerHTML: '',
      textContent: '',
      value: '',
      style: {},
      classList: { toggle() {}, add() {}, remove() {}, contains() { return false; } },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      scrollIntoView() {},
      addEventListener() {},
      appendChild() {},
      removeChild() {},
      getContext() {
        return {
          fillStyle: '',
          font: '',
          textAlign: '',
          textBaseline: '',
          fillRect() {},
          drawImage() {},
          fillText() {},
          measureText() { return { width: 50 }; },
          createLinearGradient() { return { addColorStop() {} }; },
        };
      },
      toDataURL() { return 'data:image/jpeg;base64,TEST'; },
    };
  }
  const storage = new Map(Object.entries(initialStorage));
  let lastToast = '';
  const ctx = {
    console,
    setTimeout: () => 0,
    clearTimeout: () => {},
    Promise,
    Date,
    Math,
    JSON,
    Set,
    Map,
    Array,
    Object,
    RegExp,
    Number,
    String,
    Boolean,
    URLSearchParams,
    encodeURIComponent,
    decodeURIComponent,
    btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
    atob: (s) => Buffer.from(s, 'base64').toString('binary'),
    localStorage: {
      getItem: (k) => (storage.has(k) ? storage.get(k) : null),
      setItem: (k, v) => storage.set(k, String(v)),
      removeItem: (k) => storage.delete(k),
    },
    navigator: { clipboard: { writeText: async () => {}, write: async () => {} } },
    fetch: async () => ({ ok: false, status: 404, json: async () => ({}) }),
    window: {},
    location: { search: '' },
    Image: class { set src(_) { setTimeout(() => { if (this.onload) this.onload(); }, 0); } },
    document: {
      visibilityState: 'visible',
      getElementById(id) {
        if (!domNodes.has(id)) domNodes.set(id, makeNode(id));
        return domNodes.get(id);
      },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      addEventListener() {},
      createElement(tag) { return makeNode(tag); },
      body: { appendChild() {}, removeChild() {} },
    },
  };
  ctx.window = ctx;
  ctx.window.addEventListener = () => {};
  ctx.window.open = () => {};
  vm.createContext(ctx);
  vm.runInContext(mainScript, ctx);
  // Override stamp renderer & toast capture for synchronous/fast headless testing
  vm.runInContext(`
    renderTistoryRealPhotoStamp = async (url) => 'stamped:' + url;
    const _origToast = showToast;
    window.__lastToast = '';
    showToast = (msg) => { window.__lastToast = String(msg || ''); };
  `, ctx);
  ctx.initTistoryFreshPhotoPool();
  return { ctx, domNodes, storage };
}

(async () => {
  const { ctx, domNodes, storage } = bootVm();
  vm.runInContext(`
    const fresh = getActiveQueueItemsForPhotoAllocation();
    currentItem = fresh[0];
  `, ctx);

  // A. Check 3-tier zero duplication across ENTIRE waiting queue
  const alloc = ctx.allocateUniquePhotosForQueue(3);
  const globalSeen = new Set();
  const blockedMap = ctx.getUnifiedUsedPhotosMap();
  let assignedPosts = 0;
  let missingSlots = 0;

  for (const [kwNorm, slots] of alloc.assignments.entries()) {
    const intraSeen = new Set();
    let nonNull = 0;
    for (const p of slots) {
      if (!p) {
        missingSlots++;
        continue;
      }
      nonNull++;
      assert(!intraSeen.has(p.key), 'Intra-post duplicate photo: ' + p.key + ' in ' + kwNorm);
      intraSeen.add(p.key);
      assert(!globalSeen.has(p.key), 'Cross-queue duplicate photo: ' + p.key + ' in ' + kwNorm);
      globalSeen.add(p.key);
      assert(!blockedMap[p.key], 'Published photo reused in queue: ' + p.key);
      assert(!ctx.isPhotoPermanentlyBlocked(p.key), 'Blocked photo reused in queue: ' + p.key);
    }
    if (nonNull === 3) assignedPosts++;
  }
  assert(assignedPosts === alloc.stats.queuePostCount && assignedPosts >= 25, 'Expected ALL active posts fully assigned 3 unique HD photos, got ' + assignedPosts + '/' + alloc.stats.queuePostCount);
  assert.strictEqual(missingSlots, 0, 'Expected 0 missing photo slots across full queue, got ' + missingSlots);
  assert.strictEqual(alloc.stats.shortageCount, 0, 'Expected 0 shortage count across full queue, got ' + alloc.stats.shortageCount);
  assert(alloc.stats.spareUnusedCount >= 5, 'Expected at least 5 spare unused HD photos even in 3-photo mode, got ' + alloc.stats.spareUnusedCount);

  // Render dock & verify healthy green zero-duplicate banner + 3 real photos on both head and tail posts
  await ctx.renderPhotoDock();
  const bannerHtml = domNodes.get('ts-photo-pool-banner').innerHTML;
  assert(bannerHtml.includes('이미지 중복 0건 정상 배정'), 'Expected green healthy pool banner, got: ' + bannerHtml);
  const headDockHtml = domNodes.get('tistory-photo-dock').innerHTML;
  assert((headDockHtml.match(/<img /g) || []).length === 3, 'Expected 3 rendered HD photo cards on head post');

  // Verify tail post (#28) ALSO has all 3 real HD photos (no shortage!) AND preview shows inline HD images while copy modes strip them
  vm.runInContext(`{
    const q = getActiveQueueItemsForPhotoAllocation();
    currentItem = q[q.length - 1];
  }`, ctx);
  await ctx.renderPhotoDock();
  const tailDockHtml = domNodes.get('tistory-photo-dock').innerHTML;
  assert((tailDockHtml.match(/<img /g) || []).length === 3 && !tailDockHtml.includes('미배정 (중복 차단)'), 'Tail post #28 must render 3 real HD photos, not shortage placeholder');
  const tailPreviewHtml = vm.runInContext(`buildTistoryArticleHtml(currentItem, 1, 'preview')`, ctx);
  const tailWysiwygHtml = vm.runInContext(`buildTistoryArticleHtml(currentItem, 1, 'wysiwyg')`, ctx);
  const tailCopyHtml = vm.runInContext(`buildTistoryArticleHtml(currentItem, 1, 'html')`, ctx);
  assert((tailPreviewHtml.match(/<img /g) || []).length === 3, 'Preview mode must show 3 inline HD photo previews');
  assert(!tailWysiwygHtml.includes('ts-photo-preview-guide') && !(tailWysiwygHtml.match(/<img /g) || []).length, 'WYSIWYG copy mode must exclude inline preview guide images');
  assert(!tailCopyHtml.includes('ts-photo-preview-guide') && !(tailCopyHtml.match(/<img /g) || []).length, 'HTML copy mode must exclude inline preview guide images');

  // B. Verify shortage guard STILL blocks duplicates & warns if pool is ever depleted (isolated shrunk-pool test)
  vm.runInContext(`{
    window.__savedPool = TISTORY_FRESH_PHOTO_POOL.slice();
    const freshOnly = TISTORY_FRESH_PHOTO_POOL.filter(p => !isPhotoPermanentlyBlocked(p.key)).slice(0, 6);
    TISTORY_FRESH_PHOTO_POOL.length = 0;
    freshOnly.forEach(p => TISTORY_FRESH_PHOTO_POOL.push(p));
    const q = getActiveQueueItemsForPhotoAllocation();
    currentItem = q[q.length - 1];
  }`, ctx);
  const depletedAlloc = ctx.allocateUniquePhotosForQueue(3);
  assert(depletedAlloc.stats.shortageCount > 0 && depletedAlloc.stats.unassignedSlotCount > 0, 'Depleted pool guard must leave excess slots null');
  await ctx.renderPhotoDock();
  assert(domNodes.get('ts-photo-pool-banner').innerHTML.includes('이미지 풀 보충 필요'), 'Depleted pool banner should warn');
  assert(domNodes.get('tistory-photo-dock').innerHTML.includes('미배정 (중복 차단)'), 'Depleted tail post should show shortage placeholder');
  vm.runInContext(`{
    const q = getActiveQueueItemsForPhotoAllocation();
    currentItem = q[0];
  }`, ctx);
  const firstBeforeBlocked = vm.runInContext(`allocateUniquePhotosForQueue(3).assignments.get(normalizeKey(currentItem.keyword)).map(p => p && p.key)`, ctx);
  ctx.swapTistoryPhoto(0);
  assert(ctx.__lastToast.includes('이미지 풀 보충 필요'), 'Swap with 0 spare should warn shortage, got: ' + ctx.__lastToast);
  const firstAfterBlocked = vm.runInContext(`allocateUniquePhotosForQueue(3).assignments.get(normalizeKey(currentItem.keyword)).map(p => p && p.key)`, ctx);
  assert.deepStrictEqual(firstAfterBlocked, firstBeforeBlocked, 'Swap with 0 spare must not mutate or duplicate');
  vm.runInContext(`{
    TISTORY_FRESH_PHOTO_POOL.length = 0;
    window.__savedPool.forEach(p => TISTORY_FRESH_PHOTO_POOL.push(p));
    currentItem = getActiveQueueItemsForPhotoAllocation()[0];
  }`, ctx);

  // C. Verify swapTistoryPhoto on full real HD pool picks strictly unused spare photo without collision
  vm.runInContext(`{
    photoCountMode = 1;
    const q5 = getActiveQueueItemsForPhotoAllocation().slice(0, 5);
    window.__origGetActive = getActiveQueueItemsForPhotoAllocation;
    getActiveQueueItemsForPhotoAllocation = () => q5;
    currentItem = q5[0];
  }`, ctx);
  const allocSpare = ctx.allocateUniquePhotosForQueue(1);
  assert(allocSpare.stats.spareUnusedCount >= 5, 'Expected spare unused photos for swap test');
  const beforeKey = allocSpare.assignments.get(ctx.normalizeKey(vm.runInContext('currentItem.keyword', ctx)))[0].key;
  const otherQueueKeys = new Set();
  for (const [k, sl] of allocSpare.assignments.entries()) {
    if (k !== ctx.normalizeKey(vm.runInContext('currentItem.keyword', ctx)) && sl[0]) otherQueueKeys.add(sl[0].key);
  }
  ctx.swapTistoryPhoto(0);
  const allocAfterSwap = ctx.allocateUniquePhotosForQueue(1);
  const afterKey = allocAfterSwap.assignments.get(ctx.normalizeKey(vm.runInContext('currentItem.keyword', ctx)))[0].key;
  assert.notStrictEqual(afterKey, beforeKey, 'Swap should replace with a different unused photo');
  assert(!otherQueueKeys.has(afterKey), 'Swap collided with another queue post photo: ' + afterKey);
  assert(!ctx.isPhotoPermanentlyBlocked(afterKey), 'Swap picked a permanently blocked photo: ' + afterKey);

  // Restore full queue & 3-photo mode
  vm.runInContext(`
    getActiveQueueItemsForPhotoAllocation = window.__origGetActive;
    photoCountMode = 3;
    manualPhotoOverrides = {};
    currentItem = getActiveQueueItemsForPhotoAllocation()[0];
  `, ctx);
  await ctx.renderPhotoDock();

  // D. Mark post #1 as 'published' -> verify its 3 photos are permanently saved & NEVER reused after reload!
  const targetKw = vm.runInContext('currentItem.keyword', ctx);
  const targetPhotos = vm.runInContext(`
    allocateUniquePhotosForQueue(3).assignments.get(normalizeKey(currentItem.keyword)).map(p => p && p.key).filter(Boolean);
  `, ctx);
  assert.strictEqual(targetPhotos.length, 3, 'Post #1 should have 3 photos before publishing');

  ctx.markTistoryExcluded(targetKw, 'published');
  const mergedPayload = ctx.buildMergedPublishedTistoryPayload();
  const payloadPhotoKeys = new Set((mergedPayload.usedPhotos || []).map(u => u.photoKey));
  for (const pk of targetPhotos) {
    assert(payloadPhotoKeys.has(pk), 'Merged published_tistory.json missing usedPhoto: ' + pk);
  }

  // Simulate full browser page reload using persisted localStorage!
  const persisted = Object.fromEntries(storage.entries());
  const reloaded = bootVm(persisted);
  assert.strictEqual(reloaded.ctx.isTistoryExcluded(targetKw), true, 'Published keyword resurfaced after reload');
  const reloadedAlloc = reloaded.ctx.allocateUniquePhotosForQueue(3);
  for (const pk of targetPhotos) {
    assert(reloaded.ctx.isPhotoPermanentlyBlocked(pk), 'Used photo not blocked after reload: ' + pk);
    assert(!reloadedAlloc.allocatedGlobal.has(pk), 'Used photo re-allocated to queue after reload: ' + pk);
  }

  console.log('NODE_PHOTO_DEDUPE_OK assignedPosts=' + assignedPosts + ' availableFresh=' + alloc.stats.availableFreshCount + ' shortage=' + alloc.stats.shortageCount);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
""".replace("REPOSITORY_TISTORY_HTML", os.path.join(REPO_DIR, "tistory.html"))

        proc = subprocess.run(["node", "-e", node_test], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=f"Photo dedupe Node test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("NODE_PHOTO_DEDUPE_OK", proc.stdout)

    def test_longtail_queue_article_structure_and_copy_exclusion(self):
        # 1. Python broad-head filter rejects generic head queries and accepts all curated long-tail items
        for broad_kw in ("실손보험 세대별 차이", "퇴직연금 DB형 DC형 차이", "연말정산 방법"):
            rejected, _ = cat.check_broad_head_keyword(broad_kw, "", broad_kw)
            self.assertTrue(rejected, f"Broad head term should be rejected: {broad_kw}")
        for entry in cat.TISTORY_KEYWORD_CATALOG:
            rejected, reason = cat.check_broad_head_keyword(entry["keyword"], entry["hook"], entry["readableKeyword"])
            self.assertFalse(rejected, f"Long-tail catalog entry rejected ({reason}): {entry['keyword']}")
            self.assertTrue(entry.get("targetAudience"))
            self.assertTrue(entry.get("searchIntent"))

        # 2. Headless Node VM verification on tistory.html
        node_test = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync('REPOSITORY_TISTORY_HTML', 'utf8');
const scripts = [...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);

const domNodes = new Map();
function makeNode(id = '') {
  return {
    id,
    innerHTML: '',
    textContent: '',
    value: '',
    checked: false,
    disabled: false,
    className: '',
    style: {},
    dataset: {},
    classList: {
      _set: new Set(),
      add(c) { this._set.add(c); },
      remove(c) { this._set.delete(c); },
      toggle(c, f) { if (f === undefined) { this._set.has(c) ? this._set.delete(c) : this._set.add(c); } else if (f) this._set.add(c); else this._set.delete(c); },
      contains(c) { return this._set.has(c); }
    },
    addEventListener() {},
    appendChild() {},
    removeChild() {},
    scrollIntoView() {},
    select() {},
    focus() {},
    click() {}
  };
}

let lastExecWysiwyg = '';
let lastExecPlain = '';
const store = {};
const ctx = {
  console,
  setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
  localStorage: {
    getItem: k => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: k => { delete store[k]; }
  },
  navigator: { clipboard: { writeText: async () => {}, write: async () => {} }, userAgent: 'node' },
  location: { search: '', href: 'https://lukaschoi970315.github.io/giraffe-radar/tistory.html', hostname: 'lukaschoi970315.github.io' },
  fetch: async () => ({ ok: false, json: async () => ({}), text: async () => '' }),
  URLSearchParams, Date, Math, JSON, Promise, Blob: function () {}, ClipboardItem: function () {},
  URL: { createObjectURL: () => 'blob:x' },
  Image: function () { return makeNode(); }, FileReader: function () {},
  getSelection: () => ({ removeAllRanges() {}, addRange() {} })
};
ctx.window = ctx;
ctx.document = {
  readyState: 'complete',
  hidden: false,
  getElementById: id => {
    if (!domNodes.has(id)) domNodes.set(id, makeNode(id));
    return domNodes.get(id);
  },
  querySelector: () => null,
  querySelectorAll: () => [],
  createElement: tag => makeNode(tag),
  createRange: () => ({ selectNodeContents() {} }),
  addEventListener() {},
  body: { appendChild() {}, removeChild() {} },
  head: makeNode('head'),
  execCommand: () => {
    if (ctx.window._tsForceWysiwygHtml) lastExecWysiwyg = ctx.window._tsForceWysiwygHtml;
    if (ctx.window._tsForcePlainCopy) lastExecPlain = ctx.window._tsForcePlainCopy;
    return true;
  }
};
vm.createContext(ctx);
for (const s of scripts) vm.runInContext(s, ctx);

// A. Broad-head filtering & targetAudience/searchIntent card badges
assert.strictEqual(ctx.isBroadHeadKeywordJs('실손보험 세대별 차이'), true);
assert.strictEqual(ctx.isBroadHeadKeywordJs('퇴직연금 DB형 DC형 차이'), true);
assert.strictEqual(ctx.isBroadHeadKeywordJs('연말정산 방법'), true);

vm.runInContext(`
  RUNTIME_RADAR_DATA = [...RUNTIME_RADAR_DATA, { keyword: '실손보험세대별차이', readableKeyword: '실손보험 세대별 차이', category: '🛡️ 보험·환급', cpcUsd: '$2.50' }];
  refreshAllQueuesAfterExclusion();
`, ctx);
const allItems = ctx.getAllTistoryItems();
assert(!allItems.some(it => it.keyword === '실손보험세대별차이'), 'Broad head item leaked into getAllTistoryItems');

const sbHtml = domNodes.get('sidebar-kw-list').innerHTML;
assert(sbHtml.includes('👤') && sbHtml.includes('🎯'), 'Sidebar cards missing target/intent pills');
ctx.renderRadarGrid();
const radarHtml = domNodes.get('radar-grid').innerHTML;
assert(radarHtml.includes('공략 타깃') && radarHtml.includes('예상 검색 의도'), 'Radar cards missing target/intent metadata');

// B. Draft structure (calc table >= 2 tables total, disadvantage block, 20% human-edit guides) & strict copy exclusion
const sampleItems = [
  allItems[0],
  allItems[1],
  ctx.buildDynamicHighCpcItem('임금피크제퇴직연금DC전환손익계산', '🏦 대출·금융')
];

for (const it of sampleItems) {
  const prev = ctx.buildTistoryArticleHtml(it, 1, 'preview');
  const wysi = ctx.buildTistoryArticleHtml(it, 1, 'wysiwyg');
  const htmlMode = ctx.buildTistoryArticleHtml(it, 1, 'html');

  const prevTables = (prev.match(/<table\b/g) || []).length;
  const wysiTables = (wysi.match(/<table\b/g) || []).length;
  assert(prevTables >= 2 && wysiTables >= 2, `Expected >=2 tables for ${it.keyword}, got prev=${prevTables} wysi=${wysiTables}`);
  assert(prev.includes('이런 사람은 오히려 불리합니다') && wysi.includes('이런 사람은 오히려 불리합니다') && htmlMode.includes('이런 사람은 오히려 불리합니다'), `Missing disadvantage criteria for ${it.keyword}`);

  // Preview must contain BOTH 20% human-touch guide boxes
  assert(prev.includes('직접 보강 추천 ①') && prev.includes('직접 보강 추천 ②') && prev.includes('ts-human-edit-guide'), `Preview missing human edit guides for ${it.keyword}`);

  // Both WYSIWYG and HTML copy outputs must EXCLUDE preview-only guide boxes and ad banners
  for (const [label, out] of [['wysiwyg', wysi], ['html', htmlMode]]) {
    assert(!out.includes('직접 보강 추천'), `${label} leaked human edit guide text for ${it.keyword}`);
    assert(!out.includes('ts-human-edit-guide'), `${label} leaked ts-human-edit-guide class for ${it.keyword}`);
    assert(!out.includes('data-preview-only'), `${label} leaked data-preview-only attr for ${it.keyword}`);
    assert(!out.includes('ts-ad-guide-banner'), `${label} leaked ad slot banner for ${it.keyword}`);
  }
}

// C. Actually execute copyTistoryWysiwyg() & copyTistoryHtmlSource() and verify captured clipboard payload
vm.runInContext('currentItem = getAllTistoryItems()[0]; currentPlan = 1;', ctx);
ctx.copyTistoryWysiwyg();
assert(lastExecWysiwyg.includes('<table') && lastExecWysiwyg.includes('이런 사람은 오히려 불리합니다'), 'Copied WYSIWYG missing calc table/disadvantage');
assert(!lastExecWysiwyg.includes('직접 보강 추천') && !lastExecWysiwyg.includes('ts-human-edit-guide') && !lastExecWysiwyg.includes('data-preview-only'), 'copyTistoryWysiwyg leaked preview guide!');

ctx.copyTistoryHtmlSource();
assert(lastExecPlain.includes('<table') && lastExecPlain.includes('이런 사람은 오히려 불리합니다') && lastExecPlain.includes('application/ld+json'), 'Copied HTML source missing expected structure');
assert(!lastExecPlain.includes('직접 보강 추천') && !lastExecPlain.includes('ts-human-edit-guide') && !lastExecPlain.includes('data-preview-only'), 'copyTistoryHtmlSource leaked preview guide!');

console.log('NODE_LONGTAIL_OVERHAUL_OK count=' + allItems.length);
""".replace("REPOSITORY_TISTORY_HTML", os.path.join(REPO_DIR, "tistory.html"))

        proc = subprocess.run(["node", "-e", node_test], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=f"Long-tail overhaul Node test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        self.assertIn("NODE_LONGTAIL_OVERHAUL_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
