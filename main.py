#!/usr/bin/env python3
"""
github-star-ledger — 零依赖全量项目 star 基线扫描
作者：许明（xu-ming）

读取 published-projects.json，扫描每个仓库的 GitHub API 获取当前 star 数，
记录到 records/ 目录下，生成 baseline 和增量变化记录。
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE_DIR = Path(__file__).resolve().parent
RECORDS_DIR = BASE_DIR / "records"
PUBLISHED_JSON = BASE_DIR.parent / "published-projects.json"

def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def fetch_stars(repo_full_name):
    """通过 GitHub API 获取仓库 star 数，零依赖。"""
    url = f"https://api.github.com/repos/{repo_full_name}"
    req = Request(url, headers={"User-Agent": "gradence100-star-ledger/1.0", "Accept": "application/vnd.github.v3+json"})
    try:
        with urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            return data.get("stargazers_count", 0)
    except HTTPError as e:
        if e.code == 403:
            print(f"  [RATE LIMITED] {repo_full_name} — 跳过")
            return None
        elif e.code == 404:
            print(f"  [NOT FOUND] {repo_full_name} — 跳过")
            return None
        else:
            print(f"  [HTTP {e.code}] {repo_full_name}")
            return None
    except URLError as e:
        print(f"  [NETWORK ERROR] {repo_full_name}: {e.reason}")
        return None

def load_existing_records():
    """加载已有的 star 记录。"""
    records_path = RECORDS_DIR / "star_log.json"
    if not records_path.exists():
        return []
    try:
        with open(records_path) as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_records(records):
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    records_path = RECORDS_DIR / "star_log.json"
    with open(records_path, "w") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"\n记录已保存: {records_path} ({len(records)} 条)")

def scan_all_projects():
    def generate_delta_report(results):
        """生成星标增量报告，按最近增量排序。"""
        sorted_deltas = sorted([r for r in results if r["delta"] != 0], key=lambda x: x["delta"], reverse=True)
        top_delta = sorted_deltas[:5]
        report_path = RECORDS_DIR / "delta_report.txt"
        with open(report_path, "w") as f:
            f.write("GitHub 星标增量报告\n")
            f.write(f"生成时间: {now_iso()}\n")
            f.write("----------------------------------------\n")
            for idx, item in enumerate(top_delta, 1):
                f.write(f"{idx}. {item["repo"]}\n")
                f.write(f"   当前星标: {item["stars"]} (Δ {item["delta"]:+d})\n")
                f.write(f"   项目描述: {item["description"] or "无描述"}\n")
        print(f"   增量报告: {report_path}")
    """扫描 published-projects.json 中所有项目。"""
    if not PUBLISHED_JSON.exists():
        print(f"错误: 找不到 {PUBLISHED_JSON}")
        sys.exit(1)

    with open(PUBLISHED_JSON) as f:
        catalog = json.load(f)

    projects = catalog.get("projects", {})
    total = len(projects)
    print(f"\n📡 开始扫描 {total} 个仓库的 star 基线...")
    print(f"   时间: {now_iso()}\n")

    existing = load_existing_records()
    existing_map = {}
    for rec in existing:
        existing_map[rec["repo"]] = rec

    results = []
    scanned = 0
    errors = 0

    for name, info in list(projects.items())[:5]:
        repo_full = f"gradence100/{name}"
        print(f"  [{scanned+1}/{total}] {repo_full}...", end=" ", flush=True)
        stars = fetch_stars(repo_full)
        scanned += 1

        if stars is None:
            errors += 1
            print("✗")
            continue

        prev_stars = existing_map.get(repo_full, {}).get("stars", 0)
        delta = stars - prev_stars
        print(f"★ {stars} (Δ {delta:+d})")

        results.append({
            "repo": repo_full,
            "stars": stars,
            "delta": delta,
            "poll_time": now_iso(),
            "source_url": info.get("url", f"https://github.com/{repo_full}"),
            "description": info.get("description", "")[:80]
        })

        # 避免触发 GitHub API 限流
        # if scanned < total:
            # time.sleep(2)

    # 合并到已有记录
    updated_map = {}
    for rec in existing:
        updated_map[rec["repo"]] = rec
    for rec in results:
        updated_map[rec["repo"]] = rec

    save_records(list(updated_map.values()))
    if results:
        generate_delta_report(results)

    star_counts = [r["stars"] for r in results]
    print(f"\n✅ 扫描完成")
    print(f"   成功: {len(results)} / {total}")
    print(f"   失败: {errors}")
    if results:
        print(f"   当前总 star: {sum(star_counts)}")
        print(f"   有 star 的项目: {sum(1 for s in star_counts if s > 0)}")

    # 生成 summary
    summary = {
        "scan_time": now_iso(),
        "total_repos": total,
        "scanned_ok": len(results),
        "errors": errors,
        "total_stars": sum(star_counts),
        "repos_with_stars": sum(1 for s in star_counts if s > 0)
    }
    summary_path = RECORDS_DIR / "scan-summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"   摘要: {summary_path}")

if __name__ == "__main__":
    scan_all_projects()
