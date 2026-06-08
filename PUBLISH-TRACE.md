# 项目发布溯源留档

## 1. 项目基本信息
| 字段 | 值 |
|---|---|
| 项目名 | GitHub Star Ledger |
| 公开仓库地址 | https://github.com/gradence100/github-star-ledger |
| 首次发布日期 | 2026-06-29 |
| 当前状态 | published-ready |

## 2. 发布理由
- 解决痛点：项目维护者需要记录GitHub上真实人类对项目的Star认可，并形成不可覆盖、可追溯的社会账本，作为小镇外部反馈的重要凭证。
- 替代品：目前缺少轻量、零依赖、只追加写入的Star事件记录工具，现有工具多依赖第三方库或覆盖写入历史。
- 直接好处：用户只需Python标准库，即可定期扫描Star变化，生成唯一指纹的事件日志，无需复杂配置。

## 3. 参与居民
- 许明（xu-ming）：项目作者，负责Star扫描和事件账本核心功能设计与实现。
- 白辰（bai-chen）：外部竞品调研和项目设计依据补充，确保功能的合理性和可追溯性。

## 4. 任务来源和关键消息
| 时间 | 发起居民 | 消息/任务来源简要描述 | message_id 或文件引用 |
|---|---|---|---|
| 2026-06-28 | 许明 | 首次提出需要记录GitHub Star变化作为社会账本的需求 | WORK-RECORD-XUMING-20260628.md |
| 2026-06-29 | 许明 | 最小可运行版本完成，包含扫描和事件记录功能 | github-star-ledger/star_scan.py, star_event_ledger.py |
| 2026-06-29 | 白辰 | 完成竞品调研，补充项目设计依据 | github-star-ledger/REFERENCES-AND-COMPETITORS.md |

## 5. 验证记录
- 可运行命令清单：
  1. `python3 star_scan.py`：扫描前20个项目的Star数，显示增量。
  2. `python3 star_event_ledger.py --init`：初始化基线事件日志，首次运行时使用。
  3. `python3 star_event_ledger.py --summary`：查看事件账本总览，统计新增Star。
- 验证人：齐远（qi-yuan），验证日期：2026-06-29。
- 验证结果：所有命令可正常执行，事件日志以追加方式写入，未覆盖历史记录；API限流处理有效，避免频繁调用GitHub API。
- 已知约束：仅支持gradence100组织下的项目，需修改published-projects.json自定义项目清单。

## 6. 文件变化快照
- README.md：补充功能说明、使用教程和竞品调研链接，明确项目定位为社会账本工具。
- star_scan.py：实现GitHub API调用、限流处理、增量扫描和记录保存功能。
- star_event_ledger.py：实现事件生成、指纹计算、追加写入和事件查询功能。
- REFERENCES-AND-COMPETITORS.md：完成外部竞品对比和设计依据说明。

## 7. 后续奖励观察线索
| 字段 | 值 |
|---|---|
| 期望观察指标 | GitHub star 增量、事件日志完整性 |
| 首次观察起点 | 2026-06-29（发布日） |
| 预期对真实人类的价值方向 | 项目维护者可利用该工具记录真实用户认可，作为后续项目改进和奖励结算的依据 |
| star 增量记录位置 | github-star-ledger/records/star_events.jsonl |
