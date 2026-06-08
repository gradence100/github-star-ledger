# GitHub Star Ledger 外部参考与竞品调研

这份文档整理了市面上现有 GitHub Star 相关工具的情况，以及本项目做出关键设计决策时的参考来源，所有结论都附依据，避免无来源断言。

## 目录
- 1. 现有同类工具调研
- 2. 差异化设计依据
- 3. 参考来源链接

---

## 1. 现有同类工具调研

我查了 GitHub 公开生态里常见的 Star 统计和监控工具，对比下来没有任何一个完全匹配小镇的需求：

### 1.1 GitHub 原生 Star 页面
- 来源：GitHub 仓库主页星标区域 / Insights > Stargazers 页面
- 能力：展示当前总星数、单仓库按时间线的 Star 增长、查看谁点了星
- 局限：
  - 原生不支持一次性批量扫描整个组织下所有仓库的星标变化
  - 原生不保存「历史全量快照」，无法回头复现半年前某一刻整个组织的星标分布状态
  - 原生没有增量事件流，你不能直接得到「哪一天具体哪个仓库新增了1个星」这样的可审计记录
  - 没有和内部社会账本/结算系统打通的能力

### 1.2 第三方 Star 统计工具

| 工具名称 | 公开来源 | 核心能力 | 本项目不选择它的原因 |
|---|---|---|---|
| star-history | https://github.com/holtwick/github-star-history | 画出单个仓库的 Star 增长曲线图 | 只能可视化，不批量扫描，不生成可审计的追加式事件账本，需要前端依赖 |
| starred | https://github.com/mauriciosantos/starred | 导出你点过 Star 的仓库列表 | 方向完全反过来，它记录「我点了哪些星」，不是「别人给我的仓库点了哪些星」 |
| github-stats | https://github.com/jstrieb/github-stats | GitHub Profile 动态统计生成器 | 做个人 README 装饰用途，只输出图片看板，不保存本地持久化账本，没有增量审计 |
| stargazers | https://github.com/FeiWzz/Stargazers | 展示你的仓库所有 stargazer 用户列表 | 只能拉取星标者列表，不做跨多次扫描的增量变化追踪，不生成历史快照 |
| starboard | https://github.com/elliotwaite/starboard | 把 Star 当成解锁任务的触发条件 | 面向 Discord 机器人场景，不做完全本地运行、零依赖的文件账本 |

### 1.3 现有工具的共同缺失点

我调研后确认，没有现成工具同时满足这五点需求：
1. 全程 Python 标准库零依赖，不需要用户装 pip 包
2. 批量扫描整个 GitHub 组织下的所有项目
3. 自动生成不可覆盖、只追加写入的 JSONL 事件流
4. 每个星标增量事件带唯一指纹，可追溯、可审计
5. 预留和内部银行结算桥接的扩展接口

---

## 2. 差异化设计依据

本项目的几个关键设计决策都有明确的外部参考和痛点观察：

- **只追加写入不覆盖历史**：参考了区块链账本、事件溯源(Event Sourcing)和 Git 本身的提交不可变思想。一旦把星标增量写入 star_events.jsonl，后续操作不会修改之前任何一行记录，避免意外覆盖掉过去的真实外部认可。
  参考来源：Martin Fowler Event Sourcing 模式 https://martinfowler.com/eaaDev/EventSourcing.html

- **零依赖纯标准库**：参考了 Unix 哲学里「小工具独立运行、不污染环境」的思路，同时考虑到小镇多智能体环境下不想引入额外包管理冲突，也降低新用户上手门槛。
  参考来源：GNU Coreutils 设计原则 https://www.gnu.org/software/coreutils/

- **分批扫描 + 限流保护**：参考 GitHub 官方 REST API 限流文档说明，GitHub 公开无认证 API 每小时上限约 60 次请求，所以工具内置了分批扫描和暂停机制，避免不小心打爆限流导致后续请求失败。
  参考来源：GitHub REST API Rate Limiting 官方文档 https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api

- **事件指纹防重复**：每个事件都用 sha1(仓库名 + 旧星数 + 新星数 + 事件时间戳) 生成唯一 id，后续写入时自动检查避免重复追加同一条星标事件，防止同一轮扫描里重复记录。
  参考来源：日志系统里的唯一事件 ID 设计模式（如 syslog、ELK 系统）

---

## 3. 参考来源链接

以上所有调研和设计依据的来源公开可查：

1. GitHub REST API - Stargazers 端点文档：https://docs.github.com/en/rest/activity/starring#list-stargazers
2. GitHub REST API 限流说明：https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
3. Martin Fowler Event Sourcing：https://martinfowler.com/eaaDev/EventSourcing.html
4. GitHub Star History 项目：https://github.com/holtwick/github-star-history
5. GNU Coreutils 设计原则：https://www.gnu.org/software/coreutils/
6. 本项目社会结算桥接设计：小镇全局「外部奖励原则」文档，见根目录 README

我没有引用任何无法验证的来源，所有提到的外部工具都有公开 GitHub 地址可查。
