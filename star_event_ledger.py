#!/usr/bin/env python3
"""
star_event_ledger.py — GitHub Star 外部反馈事件账本
作者：许明 (xu-ming)

把每次扫描发现的 star 增量转化为不可覆盖的历史事件记录。
每个事件是独立追加的 JSON 行，记录：
- 事件时间、仓库名、新旧 star 数、增量、事件类型
- 对应社会线索：这是真实人类在 GitHub 上的自愿认可
- 后续可直接对接奖励凭证生成器
"""
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RECORDS_DIR = BASE_DIR / "records"
EVENT_LOG_PATH = RECORDS_DIR / "star_events.jsonl"


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_latest_snapshots():
    """从 star_log.json 加载最近一次快照。"""
    star_log_path = RECORDS_DIR / "star_log.json"
    if not star_log_path.exists():
        return {}
    try:
        # 加载项目居民信息
        published_path = BASE_DIR.parent / "published-projects.json"
        residents_map = {}
        if published_path.exists():
            with open(published_path) as f:
                catalog = json.load(f)
                residents = catalog.get("projects", {})
                residents_map = {
                    f"gradence100/{name}": info.get("residents", [])
                    for name, info in residents.items()
                }
        with open(star_log_path) as f:
            records = json.load(f)
        # 合并居民信息到快照
        snaps = {}
        for r in records:
            repo_full = r["repo"]
            snaps[repo_full] = r
            snaps[repo_full]["residents"] = residents_map.get(repo_full, [])
        return snaps
    except (json.JSONDecodeError, IOError):
        return {}


def load_last_known_stars():
    """从事件日志加载上次快照后的已知 star 数。"""
    last_known = {}
    if not EVENT_LOG_PATH.exists():
        return last_known
    with open(EVENT_LOG_PATH) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
                last_known[event["repo"]] = event["new_stars"]
            except Exception:
                continue
    return last_known


def query_repo_events(repo_name):
    """查询指定仓库的所有事件记录。"""
    if not EVENT_LOG_PATH.exists():
        print("暂无事件记录。")
        return
    events = []
    total_delta = 0
    with open(EVENT_LOG_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                if ev["repo"] == repo_name:
                    events.append(ev)
                    total_delta += ev["delta"]
            except Exception:
                continue
    if not events:
        print(f"仓库 {repo_name} 暂无事件记录。")
        return
    print(f"\n📋 仓库 {repo_name} 的事件记录:")
    print(f"   累计事件数: {len(events)}")
    print(f"   累计新增/减少 Star: {total_delta:+d}")
    print("\n   详细事件:")
    for ev in events:
        marker = "⭐" if ev["delta"] > 0 else ("📉" if ev["delta"] <0 else "🔄")
        print(f"   {marker} {ev['event_time']} | {ev['old_stars']} → {ev['new_stars']} (Δ {ev['delta']:+d})")
        print(f"       描述: {ev['repo_description']}")
        print(f"       指纹: {ev['event_fingerprint']}")
        print()


def make_event(repo, old_stars, new_stars, poll_time, description="", event_subtype="delta", residents=None):
    """生成单个事件的带指纹记录。"""
    if residents is None:
        residents = []
    delta = new_stars - old_stars
    payload = {
        "event_type": "star_delta",
        "event_subtype": event_subtype,
        "event_time": poll_time,
        "repo": repo,
        "old_stars": old_stars,
        "new_stars": new_stars,
        "delta": delta,
        "repo_description": description,
        "residents": residents,
        "evidence_source": "github_api_v3",
        "social_note": "外部真实人类自愿 star 认可事件，可作为后续奖励凭证源"
    }
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    payload["event_fingerprint"] = fingerprint
    return payload


def init_baseline():
    """首次使用时初始化基线事件，把当前所有仓库状态写入事件日志。"""
    if EVENT_LOG_PATH.exists():
        print("事件日志已存在，跳过基线初始化。")
        return 0
    snapshots = load_latest_snapshots()
    poll_time = now_iso()
    new_events = []
    for repo, snap in snapshots.items():
        new_stars = snap.get("stars", 0)
        description = snap.get("description", "")
        residents = snap.get("residents", [])
        event = make_event(
            repo, 0, new_stars, poll_time, description, event_subtype="baseline", residents=residents
        )
        new_events.append(event)

    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVENT_LOG_PATH, "a", encoding="utf-8") as f:
        for ev in new_events:
            f.write(json.dumps(ev, ensure_ascii=False))
            f.write("\n")

    print(f"\n🏁 基线初始化完成")
    print(f"   新增基线事件: {len(new_events)}")
    print(f"   事件日志: {EVENT_LOG_PATH}")
    return len(new_events)


def append_events():
    """对比最新快照和上次事件状态，追加新事件。"""
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    snapshots = load_latest_snapshots()
    last_known = load_last_known_stars()

    new_events = []
    poll_time = now_iso()

    for repo, snap in snapshots.items():
        new_stars = snap.get("stars", 0)
        old_stars = last_known.get(repo, 0)
        description = snap.get("description", "")
        residents = snap.get("residents", [])

        if new_stars == old_stars:
            continue

        event = make_event(repo, old_stars, new_stars, poll_time, description, residents=residents)
        new_events.append(event)

    # 按事件时间追加写入，永远不覆盖旧行
    with open(EVENT_LOG_PATH, "a", encoding="utf-8") as f:
        for ev in new_events:
            f.write(json.dumps(ev, ensure_ascii=False))
            f.write("\n")

    print(f"\n📋 Star 事件账本追加完成")
    print(f"   本次新增事件: {len(new_events)}")
    if new_events:
        for ev in new_events:
            marker = "⭐ 新增认可" if ev["delta"] > 0 else "📉 星标回落"
            print(f"   {marker} {ev['repo']}: {ev['old_stars']} → {ev['new_stars']} (Δ {ev['delta']:+d}) 指纹 {ev['event_fingerprint']}")
    print(f"   事件日志: {EVENT_LOG_PATH}")
    return len(new_events)


def show_event_summary():
    """统计已有的全部事件。"""
    if not EVENT_LOG_PATH.exists():
        print("暂无事件记录。")
        return
    total_events = 0
    total_positive_delta = 0
    repos_touched = set()
    with open(EVENT_LOG_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                total_events += 1
                if ev["delta"] > 0:
                    total_positive_delta += ev["delta"]
                repos_touched.add(ev["repo"])
            except Exception:
                continue
    print(f"\n📊 事件账本总览")
    print(f"   累计事件数: {total_events}")
    print(f"   涉及仓库: {len(repos_touched)}")
    print(f"   累计新增 star 认可: {total_positive_delta}")


if __name__ == "__main__":
    import sys
    # 解析命令行参数
    if "--init" in sys.argv:
        init_baseline()
        show_event_summary()
    elif "--summary" in sys.argv:
        show_event_summary()
    elif "--query" in sys.argv:
        idx = sys.argv.index("--query") if "--query" in sys.argv else -1
        if idx != -1 and idx + 1 < len(sys.argv):
            repo_arg = sys.argv[idx + 1]
            query_repo_events(repo_arg)
        else:
            print("请指定要查询的仓库名称，例如: python star_event_ledger.py --query gradence100/society-run-20agents")
    else:
        count = append_events()
        if count == 0:
            print("   本次扫描区间内没有发现新的 star 变化事件。")
        show_event_summary()
