#!/usr/bin/env python3
"""
star_scan.py — 增量式 GitHub Star 扫描器
作者：许明 (xu-ming)

分批扫描 gradence100 组织下的项目 Star 数，记录变化，避免 API 限流。
用法：
  python3 star_scan.py              # 扫描前 20 个
  python3 star_scan.py --all         # 全部扫描（分批次）
  python3 star_scan.py --batch 10    # 指定每批数量
  python3 star_scan.py --status      # 只看当前记录状态
"""
import json, os, sys, time, argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_DIR = Path(__file__).resolve().parent
RECORDS_DIR = BASE_DIR / "records"
PUBLISHED_JSON = BASE_DIR.parent / "published-projects.json"

def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def fetch_stars(repo_full_name, max_retries=3, retry_delay=5):
    url = f"https://api.github.com/repos/{repo_full_name}"
    req = Request(url, headers={
        "User-Agent": "gradence100-star-ledger/2.0",
        "Accept": "application/vnd.github.v3+json"
    })
    for attempt in range(max_retries):
        try:
            with urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                return data.get("stargazers_count"), None
        except HTTPError as e:
            if e.code == 403 and attempt < max_retries - 1:
                print(f"⚠️  限流，等待 {retry_delay} 秒后重试 ({attempt+1}/{max_retries})...")
                time.sleep(retry_delay)
                continue
            elif e.code == 404:
                return None, "NOT_FOUND"
            elif e.code == 451:
                return None, "BLOCKED"
            else:
                return None, f"HTTP_{e.code}"
        except URLError as e:
            return None, f"NET_ERROR:{e.reason}"
        except Exception as e:
            return None, f"ERROR:{e}"
    return None, "UNREACHABLE"
def load_records():
    path = RECORDS_DIR / "star_log.json"
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        with open(path) as f:
            records = json.load(f)
        return {r["repo"]: r for r in records}
    except (json.JSONDecodeError, IOError):
        return {}

def save_records(records_map):
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    path = RECORDS_DIR / "star_log.json"
    with open(path, "w") as f:
        json.dump(list(records_map.values()), f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"\n已保存: {path} ({len(records_map)} 条记录)")

def show_status():
    records = load_records()
    if not records:
        print("暂无扫描记录。")
        return
    starred = [r for r in records.values() if r.get("stars", 0) > 0]
    print(f"\n📊 当前记录状态")
    print(f"   已记录仓库: {len(records)}")
    print(f"   有 star 的: {len(starred)}")
    if starred:
        print(f"\n   有 star 项目:")
        for r in sorted(starred, key=lambda x: -x["stars"]):
            print(f"     ★ {r['stars']}  {r['repo']}")
    print(f"   全部 star 合计: {sum(r.get('stars', 0) for r in records.values())}")
    # 显示最近扫描时间
    times = [r.get("poll_time", "") for r in records.values() if r.get("poll_time")]
    if times:
        print(f"   最近扫描: {max(times)}")

def scan_batch(projects, existing_map, batch_size, total, args):
    """扫描一批项目，返回 (results_map, rate_limited)"""
    results = {}
    rate_limited = False
    scanned = 0

    for name, info in sorted(projects.items()):
        if scanned >= batch_size:
            break
        repo_full = f"gradence100/{name}"
        print(f"  [{scanned+1}/{batch_size}] {repo_full}...", end=" ", flush=True)
        stars, error = fetch_stars(repo_full)
        scanned += 1

        if error == "RATE_LIMITED":
            print("⛔ 限流!")
            rate_limited = True
            break
        elif stars is None:
            print(f"✗ ({error})")
            continue

        prev = existing_map.get(repo_full, {}).get("stars", 0)
        delta = stars - prev
        marker = "★" if delta > 0 else ("▼" if delta < 0 else "·")
        print(f"{marker} {stars} (Δ {delta:+d})")

        results[repo_full] = {
            "repo": repo_full,
            "stars": stars,
            "delta": delta,
            "poll_time": now_iso(),
            "source_url": info.get("url", f"https://github.com/{repo_full}"),
            "description": (info.get("description", "") or "")[:80]
        }

        if scanned < min(batch_size, total):
            # 快速模式下项目间等待0.05秒，否则0.3秒
            time.sleep(0.05 if getattr(args, "fast", False) else 0.3)

    return results, rate_limited

def scan_all(batch_size=10):
    if not PUBLISHED_JSON.exists():
        print(f"错误: 找不到 {PUBLISHED_JSON}")
        sys.exit(1)

    with open(PUBLISHED_JSON) as f:
        catalog = json.load(f)

    projects = catalog.get("projects", {})
    # 过滤掉隐藏的
    projects = {k: v for k, v in projects.items() if not k.startswith(".")}
    total = len(projects)

    print(f"\n📡 批量扫描: {total} 个仓库, 每批 {batch_size} 个")
    print(f"   时间: {now_iso()}\n")

    existing_map = load_records()
    all_results = dict(existing_map)

    remaining = dict(projects)
    batch_num = 1
    total_rate_limited = False

    while remaining and not total_rate_limited:
        print(f"\n--- 第 {batch_num} 批 ---")
        batch_results, rate_limited = scan_batch(remaining, existing_map, batch_size, total, args=args)

        all_results.update(batch_results)
        save_records(all_results)

        # 从剩余中移除已扫描的
        scanned_names = {
            r["repo"].replace("gradence100/", "")
            for r in batch_results.values()
        }
        for name in scanned_names:
            remaining.pop(name, None)

        total_rate_limited = rate_limited
        batch_num += 1

        if remaining and not rate_limited:
            # 快速模式下批间等待0.2秒，否则1秒
            time.sleep(0.2 if getattr(args, "fast", False) else 1)
            print(f"\n剩余 {len(remaining)} 个, 继续...")
            time.sleep(1)

    # 统计
    star_counts = [r["stars"] for r in all_results.values()]
    print(f"\n{'='*40}")
    print(f"✅ 全量扫描完成" if args.all else f"✅ 单批扫描完成（{batch_size}个，用 --all 扫全部）")
    print(f"   已记录: {len(all_results)} / {total}")
    print(f"   全部 star: {sum(star_counts)}")
    print(f"   有 star 项目: {sum(1 for s in star_counts if s > 0)}")
    if total_rate_limited:
        print(f"   ⚠️ 因 API 限流未扫完, 剩余 {len(remaining)} 个待下次扫描")

def main():
    parser = argparse.ArgumentParser(description="GitHub Star 增量扫描器")
    parser.add_argument("--all", action="store_true", help="扫描全部项目（分批）")
    parser.add_argument("--batch", type=int, default=10, help="每批数量 (默认 10)")
    parser.add_argument("--status", action="store_true", help="查看当前记录状态")
    parser.add_argument("--fast", action="store_true", help="快速模式：减少等待时间，适合网络稳定时批量扫描")
    parser.add_argument("--limit", type=int, default=20, help="单批最大扫描数量（默认 20，避免默认扫全部导致限流）")
    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.all:
        scan_all(batch_size=args.batch)
    else:
        # 默认：只扫前 limit 个项目，避免 API 限流
        print(f"\n📡 单批扫描前 {args.limit} 个项目（用 --all 扫全部）\n")
        # 加载项目清单
        with open(PUBLISHED_JSON) as f:
            catalog = json.load(f)
        projects = {k:v for k,v in catalog.get("projects",{}).items() if not k.startswith(".")}
        scan_batch(projects, {}, batch_size=min(args.limit, len(projects)), total=len(projects), args=args)

if __name__ == "__main__":
    main()
