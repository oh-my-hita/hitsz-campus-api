# 07. 深圳大学城一卡通与生活服务微信小程序协议指南

> 对应 OpenAPI 规范：[`openapi/utsz-miniapp.openapi.json`](../openapi/utsz-miniapp.openapi.json)（71 条实测路径，覆盖 8 个主机）
> 脱敏样本：[`utsz-campus-card-miniapp.json`](../fixtures/utsz-campus-card-miniapp.json)、[`utsz-utility-and-water.json`](../fixtures/utsz-utility-and-water.json)、[`utsz-sports-center.json`](../fixtures/utsz-sports-center.json)

本章整理哈尔滨工业大学（深圳）学生日常使用的**深圳大学城（UTSZ）一卡通微信小程序生态**，底层由新中新（XinZhongXin / Berserker）移动服务平台驱动，并通过 OAuth2 串联校园卡、宿舍水电费、校园卡延期、大学城体育中心订场、两套宿舍热水系统与蓝牙门锁。

---

## 1. 域名与鉴权矩阵

| 模块 | 主机 | 鉴权方式 | 说明 |
| --- | --- | --- | --- |
| **云端多校路由** | `ecampus.xzxpay.com.cn` | 公开 GET | 根据小程序 `appId` 解析大学城后端地址 `https://yktdt.utsz.edu.cn` |
| **一卡通主中枢 & 水电缴费** | `yktdt.utsz.edu.cn` | 请求头 `synjones-auth: bearer <access_token>` + `synAccessSource` | 余额、付款码、消费账单与统计、通知公告、5 种宿舍水电费 |
| **校园卡延期** | `yktline.utsz.edu.cn` | OAuth2 跳转会话 | 院系/身份字典、校园卡延期申请查询 |
| **大学城体育中心订场** | `yktwtt.utsz.edu.cn` | OAuth2 会话 Cookie + `Console-Apptype: WEB_H5` + `Console-Appid` | 场馆项目、订场日历、实时空场次矩阵、门票、订单与会员卡 |
| **历史体育订单（ABP）** | `yktsport.utsz.edu.cn` | Synjones OAuth 会话 Cookie | 历史体育馆账单分页查询 |
| **宿舍热水淋浴** | `ykthot.utsz.edu.cn` | `queryextend` 换取 `accesstoken` 头 | 学校运营商列表、设备使用缓存 |
| **荔园 6-10 栋热水** | `yktrs.utsz.edu.cn` | `loginByYKTProgram` 换取表单 `token` | 预付余额与最近用水状态 |
| **宿舍蓝牙门锁** | `yktms-cs.utsz.edu.cn` | 请求头 `tenantId: 2500` + JSON 签名 `{number, rqTime, signature}` | 按学号/卡号查门锁绑定（未开通楼栋返回 `400`） |

---

## 2. 校园卡余额、付款码与消费账单 (`yktdt.utsz.edu.cn`)

### 2.1 登录换 Token
1. `GET https://ecampus.xzxpay.com.cn/cloud-api/uni/info/id?appId=<appId>&platType=miniprogram&synAccessSource=wechat-mina`
2. `POST https://yktdt.utsz.edu.cn/berserker-auth/wechat/token/mina/verify`，JSON 体 `{"code": "<wx.login code>", "appId": "<appId>", "synAccessSource": "wechat-mina"}`，返回 `data.access_token`。
3. 后续请求携带 `synjones-auth: bearer <access_token>` 与 `synAccessSource`。

### 2.2 核心业务接口
- **查询余额与卡状态**：`GET /berserker-app/ykt/tsm/queryCard` / `GET /berserker-app/ykt/tsm/getCampusCards`
  - `db_balance`（主余额）、`unsettle_amount`（过渡余额）、`elec_accamt`（电子账户），金额单位均为**分**；`lostflag`/`freezeflag` 标识挂失与冻结状态（`0` 正常）。
- **在线与脱机付款码参数链路（严格个人使用，严禁缓存或外传条形码）**：
  1. `GET /berserker-app/ykt/tsm/codebarPayinfo` 获取可用支付账户（典型值 `payacc="000"`, `paytype="1"`）与 `voucher`；
  2. `GET /berserker-app/ykt/tsm/batchGetBarCodeGet?account=...&payacc=000&paytype=1` 一次批量拉取 **9 个** 20 位短时有效在线条形码，典型有效期 `expires ≈ 54~60` 秒，`retcode="0"` 表示成功；
  3. `GET /berserker-app/ykt/tsm/offlienPar?payacc=000&paytype=1&voucher=...` 拉取脱机付款码参数（注意上游拼写为 `offlienPar`；典型返回 `version="1"`, `algorithmflag="2"`, `offline_effective_time="1"`, `offline_number="15"`, `lostflag="0"`, `freezeflag="0"`）；
  4. `GET /berserker-app/ykt/tsm/getUserOfflienSwitch` 查询脱机码开关（`{"userOfflienSwitch": "1"}`）；
  5. `GET /berserker-app/orderPay/getOrderPayinfoStatus?type=banckSwitch`（注意上游参数值拼写为 `banckSwitch`）查询银行卡联动支付开关状态（`data: 0`）。
- **账单流水与多维统计（注意「分 vs 元」单位坑点！）**：
  - `GET /berserker-search/search/personal/turnover` — 分页查询明细（常规分页 `current=1&size=8`；排行榜/筛选模式 `type=2&sortFields=tranamt&sortType=desc&timeFrom=...&timeTo=...`），**`tranamt` 与 `cardBalance` 单位为整数分**；
  - `GET /berserker-search/search/turnoverType` — 交易分类字典（实测 5 项：`1` 消费 `consume`、`2` 充值 `recharge`、`3` 退款 `refund`、`4` 二维码支付 `two-dimensional barcode payment`、`5` 补助 `subsidy`）；
  - `GET /berserker-search/statistics/turnover/count` — 区间总收入 `income` 与总支出 `expenses`（**单位：浮点数元**）；
  - `GET /berserker-search/statistics/turnover` — 按消费分类汇总金额（`type=2` 支出，**单位：浮点数元**）；
  - `GET /berserker-search/statistics/turnover/sum/user` — 按天消费趋势映射（`dateType=month&type=2`，返回 `YYYY-MM-DD -> 浮点数元`）。
  - **令牌过期行为**：`synjones-auth` 缺失或过期时返回 `HTTP 401/403` 或业务错误码，客户端需重新走微信 `code` 换签。
- **公告、协议、未读数与动账消息订阅**：
  - `GET /berserker-app/notice/page?isPublish=1&sendType=2&current=1&size=10`（可选 `isread=0` 过滤未读）；
  - `GET /berserker-app/notice?id=<noticeId>&isPublish=1&sendType=2` — 获取单篇公告/校园新闻完整 HTML 正文；
  - `GET /berserker-app/notice/getBindNotice?componentId=1141&isread=0` — 获取首页组件绑定通知；
  - `GET /berserker-app/notice/protocol?code=faceRecognition` 或 `code=serviceAgreement` — 获取各 H5 子模块协议须知；
  - `GET /berserker-app/message/getMessageUnReadAmount` — 返回整数未读角标数；
  - `GET /berserker-message/subscribe/user` — 返回动账订阅规则（如 `id=1, name="用户消费提醒", templateCode="user_ykt", tranCodesList=["15","34","99","2H","2L"]`）。

---

## 3. 全校 5 种宿舍水电费查询 (`yktdt.utsz.edu.cn/charge/*`)

所有水电缴费项与卡片充值共享同一套 `charge/feeitem` 协议，已验证的 `feeitemid` 映射如下：

| `feeitemid` | 项目名称 | 适用区域 |
| :--- | :--- | :--- |
| `201` | 卡片充值 | 校园卡主账户 |
| `202` | 研究生公寓楼电表缴费 | 研究生公寓电费 |
| `203` | 研究生公寓楼水表缴费 | 研究生公寓水费 |
| `204` | 哈工大国际设计学院公寓水电缴费 | 国际设计学院公寓 |
| `205` | **哈工大荔园 6-10 栋公寓楼水电费** | 荔园 6-10 栋 |
| `221` | 深圳大学城国际校区水电费缴费 | 大学城国际校区 |

### 级联选房与实时余额查询 (`POST /charge/feeitem/getThirdData`)
请求体为 `application/x-www-form-urlencoded`：
1. **级联拉取校区/楼栋/楼层列表**：
   - `feeitemid=205&type=select&level=0` → 第一级选项（返回 `map.data[]` 与 `map.total`）
   - `feeitemid=205&type=select&level=1&campus=...` → 下一级选项
2. **查询指定房间实时水电余额与用量**：
   - `feeitemid=205&type=IEC&level=3&building=<楼栋ID>&floor=<楼层>&room=<房间ID>`
   - 返回 `map.surplusCharge`（当前总余额字符串）、`map.showData`（中文展示字典）以及 `map.data`（含 `zye` 总余额、`yffye` 预付费余额、`bzdye`/`bzsye`/`bzzye` 补助余额、`zydl` 总用电量、`zysl` 总用水量、`allocationZydl`/`allocationZysl`/`allocationZye` 分摊量）。

---

## 4. 大学城体育中心订场与空场查询 (`yktwtt.utsz.edu.cn`)

经 `yktdt.utsz.edu.cn/berserker-base/redirect` → `yktwtt.utsz.edu.cn/oauth/authorize` 完成 OAuth2 登录并获取会话 Cookie 后，请求需附带 `Console-Apptype: WEB_H5`、`Console-Host: yktwtt.utsz.edu.cn` 与 `Console-Appid`：

### 4.1 已实测运动项目与状态枚举（重要坑点：`200` 为开放/可约，`300` 为已占！）
- **`GET /m/api/sport/project/list`**：
  - `projecttype=1`（场地预约，`openstatus=200` 表示正常开放）：羽毛球(主馆) `badminton`（参考价 40 元）、羽毛球(副馆) `badminton`（110 元）、乒乓球 `tabletennis`（25 元）、网球 `tennis`（60 元）；
  - `projecttype=2`（散客门票）：游泳 `swimming`（55 元）、健身 `keepfit`（30 元）。
- **`GET /m/api/sport/calendar/list?projectid=...`**：返回每日 `slicedate`、`status=200`、`openstatus=200`、`issale=200`（可售）、`slicenum`（总片数）、`opennum`（开放片数）、`locknum`、`saletime`。
- **`GET /m/api/sport/slice/list?projectid=...&slicedate=YYYY-MM-DD&paytype=2&scene=11`**：
  - 返回 `data.placelist[]`（全部场地编号与名称，如羽毛球主馆 25 片）和 `data.slicelist[]`（每片每时段 `starttime`~`endtime`、`finalunitpricey`（分）与库存 `stocknum`）；
  - **实测状态枚举**：`status=200` 且 `stocknum=1` 表示**可预约**；`status=300` 且 `stocknum=0` 表示**已被占用/不可约**；`freetype=0` 表示非免费时段。
- **`GET /m/api/admission/ticket/list?projectid=...&page=1&pagesize=100`**：查询游泳/健身等门票（未开售/无票时返回 `{count: 0, list: []}`）。

### 4.2 个人订单、资产与历史体育账单
- **订场与门票订单**：`POST /m/api/sport/order/list`、`POST /m/api/admission/order/list`（`{"page": 1, "pagesize": 10}`）
- **交易订单与电子收据**：`POST /m/api/trade/order/list`（`{"page": 1, "pagesize": 10, "status": 0}`）、`POST /m/api/trade/receipt/list`（`{"page": 1, "pagesize": 100, "status": 100}` → 返回 `{isopen, closememo, list, memo}`）
- **次卡/会员卡/优惠券**：`POST /m/api/card/owner/list`（`{"page": 1, "pagesize": 10, "addtype": 20}`）、`POST /m/api/vip/member/list`（`{"ispay": 1}`）、`GET /m/api/coupon/record/list?status=100&coupontypes=120,130,150&page=1&pagesize=100`
- **旧版历史账单 (`yktsport.utsz.edu.cn`)**：经 `/DXC/AppDZ/SynjonesOAuth/{OpenLoading,OAuth,OpenUser}` 建立 ABP 会话后，`POST /DXC/api/services/app/Bill/GetMyBillListAsync`（`pageIndex`, `pageNum`, `webApiUniqueID`）返回 `{result: [...], success: true, __abp: true}`。

---

## 5. 校园卡延期服务 (`yktline.utsz.edu.cn`)

- **`POST /apc/dictData`**（请求体 `{"insCode": "001"}`）：返回 `area`（2 项：`000`/`001` 深圳大学城）、`idtype`（24 项）、`nation`（239 项）、`zzmm`（13 项）、`pid`（43 项）、`department`（4229 项）、`people`（57 项）与 `pidClassFutureTime`（29 项延期年限规则）：
  - `01` 学生：`futureTime=1460` 天（4 年），`delayTime=365` 天（每次延期 1 年）；
  - `02` 教师：`futureTime=13218` 天，`delayTime=13218` 天；
  - `03` 员工 / `04` 访问 / `05` 临时：`futureTime=365` 天，`delayTime=365` 天。
- **`POST /apc/selectDelayReq`**：只读查询当前学生的校园卡延期申请记录（无申请记录时返回 `{"code": 200, "msg": "操作成功"}`）。

---

## 6. 安全与隐私使用须知

- **严格只读个人授权数据**：所有接口均应仅在本人合法登录会话下调用；严禁高频轮询体育中心空场次或编写抢场/刷票脚本。
- **敏感字段脱敏**：`/berserker-base/user`、`/berserker-app/ykt/tsm/queryCard`、`/m/api/user/playerstore/list` 等接口可能返回身份证号、银行卡号、手机号或短时付款条形码，第三方客户端在日志、缓存与报错上报中**必须彻底脱敏或丢弃**。
