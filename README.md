# hitsz-campus-api

> 社区维护的哈尔滨工业大学（深圳）/ 哈工大校园系统 HTTP 协议参考、OpenAPI 3.1 规范、脱敏 Mock 样本与轻量级多语言参考客户端，整理自 [`OH-MY-HITA`](https://github.com/oh-my-hita) 移动端与桌面端实践。

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1.0-green.svg)](openapi/)

## ⚠️ 合规与免责声明

1. **非官方社区项目**：本仓库为开源社区根据 `OH-MY-HITA` 实际接入经验整理的**非官方**校园接口协议参考，与哈尔滨工业大学（深圳）及各系统供应商无隶属或官方背书关系。
2. **仅限合法本人授权访问**：所有接口示例均假定用户使用**本人合法的校园统一身份认证账号或个人登录会话**，用于学习交流、个人课表/作业聚合及校园效率工具互操作。
3. **禁止滥用**：严禁将本仓库用于绕过验证码/风控、未授权抓取他人隐私数据、高频压测/恶意刷课或任何违反校规校纪与法律法规的行为。
4. **零隐私与零凭据**：仓库内所有文档示例、OpenAPI 样例与 `fixtures/` 均为 100% 虚构占位数据（如学号 `2026000001`、姓名 `示例同学`、会话 `example-session-placeholder`），不包含任何真实学生信息或真实 Cookie/凭据。

---

## 🗺️ 系统架构总览

```text
                ┌──────────────────────────────────────┐
                │  统一身份认证 CAS (ids.hit.edu.cn)    │
                │  校外镜像 (ids-hit-edu-cn-s.hitsz...) │
                └──────────┬───────────────────────────┘
                           │ 浏览器登录 / 会话 Cookie
       ┌───────────────────┼───────────────────┬───────────────────┐
       ▼                   ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│  教务系统 EAS │   │  校园生活门户 │   │  作业提交平台 │   │ 教师与课程资源 │
│  mjw / jw    │   │ dxcdp/utszlib│   │Grader/GeniusTA│  │homepage / HOA│
│              │   │  /lab(LIMS)  │   │              │   │              │
└──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
```

---

## 📊 已收录校园系统矩阵

> 🔍 **想一页查阅全部 388 条 API 路径与中文用途？** 直接看自动生成的 **[API 一页速查目录 (`docs/API-INDEX.md`)](docs/API-INDEX.md)**。

| 模块 | 典型主机（直连 / 校外代理） | 认证机制 | 核心能力 | 详细文档 | OpenAPI 3.1 |
| --- | --- | --- | --- | --- | --- |
| **统一身份认证 & 代理** | `ids.hit.edu.cn` / `ids-hit-edu-cn-s.hitsz.edu.cn` | CAS `CASTGC` + 业务域 Cookie | 登录态判定、WebVPN/aTrust 域名切换、安全边界 | [01-cas-sso.md](docs/01-cas-sso.md) | — |
| **教务系统 (EAS)** | `mjw.hitsz.edu.cn/incoSpringBoot`<br>`jw.hitsz.edu.cn` / `jw-hitsz-edu-cn.hitsz.edu.cn` | Bearer 令牌 + `rolecode` / Web 会话 `JSESSIONID+route` 或 `SESSION` | 学期、周/总课表、Web 成绩与 GPA、真实学分进度群、校历、考试、空教室、课程库、全校课表、抽签、培养方案、选课与办理流 | [02-eas-academic.md](docs/02-eas-academic.md) | [eas.openapi.json](openapi/eas.openapi.json)<br>[eas-workflows.openapi.json](openapi/eas-workflows.openapi.json) |
| **校园生活门户** | `dxcdp.hitsz.edu.cn`<br>`www.utszlib.edu.cn` / `www-utszlib-edu-cn-s.hitsz.edu.cn`<br>`lab.hitsz.edu.cn` | 门户 `t` 换 `token` / 智慧墙与静音仓 MD5 签名 + `pima.space-reservation-fg.sid` / LIMS Cookie | 校园卡余额与流水、门户应用目录/图书借阅/我的申请/6类资讯 JSON、图书馆智慧墙与静音仓、实验中心课表 | [03-campus-portal.md](docs/03-campus-portal.md) | [campus-portal.openapi.json](openapi/campus-portal.openapi.json) |
| **作业与实验提交** | `grader.hitsz.edu.cn`<br>`geniusta.hitsz.edu.cn:10086` | Grader `sessionid` Cookie<br>GeniusTA `gta_prod_session_<id>` + `X-GeniusTA-Session` | 账号校验、课程与作业拉取、分段截止覆盖、提交记录查询、报告上传回执 | [04-homework-grader-geniusta.md](docs/04-homework-grader-geniusta.md) | [homework.openapi.json](openapi/homework.openapi.json) |
| **教师主页 & HOA** | `homepage.hit.edu.cn`<br>可配置 `HOA_BASE_URL` | 公开访问 / HOA 可选 `X-Api-Key` | 教师姓名检索、个人资料与分栏解析、HOA 课程攻略搜索/阅读/校验/PR 共建 | [05-teacher-and-resources.md](docs/05-teacher-and-resources.md) | [teacher-resources.openapi.json](openapi/teacher-resources.openapi.json) |
| **学工、一站式与校园子系统** | `xuegong.hitsz.edu.cn`<br>`i.hitsz.edu.cn/service`<br>`info.hitsz.edu.cn` / `jxypt` / `gongyu` / `xuefei` | CAS SSO 业务 Cookie / RuoYi Token | 学工审批流与奖助/请假记录、一站式 150 项服务目录与待办、办公信息网 24 栏目检索、教学云与公寓公告 | [06-student-affairs-and-services.md](docs/06-student-affairs-and-services.md) | [campus-services.openapi.json](openapi/campus-services.openapi.json) |
| **大学城一卡通微信小程序生态** | `yktdt.utsz.edu.cn`<br>`yktwtt.utsz.edu.cn`<br>`yktline` / `yktsport` / `ykthot` / `yktrs` / `yktms-cs` | `synjones-auth` / OAuth2 Cookie + `Console-*` / `accesstoken` | 校园卡余额/付款码/账单统计、5 种宿舍水电费余额、校园卡延期、大学城体育中心实时空场次与订场、宿舍热水与门锁 | [07-utsz-wechat-miniapp.md](docs/07-utsz-wechat-miniapp.md) | [utsz-miniapp.openapi.json](openapi/utsz-miniapp.openapi.json) |

---

## 📁 目录结构

```text
hitsz-campus-api/
├── docs/                           # 中文协议指南（鉴权链、代理域、字段映射与解析坑点）
│   ├── API-INDEX.md                # 自动生成的全部 388 条 API 一页速查表
│   ├── 01-cas-sso.md
│   ├── 02-eas-academic.md
│   ├── 03-campus-portal.md
│   ├── 04-homework-grader-geniusta.md
│   ├── 05-teacher-and-resources.md
│   ├── 06-student-affairs-and-services.md
│   └── 07-utsz-wechat-miniapp.md
├── openapi/                        # OpenAPI 3.1.0 JSON 规范（零外部依赖可校验）
│   ├── eas.openapi.json
│   ├── eas-workflows.openapi.json
│   ├── campus-portal.openapi.json
│   ├── campus-services.openapi.json
│   ├── utsz-miniapp.openapi.json
│   ├── homework.openapi.json
│   └── teacher-resources.openapi.json
├── fixtures/                       # 100% 合成脱敏响应 JSON 样本
├── examples/                       # 零第三方运行时依赖的参考客户端 + 离线 Mock 测试
│   ├── python/                     # Python 3 stdlib (urllib.request + http.server)
│   ├── typescript/                 # Node >= 18 ESM (fetch + node:http) + .d.ts
│   └── kotlin/                     # JDK 17 stdlib (java.net.http.HttpClient)
├── scripts/
│   ├── generate_api_index.py       # 从 OpenAPI 自动生成/校验 docs/API-INDEX.md
│   ├── validate_specs.py           # OpenAPI 3.1 结构、$ref 与 fixture 完整性校验
│   └── verify_no_pii.py            # 零 PII / 零凭据静态扫描器
├── AGENTS.md                       # AI Agent 协作与安全规范
├── CONTRIBUTING.md                 # 贡献流程与脱敏检查清单
└── LICENSE                         # MIT
```

---

## 🚀 快速开始与离线验证

所有校验脚本与客户端单测均使用 **Python 3 标准库** 与 **Node.js >= 18 标准库**，无需安装第三方包，完全离线运行：

```bash
# 1. 校验所有 OpenAPI 3.1 规范、$ref 引用及脱敏 fixtures
python -B scripts/validate_specs.py

# 2. 运行 Python 参考客户端离线 Mock-HTTP 集成测试
python -B examples/python/test_client.py

# 3. 运行 TypeScript / Node ESM 参考客户端离线 Mock-HTTP 集成测试
node examples/typescript/test_client.mjs

# 4. 运行隐私与凭据安全扫描（确保零真实学号/手机号/Cookie/密钥）
python -B scripts/verify_no_pii.py --all

# 5. （可选，需联网）运行公开免登录接口在线冒烟测试，检测上游路径或字段漂移
python -B scripts/smoke_test_public.py --no-proxy
```

### Python 客户端最小示例

```python
from examples.python.hitsz_campus_api import (
    HitszEasWebClient,
    CampusCardClient,
    GraderClient,
    GeniusTaClient,
    TeacherHoaClient,
)

# 指向本地 Mock 或用户本人合法授权会话的校园服务
eas = HitszEasWebClient(
    base_url="https://jw.hitsz.edu.cn",
    cookie_header="JSESSIONID=example-session-placeholder; route=example-route-placeholder",
)
terms = eas.fetch_terms()
```

### TypeScript / ESM 客户端最小示例

```js
import { HitszEasWebClient, LibrarySmartWallSigner } from "./examples/typescript/hitszCampusApi.mjs";

const signedUrl = LibrarySmartWallSigner.signedUrl(
  "https://www.utszlib.edu.cn/smart-wall_api",
  "smart-walls/peoples",
  "example-seed-001",
);
```

### Kotlin (JDK 17) 客户端参考

见 [examples/kotlin/HitszCampusClient.kt](examples/kotlin/HitszCampusClient.kt)，遵循 `OH-MY-HITA` 桌面端设计：

- 默认禁用 HTTP 自动重定向 (`HttpClient.Redirect.NEVER`)，精准识别 302 会话失效；
- 严格校验 Cookie 格式并阻断 CRLF 注入；
- 涵盖 EAS Web 教务、校园卡、图书馆智慧墙/静音仓签名、Grader、GeniusTA 与教师/HOA 查询。

---

## 🤝 参与贡献与社区任务大厅（TaskDock）

本仓库已接入 [**TaskDock**](https://github.com/kajimi16/taskdock) 零服务器社区协作工作台：

- **社区任务大厅**：[`https://oh-my-hita.github.io/hitsz-campus-api/`](https://oh-my-hita.github.io/hitsz-campus-api/)
- **认领流程**：在任意带 `status: available` 标签的 Issue 下评论 `/claim`（或 `/认领`），拷贝结构化 AI Task Pack 并按 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [AGENTS.md](AGENTS.md) 提交脱敏 PR；提交前请确保本地运行 `validate_specs.py`、Python/TS 客户端测试与 `verify_no_pii.py --all` 全部通过。
