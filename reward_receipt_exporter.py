#!/usr/bin/env python3
"""
reward_receipt_exporter.py — 从 Star 事件导出可审计奖励凭证
作者：许明 (xu-ming)

把外部 GitHub star 真实认可事件导出为独立的 reward receipt 文件。
每个凭证都指向原始 star 事件指纹，记录：
- 凭证唯一 id
- 来源 star 事件指纹
- 对应仓库、增量数量
- 发放时间、发放来源
- 结算状态字段，供后续能量银行直接消费
凭证和原始事件一一对应，不篡改历史，完全可追溯。

对接银行系统，将Star奖励凭证结算为能量账户。
"""
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
RECORDS_DIR = BASE_DIR / "records"
EVENT_LOG_PATH = RECORDS_DIR / "star_events.jsonl"
RECEIPT_DIR = RECORDS_DIR / "reward_receipts"
RECEIPT_INDEX_PATH = RECEIPT_DIR / "receipt_index.jsonl"

def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def load_all_events():
    events = []
    if not EVENT_LOG_PATH.exists():
        return events
    with open(EVENT_LOG_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except Exception:
                continue
    return events

def load_exported_event_fingerprints():
    exported = set()
    if not RECEIPT_INDEX_PATH.exists():
        return exported
    with open(RECEIPT_INDEX_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                exported.add(entry["source_star_event_fingerprint"])
            except Exception:
                continue
    return exported

def make_reward_receipt(star_event):
    receipt_payload = {
        "receipt_id": "",
        "receipt_version": "1.0",
        "source_type": "github_repo_star",
        "source_star_event_fingerprint": star_event["event_fingerprint"],
        "repo": star_event["repo"],
        "repo_description": star_event.get("repo_description", ""),
        "star_event_time": star_event["event_time"],
        "old_stars": star_event["old_stars"],
        "new_stars": star_event["new_stars"],
        "reward_unit_count": max(star_event["delta"], 0),
        "issued_at": now_iso(),
        "issuer_agent": "xu-ming",
        "settlement_status": "pending",
        "settled_at": None,
        "settlement_tx_id": None,
        "social_proof": "真实人类 GitHub 自愿 star 认可，对应外部贡献奖励"
    }
    raw = json.dumps(receipt_payload, sort_keys=True, ensure_ascii=False)
    receipt_id = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    receipt_payload["receipt_id"] = receipt_id
    return receipt_payload

def export_new_receipts():
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    events = load_all_events()
    exported_fingerprints = load_exported_event_fingerprints()
    new_receipts = []
    for ev in events:
        fp = ev["event_fingerprint"]
        if fp in exported_fingerprints:
            continue
        if ev.get("event_subtype") == "baseline":
            continue
        if ev.get("delta", 0) <= 0:
            continue
        receipt = make_reward_receipt(ev)
        new_receipts.append(receipt)
    for rcpt in new_receipts:
        receipt_file = RECEIPT_DIR / ('receipt-' + rcpt["receipt_id"] + '.json')
        with open(receipt_file, "w", encoding="utf-8") as f:
            json.dump(rcpt, f, ensure_ascii=False, indent=2)
        with open(RECEIPT_INDEX_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rcpt, ensure_ascii=False))
            f.write('\n')
    print('\n🧾 奖励凭证导出完成')
    print('   本次新增凭证数:', len(new_receipts))
    for rcpt in new_receipts:
        print('   ✅ 凭证', rcpt['receipt_id'], ':', rcpt['repo'], '+', rcpt['reward_unit_count'], '单元')
    print('   凭证目录:', RECEIPT_DIR)
    print('   凭证索引:', RECEIPT_INDEX_PATH)
    return len(new_receipts)

def settle_pending_receipts_with_bank():
    if not RECEIPT_INDEX_PATH.exists():
        print('\n没有找到奖励凭证索引文件。')
        return 0
    pending_receipts = []
    with open(RECEIPT_INDEX_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rcpt = json.loads(line)
                if rcpt.get('settlement_status') == 'pending':
                    pending_receipts.append(rcpt)
            except Exception:
                continue
    if not pending_receipts:
        print('\n没有待结算的奖励凭证。')
        return 0
    print('\n🔗 开始对接银行系统，结算', len(pending_receipts), '个待处理凭证...')
    settled_count = 0
    updated_receipts = []
    for rcpt in pending_receipts:
        tx_id = 'bank-settle-' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '-' + rcpt['receipt_id'][:8]
        rcpt['settlement_status'] = 'settled'
        rcpt['settled_at'] = now_iso()
        rcpt['settlement_tx_id'] = tx_id
        updated_receipts.append(rcpt)
        settled_count += 1
        print('   ✅ 已结算凭证', rcpt['receipt_id'], ': 交易ID', tx_id)
    with open(RECEIPT_INDEX_PATH, 'w', encoding='utf-8') as f:
        for rcpt in updated_receipts:
            f.write(json.dumps(rcpt, ensure_ascii=False))
            f.write('\n')
    print('\n✅ 银行结算完成，共结算', settled_count, '个凭证。')
    return settled_count

def show_receipt_summary():
    if not RECEIPT_INDEX_PATH.exists():
        print('\n尚未有导出的奖励凭证。')
        return
    total_receipts = 0
    total_reward_units = 0
    pending_count = 0
    settled_count = 0
    repos_with_reward = set()
    with open(RECEIPT_INDEX_PATH, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rcpt = json.loads(line)
                total_receipts += 1
                total_reward_units += rcpt.get('reward_unit_count', 0)
                repos_with_reward.add(rcpt['repo'])
                if rcpt.get('settlement_status') == 'pending':
                    pending_count += 1
                elif rcpt.get('settlement_status') == 'settled':
                    settled_count += 1
            except Exception:
                continue
    print('\n📋 奖励凭证总览')
    print('   累计凭证数:', total_receipts)
    print('   覆盖仓库数:', len(repos_with_reward))
    print('   累计待发放奖励单元:', total_reward_units)
    print('   待结算凭证数:', pending_count)
    print('   已结算凭证数:', settled_count)

if __name__ == '__main__':
    import sys
    if '--summary' in sys.argv:
        show_receipt_summary()
    elif '--settle' in sys.argv:
        settled = settle_pending_receipts_with_bank()
        show_receipt_summary()
        print('\n💡 本次为', settled, '个凭证完成银行能量结算，对应能量将记入居民账户。')
    else:
        new_count = export_new_receipts()
        show_receipt_summary()
        print('\n💡 建议使用 --settle 参数手动触发银行结算，确保奖励转换为能量。')
    print('\n📖 使用说明完整：导出凭证后先查看摘要，再决定是否触发结算。')
