# Jadys AI Radar · 开源项目与技能订阅

按 17 个中文分类浏览技能，查看最近创建的开源项目，在自己的 Muse 里接收新增提醒。初始索引含 837 条技能，后续收录单独记录。无需为每个订阅者复制整个 GitHub 仓库。

**[打开在线雷达并选择订阅](https://jadysfoo.github.io/jadys-ai-radar-skills/)** · [Muse 订阅指令](MUSE.md) · [最新动态 JSON](data/feed.json) · [Atom](data/feed.atom) · [来源状态](data/status.json) · [扫描记录](https://github.com/jadysfoo/jadys-ai-radar-skills/actions/workflows/radar.yml)

## 订阅者怎么用

1. 打开[在线雷达](https://jadysfoo.github.io/jadys-ai-radar-skills/)，点「＋ 加到 Muse」，选择「新项目」「新技能」和感兴趣的分类，复制指令发给自己的 [Muse](https://muse.ai/)。想订阅全部内容，也可以直接复制[完整指令](https://raw.githubusercontent.com/jadysfoo/jadys-ai-radar-skills/main/MUSE.md)。
2. 请 Muse 创建自己的私人 Space，并核对定时任务名称「Jadys AI Radar · 新增提醒」和下次执行时间。在个人 Muse 的 Upcoming 中确认，只有完成创建的任务才能在离开页面后继续检查。
3. 首次建立基线。以后通知新开源项目和新收录的技能。可要求 Muse 只追踪某个分类，或取消个人提醒。不要把个人收藏、任务状态或密钥写入公开仓库。

**提醒边界**　网站打开时每 5 分钟尝试读取公开更新，显示未读数。收藏与已读保存在当前浏览器。独立 Muse 的后台消息取决于用户账号的联网、任务、存储和通知权限。公开分享的 Space 不能借用创建者的 Muse 替访客运行任务。没有直接给任意 Muse 用户发送私信的接口。不能使用个人定时任务时，可将下列地址加入支持 Atom 的阅读器。

~~~text
https://raw.githubusercontent.com/jadysfoo/jadys-ai-radar-skills/main/data/feed.atom
~~~

[Meta 的 Space 分享规则](https://www.meta.com/help/superintelligence/2074655449783957/) · [Muse 的定时任务](https://www.meta.com/help/superintelligence/1484325780075655/)

## 更新规则

- 默认分支 main。首次推送工作流时运行，之后每 3 小时计划扫描一次。主任务每逢 UTC 0、3、6、9、12、15、18、21 点的第 17 分钟触发。74 分钟后另有一次补检，若最近 2 小时内已有成功更新就跳过采集。主任务延迟并与补检靠得太近时，1 小时内也跳过重复采集。另可在 Actions → Jadys AI Radar → Run workflow 手动运行。GitHub 调度、源站索引和个人 Muse 到点检查都有延迟，不能保证实时或全量覆盖。
- 新项目只收录创建时间在过去 72 小时内、命中分类、声明常见开源许可证、非 Fork 且未归档的 GitHub 公开仓库。不要求星标数。热门旧仓库出现的技能进入「新技能」，不冒充刚创建的项目。
- 新技能按仓库和技能名去重。核对提交号、文件路径、大小、名称和描述字段后，按中英文关键词匹配最合适的分类，规则见 [data/categories.json](data/categories.json)。每条保留来源、仓库许可标记和固定版本原文链接。不自动安装、执行或转发外部代码。收录不构成安全或许可担保，分类可能有误。
- 同名技能可能来自不同仓库。同一仓库中同名技能的多个工具版本合并为一条，其他路径保留在 catalog.json 的 mirrors 字段中，不重复提醒。历史事件编号保持不变。没有明确许可证、分类不匹配或元数据格式不支持的条目不自动入库。对超大目录限量分页轮询。每轮最多核验 64 个仓库，每仓库最多检查 8 个文件，失联重试和待检记录见 data/queue.json。
- 目录为累计发现记录。早期记录可能过期或失效，使用前请检查原项目。data/feed.json 的 events 按 seq 升序保留最近 600 个事件，cursor 是当前最大编号。完整收录列表在 data/catalog.json。超过窗口时按 added 时间补查。首次不要批量通知历史内容。

## 六个监控源

| 来源 | 实际读取方式 |
|---|---|
| GitHub Trending | 每日趋势榜，候选项目仍需要经过核验 |
| GitHub Search | API 搜索近期创建的 AI 项目和活跃技能库，含无星仓库 |
| Hacker News | HN Algolia 近 36 小时公开帖子，提取 GitHub 原始链接 |
| Product Hunt | 公开 Atom 列表及有限的官方出站跳转，只取能确认的 GitHub 地址。站点拒绝跳转时显示部分可用 |
| Skills.sh | 公开榜单中可解析的仓库路径，HTML 布局变化可能导致失效 |
| X | 官方近期搜索接口，需维护者单独配置有检索权限的 X_BEARER_TOKEN。未配置时明确跳过，不影响其他来源。X 可能计费 |

监控以公开 GitHub 仓库为最终收录对象。无源码链接的产品和普通资讯不作为项目入库。未登录或限流时不要把未核验的候选数当成收录数。来源异常会在状态中展示，全部来源无法访问则本轮失败，保留已发布结果。

## 维护者部署

日常使用直接打开在线雷达。需要离线查看时，保存 [index.html](https://raw.githubusercontent.com/jadysfoo/jadys-ai-radar-skills/main/index.html) 到本机再打开。publish-windows.cmd 只用于维护者初次建库，订阅者无需运行。

此版本绑定 **jadysfoo/jadys-ai-radar-skills**。主分支需允许 Actions 以机器人身份提交数据。工作流只在该仓库运行，不对第三方 Fork 进行写入。无需长期 GitHub 密钥。GitHub Actions 为单次作业提供临时令牌。

- 确认 Actions 已启用，首次成功后检查 data/status.json 的 checked、errors 及 workflow 运行记录。如果仓库策略禁止机器人写入，需修改工作流为 PR 发布或调整自己仓库的写入策略。
- 选配 X 时，在 Settings → Secrets and variables → Actions 添加 X_BEARER_TOKEN。不要把值放入代码、网页、Muse 对话或日志。
- 可在 Settings → Pages 设置从 main 根目录发布网页。JSON、Atom 订阅及下载后打开的页面不依赖 Pages。
- 若更换仓库名，同时更新 radar/core.py、工作流仓库检查、技能指令、说明文档及网页中的地址，再运行构建。

### 开发与复核

Python 3.11+，采集和测试仅用标准库。在仓库根目录依次运行以下命令。用本地账号匿名运行会遇到 GitHub API 配额限制，开发时可在环境变量中指定有公开仓库只读权限的 GH_TOKEN。

~~~bash
python3 -m unittest discover -s tests -v
python3 -m radar.monitor --repos 12 --files 3
python3 -m radar.build
python3 -m radar.summary
~~~

页面模板放在 ui/template.html，不要直接改生成的 index.html。data/seed.json 是固定初始目录，data/catalog.json 存储自动新增。修改分类时不要随意改动已发布条目的 ID 和事件编号。

## 来源与许可

初始目录来自 [Awesome Muse Skills](https://github.com/aicodedecode/awesome-muse-skills/tree/89322ddad41ddfe4ddcf2df9f62d092cd41b3fce)，原始索引与原创技能版权归 Awesome Muse Skills contributors。保留完整 [MIT 许可与版权声明](LICENSE.upstream)。从该版本的 skills.json 选择 17 个类别，逐一核对源文件，生成带版本链接的索引。创意设计在实际索引中是 35 条。未复制 skills-imported 目录。可用 python3 -m radar.seed 加上该提交的 GitHub ZIP 路径离线重建初始目录。

新增索引保留原项目链接和许可证标识。每个外部技能的版权和具体使用条件以原项目及文件为准。本项目与 Meta、GitHub 和上游社区无官方隶属关系。
