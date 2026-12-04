# 贡献指南 (CONTRIBUTING)

感谢你为 `oh-my-hita/hitsz-campus-api` 贡献协议文档、OpenAPI 规范、脱敏样例或客户端示例！

## 贡献原则

1. **真实准确**：每个新增或修正的端点、参数、请求头与响应字段都应基于真实校园系统抓包或 `OH-MY-HITA` 客户端实现验证，避免猜测。
2. **彻底脱敏**：提交任何抓包样例到 `fixtures/` 或文档前，必须替换掉全部个人信息：
   - 学号替换为 `2026000001` 等合成格式；
   - 姓名替换为 `示例同学` / `王示例` 等占位名；
   - 手机号替换为 `13800000000` 或留空（切勿填写真实号码）；
   - 身份证号替换为 `440300200001010000` 或留空（`verify_no_pii.py` 会自动阻断真实 18 位身份证号）；
   - Cookie / Bearer / `synjones-auth` / Session ID 替换为 `example-session-placeholder` 等显式占位符；
   - 切勿保留 LIMS 课表第 15 列（索引 14）的班级学号列表或真实付款条形码。
3. **仅限合规用途**：不接受任何验证码识别/绕过、自动高频抢课、批量爬取他人信息的 PR。

## 变更同步清单

当你新增一个接口或修复字段说明时，请尽量同步完成：

- [ ] 更新 `docs/` 中对应的协议说明与坑点章节；
- [ ] 更新 `openapi/*.openapi.json` 中的路径与组件 Schema；
- [ ] 在 `fixtures/` 中提供对应的脱敏示例 JSON；
- [ ] 在 `examples/python` 与 `examples/typescript` 中补充离线 Mock 单测（如适用）；
- [ ] 在提交前运行全部本地校验：

```bash
python -B scripts/validate_specs.py
python -B examples/python/test_client.py
node examples/typescript/test_client.mjs
python -B scripts/verify_no_pii.py --all
```

## Commit 风格建议

推荐使用 Conventional Commits，例如：

- `docs(eas): document credit progress category fields`
- `feat(openapi): add silent pod reader verification endpoint`
- `fix(python): handle stringified integer in library smart-wall response`
