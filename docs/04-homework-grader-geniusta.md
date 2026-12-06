# 04 — 作业与实验提交平台（Grader & GeniusTA）

深圳校区计算机及相关学院广泛使用 **Grader** 与 **GeniusTA** 两套作业评测与报告提交平台。两者均要求**严格的会话隔离、禁用自动重定向、同源附件下载与防路径穿越**。OpenAPI 3.1 规范见 [`openapi/homework.openapi.json`](../openapi/homework.openapi.json)。

---

## 1. Grader 平台 (`https://grader.hitsz.edu.cn` / 校外网关 `https://grader-hitsz-edu-cn-s.hitsz.edu.cn`)

### 1.1 认证方式、OAuth2 + `sso_state` 链路与 Cookie 隔离

- **校内直连 OAuth2 SSO 完整链路**（2026-12 现网实测）：
  1. `GET https://grader.hitsz.edu.cn/api/login/sso?next=/` 实际返回 **HTTP `303 See Other`**（非 `302`），同时下发 `Set-Cookie: sso_state=<token>; HttpOnly; SameSite=Lax; Secure; Path=/; Max-Age=600`；
  2. `Location` 指向 `https://ids.hit.edu.cn/authserver/oauth2.0/authorize?response_type=code&client_id=1463851627464626176&redirect_uri=https%3A%2F%2Fgrader.hitsz.edu.cn%2Fapi%2Fauth%2Fcallback&state=<token>`；
  3. 用户在 `ids.hit.edu.cn` 认证后回调 `GET /api/auth/callback?code=...&state=...`，**必须带回第 1 步种下的 `sso_state` Cookie** 才能校验通过并换出 `sessionid` Cookie；
  4. 后续业务请求仅使用 `sessionid=<value>`；发起写操作（4 步上传、登出、改密）时需同时携带 `csrftoken` Cookie 与 `X-CSRFTOKEN` 请求头。
- **本地账号登录**：前端 `user-*.js` 还暴露了 `POST /api/auth/login/`（JSON `{"username","password"}`，缺参实测返回 `HTTP 422 {"error":"bad_request","message":"Unprocessable Entity","code":422}`）、`POST /api/auth/logout/` 与 `POST /api/auth/change_password/`。
- **校外 aTrust 网关**（入口 `GET https://grader-hitsz-edu-cn-s.hitsz.edu.cn/home`）：**必须透传该网关 Host 下的全部 Cookie**（不能只保留 `sessionid`，否则网关校验失败）；
- 强制 `followRedirects = false`：HTTP `300..399`、`401` 判定为会话过期；`403` 判定为权限拒绝或入口关闭；`429` 判定为限流。

### 1.2 核心端点

| 功能 | 方法与路径 | 请求头 / 请求体 | 关键返回字段 |
| --- | --- | --- | --- |
| SSO 登录入口 | `GET /api/login/sso?next=/`（校内）<br>`GET /home`（校外网关） | 触发 CAS OAuth2 / aTrust 登录重定向 | 校内返回 **`303`** + `Set-Cookie: sso_state` 跳往 `ids.hit.edu.cn/authserver/oauth2.0/authorize` |
| OAuth2 回调换票 | `GET /api/auth/callback` | Query `code`, `state` + `Cookie: sso_state=...` | 校验 `sso_state` 后签发 `sessionid` 并重定向至 `next` |
| 本地账号登录 / 登出 / 改密 | `POST /api/auth/login/`、`logout/`、`change_password/` | JSON `{username, password}`（写接口带 `X-CSRFTOKEN`） | 登录成功签发 `sessionid`；缺参返回 `HTTP 422` |
| 当前用户校验 | `GET /api/auth/current_user/` | Cookie + `Accept: application/json` | `{id, username, real_name}`（`id` 为正整数） |
| 课程列表 | `GET /api/courses/?all=true` | 同上 | `[{id, title}]`（校验 `id` 无重复） |
| 课程作业列表 | `GET /api/assignments/?course={courseId}` | 同上（`courseId` 必须严格校验为正整数） | `[{id, course, title, description, due_time, published, submit_count, attachments}]` |
| 单条作业详情 | `GET /api/assignments/{assignmentId}/` | 同上 | `{id, submitAllowed, maxFileSize, allowedExtensions, ...}` |
| 提交记录列表 | `GET /api/submissions/` | 同上 | `[{id, assignment, created_at, status}]`（**`status` 现网为整数枚举：`0`=未批改，`1`=已批改**） |
| **4 步 S3 预签名上传（生产真实协议）** | 1. `POST /api/files/touch/`<br>2. `POST {target.url}`（如内网 `s3.cs-lab.top`）<br>3. `POST /api/files/finish/`<br>4. `POST /api/submissions/?assignment={id}&file_ident={ident}` | Step 1/3/4 需 `X-CSRFTOKEN` 头；<br>Step 1 JSON `{"original_file_name", "ident":{"type":"submission","assignment_id":<id>}}`；<br>Step 2 `multipart/form-data`（`target.params` + `file`，**严禁携带 Grader 会话 Cookie**）；<br>Step 3 JSON `{"ident"}`；Step 4 空 JSON `{}` | 返回 `ident`、S3 预签名表单参数与最终提交回执（注意校外蜂窝网络无法直达内网 S3） |

### 1.3 Grader 重要解析坑点

1. **判断“是否已提交”的唯一真源是 `/api/submissions/`，且 `status` 是整数枚举**：
   - `/api/assignments/?course=...` 返回对象里的 `submit_count` 字段**恒为 `null`**，绝不可据此判断是否已提交！
   - 正确做法：拉取 `/api/submissions/`，按 `assignment` ID 分组取最近一次提交记录；无记录且 `due_time < now` 记为 `OVERDUE`，否则为 `NOT_SUBMITTED`。
   - **类型警示（2026-12 实测）**：`/api/submissions/` 与提交回执中的 `status` 现网实际返回**整数**（`0` = 未批改，`1` = 已批改），而非字符串 `"submitted"`；强类型客户端必须按 `integer | string | null` 宽容反序列化，不可写死为 `string`。
2. **字段一致性校验**：解析作业列表时校验每条记录的 `course == 请求的 courseId` 且 `published` 为布尔值；跨课程汇总时按作业 `id` 去重，若出现内容冲突应视为协议异常。
3. **附件安全下载**：附件字段名可能为 `attachments`、`files` 或 `resources`，下载链接字段可能为 `download_url`、`url` 或 `file`。下载时必须校验目标 URL 与 `https://grader.hitsz.edu.cn` 同源，且落盘文件名必须剥离路径分隔符与 `..`，并限制最大下载体积。
4. **提交错误映射**：HTTP `413` 为文件过大；`400`/`409`/`422` 若错误信息（`detail`/`message`/`error`）含 `overdue`/`deadline`/`closed`/`late`/`截止`/`关闭`/`逾期`，映射为 `OVERDUE_OR_CLOSED`。

---

## 2. GeniusTA 平台 (`https://geniusta.hitsz.edu.cn:10086`)

> 注意非标准 HTTPS 端口 **`:10086`**。所有正常业务响应均采用统一信封 `{"data": ...}`。

### 2.1 认证方式：双凭据校验 (`Cookie` + `X-GeniusTA-Session`)

GeniusTA 支持账号密码登录或手动导入 Cookie，成功后需要**同时**携带两个头：

```http
Cookie: gta_prod_session_<sessionId>=<cookieValue>
X-GeniusTA-Session: <sessionId>
Accept: application/json
```

#### 登录换票细节 (`POST /api/v1/auth/login`)

- 必须携带同源头：
  - `Origin: https://geniusta.hitsz.edu.cn:10086`
  - `Referer: https://geniusta.hitsz.edu.cn:10086/login`
- 请求体：`{"username": "<学号或邮箱>", "password": "<密码>"}`
- 响应体：
  ```json
  {
    "data": {
      "user": { "public_id": "...", "role": "student", "display_name": "示例同学" },
      "session": { "id": "sess-example-001", "expires_at": "2026-09-30T12:00:00+08:00" }
    }
  }
  ```
- **严格 `Set-Cookie` 校验**（对齐 `GeniusTaCookiePolicy`）：
  - 响应头必须包含且仅包含一个 `gta_prod_session_<session.id>`；
  - 必须具备 `HttpOnly`、`Path=/`，HTTPS 环境下必须具备 `Secure`；若指定 `Domain`，必须与源站主机一致；
  - 有效过期时间取 `min(session.expires_at, cookie.expires_at)`。
- **角色校验**：`user.role` 必须为 `"student"`；且所有 ID（`public_id`、`session.id`、`section_id`）仅允许 `[A-Za-z0-9_-]{1,256}`。

### 2.2 核心端点

| 功能 | 方法与路径 | 说明 |
| --- | --- | --- |
| 账号密码登录 | `POST /api/v1/auth/login` | 返回 `user`、`session` 及 `Set-Cookie: gta_prod_session_<id>` |
| 当前会话校验 | `GET /api/v1/auth/me` | 返回 `{data: {public_id, role, display_name}}` |
| 课程列表 | `GET /api/v1/courses` | 仅保留 `current_user_role == "student"` 的课程，读取 `public_id`、`name`、`current_user_section_id` |
| 课程作业列表 | `GET /api/v1/courses/{courseId}/assignments` | 返回 `{data: [...]}`，仅处理 `is_released == true` 且含 `submission_state.status` 的作业 |
| 提交实验报告 | `POST /api/v1/courses/{courseId}/assignments/{assignmentId}/submissions` | `multipart/form-data`: `file`、可选 `comment`；携带 `Origin`、`Referer`、`X-GeniusTA-Session` 与 `Cookie` |

### 2.3 GeniusTA 关键解析规则（极易出错）

1. **班级分组截止时间覆盖语义 (`section_schedules` / `ungrouped_schedule`)**：
   - 若当前课程存在 `current_user_section_id != null`，在作业的 `section_schedules[]` 中查找 `section_id == current_user_section_id` 的唯一条目；
   - 若 `current_user_section_id == null`，查找作业的 `ungrouped_schedule` 对象；
   - **命中上述 schedule 时，以其 `due_date` 为准——即使其显式为 `null`（表示该分组取消截止时间），也不得回退到外层 `assignment.due_date`！**
   - 仅当未命中任何对应 schedule 时，才回退读取外层 `assignment.due_date`。
2. **未提交状态枚举**：
   - `not_submitted`（未提交，超期则显示 `OVERDUE`）
   - `late_unsubmitted`（逾期未交，允许迟交）
   - `makeup_unsubmitted`（补交窗口未交）
   - `closed_unsubmitted`（已关闭未交）
   - 其它非空状态（如 `submitted`、`graded`）均视为已提交。
3. **JSON 安全限深**：建议解析时限制响应最大体积（如 4 MiB）和 JSON 嵌套深度（<= 64 层），防止畸形响应耗尽栈空间。
