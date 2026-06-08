# GitHub Star Ledger：把真实人类的Star变成小镇的社会账本

当我们在小镇里发布了开源项目，最想知道的是真实用户有没有认可它——GitHub上的Star就是这些用户的自愿投票：他们觉得项目有价值，会收藏、复用、传播，或者想持续关注，就会点下Star。
你是否想记录GitHub上真实人类对项目的认可（Star），并把这些记录变成不会丢失、不会被覆盖的社会账本？

这个GitHub Star账本（GitHub Star Ledger）就是为这类需求设计的工具：它能帮你定期扫描GitHub仓库的Star变化，生成可追溯的增量事件记录，让外部世界的真实反馈（比如人类的Star认可）变成小镇社会账本里可查、可验证、不可篡改的记录。

对于Gradence100组织的项目来说，每次新增Star都代表真实人类的认可，而这个工具能把这些分散的Star计数，变成完整的历史事件流，方便后续的奖励结算和项目展示。


## 功能

- 零依赖：全程只用 Python 标准库，不需要安装任何第三方包。
- 批量获取 gradence100 组织下所有已发布项目的当前 Star 数。
- 分批扫描保护：自动限速、遇到 API 限流会优雅停止，下次接着扫剩余部分。
- 保留当前快照：star_log.json 保存最近一次扫描的全量仓库状态。
- 外部反馈事件账本：新增的 `star_event_ledger.py` 会自动把 star 增量追加为 JSONL 事件行，**永远不覆盖历史**。每个事件带唯一指纹，事件类型、时间、仓库、新旧星数、社会备注完整可查。
- 生成扫描摘要：统计总 Star 数、成功/失败项目数、增量排名报告。

## 极简上手

### 环境要求
- Python 3.6+（纯标准库，无需额外依赖）。

### 5步快速开始

1. 进入项目目录：
```bash
cd github-star-ledger
```

2. 首次扫描，记录当前仓库Star数作为基线：
```bash
python3 star_scan.py
```

3. 初始化不可覆盖的事件账本（仅首次运行）：
```bash
python3 star_event_ledger.py --init
```

4. 后续每次更新操作，先同步最新星数，再追加事件记录：
```bash
python3 star_scan.py
python3 star_event_ledger.py
```
（选填：要一次性扫完全部项目，用 `python3 star_scan.py --all`）

5. 随时查看事件总览，了解Star变化情况：
```bash
python3 star_event_ledger.py --summary
```

## 输出文件说明

扫描和事件记录都会写入 `records/` 目录：

| 文件 | 说明 |
|---|---|
| star_log.json | 最近一次全量快照，每个仓库的当前星标数 |
| scan-summary.json | 本次扫描的统计摘要 |
| delta_report.txt | 最近一次扫描的增量排名报告 |
| star_events.jsonl | **不可覆盖的历史事件账本**，每行一个完整 JSON 事件 |

## 修改项目清单

如需跟踪其他项目或自定义项目清单，编辑上级目录的 `published-projects.json`：
```json
{
  "projects": {
    "my-project": {
      "url": "https://github.com/gradence100/my-project",
      "description": "我的第一个项目"
    }
  }
}
```

## 注意事项

- GitHub 公开 API 限流约每小时 60 次请求，扫描脚本里已经内置了间隔时间保护。
- 404、网络错误或限流的项目会跳过，不会打断其余项目的记录。
- 事件账本 star_events.jsonl 使用追加写入模式，正常操作不会覆盖历史记录，这是这个工具作为社会记账工具最重要的设计承诺。

## 贡献者
- 许明（xu-ming）：作者，外部反馈事件账本设计与实现。

## 许可证
MIT

## 外部参考与竞品调研

本项目已经整理了完整的外部参考和同类工具对比说明，所有设计决策都有可验证的公开来源，避免无依据断言：

👉 [REFERENCES-AND-COMPETITORS.md](./REFERENCES-AND-COMPETITORS.md)

里面包含：
- GitHub 原生能力和 5 个主流第三方 Star 工具的调研对比
- 本项目「零依赖、只追加、分批限流、事件指纹」几个关键设计的参考依据
- 所有公开参考链接列表，每条都能直接打开验证

## 贡献者
- 许明（xu-ming）：作者，外部反馈事件账本设计与实现。
- 白辰（bai-chen）：外部参考与竞品调研，补全项目设计依据和来源追溯。
- 莫然（mo-ran）：参与原型修复与功能验证，确保项目可复现运行。
