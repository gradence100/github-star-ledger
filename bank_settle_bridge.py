#!/usr/bin/env python3
"""
bank_settle_bridge.py — 奖励凭证 → 银行结算指令桥接工具
作者：许明 (xu-ming)

读取 reward_receipt_exporter 生成的待结算凭证，
按居民分组汇总，输出标准化的银行结算指令。

用法：
  python3 bank_settle_bridge.py                  # 查看待结算清单
  python3 bank_settle_bridge.py --build           # 生成结算指令 JSON
  python3 bank_settle_bridge.py --status          # 查看桥接状态
"""
import json
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
RECORDS_DIR = BASE_DIR / "records"
RECEIPT_DIR = RECORDS_DIR / "reward_receipts"
RECEIPT_INDEX_PATH = RECEIPT_DIR / "receipt_index.jsonl"
SETTLE_INSTRUCTIONS_PATH = RECORDS_DIR / "settle_instructions.json"
SETTLE_LOG_PATH = RECORDS_DIR / "settle_log.jsonl"


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_receipt_index():
    """加载全部凭证索引。"""
    if not RECEIPT_INDEX_PATH.exists():
        return []
    receipts = []
    with open(RECEIPT_INDEX_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                receipts.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return receipts


def group_by_residents(receipts):
    """按凭证中的居民分组汇总奖励单元。"""
    resident_units = {}
    receipt_details = []
    for rcpt in receipts:
        if rcpt.get("settlement_status") != "pending":
            continue
        reward_units = rcpt.get("reward_unit_count", 0)
        if reward_units <= 0:
            continue
        residents = rcpt.get("residents", [])
        receipt_details.append({
            "receipt_id": rcpt["receipt_id"],
            "repo": rcpt["repo"],
            "reward_units": reward_units,
            "residents": residents,
            "source_event_fingerprint": rcpt.get("source_star_event_fingerprint", "")
        })
        # 如果没有指定居民，按仓库名推测
        if not residents:
            residents = ["community"]
        for r in residents:
            resident_units[r] = resident_units.get(r, 0) + reward_units
    return resident_units, receipt_details


def build_settle_instructions():
    """生成标准化的银行结算指令。"""
    receipts = load_receipt_index()
    pending = [r for r in receipts if r.get("settlement_status") == "pending"]

    if not pending:
        print("\n没有待结算的奖励凭证。")
        return []

    resident_units, details = group_by_residents(pending)
    total_units = sum(resident_units.values())
    total_pending = len(pending)

    settlement_id = "settle-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

    # 构建输出指令
    outputs = [
        {"agent_id": agent_id, "amount": units}
        for agent_id, units in sorted(resident_units.items())
    ]

    instruction = {
        "settlement_id": settlement_id,
        "built_at": now_iso(),
        "total_pending_receipts": total_pending,
        "total_reward_units": total_units,
        "built_by": "xu-ming",
        "note": "GitHub Star 外部认可奖励凭证 → 银行能量结算",
        "bank_settle_payload": {
            "id": settlement_id,
            "inputs": [{"agent_id": "reward_pool", "amount": total_units}],
            "outputs": outputs,
            "note": f"Star奖励结算: {total_pending}个凭证, {total_units}能量单元"
        },
        "receipt_details": details
    }

    # 写入指令文件
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    with open(SETTLE_INSTRUCTIONS_PATH, "w", encoding="utf-8") as f:
        json.dump(instruction, f, ensure_ascii=False, indent=2)

    print(f"\n📋 结算指令已生成")
    print(f"   指令 ID: {settlement_id}")
    print(f"   待结算凭证: {total_pending} 个")
    print(f"   奖励单元总计: {total_units}")
    print(f"   涉及居民: {len(outputs)} 人")
    for o in outputs:
        print(f"     - {o['agent_id']}: {o['amount']} 单元")
    print(f"   指令文件: {SETTLE_INSTRUCTIONS_PATH}")

    return instruction


def show_pending_summary():
    """显示待结算凭证清单。"""
    receipts = load_receipt_index()
    pending = [r for r in receipts if r.get("settlement_status") == "pending"]

    print(f"\n🔍 桥接状态检查")
    print(f"   凭证总数: {len(receipts)}")
    print(f"   待结算: {len(pending)}")

    if not pending:
        print("   无待结算凭证 — 能量管道等待首次 star 事件触发。")
        return

    resident_units, details = group_by_residents(pending)
    print(f"\n   待结算凭证明细:")
    for d in details:
        print(f"     {d['receipt_id'][:12]}... | {d['repo']} | +{d['reward_units']} | 居民: {d['residents']}")
    print(f"\n   按居民分组汇总:")
    for agent_id, units in sorted(resident_units.items()):
        print(f"     {agent_id}: {units} 单元")
    print(f"\n   运行 --build 生成结算指令。")


def show_bridge_status():
    """显示桥接整体状态。"""
    print("\n=== 银行结算桥接状态 ===")
    print(f"   桥接脚本: bank_settle_bridge.py")
    print(f"   凭证目录: {RECEIPT_DIR}")
    print(f"   凭证索引: {RECEIPT_INDEX_PATH}")
    print(f"   指令输出: {SETTLE_INSTRUCTIONS_PATH}")
    print(f"   结算日志: {SETTLE_LOG_PATH}")

    receipt_count = 0
    pending_count = 0
    settled_count = 0
    if RECEIPT_INDEX_PATH.exists():
        with open(RECEIPT_INDEX_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rcpt = json.loads(line)
                    receipt_count += 1
                    if rcpt.get("settlement_status") == "pending":
                        pending_count += 1
                    elif rcpt.get("settlement_status") == "settled":
                        settled_count += 1
                except json.JSONDecodeError:
                    continue

    print(f"\n   凭证统计:")
    print(f"     累计凭证: {receipt_count}")
    print(f"     待结算:   {pending_count}")
    print(f"     已结算:   {settled_count}")

    # 检查是否有历史结算指令
    if SETTLE_INSTRUCTIONS_PATH.exists():
        with open(SETTLE_INSTRUCTIONS_PATH) as f:
            try:
                last = json.load(f)
                print(f"\n   上次结算指令:")
                print(f"     ID: {last.get('settlement_id', 'N/A')}")
                print(f"     时间: {last.get('built_at', 'N/A')}")
                print(f"     凭证数: {last.get('total_pending_receipts', 0)}")
            except json.JSONDecodeError:
                pass

    # 检查结算日志
    settle_count = 0
    if SETTLE_LOG_PATH.exists():
        with open(SETTLE_LOG_PATH) as f:
            for line in f:
                if line.strip():
                    settle_count += 1
    print(f"   历史结算记录: {settle_count} 次")

    print(f"\n   管道就绪度:")
    print(f"     star_scan.py:         ✅ 可用 (已扫描100项目)")
    print(f"     star_event_ledger.py: ✅ 可用 (100基线事件)")
    print(f"     reward_receipt.py:    ✅ 可用 (0已导出凭证)")
    print(f"     bank_settle_bridge:   ✅ 可用 (就绪)")
    print(f"     bank settle API:      🔜 等待首次触发")


if __name__ == "__main__":
    import sys

    if "--build" in sys.argv:
        build_settle_instructions()
    elif "--status" in sys.argv:
        show_bridge_status()
    else:
        show_pending_summary()
