# 03 — 校园生活服务门户（校园卡、图书馆智慧墙、静音仓、实验中心）

本节涵盖 `OH-MY-HITA` `plugin-campus` 接入的四套高频校园生活服务，OpenAPI 3.1 规范见 [`openapi/campus-portal.openapi.json`](../openapi/campus-portal.openapi.json)。

---

## 1. 深圳综合信息门户 — 校园卡 (`https://dxcdp.hitsz.edu.cn/portal-api`)

### 1.1 两段式鉴权流（CAS `t` 换 `token`）

1. 用户经 CAS 认证入口跳转：
   ```text
   https://ids.hit.edu.cn/authserver/login?service=https%3A%2F%2Fdxcdp.hitsz.edu.cn%3A443%2Fportal-api%2Flogin_cas
   ```
2. 服务端完成 CAS 校验后 302 跳转至前端落地页 `/portal/?t=<ticket>`（或 Hash 路由 `/portal/#/...?t=<ticket>`，也可能嵌在 HTML 重定向脚本内）。
   - 安全约束：跟随跳转最多 10 跳，仅允许 `https://`，仅向 `dxcdp.hitsz.edu.cn` 与 `ids.hit.edu.cn` 发送各自 Origin 的 Cookie，绝不向 `trust.hitsz.edu.cn` 转发凭据。
3. 使用提取到的 `t` 调用：
   ```http
   GET /portal-api/ssologin?t=<url_encoded_ticket>
   Referer: https://dxcdp.hitsz.edu.cn/portal/
   ```
   成功返回 `{"code": 0, "msg": "success", "data": "<portal-access-value>"}`。
4. 后续业务接口在请求头携带 `token: <data>`（以及 `Referer: https://dxcdp.hitsz.edu.cn/portal/`）。

### 1.2 校园卡与门户综合端点（`dxcdp.hitsz.edu.cn/portal-api`）

| 功能 | 方法与路径 | 查询参数 | 核心响应字段与单位 |
| --- | --- | --- | --- |
| 余额与卡状态 | `GET /portal-api/index/getBillSummaryBySno` | 无 | `data.cardbalance`（**单位：分**，整数或数字字符串）、`data.flagname`（如 `正常`）、`data.procdatetime` |
| 消费汇总 | `GET /portal-api/index/getCountYkt` | 无 | `data.yesterdayAmount`、`data.weekAmount`、`data.monthAmount`（附加信息，失败时可静默降级） |
| 消费流水 | `GET /portal-api/index/getBillDetailList` | `status=1`, `pageNum`, `pageSize`, 可选 `beginTime`, `endTime` | `rows[].{tranamt, effectdate, mercname, tranname}` + `total` |
| 门户用户信息 / 头像 | `GET /portal-api/system/getUserInfo`、`getUserPic` | 无 | `data.{id, loginName, name, userType, bmmc, office}` |
| 全校应用入口 / 热门排行 | `GET /portal-api/index/getAppEntrances`、`getHotAppEntrances` | 无 | `data[].{id, name, type, url, deptName, visitsCount}`（25 字段；`visitsCount` 在 `getHotAppEntrances` 为数值，在 `getAppEntrances` 常为 `null`） |
| 图书借阅明细 / 汇总计数 | `GET /portal-api/index/getBookDetailList`<br>静态 JS：`GET /portal-api/index/getCountBook` | `pageNum`, `pageSize` / 无 | `{code, pageNum, total, rows[]}`；`getCountBook` 静态契约返回 `data.{borrowCount, returnCount}`（学生端 `#/borrowDetails` 实测走 `getBookDetailList`） |
| 最新 / 热门办事服务与指南 | `GET /portal-api/service/new/s`、`service/ranking/day`<br>静态 JS：`GET /portal-api/service/getServiceById` | `pageNum`, `pageSize` / `serviceId` | `data[]` 含 43 字段（`id, name, srServiceId, appName, visitsCount, bmmc, isCollect, appUrlStr, avrgScore, isSupportPC`）；`ranking/day` 当日无数据时返回 `data: []`；`getServiceById` 返回 `data.{id, isCollect, appUrlStr, rsPO:{name, blsxclList}}` |
| 我的办事申请 / 待办 / 收藏 / 消息 | `GET /portal-api/personal/myApply`、`personal/myTask`、`collect/mycollect`、`personal/category`<br>静态 JS：`GET /portal-api/personal/MyMessage`、`collect/{save,del}` | `myApply`/`myTask`: `status` (`0`/`1`), `pageNum`, `pageSize`; `mycollect`: `pageNum`, `pageSize`; `MyMessage`: `receiveResult` (`0`/`1`), `pageNum`, `pageSize`; `collect/{save,del}`: `serviceId` | 均返回 `{code: 0, msg: "success", data: PageInfo}`（含 `total, list[], pageNum, pageSize, pages`）；**注意**：`MyMessage` 大小写敏感且学生会话（`userType != 1`）默认隐藏；收藏增删 `collect/save` 与 `collect/del` 前端使用 `GET` 请求 |
| 校园资讯与通知 JSON（6 类） | `GET /portal-api/info/{workNotice, meetingActivities, announcementPublicity, information, news, synthesizeNews}` | `pageNum`, `pageSize` | `{code: 0, msg: "success", data: Array<string[]>}`（无 `total` 分页包装，**实测元组顺序修正**：前 4 类为 4 元组 **`[url, title, publishTime, sourceDept]`**；`news` 与 `synthesizeNews` 为 3 元组 **`[url, title, publishTime]`**，不含发布部门） |

### 1.3 解析坑点与错误判定

- **时间格式**：查询参数 `beginTime` / `endTime` 使用 `yyyy/MM/dd HH:mm:ss`（`Asia/Shanghai`）；响应中的 `effectdate` 存在多种格式（`yyyy-MM-dd HH:mm:ss`、`yyyy/MM/dd HH:mm:ss`、`yyyyMMddHHmmss`、`yyyy-MM-dd HH:mm`、`yyyy-MM-dd`）。
- **金额类型抖动**：`tranamt` 既可能是数字也可能是字符串，单位均为**分**（支出通常为负数，如 `-1450` 表示消费 14.50 元）。
- **鉴权失效特征**：除 HTTP 401/403 外，门户在 `token` 缺失或过期时常返回 HTTP 200 + `{"code": 500, "msg": "参数缺失"}` 或 `code == 401`。
- **6 类资讯元组长度差异（实测纠错）**：`/portal-api/info/{workNotice, meetingActivities, announcementPublicity, information}` 每条为 4 元素 `[url, title, publishTime, sourceDept]`，而 `/portal-api/info/{news, synthesizeNews}` 每条仅为 3 元素 `[url, title, publishTime]`；客户端解析时应始终按 `tuple[0]=url, tuple[1]=title, tuple[2]=publishTime, tuple[3]=sourceDept||""` 兼容。样本见 [`fixtures/portal-info-and-apps.json`](../fixtures/portal-info-and-apps.json)。

### 1.4 校内羽毛球场地预约 (`https://dxcdp.hitsz.edu.cn/api`，前端 `/biz/`)

社区实测确认 `dxcdp.hitsz.edu.cn` 除 `/portal-api/*` 外，还承载 `/api/*` 校内业务系统（前端落地页 `https://dxcdp.hitsz.edu.cn/biz/`），其中包含校内羽毛球场地查询与预约接口（OpenAPI 分组 `CampusBadminton`，100% 脱敏样本见 [`fixtures/dxcdp-badminton-booking.json`](../fixtures/dxcdp-badminton-booking.json)）：

- **复用门户鉴权**：沿用 `/portal-api/ssologin?t=...` 换取的 `token` 请求头，并附带 `Origin: https://dxcdp.hitsz.edu.cn`、`Referer: https://dxcdp.hitsz.edu.cn/biz/`。若客户端将令牌持久化为 `{"value":"<token>","expire":<epoch_ms>}` 包装对象，发送请求头时仅提取内层 `value` 字符串（切勿在仓库或日志中记录真实令牌）。缺失或过期时服务端返回 HTTP 200 `{"code": 500, "msg": "参数缺失"}`。
- **端点清单（7 条）**：

| 功能 | 方法与路径 | 参数 / JSON 请求体 | 核心响应与说明 |
| --- | --- | --- | --- |
| 查询羽毛球场地列表 | `GET /api/dspBdmResource/list` | 无 | `{code: 0, rows: [{id, bdmName, ...}]}`（如 `1号羽毛球场`） |
| 业务侧当前用户信息 | `GET /api/system/getUserInfo` | 无 | `{code: 0, data: {xm, zgh, bmmc, contact/phone/mobile}}`（字段名与 `/portal-api/system/getUserInfo` 不同） |
| 查询多日可预约时段 | `GET /api/dspApproveApplyBdm/getOptionalTime` | Query `bdmId=<court_id>` | `{code: 0, data: [{date, isAvail, data: [{occupationTime}], timeBlocks: [{startTime, endTime}]}]}` |
| 获取滑块验证码挑战 | `GET /api/dspApproveApplyBdm/captcha` | 无 | `{code: 0, data: {token, bg, slider, width, y, blockSize}}`（**仅作协议记录**） |
| 校验滑块偏移量 | `POST /api/dspApproveApplyBdm/captchaVerify` | JSON `{token, x}` | `token` 与 `x` 须来自同一挑战；`code == 0` 表示通过 |
| 暂存预约草稿 | `POST /api/dspApproveApplyBdm/saveBdmInfo` | JSON `{applyName, personId, applyUnitName, contact, bdmId, bdmName, bookingDate, bookingTime, bookingCategory: "1"}` | `bookingCategory="1"` 表示个人预约 |
| 提交最终预约 | `POST /api/dspApproveApplyBdm/confirmBdmInfo` | 同上 + `{captchaToken, captchaX}` | 预约规则为次日场地每日 `08:00` 开放 |

- **可预约整点时段计算规则（`08:00`–`21:00`）**：
  对于某一天 `day` 的第 `hh` 小时时段（`hh ∈ 8..21`，即 `hh:00`–`(hh+1):00`），当且仅当同时满足以下三项时该时段可预约：
  1. `day.isAvail` 为真；
  2. `f"{hh:02d}:00:00"` 不在 `day.data[].occupationTime` 集合中；
  3. 区间 `[hh*60, (hh+1)*60)` 不与 `day.timeBlocks[]` 中任意 `[startTime, endTime)` 重叠（即不存在 `start_min < (hh+1)*60 && end_min > hh*60`）。
- **合规红线**：最终提交（`confirmBdmInfo`）强制要求**人工交互完成滑块验证码**；本仓库与参考客户端仅提供**只读场地与空闲时段查询**，严禁编写自动识别/绕过滑块验证码、高频轮询或自动化抢场脚本。

---

## 2. 大学城图书馆智慧墙 (`https://www.utszlib.edu.cn/smart-wall_api`)

校园网内通常可匿名直连（免读者登录）；校外经 aTrust 访问时若未放行会返回 302/登录页或 502 HTML。

### 2.1 签名算法 (`LibrarySmartWallSigner`)

每个请求必须附带三个 Query 参数：`lang`、`nonce`、`signature`（原有无关 Query 必须丢弃，否则校验失败）：

```text
lang      = "zh_CN"
nonce     = md5_hex_lower(random_seed)                          # 32 位小写十六进制；每次请求必须刷新
signature = md5_hex_lower("lang=zh_CNnonce=" + nonce + "wm-receive-confirm")
```

### 2.2 智慧墙端点

| 功能 | 路径 | 响应信封 `{success, errorCode, errorMsg, model}` |
| --- | --- | --- |
| 在馆人数与今日入馆 | `GET /smart-wall_api/smart-walls/peoples` | `model.curInNum`（当前在馆）、`model.todayInNum`（今日累计入馆） |
| 静音仓占用概览 | `GET /smart-wall_api/smart-walls/room-nums` | `model.haveUse`（已占用）、`model.useAble`（当前可用） |

- **解析坑点**：`curInNum` / `todayInNum` / `haveUse` / `useAble` 经常被序列化为字符串（如 `"312"`）甚至带 `.0` 的小数字符串，必须宽松转换；部分部署会将 aTrust 502 页面塞进 HTTP 200，需检测正文是否含 `aTrust` 或 `应用服务器连接建立失败`。

---

## 3. 大学城图书馆静音仓预约 (`x-space-reservation-api` & `x-bdc-service-api`)

- **直连基址（校内）**：`https://www.utszlib.edu.cn/space-reservation-fg/x-space-reservation-api`
- **代理基址（校外）**：`https://www-utszlib-edu-cn-s.hitsz.edu.cn/space-reservation-fg/x-space-reservation-api`
- **读者核验基址**：将后缀 `/x-space-reservation-api` 替换为 `/x-bdc-service-api`
- **会话 Cookie**：仅发送单值 `pima.space-reservation-fg.sid=<value>`（HttpOnly）；缺失或过期返回 `401` 或 `302`。
- **登录入口坑点**：不要直接深链 `cas.utszlib.edu.cn/channel-auth`，服务端生成的双斜杠回调会导致 `channelAuthError`（state 非法）；应始终引导至入口页 `https://www.utszlib.edu.cn/space-reservation-fg/?locale=zh_CN`。

### 3.1 通用请求签名算法 (`SilentPodSigner`)

所有 GET 与 POST 均采用 `PimaRequestSigner` 规则：

1. 收集所有非空 Query 参数（同名取第一个）；
2. 若为 POST 请求，**将顶层 JSON 字段也合并入签名表**（数组按无空格串形式参与，例如 `subUserContactsIds` 为 `"[101,102]"` 或 `"[]"`，`null` 字段省略）；
3. 强制注入三个系统参数：`lang="zh_CN"`、`nonce=<32位小写MD5>`、`trackingId=<32位小写MD5>`；
4. 按键的 **UTF-8 字节字典序** 升序排序，无分隔符拼接为 `k1=v1k2=v2...`；
5. 在末尾直接追加固定盐 `pima_space_reservation_fg`，计算 32 位小写 MD5 得到 `signature`；
6. 将业务 Query + `lang` + `nonce` + `trackingId` + `signature` 拼在 URL Query 中（空格须编码为 `%20` 而非 `+`）。

### 3.2 静音仓端点列表

| 功能 | 方法与相对路径 | 关键参数 / Body | 说明 |
| --- | --- | --- | --- |
| 查询某日空间与时间轴 | `GET /web/spaces` | `selectedDate=yyyy-MM-dd`, `ruleIsNull=false`, `page=1`, `limit=1000` | `spaceTypeId`: `40`=带门禁 4 人仓、`42`=4 人仓、`41`=单人仓；含 `allowUseDurationList`、`disabledDurationList` |
| 我的预约列表 | `GET /web/reservations` | `page=1`, `limit=10` | 状态 `status`: `PENDING` / `UNDERWAY` / `ENDED` / `CANCELED` / `OFF` |
| 创建预约 | `POST /web/reservations` | JSON `{reservationDate, startTime, endTime, spaceId, subUserContactsIds, notes}` | 多人仓（`reservationType="TEAM"`）须传 1~3 个同行成员 ID，否则报 `TEAM_PEOPLE_NUM_NO_EQUAL`；返回 `model` 可能是数字 ID 或 `{id}` |
| 取消预约 | `POST /web/reservations/{reservationId}/cancel` | JSON `{reason}`（最长 200 字） | 仅对网关 502 可重试，写接口已落库时不可盲目重试 |
| 同行成员列表 | `GET /web/reservation-contacts` | `page=1`, `limit=100` | 返回 `data[]` 及 `other.mobile`（常用手机号） |
| 读者证号核验 | `GET {bdcBase}/commons/readers/{cardNo}` | Query `cardNo=<cardNo>` | 返回 `model.{name, cardNo}`；不存在时返回 `errorCode: "NO_EXISTS"` |
| 新增同行成员 | `POST /web/reservation-contacts` | JSON `{contactUserName, contactUserNo, mobile?}` | 空 `mobile` 不得传入，否则会破坏签名一致性 |
| 删除同行成员 | `POST /web/reservation-contacts/{contactId}/remove` | JSON `{}` | — |

---

## 4. 实验中心（GvSun LIMS，`https://lab.hitsz.edu.cn`）

- **登录入口**：`https://lab.hitsz.edu.cn/hitszlims/test?PROJECT_NAME=hitszlims`
- **超时建议**：整学期课表实测耗时长（10 秒以上），建议读超时 >= 35 秒。

### 4.1 两步查询流程

1. `GET /hitszlims/schedule/myScheduleInfo` (`Accept: text/html`)：
   - 校验页面包含 `id="termId"` 或 `myScheduleInfoAjax`，且不含 `/webapp/login` 或 `name="j_username"`；
   - 解析 `<select id="termId">` 中带 `selected` 的 `<option>`（缺失时回退到最后一个选项）获取 `termId`，从 `<select id="week">` 读取当前教学周。
2. `GET /hitszlims/schedule/myScheduleInfoAjax?termId=<id>&week=` (`Referer: .../myScheduleInfo`, `X-Requested-With: XMLHttpRequest`)：
   - **关键细节**：`week=` 必须显式保留空值参数（省略 `week` 服务端行为不同），空值代表拉取整学期。
   - 响应为**裸二维 JSON 数组**（无外层对象信封；空字符串代表空课表；非 `[` 开头说明被网关或登录页替换）。

### 4.2 二维数组列定义与隐私过滤规则

| 列索引 | 含义 | 解析与安全规则 |
| --- | --- | --- |
| `[0]` | 教学班编号 | 以 `-paikao`（忽略大小写）结尾为排考记录，**剔除** |
| `[1]` | 课程名称 | 以 `[理]` 开头为理论课，**剔除** |
| `[2]` | 开课单位 | 可选展示 |
| `[4]` | 星期 (`1..7`) | 校验范围 `1..7` |
| `[5]` / `[6]` | 起始节 / 结束节 | 结束节 `<` 起始节时取起始节 |
| `[7]` | 周次表达式 | 支持 `"11"`、`"3,6,8,10"`、`"10-17"`、`"1-4,6"` 及全角符号，合法范围 `1..33` |
| `[9]` | 授课教师 | 可选展示 |
| `[11]` | 实验室房间号 | 可选展示 |
| `[14]` | 同班学生学号列表 | **隐私红线：客户端严禁读取、缓存、展示或落盘此列！** |

去重键：`教学班编号|周次|星期|起始节`。
