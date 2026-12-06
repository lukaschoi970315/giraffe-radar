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
            # Ensure related but distinct topic is NOT falsely blocked by 퇴직연금 DB/DC exclusion
            self.assertIn("연금저축펀드IRP세액공제900만원", kept_kws_1)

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
                add_excluded="연말정산부양가족인적공제기준",
                exclude_reason="published",
                now_arg="2026-12-06",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            # Add a second deleted item + inject similar live Suggest variants
            signals = {
                "googleTrendsKr": [],
                "googleNewsRecent": [],
                "googleSuggest": [
                    "연말정산 부양가족 인적공제 요건",
                    "알뜰폰 요금제 번호이동 비교",
                    "연말정산 영어로",
                    "토렌트 무료 다운로드",
                    "연말정산 미리보기 신청 방법",
                ],
                "daumSuggest": [
                    "연말정산 부양가족 기본공제 기준",
                    "알뜰폰 번호이동 유심 비교",
                    "연말정산 미리보기 신청 방법",
                ],
                "droppedTrends": [],
                "feedErrors": [],
            }
            payload = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                add_excluded="알뜰폰번호이동요금제비교",
                exclude_reason="deleted",
                now_arg="2026-12-06",
                offline=False,
                rss_xml_override=SAMPLE_RSS_39_44,
                signals_override=signals,
            )
            kept_kws = {k["keyword"] for k in payload["keywords"]}
            self.assertNotIn("연말정산부양가족인적공제기준", kept_kws)
            self.assertNotIn("알뜰폰번호이동요금제비교", kept_kws)
            for k in kept_kws:
                self.assertFalse("부양가족" in k and "연말정산" in k, f"Lookalike slipped through: {k}")
                self.assertFalse("알뜰폰" in k and "번호이동" in k, f"Lookalike slipped through: {k}")
            # Valid cross-platform discovery should survive
            self.assertTrue(any("미리보기" in k for k in kept_kws))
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
            self.assertIn("종합소득세정기신고5월환급방법", stale_kws)
            self.assertIn("여름철에어컨전기요금누진세절약", stale_kws)

            # In May 2026, May 종합소득세 MUST become active and NOT stale!
            payload_may = radar.run_pipeline(
                published_file=pub_path,
                live_tistory_file="",
                output_file=out_path,
                now_arg="2026-05-10",
                offline=True,
                rss_xml_override=SAMPLE_RSS_39_44,
            )
            may_kept = {k["keyword"] for k in payload_may["keywords"]}
            self.assertIn("종합소득세정기신고5월환급방법", may_kept)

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
  'nav-current-kw','writer-active-kw','writer-active-cpc','writer-active-cat','writer-naver-status',
  'personal-note-input','preview-h1-title','blog-preview-wrapper','adsense-safety-live-banner',
  'titles-container','seo-meta-container','tistory-photo-dock','cluster-next-box','quick-seed-row',
  'radar-grid','radar-search-input','radar-sort-select','schedule-start-input','schedule-interval-select',
  'schedule-queue-list','sim-visitors','sim-pv','sim-rpm','sim-result-bar','top-sync-pill',
  'conv-naver-count','conv-naver-list','ts-font-select','status-badge','toast-popup',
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

// 3. Assert adding internal link (myPosts) immediately excludes matching topic & decodes title
domNodes.get('set-ts-post-title').value = '월세 세액공제 조건과 현금영수증&middot;경정청구 방법';
domNodes.get('set-ts-post-url').value = 'https://giraffe-choi.tistory.com/46';
ctx.addMyTistoryInternalLink();
assert.strictEqual(ctx.isTistoryExcluded('월세세액공제조건현금영수증신청'), true, 'Internal link topic must be excluded');
assert(!domNodes.get('sidebar-kw-list').innerHTML.includes('월세세액공제조건현금영수증신청'));
assert(!domNodes.get('my-ts-links-list').innerHTML.includes('&amp;middot;') && !domNodes.get('my-ts-links-list').innerHTML.includes('영수증&middot;'));

// 4. Assert manual delete persists across fresh RUNTIME_RADAR_DATA reloads and blocks similar lookalikes
ctx.markTistoryExcluded('파킹통장금리비교예금자보호', 'deleted');
assert.strictEqual(ctx.isTistoryExcluded('파킹통장금리비교예금자보호'), true);
assert.strictEqual(ctx.isTistoryExcluded('파킹통장 금리 비교 추천'), true);
vm.runInContext("RUNTIME_RADAR_DATA = JSON.parse(JSON.stringify(RUNTIME_RADAR_DATA)); refreshAllQueuesAfterExclusion();", ctx);
assert(!domNodes.get('sidebar-kw-list').innerHTML.includes('파킹통장금리비교예금자보호'));
assert(!domNodes.get('radar-grid').innerHTML.includes('파킹통장금리비교예금자보호'));

// 5. Assert internal links box HTML decodes entities even if myPosts held encoded title
domNodes.get('set-ts-post-title').value = '실손보험 세대별 1&amp;middot;2세대 vs 4&amp;middot;5세대';
domNodes.get('set-ts-post-url').value = 'https://giraffe-choi.tistory.com/47';
ctx.addMyTistoryInternalLink();
const boxHtml = vm.runInContext("buildTistoryInternalLinksBoxHtml({keyword:'건강보험피부양자자격조건탈락', category:'🛡️ 보험·환급'})", ctx);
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
        self.assertIn("cron: '0 */3 * * *'", wf)
        self.assertIn("workflow_dispatch:", wf)
        self.assertIn("https://giraffe-choi.tistory.com/rss", wf)
        with open(os.path.join(REPO_DIR, "tistory_radar_data.json"), encoding="utf-8") as f:
            radar_json = json.load(f)
        self.assertFalse(radar_json.get("externalAiApiUsed", True))


if __name__ == "__main__":
    unittest.main()
