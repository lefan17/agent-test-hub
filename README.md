# 🤖 AgentTest Hub — Agent 自动测试系统

> 一个项目，同时打通 **软件测试工程师** 与 **Agent 开发工程师** 两条求职路线。
>
> LangGraph + LangChain 编排的 **API + Web UI + RAG 检索链路** 三覆盖自动化测试系统：Agent 从 OpenAPI 契约生成测试计划、执行测试、自动重试、归因缺陷、产出可视化报告。
>
> 📄 **在线测试报告（GitHub Pages）**：https://lefan17.github.io/agent-test-hub/report.html
>
> 📊 **这份报告是真实 LLM 跑出来的**：页面标注 `Brain：llm（真实 LLM）`，一次运行 26 条用例、
> 发现 5 个缺陷。brain 名、是否降级、起止时间等证据快照见 [`docs/evidence/`](docs/evidence/) ——
> 这里是**真实 provider** 而非 Mock 兜底的证明。
>
> 🧪 **配套实践项目**：[software-testing-practice](https://github.com/lefan17/software-testing-practice) —— 契约驱动的接口自动化测试实践：Flask 被测系统 + 27 条登录接口 pytest 用例 + 用例设计/测试报告/SQL 数据校验文档（测试基本功配套仓库）
>
> ✅ **CI**：[![AgentTest Hub CI](https://github.com/lefan17/agent-test-hub/actions/workflows/test.yml/badge.svg)](https://github.com/lefan17/agent-test-hub/actions/workflows/test.yml) —— 6 个 job（测试+覆盖率双门槛 / mypy+ruff / 容器构建冒烟 / 依赖漏洞扫描 / 提交规范 / 失败通知），触发于 `push` / `pull_request` / 每周夜间回归 `schedule` / `workflow_dispatch`，见 `.github/workflows/test.yml`。
>
> 🤖 **LLM 冒烟**：[![LLM smoke](https://github.com/lefan17/agent-test-hub/actions/workflows/llm-smoke.yml/badge.svg)](https://github.com/lefan17/agent-test-hub/actions/workflows/llm-smoke.yml) —— [llm-smoke.yml](.github/workflows/llm-smoke.yml)（**只挂 `workflow_dispatch`**，不进 PR 门禁）—— 真跑一次真实 provider 的规划+归因链路，断言结构契约而非结果好坏，理由见下文「真实 LLM 冒烟：为什么它不在 PR 门禁里」
>
> 　**它在 Actions 上真跑过**：[run #40098709674](https://github.com/lefan17/agent-test-hub/actions/runs/40098709674)（2026-10-24）→ `5 passed in 56.11s`，用的是仓库 secret `LLM_API_KEY` + `LLM_BASE_URL`（DeepSeek），没有跳过、没有降级。
>
> 🐳 **容器化**：`docker compose --profile app up`（起被测系统）/ `--profile test up`（跑测试+覆盖率门槛）
>
> 🤝 **协作规范**：见 [CONTRIBUTING.md](CONTRIBUTING.md) · 变更记录见 [CHANGELOG.md](CHANGELOG.md)

> 🧭 **在作品集中的位置**：这条测试 / 质量线上的**第三段**。前两段是
> [fullstack-test-framework](https://github.com/lefan17/fullstack-test-framework)——接口 + UI + 业务全链路
> 自动化测试框架（pytest + FastAPI + Playwright + Allure + CI），负责把执行与断言做扎实；
> 与 [perf-baseline-quality-gate](https://github.com/lefan17/perf-baseline-quality-gate)——性能与稳定性
> 基线平台 + 质量度量与 CI 门禁平台（自研压测引擎、P95/P99 与拐点判定、flaky 识别、12 条门禁规则
> 接入 CI），负责回答"变慢了没有、门禁拦不拦得住"。本仓库接在最后：把**用例生成、执行与缺陷归因
> 交给 LangGraph 编排的 Agent**——接口自动化 → 性能与质量门禁 → Agent 自动测试。

## 30 秒速览

| 问题 | 答案 |
|---|---|
| **解决什么** | 让 Agent 读 OpenAPI 契约生成测试用例、执行、归因缺陷、产出可视化报告（API + UI + RAG 三条链路） |
| **真的调 LLM 吗** | 是。[在线报告](https://lefan17.github.io/agent-test-hub/report.html) 头部标 `Brain：llm（真实 LLM）`，一次运行 **26 条用例 / 18 通过 / 8 失败 / 5 个缺陷** |
| **怎么证明没静默降级** | `brain_fallback_reason` 为空 + trace 首行 `[planner] llm 生成 26 条测试用例`；证据快照见 [`docs/evidence/`](docs/evidence/) |
| **工程外壳** | Agent 编排（可配置重试轮次与真实回边）· 三层断言 · 覆盖率双门槛 · mypy + ruff · docker compose · 依赖漏洞扫描 |
| **怎么跑** | `pip install -e .` → 配 `AGENTTEST_LLM_API_KEY` → `python -m agenttest.cli run --base-url http://127.0.0.1:5001` |
| **不配 key 能跑吗** | 能（MockBrain + 纯标准库 BM25），但报告会**显式标注降级原因**，不伪装成真实 LLM |
| **对陌生契约能工作吗** | 能。[对第三方 Petstore 跑过](docs/第三方契约验证.md)：20 用例 / 16 通过 / 4 失败 / 4 缺陷，其中 3 条是对方真的没兑现契约、1 条被 agent 自己判成 `test_issue` |
| **哪些是我自己写的** | 纯标准库 BM25（`demo_app/rag.py`）、检索质量评测口径（`agenttest/tools/rag_metrics.py`）、6 类检索缺陷注入 |

> 这一节只回答「它是什么、真调没调 LLM、怎么跑」。设计取舍与踩坑记录在下面各节，
> 面试追问预案在 [`docs/面试QA.md`](docs/面试QA.md)。

![在线测试报告首屏：Brain 标注 llm（真实 LLM），一次运行 26 条用例 / 18 通过 / 8 失败 / 5 个缺陷](docs/images/report-hero.png)

<details>
<summary>展开看执行轨迹（26 条用例逐条判定 + critic 归因出 5 个缺陷）</summary>

![执行轨迹：首行是 [planner] llm 生成 26 条测试用例，末行是 [critic] 失败 8/26，归因出 5 个缺陷](docs/images/report-trace.png)

</details>

## 对第三方契约跑一遍（「不只是自测自建」的证据）

上面那份报告的被测系统是我自己写的（`demo_app/`，连缺陷都是我注入的）。所以补了一个
入口 `scripts/run_remote.py`：同一套 LangGraph 流程，target 换成公网上的第三方服务
（Swagger 官方 Petstore v3），契约从对方 `/openapi.json` 现取，用例由 LLM 现场生成。

2026-10-25 的一次真实运行（36 秒，`brain_name = llm`）：**20 条用例 / 16 通过 / 4 失败 /
归因出 4 个缺陷**。三条是对方真的没兑现契约 ——

| 缺陷 | 现象 |
|---|---|
| `DEF-001` high/contract | `POST /pet` 不带 `name` / `photoUrls`（契约标为 required）仍 200 并落库 |
| `DEF-002` high/contract | `POST /pet` 的 `status` 传非法枚举值 `notastatus` 被接受并持久化 |
| `DEF-003` high/contract | `GET /user/login` 不带凭据返回 200，还**建立了会话** |

![对第三方 Petstore 契约的报告首屏：Brain 标注 llm（真实 LLM），被测系统是 https://petstore3.swagger.io/api/v3，20 条用例 / 16 通过 / 4 失败 / 4 个缺陷，其中 DEF-004 被标成 test_issue](docs/images/petstore-report.png)

第四条（`GET /pet/1` 期望 200 实际 404）被 critic 自己判成 **`test_issue`** 而不是缺陷，
理由是「该用例依赖固定 id=1 的数据，说明数据非自建」——把「我不知道那是你的测试数据」
和「你的实现有问题」分开，比多报三条缺陷更能说明判断力。

细节、三个工程坑（提示词花括号把 `.format()` 打崩、`sys.path`、远端目标被当成本机起
本地 demo）与诚实边界都在 [`docs/第三方契约验证.md`](docs/第三方契约验证.md)；
原始产物在 [`docs/evidence/petstore/`](docs/evidence/petstore/)。

## 为什么这个项目能同时投两个岗位

| 视角 | 体现的能力 | 对应简历点 |
| --- | --- | --- |
| **软件测试工程师** | 测试用例设计（正/反/边界/契约）、缺陷发现与归因、测试报告、pytest 工程化、OpenAPI 契约测试、Flaky 处理、RAG 检索质量评测（recall@k / MRR） | 接口自动化、UI 自动化、检索评测、测试框架搭建、缺陷管理 |
| **Agent 开发工程师** | LangGraph 状态机编排、LangChain 结构化输出、Tool 抽象、LLM 调用失败时的降级与可观测 trace、确定性工具设计 | Agent 框架使用、Prompt 工程、LLM 应用落地、系统设计、RAG 链路工程 |

## 核心特性

- **契约驱动**：从被测系统 `/openapi.json` 读取 OpenAPI 规范并摘要后交给 Brain 生成测试用例；`LLMBrain` 路径按契约生成，`MockBrain` 路径是固定的 28 条模板（不读 spec，保证离线确定性）
- **API + UI + RAG 三覆盖**：接口断言 + 真实浏览器（Chrome 无头）渲染断言与截图 + 检索链路质量断言（recall@k / MRR / 排序 / 去重 / 索引一致性）
- **检索质量可量化**：RAG 用例产出 recall@k 与 MRR 具体数值写入报告证据，可被 pytest 断言
- **智能缺陷归因**：失败用例由 Brain（LLM 或规则引擎）自动归类为 bug / contract / flaky / environment / test_issue / relevance 六类。规则引擎覆盖全部六类：四类由 HTTP 语义映射（400→500 契约不符 / 400→200 校验缺失 / 503 flaky / 没拿到任何响应→environment），`test_issue` 与 `relevance` 分别兜 API 与 RAG 的其余失败
- **自动重试（两层）**：① executor 内对 5xx / 网络异常连续退避重试（0.3s/0.6s/1.2s，最多 `max_attempts=3`）；② 图级**条件回边**再补跑一轮（`retry_rounds=1`），只补跑失败的那批用例、不重跑全量，专门给 `/api/flaky` 这类概率性失败留第二次机会。两层都用尽才进归因——重试不掩盖真缺陷
- **双 Brain 可切换**：`MockBrain`（规则引擎，离线可跑、演示确定性）+ `LLMBrain`（LangChain 结构化输出，接 DeepSeek/OpenAI/通义等）
- **可观测**：报告含 Agent 思考轨迹（trace）、覆盖率、缺陷证据与截图（截图仅在 UI 用例真正跑通时产生）、以及「本轮是否降级为规则引擎」的显式声明
- **自带被测系统**：Flask Demo 应用注入 2 个 API 契约缺陷 + 1 处 Flaky 注入 + 6 个 RAG 检索缺陷开关（覆盖 9 个缺陷面），Agent 演示「发现缺陷」而非「跑一遍全绿」
- **零新增依赖**：RAG 检索默认后端用纯标准库实现 BM25（`demo_app/rag.py`），不引入 rank_bm25 / jieba / numpy 等任何检索库，离线确定性可回归
- **企业级工程化外壳**：容器化（Dockerfile + compose 双 profile）、覆盖率双重门槛（仓库级 70% + **per-file 60%**，实测分支覆盖 **不低于 91.22%**）、mypy 全绿、ruff、pip-audit 漏洞扫描 + Dependabot、依赖锁文件（pip-tools）、pre-commit、Conventional Commits 门禁（commitlint + 零依赖 Python 替代）、Issue/PR 模板、CODEOWNERS、环境分层（dev/staging/prod）——见 [工程化能力](#工程化能力)

## 工程化能力

> 这一节是**面试可追问**的部分：每一项都给出「怎么用」与「为什么这么做」，以及**哪些尚未在本机验证**。

| 能力 | 落地位置 | 怎么用 |
| --- | --- | --- |
| 容器化 | `Dockerfile`、`docker-compose.yml` | `docker compose --profile app up --build` / `--profile test up --build` |
| 覆盖率门槛（仓库级） | `pyproject.toml [tool.coverage.report]`、CI `test` job | `--cov=agenttest --cov=demo_app --cov-fail-under=70` |
| 覆盖率门槛（**每文件**） | `[tool.coverage.perfile]`、`scripts/check_coverage.py`、CI 独立一步 | `python scripts/check_coverage.py` → 逐文件判 `fail_under`；拦得住「单点失守」，仓库级拦不住 |
| LLM 链路冒烟 | `tests/test_llm_smoke.py`、`.github/workflows/llm-smoke.yml` | `pytest -m llm_smoke` → 真调 provider 跑全链路；**不进 PR 门禁**（贵/慢/判据不同），只手动触发 |
| 静态类型 | `pyproject.toml [tool.mypy]`、CI `lint` job | `python -m mypy` → `Success: no issues found in 24 source files` |
| 代码规范 | `pyproject.toml [tool.ruff]`、CI `lint` job、pre-commit | `python -m ruff check .` → `All checks passed!` |
| 漏洞扫描 | `.github/dependabot.yml`、CI `security` job | `pip-audit -r requirements.lock`（**非阻塞**，理由见下） |
| 依赖锁文件 | `requirements.lock`（pip-tools 生成）、CI `lint` job 的格式校验步骤 | `python -m piptools compile requirements.txt -o requirements.lock` |
| 依赖分层 | `requirements.txt`（运行）/ `requirements-dev.txt`（工程化） | 镜像用 `ARG INSTALL_DEV=0/1` 切换 |
| 本地钩子 | `.pre-commit-config.yaml` | `python -m pre-commit run --all-files` |
| 提交规范 | `commitlint.config.mjs`、`.husky/commit-msg`、`scripts/check_commit_msg.py` | 见 [CONTRIBUTING.md](CONTRIBUTING.md#3-提交信息规范conventional-commits) |
| 协作模板 | `.github/PULL_REQUEST_TEMPLATE.md`、`.github/ISSUE_TEMPLATE/`、`CODEOWNERS` | 开 PR / issue 时自动带出 |
| 环境分层 | `scripts/env/{dev,staging,prod}.env`、`agenttest/config.py` | `AGENTTEST_ENV=staging python -m agenttest run` |
| CI 定时与并发 | `.github/workflows/test.yml` `on.schedule` / `concurrency` | 每周日 19:00 UTC 夜间回归；同 ref 自动取消旧运行 |
| CI 失败通知 | CI `notify` job | **零 secret**：写 step summary + 用内置 `GITHUB_TOKEN` 自动开 issue（仅 `push` / `schedule` 失败时；PR 失败不开，理由见下） |

### 覆盖率

实测命令与结果（本机 `.venv`，Python 3.12.10）：

```bash
# 仓库默认配置（pyproject 里 branch = true）
.venv/Scripts/python.exe -m pytest -o addopts= -q --ignore=tests/test_ui_tool.py \
    --cov=agenttest --cov=demo_app --cov-report=term-missing
#   无 Key（= CI 口径，4 条 LLM 冒烟 skip）：TOTAL 1558 stmts / 436 branch ≥ 91.22%
#   有 Key（4 条冒烟真跑）：              TOTAL 1558 stmts / 436 branch = 91.78%
```

> **2026-10-25 更新（当前树）**：加了第三方契约支持（`scripts/run_remote.py`）与
> Chrome 探测修复之后，分母从 1558 涨到 **1618**，CI 实测（run `40165290467`）：
>
> ```
> TOTAL 1618 stmts / 113 miss / 91.61%   （门槛 70）
> 338 passed, 4 skipped, 15 xfailed in 44.56s
> ```
>
> 同一次运行的收集数是 **361**（本机有 Chrome + Key 时全量 346 passed）。
> 下面那段 91.22% / 91.78% 是 **2026-10-20 那棵树**（1558 stmts）的实测，保留原文
> 是为了说明「两个数为什么差 0.46pp」这个机制；当前值以 91.61% 为准。

> 上面这两个值都是 2026-10-20 补完 `runner.py` / `config.py` / `spec_tool.py` /
> `ui_tool.py` 四处缺口、再补上真实 LLM 链路的 4 条冒烟与 3 条 `invalid_case` 回归、
> 以及 5 条 LLM 传输层回归之后的数字；当初是 **76.88%**（1500 stmts / 311 miss）。
>
> **为什么是两个数**：覆盖率的分母不变（1558 / 436），变的是分子——无 Key 时那 4 条
> LLM 冒烟 skip，`agenttest/brain/llm_brain.py` 只有 83.9%；配上 Key 它们真跑一趟，
> 同一个文件变成 92%+，总量因此差 0.46pp。**这不是抖动，是可解释的差异**，
> 所以两个都写出来：CI 上必然是前一个数，你自己跑出后一个数时不必怀疑看错了。
>
> 真正会抖的是 `demo_app/rag.py` 那个 10% 概率返回 503 的注入缺陷（`FLAKY-001`），
> 命中重试路径时多覆盖或少覆盖几行。同口径重复跑的实测跨度是
> **91.22% ~ 92.01%**：下限 91.22% 是本机无 Key 口径最差的一次，上限 92.01% 是本机
> 连续运行里最顺的一次，CI runner 实测 91.37% 落在带内。**记账取下限 91.22%**。
> 之所以不写成一个「典型值 ± 误差」，是因为这个抖动的来源已知（见下），
> 把观测到的极值直接列出来比给一个看起来很精确的区间诚实。
> 一个区间只能说明测量有抖动，而这里真正需要说清的是「最低的那个文件离门槛有多远」，
> 那件事由下面的 per-file 表回答。
> 补的是真缺口，不是为凑数字写的空测试 —— 每一处都对应一个「原来没人验证、
> 坏了也不会有人知道」的行为，细节见下面的「覆盖率短板」表与
> `tests/test_runner_cli.py` / `tests/test_config.py` / `tests/test_spec_tool.py` /
> `tests/test_ui_tool_errors.py` 的文件头注释。

**CI 门槛取 70**，理由：低于实测口径（分支覆盖不低于 91.22%），留出约 21pp 的余量以容纳正常重构。这个门槛能拦住什么、拦不住什么——**实测口径，不是估算**：

| 假设的退化 | 反推覆盖率 | 是否击穿 70 |
| --- | --- | --- |
| `agenttest/graph/nodes.py`（356 单位，已覆盖 322）整体失去覆盖 | 75.1% | ❌ 拦不住 |
| `demo_app/rag.py`（338 单位，已覆盖 274）整体失去覆盖 | 77.5% | ❌ 拦不住 |
| `demo_app/app.py`（218 单位，已覆盖 195）整体失去覆盖 | 81.4% | ❌ 拦不住 |
| `agenttest/runner.py`（164 单位，已覆盖 152）整体失去覆盖 | 83.6% | ❌ 拦不住 |
| `agenttest/brain/llm_brain.py`（164 单位，已覆盖 140）整体失去覆盖 | 84.2% | ❌ 拦不住 |

**这张表在本轮之后几乎全是「拦不住」，这不是退步，是仓库级门槛的固有性质**：分母（1994 个单位）越大，单个文件占比越小，任何一个文件整个失守都撼动不了总量。70 这道门现在只剩一个作用——拦住「大面积同时失守」（例如换掉整个 `agenttest/tools/` 目录）。

真正拦住单点退化的手段是**每文件门槛（per-file gate）**，本轮已经落地：`scripts/check_coverage.py` 读 `--cov-report=json` 的产物，按 `pyproject.toml` 的 `[tool.coverage.perfile]` 逐个文件判。当前的活证据是 `agenttest/runner.py`：它是这套系统的主入口，**原先是 0% 覆盖（126 语句 / 34 分支，missing 10-198 全段），而仓库级 70 这道门照样绿**。把它补到 92.7% 之后，本轮参与判定的 16 个文件最低是 `demo_app/rag.py` 81.1%，于是 per-file 门槛从首轮的 30（刻意只抓 `runner.py` 一个）抬到 **60**。

> 关于抖动：`demo_app/rag.py` 有一个 10% 概率返回 503 的注入缺陷（`FLAKY-001`），它让总量在 **91.22% ~ 92.01%** 之间摆。这个幅度对 70 这道门完全不构成威胁（余量 21pp）。**反倒是上一版配置的风险更大**：当时总量 76.88%、门槛 70，只有 6.9pp 余量，而同一个缺陷的抖动理论上能吃掉其中相当一部分 —— 一个只剩几个百分点余量的门槛，迟早会在某个倒霉的 PR 上间歇性变红，然后被人用重跑糊过去。这也是本轮把测试补齐之后的一个副产品：门槛没变，但它从「刚好够用」变成了「有真实余量」。

覆盖率短板（`--cov-report=term-missing` 实测，按缺失语句数排序）——**2026-10-18 之前的表**：

| 文件 | 覆盖（旧） | 未覆盖的原因 |
| --- | --- | --- |
| `agenttest/runner.py` | **0%**（122 行全未覆盖） | CLI 入口与退出路径。测试套件直接调用 `build_context()`/图节点，不 fork 子进程跑 CLI |
| `agenttest/config.py` | 39% | 环境分层的档案读取与 `pick_int` 异常分支：既有测试不设置 `AGENTTEST_ENV`/`AGENTTEST_MAX_ATTEMPTS`，走不到 |
| `agenttest/tools/ui_tool.py` | 78% | Chrome 无头 / Selenium 分支：本条覆盖率口径是 `--ignore=tests/test_ui_tool.py`，UI 用例被排除在外；在禁止创建子进程的环境里 Chrome 也起不来，两条分支都走不到 |
| `agenttest/tools/spec_tool.py` | 32% | 需要真实 HTTP 拉取 `/openapi.json`；端到端用例只覆盖了它的一部分 |
| `agenttest/brain/llm_brain.py` | 84% | 联网调用与结构化解析那几行；失败降级路径与缺陷关联用例的白名单/兜底都有单测覆盖（见 `tests/test_llm_brain.py`） |

**这张表已经被逐条处理（2026-10-18）**，现在的实际数字：

| 文件 | 覆盖（今） | 补了什么 |
| --- | --- | --- |
| `agenttest/runner.py` | **0% → 92.7%** | `tests/test_runner_cli.py`：`parse_args` 每个 flag 与非法值、`pick_brain` 三种分支、`wait_for_health` 超时/重试、`DemoServer` 生命周期、`main` 的 0/1 两条退出路径。这是本轮最重要的一处 —— 它曾经让「主入口整个失效」在 CI 里看不出来 |
| `agenttest/config.py` | **39% → 97.4%** | `tests/test_config.py`：三层优先级（环境变量 > 档案 > 代码默认）逐层验证、dotenv 不覆盖已有变量、非法环境名报错、`llm_configured` 真假两态、`_find_chrome` 的路径有效性 |
| `agenttest/tools/ui_tool.py` | **78% → 99.2%** | `tests/test_ui_tool_errors.py`：chrome 非零退出/空输出、无 Chrome 时抛 `UiUnavailableError`、**未实现的断言类型必须判失败**（两个后端各测一遍）、selenium 异常时 driver 仍 quit |
| `agenttest/tools/spec_tool.py` | **32% → 100%** | `tests/test_spec_tool.py`：缺 `paths`、非法 JSON、非 dict 响应等契约解析异常分支 |
| `agenttest/brain/llm_brain.py` | **84% → 83.9%（无 Key）/ 92.7%（有 Key）** | 联网调用那几行只有真实 provider 能覆盖，交给 `pytest -m llm_smoke` 的 4 条冒烟用例。**同一份代码两个数字，差别就是那 4 条跑不跑**：无 Key 时它们 skip（CI 上必然如此），配了 Key 真跑一趟就多覆盖 13 行 |

**为什么这几处值得补，而不是「为凑数字」**：它们共同的特征是**坏了不会有任何一条现有测试变红**。`runner.py` 是极端例子 —— 它 0% 覆盖时，全仓总量仍是 76.88%、稳稳高于 70 那道门。**零覆盖的文件对一个「总量百分比」门禁的贡献是零，所以它对总量门禁完全隐形**：删掉它、写坏它、让它天天抛异常，总量都不动。这正是 per-file 门槛存在的理由，也是「补上它之后总量门禁反而更没用了」的原因（见上表的反推）。

其余模块普遍 80%~100%（`models.py`、`rag_metrics.py`、`graph/*` 均接近满分）。`agenttest/__main__.py` 是 3 行 CLI 薄壳，已在 `[tool.coverage.run] omit` 中排除——单独跑它没有断言价值。

上面这几处都属于「需要外部条件（CLI 子进程 / 特定环境变量 / 联网 / 真实浏览器）才能覆盖」，是**已知缺口而非遗漏**，也正是门槛取 70 而不是 90 的原因：把门槛定到实际够不到的位置，只会逼出「为凑数字而写无意义测试」。

### 真实 LLM 冒烟：为什么它不在 PR 门禁里

`tests/test_llm_smoke.py` 会**真的调外部 LLM API**，跑一次完整链路（规划 → 执行 → 归因 → 报告）。
它验证的不是「这次改动有没有引入错误」，而是「这条链路在一个真实 provider 上今天还通不通」。

三件事使它不适合当 PR 门禁：**贵**（每条用例至少一次规划 + 一次归因，按 PR 数烧额度）、
**慢且不确定**（LLM 延迟让 PR 反馈时间不可预测，而 PR 门禁的价值一半在于快）、
**判据不同**（它问的是外部依赖还认不认我们的提示词与结构化输出协议，合理频率是
发版前 / 换模型时 / 每月一次）。所以入口只有 `.github/workflows/llm-smoke.yml`，**只挂
`workflow_dispatch`**（手动点按钮，无定时、无 push/PR 触发）。

反面教材就在本仓历史里：一个挂在 PR 上、又贵又不稳定的检查，最后一定会被改成
`continue-on-error` 或者被绕过，那时它比没有检查更坏——因为它会让人以为有保护。

**断言的是结构契约，不是结果好坏。** LLM 生成的用例每次都不一样，断言「必须发现 3 个缺陷」
只会制造随机红灯。这里钉的是「一旦坏了就说明集成断了」的性质：

| 断言 | 坏了意味着什么 |
| --- | --- |
| 全链路退出码 0、`report.json` 落盘 | 链路在真实 provider 上已经断了 |
| `brain_name == "llm"` 且 `brain_fallback_reason` 为空 | 调用失败后静默降级成规则引擎，而报告仍自称 LLM |
| 用例 `kind` ∈ {api, ui, rag}、`attempts ≥ 1` | 结构化输出退化成自由文本，或用例没真的进 executor |
| 缺陷 `category` ∈ 六个枚举 | 反序列化路径没把枚举外的值收敛成 `bug` |
| `related_case_ids` ⊆ 本次真实失败集 | `_resolve_related_case_ids()` 的白名单失效，报告里每个缺陷那栏会变成噪声 |

文件里还有一条**不需要真 Key** 的反向验证 `test_fallback_path_is_visible_when_llm_breaks`：
它用替身把 `_chat()` 打坏，断言 `last_fallback_reason` 非空。这条的作用是证明上面那句
「`brain_fallback_reason` 为空」不是永远为真的空断言——如果降级从不写这个字段，
断言就毫无意义。用假 Key 即可，所以它在任何机器上都真跑，不 skip。

```bash
export AGENTTEST_LLM_API_KEY=sk-...
python -m pytest tests/test_llm_smoke.py -v -o addopts= -m llm_smoke
```

没有 Key 时那 4 条真实用例 **skip（不是 fail）**，全量套件照常绿。CI 上没配 secret 时
workflow 会在第一个 step **显式失败**并打印怎么配——静默跳过的冒烟等于没有冒烟。

#### 一个 `NO_PROXY` 里的 `[::1]` 能让整条链路连构造都失败

这是本仓第三个「传输层被环境变量接管」的坑（前两个：[`agenttest/tools/api_tool.py`] 的
`_direct_session()`、`perf/run_load.py` 的 `_OPENER`），但这次不是量错数据，是**直接崩**。

现象：真实 LLM 冒烟报 `InvalidURL: Invalid port: ':1]'`，规划与归因**全部**降级到
MockBrain，而 `brain_name` 仍是 `llm` —— 看起来像"模型服务不稳定"，实际是本地代码在
构造 HTTP 客户端时就抛异常了，一次请求都没发出去。

根因在 httpx 0.28.1 的 `get_environment_proxies()`：它给 `NO_PROXY` 每个条目分类时先判
`is_ipv4_hostname` / `is_ipv6_hostname`，而 **`[::1]`（带方括号，curl 明确支持的写法）
两个都不是**，于是落进 `else` 分支被当成域名，拼成 `all://*[::1]`；该 pattern 解析时
把 `1]` 当端口 → `InvalidURL`。这段解析发生在 `httpx.Client(...)` 构造阶段，所以
`ChatOpenAI(...)` 连实例都造不出来。

| 输入 | 结果 |
| --- | --- |
| `NO_PROXY=...,::1,...` | 正常（`is_ipv6_hostname('::1')` 为真） |
| `NO_PROXY=...,[::1],...` | `InvalidURL: Invalid port: ':1]'` |
| `URLPattern('all://[::1]')` | 正常 |
| `URLPattern('all://*[::1]')` | 崩 —— 上面就是这条路径 |

**修法**：`agenttest/brain/llm_brain.py` 的 `_direct_httpx_client(proxy="")` /
`_direct_async_httpx_client(proxy="")` 给 `ChatOpenAI` 两个 `trust_env=False` 的客户端。
**两个都要给**：`ChatOpenAI.validate_environment` 会同时建同步与异步两个默认客户端，
只传同步那个，崩点会转移到 `_get_default_async_httpx_client` —— 这个实测踩过一次，
栈里看得很清楚。

**逃生口**：需要走代理才能出网的机器，填 `AGENTTEST_LLM_HTTP_PROXY`（不是 `HTTP_PROXY`）。
**刻意不自动继承环境变量** —— 自动继承正是这个缺陷的来源，也让「LLM 调用的凭据与流量
经过不明代理」变成一个默认行为。

**验收**：`tests/test_llm_transport.py`（5 条）。升级到 langchain-openai 1.8.11
带来 httpx 0.29.0 后，上游构造期崩溃已修复；`test_bracketed_ipv6_in_no_proxy_no_longer_crashes`
现在断言 `ChatOpenAI(...)` 可正常构造。本仓库仍显式传自定义客户端，一条是显式代理的
**对偶验证**（传了 proxy 必须真的生成 mount 规则）。

### 为什么 pip-audit 是非阻塞的

它查的是**外部漏洞库**，不是本仓库的代码质量。同一条正确无误的提交，可能今天全绿、明天因为某个依赖被披露新 CVE 而变红；设成阻塞会让「与本次改动无关的失败」卡住所有人的 PR。所以：结果照跑、照进日志与 step summary 与 artifact，但不阻断；真正需要强迫升级时由 Dependabot 自动开 PR。

### ⚠️ 本机未验证项（诚实声明）

| 项 | 状态 | 原因 |
| --- | --- | --- |
| `docker build` / `docker run` | **未验证** | 本机 Docker daemon 无法启动（WSL `E_ACCESSDENIED`）。`Dockerfile` 与 `docker-compose.yml` **只通过 `docker compose --profile '*' config --quiet` 静态校验（EXIT=0）**，从未真实构建或运行。真实构建与冒烟由 CI 的 `container` job 承担。 |
| `pip-audit` | **未验证** | 需创建临时虚拟环境，沙箱拒绝 `ensurepip`（`PermissionError: [WinError 5]`）；且它把缓存写死在 `%LOCALAPPDATA%\pip-audit`，`--cache-dir` 也绕不过。仅在 CI 的 `security` job 里被真实验证。配置已就位，本地从未跑通。 |
| `pre-commit` | **未验证** | 同上（hook 需要独立虚拟环境）。配置仅通过 `yaml.safe_load` 静态语法校验；等价检查由 CI 的 `lint` job 承担。 |
| `commitlint` 完整 CLI | **未验证** | `npm install` 已走本机代理成功（`node_modules/` 存在），`commitlint.config.mjs` 的语法与规则已用真实 `@commitlint/load` + `@commitlint/lint` 验证（7 个用例全部符合预期）。但 commitlint CLI 会 spawn `git` 取提交信息，沙箱命名管道限制让 `spawn` 报 `Error: spawn EPERM`——沙箱边界，非配置问题。`.husky/commit-msg` 同样未真实触发。CI 的 `commit-msg` job 覆盖同一份规则。 |
| `requirements-dev.txt` 钉的两个版本 | **无法核对** | `pre-commit==4.3.0` 与 `commitizen==4.9.1` **本机从未安装过**（沙箱拒绝建 venv），版本号无法核对。其余六个包（pytest-cov / coverage / ruff / mypy / pip-audit / pip-tools）已用 `importlib.metadata` + `pip show` 双口径实测，**与钉版逐条一致**（详见该文件顶部核对表）。另：本机这三个包是从同机另一个 3.12 venv 复制到 `site-packages` 的，不是 `pip install` 进来的——「覆盖率 91%」「ruff 全绿」是真跑出来的，但 CI 能否解析安装这些版本号，只能等 CI 首次运行。 |


## 测试套件

采集数 **361**。计数取决于「有没有 Chrome」与「有没有 Key」两个条件，下表都给出：

| 环境 | 全量 `pytest -o addopts= -q` | `--ignore=tests/test_ui_tool.py` |
| --- | --- | --- |
| 本机（有 Chrome + `.env` 里有 Key） | **346 passed, 15 xfailed** | **342 passed, 15 xfailed** |
| CI runner（有 Chrome、无 Key；实测 run 40164876323） | **342 passed, 4 skipped, 15 xfailed** | **338 passed, 4 skipped, 15 xfailed** |

差的 4 条是真实 LLM 冒烟（`llm_smoke` marker，无 Key 时 skip）。**这 4 条 skip 不是「被禁用的测试」**：它们需要真实 provider Key，缺条件时跳过是正确行为；配上 Key 后它们真跑并真的通过（见 `llm-smoke` workflow 的 run 记录）。

> **2026-10-25 修正了一个持续很久的假象**：这张表原来有一行「CI runner（无 Chrome）→ 8 skipped」，
> 把 4 条真实浏览器用例算成了「环境不具备」。实际上 GitHub 的 ubuntu runner 自带
> `/usr/bin/google-chrome`，只是 `agenttest/config.py` 的候选路径只写了 Windows 的那四条
> （issue #24）。补上 Linux/macOS 路径与 `shutil.which` 兜底之后，CI 上的
> `342 - 338 = 4` 正是 `tests/test_ui_tool.py` 那 4 条 —— **UI 渲染断言在 Linux runner 上
> 真的跑了、且全过**，「Agent 能做 UI 验证」这条能力从此在 CI 上有据可查。

> 本轮新增 8 条 `tests/test_graph_edges.py`：专测「图本身」——条件边与回边是否真的存在、补跑是否只跑失败用例、补跑清单会不会被消费掉（防死循环）、以及「第一轮 503 / 第二轮 200 时这条用例被救回为 PASS」这条业务价值。该文件用打桩把 api/rag 执行器全部短路，**0.98 秒跑完 8 条**，不依赖网络与服务。

```bash
# 全量（含 UI）
.venv/Scripts/python.exe -m pytest -q

# 不含 UI：CI 的阻塞口径
.venv/Scripts/python.exe -m pytest -q --ignore=tests/test_ui_tool.py

# 带覆盖率门槛（CI test job 同一条命令）
.venv/Scripts/python.exe -m pytest -o addopts= -q --ignore=tests/test_ui_tool.py \
    --cov=agenttest --cov=demo_app --cov-report=term-missing \
    --cov-report=json:.coverage.json --cov-fail-under=70
#   → 有 Key：342 passed, 15 xfailed；无 Key：338 passed, 4 skipped, 15 xfailed
#   → TOTAL 1598 stmts / 446 branch ≥ 91.22%（无 Key，CI 口径）
#   → Required test coverage of 70.0% reached.

# per-file 门禁（读上一条命令产出的 .coverage.json）
.venv/Scripts/python.exe scripts/check_coverage.py
#   → [coverage-perfile] 门槛 60%（分支口径）· 参与 16 个文件（语句数 ≥ 10）· 排除 0 项
#   → [coverage-perfile] 通过：所有参与判定的文件都不低于 60%
```

> `-o addopts=` 不能省：`pyproject.toml` 里 `addopts = "-q"`，而 `-q` 会把末尾的 `312 passed, ...` 汇总行一起吞掉；命令行覆盖为空之后计数才会出现在输出与 CI 日志里。
>
> **`.env` 不是运行前提，是显式输入**：LLM 冒烟在导入期就调 `_load_dotenv()`（复用 `agenttest.config` 里同一个加载器，不另写解析），所以「Key 写在 `.env` 里」与「Key 写在环境变量里」等价。这里踩过一个坑——早期版本在模块导入时读 `os.getenv`，而 `.env` 是由 `Config.from_env()` 在更晚的时候才加载的，于是 Key 明明配好了测试却仍然 skip，skip reason 还反着说「未设置」：**永远跳过的测试永远绿，提示语还把人指向错误方向**。

**per-file 门禁的判定集合，完全继承它旁边那次 coverage 运行的 `--cov` 口径。**
本仓是 `--cov=agenttest --cov=demo_app`，参与判定 16 个文件。换成 `--cov=.`
就会把 `tests/` 也统计进来，于是 `tests/test_llm_smoke.py` 被判 **42.1% 失守** ——
那个文件 5 条用例里有 4 条在没配 key 时会 `skip`，被跳过的行当然是"未覆盖"。

这不是门禁出错，是调用方换了口径。写在这里的原因是它踩过一次（2026-10-19，
我本地用 `--cov=.` 验证，看到一条解释不通的红）。**测试文件的覆盖率不是
质量问题**：拿"测试有没有覆盖测试"当门禁，会逼着人给测试写测试。
所以两条纪律：本地复现门禁必须抄 CI 那条命令；`--cov` 口径变化时，
per-file 的门槛值要重新核一遍（分母变了，最低文件可能换人）。

| 文件 | 条数 | 覆盖 |
| --- | --- | --- |
| `tests/test_demo_app.py` | 15（13 passed + 2 xfail） | 被测系统功能 + 2 项 API 缺陷基准 |
| `tests/test_rag_engine.py` | 39 | BM25 后端、中文分词、排序/去重/索引不变量、检索指标纯函数、标注集指标复现、embedding 降级 |
| `tests/test_rag_tool.py` | 26（18 passed + 8 xfail） | RAG 工具层 + 端点契约缺陷基准（空 q / 非法 top_k / 超长 q 应 400） |
| `tests/test_rag_sut.py` | 30（25 passed + 5 xfail） | RAG 端点功能、语料增删改（含覆盖写入）、索引一致性、并发读写、缺陷复现 + 正确实现对照组 |
| `tests/test_checks.py` | 19 | executor 断言求值层：API 双断言、rag_status、未实现断言必须失败（RAG/API/UI 三处）、指数退避 |
| `tests/test_llm_brain.py` | 10 | LLM 调用失败 / 畸形输出 / 空计划时必须降级为规则引擎而不是崩掉；缺陷关联用例的白名单过滤与同 kind 兜底（用假 `_chat` 注入，不需要真 Key） |
| `tests/test_rag_coverage.py` | 8 | coverage 端点映射：声明表 vs `rag_tool` 真实调用记录（谁加了端点没同步声明就变红）、API/UI 键语义不变 |
| `tests/test_rag_eval.py` | 14 | 评测集端到端判阈值：空标注 / 被测量缺失 / 服务正常但召回为 0 都必须判失败，正确实现判通过 |
| `tests/test_api_tool.py` | 4 | 接口工具集成 |
| `tests/test_mock_brain.py` | 7 | 规划与归因 |
| `tests/test_report.py` | 3 | 报告渲染（含「降级必须在报告里可见」） |
| `tests/test_runner_e2e.py` | 1 | 端到端（必须发现 contract+bug 缺陷）。**注意：它绕过 runner 直接调 `graph.invoke`，所以它不能证明 CLI 能用** —— CLI 那层的证明在 `test_runner_cli.py` |
| `tests/test_llm_smoke.py` | **5**（4 条需真 Key，无 Key 时 skip） | 真实 LLM 链路冒烟（2026-10-19 补）：全链路退出码、报告 `brain_name` 与 `brain_fallback_reason`、缺陷 `category` 落在六个枚举内、`related_case_ids` 来自本次真实失败集。断言**结构契约**而非结果好坏——LLM 内容每次都变，断言「必须发现 3 个缺陷」只会制造随机红灯。另有一条不需要 Key 的反向验证（打坏 `_chat()` 证明降级标记可见），它同时证明上面那些断言不是空断言 |
| `tests/test_runner_cli.py` | **27** | `runner.py` 的 CLI 级测试（2026-10-18 补）：`parse_args` 的每个 flag 与非法值、`pick_brain` 的三种分支、`wait_for_health` 的超时与重试、`DemoServer` 生命周期与端口解析报错、`main()` 返回 0/1 两条退出路径。这一层原先 0% 覆盖 |
| `tests/test_config.py` | **40** | `config.py` 的三层优先级（环境变量 > 档案 > 代码默认）逐层验证、dotenv 不覆盖已有变量、非法环境名报错、`llm_configured` 真假两态、`_find_chrome` 的路径有效性（2026-10-18 补） |
| `tests/test_spec_tool.py` | **13** | 契约解析的异常分支：缺 `paths`、非法 JSON、非 dict 响应（2026-10-18 补） |
| `tests/test_ui_tool_errors.py` | **31** | UI 工具的**出错路径**（不依赖浏览器）：chrome 非零退出/空输出、无 Chrome 时抛 `UiUnavailableError`、未实现断言类型必须判失败（两个后端各测）、selenium 异常时 driver 仍 quit（2026-10-18 补） |
| `tests/test_check_coverage_script.py` | **25** | per-file 门禁脚本自身的测试：配置缺失要退出 1 不是静默通过、排除路径写错要报错、失败输出按百分比升序、JSON 里改低 1pp 必须被抓到（2026-10-18 补） |
| `tests/test_ui_tool.py` | 4 | UI 工具（**需能真正启动的 Chrome**；在禁止创建子进程的环境里这 4 条会失败，与代码无关） |
| `tests/test_graph_edges.py` | **8**（2026-10-24 新增） | **图本身的行为**，不是节点行为：① 可重试集只取 5xx/无响应，业务 4xx 不补跑；② `invalid_case` 不补跑（用例写错重跑还是错）；③ 图级与节点级可重试集必须一致；④ 编译后的图里真的存在 `executor → retrier/critic` 条件分支与 `retrier → executor` 回边；⑤ `retry_rounds=0` 时不触发；⑥ 有可重试失败时恰好补跑一轮且只跑失败用例；⑦ 补跑清单被消费、不死循环；⑧ 第一轮 503 / 第二轮 200 时该用例被救回 PASS。全部用打桩短路网络，**0.98 秒**跑完 |

15 项 xfail 是**缺陷基准**：用 `@pytest.mark.xfail(strict=True)` 包住「断言契约期望行为」的用例——缺陷存在则 xfail，缺陷被修好会 XPASS 报错提醒更新基准。另有「钉住当前实际行为」的用例直接断言缺陷现状。4 条 UI 用例的结果取决于运行环境：本机**装了** Chrome（`C:\Program Files\Google\Chrome\Application\chrome.exe`），能启动 Chrome 子进程时 4 条全部通过（即上表第一行：配了 Key 是 312 passed，无 Key 是 308 passed）；在禁止创建子进程的环境里它们会以 failed 收场（例如 `crashpad_client_win.cc:430 OpenProcess: 拒绝访问 (0x5)`），与代码无关，因此 CI 里那条全量命令设了 `continue-on-error`。

## 架构

```mermaid
flowchart TD
    U[用户: python -m agenttest run] --> R[runner]
    R --> S[被测系统 Flask Demo<br/>API + Web 页面 + RAG 检索 + 注入缺陷]
    R --> O[获取 OpenAPI 契约]
    R --> B{Brain}
    B -->|无 API Key| M[MockBrain 规则引擎]
    B -->|有 API Key| L[LLMBrain LangChain 结构化输出]
    R --> G[LangGraph 状态图]
    G --> P[planner 生成测试计划]
    P --> E[executor 执行用例 + 自动重试]
    E -->|还有 5xx 失败且轮次未用完| Rt[retrier 补跑一轮]
    Rt --> E
    E -->|无剩余可重试失败| C[critic 失败归因 / 覆盖率]
    C --> Rp[reporter 生成 HTML + JSON 报告]
    E -->|api_request| S
    E -->|rag_search RAG 工具| S
    E -->|ui_check Chrome 无头| S
```

## 快速开始（Windows）

> 完整操作手册（安装/运行/配置 LLM/故障排查/二次开发）见 [**docs/操作指南.md**](docs/操作指南.md)
>
> 想读懂代码、搞清「谁调谁、谁写谁」的读者，从 [**docs/零基础入门.md**](docs/零基础入门.md) 开始
> —— 从跑第一条命令到逐行走完五个节点，含调用链、目录地图、22 个测试文件与源码的对照表、动手练习与自测题。

### 1. 环境要求

- Python 3.11+（LangChain 1.x / LangGraph 1.x 的最低要求；本项目在 3.12 上验证）
- 本机装有 Chrome 或 Edge（用于 UI 自动化；没有也不影响 API 测试）
- 可选：DeepSeek / OpenAI / 通义等任意 OpenAI 兼容 API Key

### 2. 一键安装并运行

```bash
# Git Bash / WSL / macOS
bash scripts/demo.sh

# Windows CMD / PowerShell 双击即可
scripts\demo.bat
```

或手动执行：

```bash
python -m venv .venv
# 只跑被测系统 → 装运行依赖即可
.venv/Scripts/python.exe -m pip install -r requirements.txt   # Windows
# .venv/bin/python -m pip install -r requirements.txt          # Linux/macOS

# 要跑测试 / 覆盖率 / mypy / ruff → 装工程化依赖（它已用 -r 引用上面那份）
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt

.venv/Scripts/python.exe -m agenttest run
```

跑完打开 `reports/report.html` 查看报告。

## 常用命令

```bash
# 全量运行（API + UI + RAG，默认 MockBrain，无需 Key，28 条用例）
.venv/Scripts/python.exe -m agenttest run

# 跳过 UI 用例（25 条：15 API + 10 RAG）
.venv/Scripts/python.exe -m agenttest run --no-ui

# 使用真实 LLM 规划与归因（需配置 Key）
.venv/Scripts/python.exe -m agenttest run --force-llm

# 运行项目自身的测试套件（展示测试功底）
.venv/Scripts/python.exe -m pytest

# 带覆盖率门槛（CI test job 的同一条命令）
.venv/Scripts/python.exe -m pytest -o addopts= -q --ignore=tests/test_ui_tool.py \
    --cov=agenttest --cov=demo_app --cov-report=term-missing --cov-fail-under=70

# 静态检查（与 CI lint job 完全一致）
.venv/Scripts/python.exe -m mypy            # 需先 pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m ruff check .

# 切到 staging 配置档案（被测系统指向 5002、UI 后端固定 selenium、报告写 reports/staging）
AGENTTEST_ENV=staging .venv/Scripts/python.exe -m agenttest run

# 只跑 RAG 检索链路相关测试
.venv/Scripts/python.exe -m pytest tests/test_rag_engine.py tests/test_rag_tool.py tests/test_rag_sut.py
```

## 环境分层（dev / staging / prod）

`AGENTTEST_ENV` 选择一套配置档案，档案文件在 `scripts/env/<profile>.env`：

| 档案 | 被测系统 | UI 后端 | 报告目录 | 说明 |
| --- | --- | --- | --- | --- |
| `dev`（默认） | `http://127.0.0.1:5001` | `auto` | `reports` | 本地开发，**取值与代码默认值逐条一致** |
| `staging` | `http://127.0.0.1:5002` | `selenium` | `reports/staging` | 预发/联调，与 dev 实例并存不冲突 |
| `prod` | 生产地址（占位） | `selenium` | `reports/prod` | 只读契约验证，重试收紧到 1 次，报告独立归档 |

**取值优先级（从高到低）：真实环境变量（含 `.env`）> 档案文件 > 代码默认值。**

关键设计：`scripts/env/dev.env` 的每个值都与 `agenttest/config.py` 的代码默认值一致，因此**不设置 `AGENTTEST_ENV`（也不设任何相关环境变量）时的行为，与引入环境分层之前完全相同**——已由既有 121 条测试回归确认。`AGENTTEST_ENV` 写成非法值会直接 `ValueError`（明确报错优于静默跑错环境），而不是悄悄回落到 dev。

LLM Key 一律只写进 `.env` 或真实环境变量，**绝不写进档案文件**（档案文件是入库的，见 `scripts/env/prod.env` 顶部的说明）。

## 容器化

```bash
# 静态校验（不需要 daemon，CI 的 container job 第一步就是它）
# ⚠️ 必须带 --profile '*'：两个 service 都挂了 profiles，不带 profile 时
#    config 会把它们全过滤掉，退化成 `services: {}` 却依然 EXIT=0。
docker compose --profile '*' -f docker-compose.yml config --quiet

# 路径一：只起被测系统 → http://127.0.0.1:5001
docker compose --profile app up --build demo-app

# 路径二：只跑项目测试套件（含覆盖率门槛，等价 CI 的 test job）
docker compose --profile test up --build --abort-on-container-exit tests

# 两条一起（测试会等 demo-app healthy 之后再启动）
docker compose --profile app --profile test up --build
```

镜像基于 `python:3.12-slim`（与 CI 及本机 `.venv` 的 3.12 对齐，避免版本漂移）。`Dockerfile` 用 `ARG INSTALL_DEV` 区分两批依赖：`0` 只装 `requirements.txt`（起被测系统），`1` 额外装 `requirements-dev.txt`（跑测试与覆盖率）。依赖层与源码层分离，改代码不会让依赖层缓存失效。

**容器内必须绑 `0.0.0.0`**：`demo_app/app.py:305` 原本写死 `host="127.0.0.1"`，那在容器里是**容器自身的回环**，宿主经 `-p 5001:5001` 转发进来的连接会被容器网络栈直接 reset，表现为 `curl: (56) Recv failure: Connection reset by peer`——容器日志却显示 `* Running on http://127.0.0.1:5001`，看起来一切正常。现在该行读 `os.getenv("AGENTTEST_BIND_HOST", "127.0.0.1")`，默认值与改动前**逐字符一致**，只有 `Dockerfile` 与 `docker-compose.yml` 显式注入 `AGENTTEST_BIND_HOST=0.0.0.0`。已在本机用 `netstat -ano` 实测两侧都符合预期：

```
不设该变量           → TCP 127.0.0.1:5001 LISTENING
AGENTTEST_BIND_HOST=0.0.0.0 → TCP 0.0.0.0:5001   LISTENING
```

CI 的冒烟步骤也据此改成**双段探活**（`docker exec` 查容器内 + `curl` 查宿主侧），失败时能直接区分「服务没起来」与「服务起来了但宿主不可达」，而不是只丢一句 reset。

**构建上下文**由 `.dockerignore` 收窄：排除 `.git/`（完整历史）、`.venv/`（数百 MB）、`__pycache__/`、各类工具缓存、`reports/`、`.tmp/`，以及 `.env*`——后者可能含 `AGENTTEST_LLM_API_KEY`，而**镜像层里删掉的文件依然留在历史层里**，必须在上下文阶段就挡掉。`.dsh-vision-router/`（本机调试截图，文件名还编码了本机绝对路径）同样排除，它不该出现在任何产物中。刻意**不排除** `README.md` / `LICENSE` / `pyproject.toml`：`pyproject.toml` 声明了 `readme = "README.md"`，将来若加 `pip install .`，缺这些文件会直接构建失败。

> ⚠️ `docker compose config --quiet` 只能校验**编排文件语法**，证明不了任何一层是否真的能装上、能不能跑起来——那是 `container` job 在 CI 上做的事。本地从未构建过镜像。

**为什么必须 `python -m pytest` 而不是裸 `pytest`**：镜像里没有 `pip install -e .`，`demo_app/` 不在 `site-packages`。裸 `pytest` 不会把 WORKDIR 加进 `sys.path`，容器内会直接 `ModuleNotFoundError: No module named 'demo_app'`——与 CI 那条坑是同一回事。

> ⚠️ **本机未验证**：本开发沙箱的 Docker daemon 无法启动（WSL `E_ACCESSDENIED`）。`Dockerfile` 与 `docker-compose.yml` **只做过 `docker compose --profile '*' config --quiet` 静态校验（EXIT=0），从未真实 `docker build` 或 `docker run`**。真实构建 + 探活冒烟由 CI 的 `container` job 承担（`docker/build-push-action` 构建两个镜像，运行镜像探 `/openapi.json`，测试镜像内跑测试套件）。
>
> 另需说明这条静态校验的**实际强度**：它只证明「YAML 语法合法 + 变量插值能求值 + service 定义结构正确」，**证明不了**镜像能不能装上依赖、容器能不能起来。而且不带 `--profile '*'` 时它会退化成校验 `services: {}`——同样 EXIT=0，属于假绿。


## 配置真实 LLM（可选）

复制 `.env.example` 为 `.env` 并填写，或直接设置环境变量：

```bash
export AGENTTEST_LLM_API_KEY=sk-xxxx
export AGENTTEST_LLM_BASE_URL=https://api.deepseek.com/v1   # 以 DeepSeek 为例
export AGENTTEST_LLM_MODEL=deepseek-chat
```

配置后运行 `--force-llm`，Agent 会真正调用 LLM：读取契约摘要 → 结构化生成 12~20 条用例 → 失败结果交给 LLM 归因。未配置 Key 时自动降级 MockBrain，保证离线可演示。

## 被测系统与注入缺陷

`demo_app/` 是一个带缺陷的待办清单服务（Flask），契约在 `demo_app/openapi.json`：

| 缺陷 | 位置 | 契约要求 | 实际行为 |
| --- | --- | --- | --- |
| BUG-API-001 契约不符 | `GET /api/todos?status=invalid` | 400 | 500 |
| BUG-API-002 缺失参数校验 | `POST /api/todos` 空 title | 400 且不落库 | 200 且写入脏数据 |
| FLAKY-001 不稳定服务 | `GET /api/flaky` | 200 | 约 10% 概率 503（触发 Agent 重试） |

另有 RAG 检索链路的 6 个缺陷开关，见下一节。

运行一次演示（`--no-ui`），Agent 实测会发现 **11 条缺陷记录**：2 条 API 契约/校验 + 9 条 RAG 检索，并在 trace 中展示重试过程。

> **11 是记录条数，不是缺陷种类数。** 实测三种口径（同一份被测服务）：
>
> | 口径 | 缺陷记录 | 按标题去重 |
> |---|---:|---:|
> | `MockBrain`（无 Key，默认） | 11 | **7** |
> | 真实 LLM（`--force-llm`，DeepSeek） | **4 或 5**（每次生成不同） | 与记录数相同，无重复 |
>
> 去重后变少只发生在 MockBrain 上：它按「每条失败用例 ⇒ 一条缺陷」归因，而 `BUG_RAG_LOOSE_CONTRACT` 这一个开关被 4 条用例分别撞到（空 `q` / 超长 `q` / `top_k=0` / 非数字 `top_k`），于是记成 4 条。真实 LLM 会把同类失败合并成一条，所以它报得少（4–5 条）但基本不重复。
>
> **面试别说「11 个里 7 个是人没发现的」**。去数过：注入面共 9 个，其中 8 个都有人类 `xfail` 钉住，唯一人类零覆盖的是 `/api/flaky`（概率性缺陷）。真正可讲的是「Agent 在不知开关位置的前提下，把人类已知的缺陷独立抓回来了，并且额外抓到了没人写用例的那个」。

## RAG 检索链路测试

除 API / UI 之外，本项目还把**检索链路（RAG）**当作一类被测对象：检索质量不能只靠「接口返回 200」判定，必须对召回、排序、去重、索引一致性下断言，并把 recall@k / MRR 这类**可量化指标**写进证据。

### 被测端点（`demo_app/rag.py`，纯标准库 BM25）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/rag/search?q=<query>&top_k=<int>` | 返回 `{query, top_k, hits[{doc_id,score,rank,text}], index{backend,size,version}}`；`q` 缺失/为空/超长(>200)、`top_k` 非正/超过上限 50 时返回 400 |
| GET | `/api/rag/index` | 索引与语料元信息：`backend` / `size` / `version` / `doc_ids` / `index_size` |
| POST | `/api/rag/reindex` | 依据当前语料重建索引，返回新的 `version`（验证索引与语料一致性） |
| POST | `/api/rag/docs` | 新增/覆盖语料文档（`doc_id` + `text`，**upsert 语义**：同 `doc_id` 覆盖写入并先清旧倒排项，响应带 `upserted` 标志），返回新 `version`；`openapi.json` 只声明 201/400，没有 409 |
| PATCH / DELETE | `/api/rag/docs/<doc_id>` | 更新 / 删除语料文档（用于验证「删除后仍被召回」这类陈旧索引缺陷） |

默认语料 11 篇：5 篇中文（`DOC-CN-001..005`）+ 4 篇英文（`DOC-EN-001..004`）+ 2 篇精确并列的 `DOC-TIE-001/002`（用于暴露并列排序缺陷）。

**两套后端**：默认 `bm25`（纯标准库实现，离线、确定性、可回归）；另留可选 `embedding` 后端（走 LLM/embedding API，**仅在有 Key 时启用**，依赖延迟导入，缺 Key 或调用失败时自动降级回 BM25 并在 `GET /api/rag/index` 的 `fallback` 字段说明原因）。CI 与演示全程走 BM25，不依赖网络。

### RAG 注入缺陷表（`demo_app/rag.py` 的 `RAG_BUGS`，默认全开）

| 缺陷开关 | 缺陷类别 | 契约要求 | 实际行为 |
| --- | --- | --- | --- |
| `BUG_RAG_CJK_TOKENIZER` | 召回 | 中文查询「向量数据库」应召回 `DOC-CN-002` | 整段连续中文只切一个 token，中文查询召回为 **0** |
| `BUG_RAG_SORT_ASC` | 排序 | `hits` 按 score 降序 | 按 score **升序**返回 |
| `BUG_RAG_NO_TIEBREAK` | 排序 | 分数并列时按 `doc_id` 升序 | 返回 `DOC-TIE-002` 在 `DOC-TIE-001` 之前 |
| `BUG_RAG_DUPLICATE_HITS` | 去重 | 同一 `doc_id` 在 `hits` 中只出现一次 | 多 term 命中同一文档产生重复 hits（`DOC-EN-001` 出现 2 次） |
| `BUG_RAG_STALE_INDEX` | 索引一致性 | 删除文档后不得再被召回 | 倒排索引未同步 → ghost hit，`index_size(12) != size(11)` |
| `BUG_RAG_LOOSE_CONTRACT` | 契约边界 | 空 `q` / 超长 `q` / `top_k<=0` / `top_k>50` 返回 400 | 一律静默修正后返回 200 |

### 检索质量指标定义

- **recall@k** = |top-k 召回的 doc_id ∩ 标注相关 doc_id| / |标注相关 doc_id|（单查询；多查询取算术平均）
- **MRR** = mean(1 / 首个相关文档的 rank)，未召回相关文档时该查询 RR=0

指标由 `agenttest/tools/rag_metrics.py`（纯函数）计算，写入 `TestResult.metrics` 与 `evidence`/`notes`，因此可被 pytest 直接断言。

标注集（7 条查询，4 英文 + 3 中文）就是 `agenttest/tools/rag_metrics.py` 里的 `LABELED_QUERIES` 常量——文档里的数字由它复现，`tests/test_rag_engine.py` 有一条用例专门断言「文档写的 0.5714 / 1.0000 与代码算出来的一致」，防止文档与实现漂移。

实测数值（同一套 7 条查询，`agenttest/tools/rag_metrics.py` 口径，k=5）：

| 实现 | recall@5 | MRR |
| --- | --- | --- |
| 缺陷实现（`RAG_BUGS` 全开，即默认状态） | **0.5714** | **0.5714** |
| 正确实现（`RAG_BUGS` 全关） | **1.0000** | **1.0000** |

差距全部来自 3 条中文查询（「向量数据库」「中文分词质量」「索引重建」）在缺陷实现下召回为 0；4 条英文查询两种实现都命中且排第 1。

### 如何运行 RAG 测试

```bash
# 端到端：报告里会出现 RAG-001..RAG-010，并把检索缺陷归因成 relevance / contract / bug 条目
.venv/Scripts/python.exe -m agenttest run --no-ui

# 只跑新增的 RAG 相关测试
.venv/Scripts/python.exe -m pytest tests/test_rag_engine.py tests/test_rag_tool.py tests/test_rag_sut.py

# 手动验证某个缺陷（ghost hit）
.venv/Scripts/python.exe -c "from demo_app.rag import RagService; s=RagService(); s.add_doc('D1','ghost probe'); s.remove_doc('D1'); print(s.search('ghost probe',5))"
```

Agent 侧新增的 RAG 断言类型：`rag_hits_include` / `rag_rank_monotonic` / `rag_tie_by_doc_id` / `rag_no_duplicate` / `rag_recall_at_least` / `rag_mrr_at_least` / `rag_no_ghost_hit` / `rag_status`，由 `agenttest/graph/nodes.py` 的 RAG 分派分支求值；`Defect.category` 新增 `relevance` 取值承载检索质量类归因。

三条求值路径（RAG / API / UI）遵循同一条口径：**未实现的 `check.type` 一律判失败，不得静默跳过**。RAG 由 `_eval_rag_check` 末尾兜底返回 `ok=False`；API 由 `_eval_api_check` 兜底返回 `ok=False`；UI 由 `agenttest/tools/ui_tool.py` 两个后端分支的 `else` 分支各追加一条 `ok=False` 的 result（否则 `all([])` 恒为 `True`，会让挂了未识别断言的用例假绿）。

## 工作原理

### LangGraph 五节点流水线（含一处条件边与一条回边）

```mermaid
flowchart LR
    P[planner<br/>生成测试计划] --> E[executor<br/>执行用例 + 节点内重试]
    E -->|还有 5xx/无响应失败<br/>且轮次未用完| R[retrier<br/>算出待补跑用例]
    R -->|只补跑这批失败的<br/>不重跑全量| E
    E -->|无可重试失败<br/>或轮次已用完| C[critic<br/>归因缺陷]
    C --> RP[reporter<br/>HTML + JSON 报告]
```

```mermaid
sequenceDiagram
    participant U as 用户
    participant G as LangGraph
    participant B as Brain
    participant T as 工具层
    U->>G: invoke({goal, spec})
    G->>B: make_plan(契约摘要)
    B-->>G: 28 条用例（15 API + 3 UI + 10 RAG）
    G->>T: api_request / ui_check / rag_search
    T-->>G: 结构化结果（status/body/DOM/hits）
    Note over G: 条件边判：还有 5xx 失败吗？→ retrier 补跑一轮（retry_rounds 默认 1）
    G->>B: analyze_failures(失败结果)
    B-->>G: 缺陷列表（bug/contract/flaky/relevance）
    G->>G: reporter 产出 HTML+JSON 报告
```

> **关于「有环」这件事**：executor 之后的出边是**条件分支**（`add_conditional_edges`），
> 走 `retrier` 还是 `critic` 由 `_route_after_executor` 运行时决定；`retrier -> executor`
> 是一条**真实的回边**。这两点在 `agenttest/graph/build.py` 里，由
> `tests/test_graph_edges.py::test_graph_has_conditional_edge_and_back_edge` 机器化守卫——
> 谁把条件边改回单条 `add_edge`，测试就红。
>
> **为什么需要跨轮补跑**：executor 内部的重试是**同一次执行里的连续退避**
> （0.3s/0.6s/1.2s），对偶发 503 常常在整个抖动窗口内连续失败；跨轮补跑把时间
> 窗口拉开，`/api/flaky`（10% 触发）这种概率性失败才有机会第二轮通过，不被误判成
> 缺陷。轮次刻意压到 1（`Config.retry_rounds`）：轮次越多越像用重试掩盖真缺陷。
>
> **没有的东西，别当成有**：没有 checkpointer（进程中断无法断点续跑）、没有
> `interrupt`（无人工介入）、没有 `Send`/subgraph（无并行分发）。这三项在
> `docs/面试QA.md` 的 Q24「下一步」里。

### 设计要点（面试可直接讲）

1. **Brain 抽象**：`BaseBrain` 协议同时被规则引擎与 LLM 实现——展示「AI 能力可替换」的系统设计，也保证无 Key 时可演示、CI 可回归。
2. **确定性工具层**：Agent 只负责「决策」（规划/归因），执行走确定性代码（requests / Chrome 无头 / BM25 检索），结果可复现——这是测试系统的基本要求。
3. **结构化输出**：LLMBrain 用 `with_structured_output` 把 LLM 输出约束为 Pydantic 模型，杜绝自由文本解析的脆弱性。
4. **可观测性**：每个节点写入 trace，报告呈现完整思考轨迹——调试、演示、面试都能用。
5. **失败重试与归因分离**：两层重试——① executor 内对 5xx/网络错误连续退避（最多 `max_attempts=3` 次）；② 图级条件回边补跑一轮（`retry_rounds=1`）。两层都用尽仍失败才进入 critic 归因，避免把 Flaky 误报成 Bug。补跑只针对「5xx/无响应且不是用例写错」的结果，业务 4xx 一律不补跑（那是确定性行为，重跑只会拖慢流水线）。
6. **检索质量可量化**：RAG 断言不止看 HTTP 200，而是把 recall@k / MRR / rank 单调 / 并列稳定 / 去重 / ghost hit 变成可断言的指标——「检索效果变差」从主观描述变成可回归的数字。

## 项目结构

```
├─ agenttest/            # Agent 主包
│  ├─ brain/             # MockBrain（规则引擎）/ LLMBrain（LangChain）
│  ├─ graph/             # LangGraph：state / nodes / build
│  ├─ tools/             # api_request / ui_check / fetch_openapi / rag_tool / rag_metrics
│  ├─ report/            # HTML 报告渲染
│  ├─ config.py / models.py / runner.py   # config.py 含 dev/staging/prod 环境分层
├─ demo_app/             # 被测系统（Flask + OpenAPI + RAG 检索 + 注入缺陷）
├─ tests/                # 项目自身 pytest（332 collected，以 `pytest --collect-only` 输出为准；4 条 UI 需浏览器、4 条 LLM 冒烟需 Key，缺条件时 skip，15 条缺陷基准 xfail）
│  └─ test_llm_transport.py  # 钉「LLM 链路的 HTTP 客户端不吃代理环境变量」（5 条，含 1 条反向验证）
├─ docs/                 # 简历描述 / 面试 QA / 架构文档
├─ scripts/              # demo.bat / demo.sh 一键演示
│  ├─ check_commit_msg.py  # 零依赖的 Conventional Commits 校验（无 Node 环境的降级路径）
│  └─ env/               # 配置档案：dev.env / staging.env / prod.env
├─ .github/              # CI workflow / Dependabot / PR 与 Issue 模板
├─ .husky/               # commit-msg 钩子（调用 commitlint）
├─ reports/              # 运行产物（HTML/JSON 报告 + 截图）
├─ Dockerfile / docker-compose.yml / .dockerignore   # 容器化（app / test 两个 profile）
├─ requirements.txt      # 运行依赖（全 == 钉死）
├─ requirements-dev.txt  # 工程化依赖（在其之上叠加 pytest-cov / mypy / ruff / pip-audit / pre-commit）
├─ requirements.lock     # pip-tools 生成的完整锁文件（CI 的 lint job 只校验「存在 + 每行是合法 pin」，不重新解析依赖树）
├─ pyproject.toml        # 打包元数据 + [tool.mypy] / [tool.ruff] / [tool.coverage.*]
├─ .pre-commit-config.yaml / commitlint.config.mjs
└─ README.md / CONTRIBUTING.md / CHANGELOG.md / CODEOWNERS
```

## 常见问题

- **没有 Chrome / Chrome 起不来会怎样？** UI 用例会失败并在报告中标注「UI 后端不可用」，API 与 RAG 用例照常；也可 `--no-ui` 跳过。注意 `auto` 后端只看 Chrome **是否存在**（`config.py` 的 `_find_chrome()` 是 `Path.exists()`），Chrome 存在但被沙箱禁止启动时不会退回 Selenium。
- **UI 自动化为什么不用 Selenium/Playwright？** 项目默认用系统 Chrome 无头模式（`--dump-dom` + 截图），零驱动零下载；同时内置 Selenium 后端，`--ui-backend selenium` 可切换，体现多方案能力。
- **RAG 为什么要自己实现 BM25？** 为了不引入任何第三方依赖、保证离线确定性可回归；embedding 后端是可选增强，缺 Key 自动降级，不影响 CI。
- **怎么把 MockBrain 换成真 LLM？** 配置 `AGENTTEST_LLM_*` 环境变量后加 `--force-llm`。
- **Python 3.8/3.9/3.10 能跑吗？** 不行，升级后的 LangChain 1.x / LangGraph 1.x 需要 Python 3.11+；本机验证用 Python 3.12。CI 与容器统一用 3.12。
- **CI 有哪些 job？** 六个：`test`（测试 + 覆盖率门槛）、`lint`（mypy + ruff + 锁文件校验）、`container`（compose 静态校验 + 构建 + 冒烟）、`security`（pip-audit，非阻塞）、`commit-msg`（Conventional Commits）、`notify`（仅在失败时触发）。每个 job 都有 `timeout-minutes` 与 pip 缓存；同分支连续 push 会由 `concurrency` 自动取消旧运行。
- **为什么 CI 里 `pip-audit` 不阻塞？** 它查的是外部漏洞库，与本次改动的代码质量无关；一条正确的提交也可能隔天因为某个依赖被披露新 CVE 而变红。结果照进日志、step summary 与 artifact，但不拦 PR。需要强迫升级时由 Dependabot 自动开 PR。
- **Dependabot 的配置有哪些坑？** 三条，都写在 `.github/dependabot.yml` 的头部注释里：① `labels` 里的每个名字**必须先在仓库里存在**，否则每个 PR 都会留一条「The following labels could not be found」评论并随之发一封邮件（2026-10-13 因此产生 12 条评论）；② **不要写 `reviewers`**——这个属性正在弃用（官方 dependabot 文档：「the `reviewers` property is closing down」），且它是多余的：review 请求已经由 `CODEOWNERS` 自动产生，两处都写只是把同一份声明写两遍。注意 **`CODEOWNERS` 在单人仓库里同样会请求 review，因此每开一个 PR 仍会有一封「Review requested」邮件**——那是 `CODEOWNERS` 生效的代价，代码侧关不掉（实测：`atd` 与 `p02` 的 dependabot 配置从来没有 `reviewers` 字段，它们的 PR 一样被请求 review）；③ `groups` 的顺序有意义：一个依赖命中多个组时只进**第一个**命中的组，所以「必须锁在一起」的组要排在通配组前面，否则 `langchain` 的补丁级更新会被 `pip-patch` 先抓走，出现「只升了 langchain、没升 langgraph」的装不上的中间态。
- **CI 失败会通知我吗？** 分两种：**运行页面的 Step Summary 一律写**；**issue 只在 `push` 与 `schedule` 失败时开**（`if: failure() && (github.event_name == 'push' || github.event_name == 'schedule')`），用仓库内置 `GITHUB_TOKEN`，**不需要配置任何 secret**。
  PR 失败不开 issue 是有意的：PR 的 CI 状态本来就显示在 PR 页面上，再开一个 issue 等于把同一条信息发两遍；更糟的是 PR 常被 force-push，issue 里的提交号很快指向一个不存在的状态。
  实测代价：2026-10-13 的 4 个 dependabot PR 各留了一个 issue（标题形如「CI 失败：5/merge」），失败原因完全相同。想接企业微信/钉钉机器人（需要 webhook secret）的做法写在 workflow 的注释里，代码中刻意不引用不存在的 secret。
- **为什么同时有 commitlint 和 scripts/check_commit_msg.py？** commitlint 要求本机有 Node + `npm install`；在只有 Python 的机器上就废了。Python 版零依赖，是**降级路径**而非重复劳动，也保证即使移掉 `package.json`，提交规范门禁依然成立。
  两者还有一个不对称之处：Python 版按作者跳过机器人提交（`SKIP_AUTHORS = ("dependabot[bot]", "github-actions[bot]")`），commitlint 只拿到提交文本、拿不到作者。所以 Dependabot 的分组升级标题（固定句式，实测 76/77 字符，超过本仓 72 上限）只在 commitlint 这一侧判红。处理方式是给 `commitlint.config.mjs` 加一条只匹配该固定句式的 `ignores`，**长度上限本身没有放宽**——它是给人的约束，不该为了迁就机器人而对所有人工提交一起放松。
- **`ruff format` 为什么一开始没启用、后来为什么又启用了？** 起初实测 `ruff format --check .` → 「35 files would be reformatted, 11 files already formatted」（EXIT=1）。挂进 pre-commit 后任何人 commit 一次就会被强制格式化 35 个业务文件，跨越当时「只动工程化外壳」的边界，所以先只跑 `ruff check`。**2026-10-18 把存量一次清完**：`ruff format .` 重排 38 个文件、12 个已合规，重排后 `50 files already formatted`；同一棵树复跑 `pytest -o addopts= -q` 仍是 **301 passed / 15 xfailed**、`python -m mypy` 仍是 **24 source files 零问题**——证明这次重排只动空白。存量清零之后才把 `ruff-format` 同时挂进 pre-commit 与 CI 的 `lint` job（两边同一口径，都跑 `--check`），此后再有人提交未格式化的代码会当场被拦。

## License

MIT
