# AGENTS.md — AI Agent 协作与安全规范

本仓库为面向开发者与 AI Agent 的 HITSZ / HIT 校园协议参考与 OpenAPI 3.1 规范库。任何自动化工具或 AI Agent 在读取、修改本仓库时必须遵守以下规则。

## 1. 严格隐私与安全红线

- **零真实个人数据 (Zero PII)**：严禁出现任何真实学号、真实姓名、真实手机号、真实邮箱、真实课程成绩或可关联到个人的流水记录。
  - 示例学号统一使用 `2026000001` 等明显占位编号；
  - 示例姓名统一使用 `示例同学`、`张示例`、`李示例`；
  - 示例 Cookie / 会话值统一使用 `example-session-placeholder` 等占位文本。
- **零凭据与 Gitleaks 合规**：
  - 严禁提交真实 Cookie、Bearer 凭据、密码或第三方服务凭据；
  - 在示例代码中，禁止将常量命名为 `*_KEY = "..."`、`*_TOKEN = "..."`、`*_SECRET = "..."`，以免误触发秘密扫描规则。
- **禁止滥用逻辑**：严禁编写验证码绕过、自动高频刷课、并发压测或跨用户越权抓取脚本。

## 2. 事实来源与变更流程

- 所有协议路径、请求头、字段名与解析规则必须来自实测或 `OH-MY-HITA` 源码，不得臆造字段。
- 修改或新增接口时，须同步更新：
  1. `docs/*.md` 中文协议文档；
  2. `openapi/*.openapi.json` 对应规范（确保 `$ref` 有效且符合 OpenAPI 3.1.0）；
  3. `fixtures/*.json` 合成脱敏样本；
  4. `examples/{python,typescript,kotlin}` 客户端及离线 Mock 测试。

## 3. 必跑本地验证命令

```bash
python -B scripts/validate_specs.py
python -B scripts/generate_api_index.py --check
python -B examples/python/test_client.py
node examples/typescript/test_client.mjs
python -B scripts/verify_no_pii.py --all
```
