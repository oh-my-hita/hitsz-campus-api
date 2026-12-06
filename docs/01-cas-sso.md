# 01 — 统一身份认证（CAS SSO）与校外代理域（WebVPN / aTrust）

哈尔滨工业大学（深圳）绝大多数校园 Web 服务共用统一身份认证中心（CAS），在校园网外访问时则经常通过 aTrust / WebVPN 反向代理域（`*-s.hitsz.edu.cn` 或 `jw-hitsz-edu-cn.hitsz.edu.cn`）进行转发。本节总结 `OH-MY-HITA` 移动端与桌面端共用的认证流、域名白名单与安全边界。

---

## 1. 核心主机与入口

| 角色 | 直连域名（校内） | 校外代理 / 镜像域名 | 说明 |
| --- | --- | --- | --- |
| 统一身份认证 CAS | `https://ids.hit.edu.cn` | `https://ids-hit-edu-cn-s.hitsz.edu.cn` | `/authserver/login?service=<URL编码回调>` |
| 信任中转页 | `https://trust.hitsz.edu.cn` | — | 停留在此时视为**未完成登录**，不得转发业务 Cookie |
| 深圳教务 Web | `https://jw.hitsz.edu.cn` | `https://jw-hitsz-edu-cn.hitsz.edu.cn` | 直连与代理现网均可能下发 Spring Session 的 `SESSION`（或 `JSESSIONID` + `route`），**禁止仅凭 Cookie 名强判通道** |
| 综合信息门户（校园卡） | `https://dxcdp.hitsz.edu.cn` | `https://dxcdp-hitsz-edu-cn-s.hitsz.edu.cn` | CAS 回调 `/portal-api/login_cas` 后在 `/portal/?t=...` 落地 |
| 大学城图书馆 | `https://www.utszlib.edu.cn` | `https://www-utszlib-edu-cn-s.hitsz.edu.cn` | 图书馆独立认证中心 `cas.utszlib.edu.cn` / `cas-utszlib-edu-cn-s.hitsz.edu.cn` |
| 实验中心 LIMS | `https://lab.hitsz.edu.cn` | — | 入口 `/hitszlims/test?PROJECT_NAME=hitszlims`，经 CAS 放行 |

### 常用 CAS 登录入口模板

- **深圳教务直连**：
  ```text
  https://ids.hit.edu.cn/authserver/login?service=https%3A%2F%2Fjw.hitsz.edu.cn%2FcasLogin
  ```
- **深圳信息门户（校园卡）**：
  ```text
  https://ids.hit.edu.cn/authserver/login?service=https%3A%2F%2Fdxcdp.hitsz.edu.cn%3A443%2Fportal-api%2Flogin_cas
  ```

---

## 2. 推荐登录方式：用户浏览器 / WebView 完成认证

校园统一身份认证可能随校内风控策略开启图形验证码、短信二次验证或设备信任校验。为严格遵守合规与安全原则，`OH-MY-HITA` 推荐采用以下架构：

1. **不在非官方客户端内自动绕过验证码或硬编码抓表单**；
2. 由用户在系统浏览器或内嵌 WebView 中自行完成 `ids.hit.edu.cn` 登录；
3. 客户端仅在**命中业务落地页**且检测到对应业务域会话 Cookie 后，开始调用业务接口。

### Cookie 域绑定原则（极易踩坑）

> **重要**：校外代理域拿到的会话 Cookie **不能**发送给校内直连域名，反之亦然！

以深圳教务 Web (`jw.hitsz.edu.cn`) 为例（**2026-12 现网实测纠错**）：

- 校内直连 `https://jw.hitsz.edu.cn` 现已改用 Spring Session，登录 `/authentication/main` 后**直接下发 `SESSION=...`**（不再必然附带 `JSESSIONID`）。因此**不得**再按旧经验写死「存在 `SESSION` 且不含 `JSESSIONID` 就强制切到代理域 `jw-hitsz-edu-cn.hitsz.edu.cn`」，否则会把有效直连会话立刻打成 302 跳回统一身份认证！
- **正确路由策略**：
  1. **优先尊重 Cookie 来源域 / 用户选定的访问通道**（直连 `https://jw.hitsz.edu.cn` 或校外代理 `https://jw-hitsz-edu-cn.hitsz.edu.cn`）；
  2. 当首跳会话探针（如 `POST /UserManager/queryxsxx`）返回 `302`/`303` 时，可在 `DIRECT ↔ PROXY` 之间**自动回退重试一次**，仍失败再判定会话过期；
- 图书馆静音仓同理：在 `www-utszlib-edu-cn-s.hitsz.edu.cn` 取得的 `pima.space-reservation-fg.sid` 必须发往该代理域的 `/space-reservation-fg/x-space-reservation-api`。

---

## 3. 已登录态判定规则

| 系统 | 判定为已登录的落地特征 | 明确未登录 / 会话失效特征 |
| --- | --- | --- |
| 深圳教务 Web | Host 为 `jw.hitsz.edu.cn` 或 `jw-hitsz-edu-cn.hitsz.edu.cn`；路径包含 `authentication/main`、`student_index`、`user/me`、`xszykb`、`xsxk`；且存在 `SESSION` 或 (`JSESSIONID` + `route`) | HTTP 301/302/303/307/308、`Location` 含 `authserver`/`casLogin`/`/login`/`trust.hitsz.edu.cn`/`authentication/require`；或 200 返回 HTML 登录壳 |
| 信息门户校园卡 | Host 为 `dxcdp.hitsz.edu.cn`、路径在 `/portal/` 且非 `login_cas`、已建立 Cookie，并从跳转链或页面提取到参数 `t` | 停留在 `ids.hit.edu.cn`、`ids-hit-edu-cn-s.hitsz.edu.cn`、`trust.hitsz.edu.cn` 或 `/portal-api/login_cas`；接口返回 `code=401` 或 `code=500` 且 `msg` 含 `参数缺失` |
| 图书馆静音仓 | 存在合法单值 Cookie `pima.space-reservation-fg.sid`（可辅以页面内联 `window.__INITIAL_STATE__.loginStatus.loggedIn == true`） | HTTP 401/403/3xx，或停留在 `cas.utszlib.edu.cn` / `channelAuthError` |
| 实验中心 LIMS | Host 为 `lab.hitsz.edu.cn`，页面包含 `id="termId"` 或 `myScheduleInfoAjax` 且不含登录标志 | 路径含 `/webapp/login`、`/hitszlims/login`、`/uaa/`，或 HTML 含 `name="j_username"` |

---

## 4. 协议层安全红线（客户端必做）

1. **禁用自动 HTTP 重定向 (`followRedirects = false` / `Redirect.NEVER`)**：
   - 校园业务系统会话过期时普遍返回 `302 Found` 跳往 `ids.hit.edu.cn`。若客户端自动跟随重定向，一方面可能将业务 Cookie 泄漏到非预期域名，另一方面会把 200 的登录页 HTML 当成 JSON 解析导致误报。
2. **Cookie 清洗与 CRLF 注入拦截**：
   - 严格拒绝包含 `\r`、`\n`、`\0` 或任意 `< 0x20` / `>= 0x7F` 控制字符的 Cookie 字符串；
   - 按站点做**最小化 Cookie 裁剪**（如 Grader 只发送 `sessionid=<v>`，静音仓只发送 `pima.space-reservation-fg.sid=<v>`，不把浏览器其它站点凭据一并转发）。
3. **Host 白名单与 HTTPS 强校验**：
   - 跳转 `Location` 解析后必须为 `https://` 且命中允许域白名单，防止开放重定向窃取会话。
4. **aTrust 网关 502 识别**：
   - 校外代理在后端波动时常返回 HTTP 502（甚至 HTTP 200）包裹的 `<title>aTrust</title>` / `应用服务器连接建立失败` HTML 页。客户端应将其归类为**网关暂不可用**而非“登录失效”或“JSON 解析失败”。
5. **日志脱敏**：
   - 日志中只允许打印 Cookie 键名列表（如 `keys=[JSESSIONID, route]`）及脱敏学号（如 `20******01`），严禁打印 Cookie 原值或密码。

---

## 5. 常见 CAS / aTrust / 子系统登录引导路由速查

| 系统 | 登录引导 / 预检路径 | 说明 |
| --- | --- | --- |
| 统一身份认证 CAS | `GET /authserver/checkNeedCaptcha.htl?username=...` | AJAX 预检登录是否需要图形验证码 |
| 统一身份认证 CAS | `GET /authserver/reAuthCheck/*` | 二次认证 / MFA 校验页 |
| 统一身份认证 CAS | `GET /authserver/oauth2.0/callbackAuthorize` | `CasOAuthClient` OAuth2 授权回调 |
| aTrust 零信任网关 | `GET https://trust.hitsz.edu.cn/portal/shortcut.html` / `/controller/v1/public/verify` | aTrust 门户快捷跳转与登录态核验路由 |
| 深圳教务 Web | `GET https://jw.hitsz.edu.cn/cas`（含代理域） | 当重定向至 `/authentication/require` 或 `/session/invalid` 时触发重认证 |
| 图书馆静音仓 | `GET https://www.utszlib.edu.cn/space-reservation-fg/?locale=zh_CN` | 静音仓登录引导页（校外走 `www-utszlib-edu-cn-s.hitsz.edu.cn`） |
