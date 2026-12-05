# 06 — 学工系统、一站式服务大厅与校园子系统协议

本节记录通过只读实测确认的 HITSZ 其余核心校园子系统接口协议，OpenAPI 3.1 规范见 [`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json)。

---

## 1. 学工系统 (`https://xuegong.hitsz.edu.cn`)

- **CAS 入口**：`http://xuegong.hitsz.edu.cn/cas` -> 自动跳转至 `https://xuegong.hitsz.edu.cn/xs/mh`
- **认证方式**：CAS SSO 建立的业务 Cookie 会话；绝大多数业务接口采用 `POST` + `Content-Type: application/json`，统一返回 `{isSuccess: boolean, module: ..., msg: string}`。

### 1.1 已实测核心只读端点

| 功能 | 方法与路径 | 关键返回结构 |
| --- | --- | --- |
| 基本信息与辅导员 | `POST /center/getjbxx` | `module.{YHID, XM, XB, XYDM, XYMC, NJ, XSLB, FDYXM, SFZYZ}` |
| 我的待办 | `POST /center/getXsdb` | `module[]` 待办数组 |
| 未读消息数 | `POST /center/gettsxx` | `module.XXSL`（整数） |
| 我的申请审批流 | `POST /center/getwdsq` | `module[].{slid, sqlx, sqmc, dqhj, hjhslh, jdmx, url}` |
| 个人照片 | `GET /center/getZp` | 图片流 |
| 奖学金申请历史 | `POST /xs/jxjsqls/getjxjls` | `module.data[]`（学年度、名称、等级、金额、当前环节） |
| 荣誉称号历史 | `POST /xs/rychsqls/getrychls` | `module.data[]` |
| 请假/销假记录 | `POST /zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl` | `module.data[].{id, bt, bdmc, bmmc, cjsj, clzt, clrxm, clyj}` |
| 学年度字典 | `POST /xtgl/nddmbgl/getndlist` | `[{id, nddm, ndmc, kssj, jssj}]` |

---

## 2. 一站式服务大厅 (`https://i.hitsz.edu.cn/service`)

- **CAS 入口**：`http://i.hitsz.edu.cn/service` -> `https://i.hitsz.edu.cn/service/a/index`（Cookie 会话）
- **覆盖范围**：12 个校内职能部门共约 150 项服务（其中 111 项支持线上办理）。

| 功能 | 方法与路径 | 参数与返回要点 |
| --- | --- | --- |
| 服务目录检索 | `POST /service/a/service/center/list` | `form-urlencoded`；`content.{count, pageNo, pageSize, list[{id, name, appName, way, role, evaluateScore}]}` |
| 办事指南详情页 | `GET /service/a/service/bszn?serviceId=<id>` | 服务端渲染指南 HTML |
| 我的待办 | `GET /service/a/person/task/need?pageNo=1` | `{code, content:{count, pageNo, pageSize, list[]}, msg}` |
| 我的已办 | `GET /service/a/person/task/done?pageNo=1` | 同上分页结构 |
| 我发起的事项 | `GET /service/a/person/mytask?pageNo=1` | 同上分页结构 |
| 推荐服务 / 限额 | `POST /service/a/person/recommend` / `limited` | `{code, content[], msg}` |

---

## 3. 校内办公/综合信息网 (`http://info.hitsz.edu.cn`)

- **CAS 入口**：访问 `https://info.hitsz.edu.cn/` -> `/system/resource/code/auth/caslogin.jsp?owner=<owner_id>` -> 落至 `http://info.hitsz.edu.cn/index.jsp`（VSB 博达网站群，纯服务端渲染 JSP）。
- **日常通知优先建议**：若只需要「工作通知 / 会议活动 / 公告公示 / 校区要闻 / 综合信息」的 JSON 数据，建议优先使用综合门户 [`dxcdp.hitsz.edu.cn/portal-api/info/*`](03-campus-portal.md)；需要完整 24 栏目或正文/高级检索时再访问 `info.hitsz.edu.cn`。
- **核心路由**：
  - 栏目列表：`GET /list.jsp?urltype=tree.TreeTempUrl&wbtreeid=<id>&PAGENUM=<page>`（第 1 页可省略 `PAGENUM`，第 2 页起传入 `PAGENUM=2` 等）
  - 正文详情：`GET /content.jsp?urltype=news.NewsContentUrl&wbtreeid=<id>&wbnewsid=<news_id>`
  - 高级检索：`POST /gjjslby.jsp?wbtreeid=1021`（表单键：`INTEXT`, `condition`, `fromtime`, `totime`, `wbnewsfield`, `Find`, `entrymode`, `INTEXT2`, `news_search_code`, `wbtreeids`）

### 3.1 校区官网公开学术讲座 (`http://www.hitsz.edu.cn`)

- **免登录公开接口（HTML 列表）**：`GET http://www.hitsz.edu.cn/article/id-78.html?maxPageItems=<size>&keywords=&pager.offset=<offset>`（建议带 `X-Requested-With: XMLHttpRequest`），解析 `ul[class^=lecture_n] li` 可提取讲座标题、相对详情链接 `/{articlePath}`、主讲人、讲座时间、地点与发布日期。
- **完整 24 栏目 `wbtreeid` 映射**：
  - 主分类：信息汇总 `1053`、工作通知 `1023`、会议活动 `1024`、公告公示 `1025`、综合信息 `1026`
  - 部门专栏：党务工作 `1027`、内审工作 `1083`、教务教学 `1028`、科学研究 `1029`、学生工作 `1030`、群团工作 `1031`、招生就业 `1032`、发展规划 `1033`、人力资源 `1034`、国际合作 `1035`、财务信息 `1036`、资产管理 `1037`、实验教学 `1038`、网络安全 `1039`、档案信息 `1040`、继续教育 `1041`、校友工作 `1042`、综合事务 `1043`、生活服务 `1044`

---

## 4. 一体化教学云平台 (`https://jxypt.hitsz.edu.cn/ve/`)

- **CAS 入口**：自动跳转 `/ve/back/rp/common/rpIndex.shtml?method=studyCourseIndex&sessionId=<id>`（Cookie + URL `sessionId`）。
- **页面路由（`.shtml?method=...` 为主）**：
  - 首页与课表：`studyCourseIndex`（我的课程）、`myTimeTableDetail.shtml?method=skipIndex`（我的课表）、`resourceSpace.shtml?method=toResourceSpace`（资源空间）、`myjpushlist.shtml?method=courseList`（用户通知）
  - 单门课程子模块：`getStudyCourseLiveList`（课程视频）、`getStudyCourseCutLiveList`（微课）、`studyCoursewareList`（课堂课件）、`teachCourseNoteDeatil`（学生笔记）、`teachHomeWorkDeatil`（课后作业）、`stuSignDetails`（考勤详情）、`testCenter.shtml?method=stuExamList`（课堂测验）、`stuCenterQuestionList`（课堂试题）
  - JSON XHR：`POST /ve/back/evalManage.shtml?method=...` -> `{flag, myConductEvalList[], myFinishEvalList[]}`

---

## 5. 宿管/公寓系统 (`https://gongyu.hitsz.edu.cn`)

- **CAS 入口**：`http://10.248.17.96/casLogin` -> `GET /prod-api/cas/auth/loginUrl` -> CAS 回调 `POST https://gongyu.hitsz.edu.cn/prod-api/cas/auth/callback`（RuoYi-Vue-Plus 架构，Token + `clientid`）。
- **学生角色可见端点**：`GET /prod-api/system/menu/getRouters`（学生返回空路由 `[]`）、`GET /prod-api/system/notice/getNewestOne`、`GET /prod-api/system/userMessage/listCurrent`、`GET /prod-api/workflow/task/pageByTaskWait`、`GET /prod-api/safetycheck/issue/myIssueCount`、`GET /prod-api/buildingStat/count`、`GET /prod-api/system/dict/data/type/<dictType>`。

---

## 6. 校本部/联动网上办事大厅 (`https://fuwu.hit.edu.cn`)

- **CAS 入口**：`https://fuwu.hit.edu.cn/fe/taskCenter/matterApplication` -> CAS SSO（Cookie 会话；部分接口要求额外 `sign-key` 请求头）。
- **响应信封**：所有接口统一返回 `{"d": ..., "e": "", "m": "操作成功"}`。
- **已实测核心端点**：
  - 个人与部门：`GET /site/user/baseinfo`、`GET /site/user/departs`、`GET /site/department/tree`
  - 办事与任务：`GET /site/app/all?page=1`、`GET /site/session/list?status=&p=1`（我的申请）、`GET /site/task/list?task_type=1&query_type=1&p=1`（我的任务）、`GET /site/share/tasks`、`GET /site/message/list?page=1&pageSize=10`、`GET /site/statistics-base/list?p=1&pageSize=10`

---

## 7. 实验室安全与设备平台 (`https://labsafe.hitsz.edu.cn`) & 正版软件 (`https://zb.hit.edu.cn`)

- **实验室安全信息管理系统 (`https://labsafe.hitsz.edu.cn`)**：
  - CAS 入口 `GET /caslogin.aspx` -> 学生中心 `/Customer/MasterPage/UserCenterPage.html`（含信誉积分、资格证书、仪器预约、安全准入）。
  - **统一 RPC 架构**：前端通过 `POST /WebService/wxPublicInterface.asmx/IoControl`（`Content-Type: application/json`，请求携带 CryptoJS 加密的 `DESJson`，包含控制器 `c` 与方法 `f`，如 `GetUserInfo`、`GetDevsPreList`、`GetApparatusList_Nei`）返回 `{"d": "<加密 JSON 字符串>"}`。（合规红线：仅支持只读准入/预约状态查询，严禁任何代考/自动答题逻辑。）
- **正版软件平台 (`https://zb.hit.edu.cn`)**：
  - 纯服务端渲染 HTML；目录与指南可免登录公开访问：`GET /soft?categoryid={2|3|5|6|8|12|13|14|18}`、`GET /soft/detail/{softwareId}`、`GET /help/detail/{id}`；点击 `GET /login` 完成 CAS 登录后可访问 `GET /profile` 与客户端下载。

---

## 8. 统一身份认证个人中心 (`https://ids.hit.edu.cn/personalInfo/`)

- **访问方式**：使用有效 CAS 会话 Cookie，配合 `referertoken` 请求头与 `Content-Type: application/json`，响应信封为 `{"code": "0", "datas": ..., "message": ...}`（注意 `https://ids.hit.edu.cn/portal/` 返回 404，正确入口为 `/personalInfo/personCenter/index.html`）。
- **已实测只读端点**：
  - 数字身份与配置：`POST /personalInfo/common/getUserConf`、`POST /personalInfo/UserData/identity/basicInfo`、`GET /personalInfo/UserData/identity/latestAccessApps`（最近访问的 CAS 应用）、`POST /personalInfo/UserData/identity/changeRecord`
  - 安全与绑定：`POST /personalInfo/accountSecurity/accountSetting`、`POST /personalInfo/accountRelation/combinedLoginSettingList`、`POST /personalInfo/otpToken/isBind`
  - 在线会话与审计日志：`GET /personalInfo/UserOnline/user/queryUserOnline`、`POST /personalInfo/UserLogs/user/queryUserLogs`、`POST /personalInfo/UserLogs/user/querySelectAppName`

---

## 9. 本研招生、迎新与公开校园工具

- **本科招生网 (`https://zsb.hitsz.edu.cn`)**（免登录公开 JSON）：
  - 字典：`POST /zs_common/bkzn/ndDmx`（招生年度）、`POST /zs_common/bkzn/szsDmxByZsjh` / `szsDmxBylnfs`（省份字典）、`POST /zs_common/bkzn/zylbDmx`（科类/专业类别）
  - 招生计划：`POST /zs_common/bkzn/creatZsjhArea` -> `{isSuccess, module:{total, data[{smc, xymc, zymc, zylb, zsdljhrs, xf, xz}]}}`
  - 历年分数线：`POST /zs_common/bkzn/creatLnfsArea` -> `{isSuccess, module:{total, data[{smc, xymc, zymc, zylb, jhrs, zdf, pjf, zgf}]}}`
- **研究生招生网 (`https://yzb.hitsz.edu.cn`) & 迎新系统 (`https://yx.hitsz.edu.cn`)**（免登录公开）：
  - `POST /zs/listLbtxx`（研招轮播与通知 JSON）、`POST /common/mxxzgl/getMxxzList`（迎新指南 HTML 片段）。
- **有度即时通讯门户 (`http://youdu.hitsz.edu.cn:7081`)**（免登录公开 JSON）：
  - `GET /userportal/check_agent_online`、`GET /userportal/downloadshare_info`（企业服务器地址与客户端下载元数据）。

---

## 10. 学费查询与实测异常/受限系统备忘

- **学费管理系统 (`https://xuefei.hitsz.edu.cn:8333/hgdrcm/a/casStu/info`)**：CAS 自动登录，纯服务端渲染 HTML；支持 `GET /hgdrcm/a/casStu/info?cas_stu_id=<id>`（个人信息）与 `POST /hgdrcm/a/casStu/payList?stuId=<id>`（历史缴费记录，只读，绝不涉及支付写入）。
- **OA 办公平台 (`https://oa.hitsz.edu.cn/`)**：CAS 认证后明确拒绝学生角色（`应用没有权限 · 当前登录用户不允许访问目标应用`），仅面向教职工。
- **国际事务系统 (`http://management-intlaffairs.hitsz.edu.cn/common/casLogin`)**：当前上游返回 `HTTP 502 Bad Gateway`（不可达）。
- **Blackboard (`https://bb.hitsz.edu.cn/`)**：当前实测返回 `net::ERR_EMPTY_RESPONSE`（不可达）。
- **信息化报修 (`http://baoxiu.hitsz.edu.cn/`)**：CAS 发票跳转至 `https://baoxiu.hitsz.edu.cn/OAuth?ticket=...` 后服务端 TLS 证书过期（`net::ERR_CERT_DATE_INVALID`），客户端不得关闭证书校验绕过。

---

## 11. 公开免登录接口实测解析备注（`zb.hit.edu.cn` / `www.hitsz.edu.cn` / `zsb` / `yx`）

> 对应脱敏样本：[`public-campus-and-software.json`](../fixtures/public-campus-and-software.json) · 在线冒烟脚本：[`scripts/smoke_test_public.py`](../scripts/smoke_test_public.py)

1. **校区官网学术讲座路径迁移（`www.hitsz.edu.cn`）**：
   - 旧版静态路径 `/article/id-78.html` 现已实测返回 `HTTP 404`；
   - 当前线上生效的「讲座会议」列表页为 **`GET https://www.hitsz.edu.cn/news/jzlt/list.htm`**（综合新闻为 `/news/9/list.htm`），单篇详情链接匹配 `/news/YYYY/MMDD/c<栏目>a<文章ID>/page.htm`。
2. **正版软件平台版本与 MD5 解析（`zb.hit.edu.cn`）**：
   - 公开目录页 `GET /soft` 列出各软件详情链接 `/soft/detail/{softwareId}`；
   - 详情页 `GET /soft/detail/{softwareId}` 的 HTML 源码中直接内嵌了软件版本 JSON 片段（含 `"versionid"`、`"md5"` 32 位十六进制校验值与 `"sort"` 字段），无需登录即可稳定提取版本清单与校验码。
3. **本研招生与迎新系统 `info` 表单包装约定（`zsb.hitsz.edu.cn` / `yx.hitsz.edu.cn`）**：
   - `POST /zs_common/bkzn/szsDmxBylnfs` 需传 `application/x-www-form-urlencoded` 字段 `info={"ndm":"<年度id>"}`；
   - `POST /zs_common/bkzn/listLnfsTc` 需传 `info={"nddm":"<年度id>","sm":"<省份代码或空串>"}`；
   - `POST https://yx.hitsz.edu.cn/common/mxxzgl/getMxxzList` 需传 `info={"xxfl":"1","fbzt":"1","page":1,"pageSize":10,"take":10,"skip":0}`；若直接发送空表单体，上游会返回 `HTTP 500` 系统提示页。

---

## 9. 哈尔滨工业大学（深圳）就业网 (`https://job.hitsz.edu.cn/zhxy-szxszyfzpt`)

就业网与学工系统同属 `zhxy` 框架，首页大量招聘、宣讲与通知数据以**公开免登录 `POST` JSON 接口**形式暴露，统一返回信封 `{"isSuccess": true, "module": ..., "msg": ""}`，规范收录在 [`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json) 的 `CareerEmployment` 分组，脱敏样例见 [`fixtures/job-hitsz-public.json`](../fixtures/job-hitsz-public.json)。

### 9.1 实测公开 JSON 端点清单

| 功能 | 方法与路径 | `application/x-www-form-urlencoded` 参数 | 返回 `module` 结构 |
| --- | --- | --- | --- |
| 就业通知公告 | `POST /zhxy-szxszyfzpt/listTzgg` | 空表单体（可选分页） | 数组 `[{id, fbxxbt, fbsj, nf, yf, sfzd, llcs, tzurl}]` |
| 招聘信息列表 | `POST /zhxy-szxszyfzpt/listZpxx` | `info={"zplx":"0"}`（校园招聘）或 `{"zplx":"1"}`（实习/社会招聘） | 数组 `[{id, dwmc, zpxxmc, dwhy, dwgm, dwxz, gzddmc, bkxlyq, ssxlyq, bsxlyq, zpksrq, zpjsrq, jltdfs, fbsj}]` |
| 按月专场宣讲会日历与清单 | `POST /zhxy-szxszyfzpt/listZczphxx` | `info={"zphrq":"YYYY-MM"}` | 对象 `{date: ["YYYY-MM-DD", ...], zczph: [{id, zczphmc, dwmc, zphrq, kssj, jssj, zphcd, rnrs, jbxs}]}` |
| 按日专场宣讲会列表 | `POST /zhxy-szxszyfzpt/listZczph` | `info={"zphrq":"YYYY-MM-DD"}` | 数组 `[{id, zczphmc, dwmc, zphrq, kssj, jssj, zphcd, jbxs}]` |
| 首页要闻聚焦 | `POST /zhxy-szxszyfzpt/listYwjj` | `info={"lmflbs":"ywjj_sy_htgf"}` | 单对象 `{id, bt, jj, lmflbs, tpdz}` |
| 首页图文信息 | `POST /zhxy-szxszyfzpt/listTwxx` | `info={"lmlxdm":"4"}` | 数组（无数据时返回 `[]`） |
| 首页轮播图 | `POST /zhxy-szxszyfzpt/getLbtxx` | `info={"lmlxdm":0}` | 数组 `[{id, bt, lmlxdm, lbxh, fbsj, pcdurl}]` |

### 9.2 解析坑点与隐私红线

1. **必须走 `POST` + `info=JSON.stringify(...)`**：对上述端点直接发 `GET` 会返回 `HTTP 405 Method Not Allowed`；除 `listTzgg` 外，若直接发普通 JSON 体或扁平表单而非 `info=<JSON字符串>`，服务端会返回 `{"isSuccess":false,"module":null,"msg":"参数数据格式错误;"}`。
2. **日期粒度区分**：`listZczphxx` 接收月粒度 `YYYY-MM`，而 `listZczph` 必须传日粒度 `YYYY-MM-DD`（或 `YYYY/MM/DD`），传 `YYYY-MM` 会报格式错误。
3. **企业联系人隐私过滤**：宣讲会与招聘响应中可能包含企业联系人/申请人字段（`lxr`、`lxdh`、`lxrsj`、`sqr`、`sqrsjh`）；客户端与开源样例应严格采用白名单字段映射，严禁抓取、缓存或公开此类个人联系方式。

### 9.3 各子系统 `POST` 请求体与分页参数对照（`campus-services.openapi.json`）

- **学工系统 (`xuegong.hitsz.edu.cn`)**：统一 `POST` + `application/json`，无筛选条件时发送空对象 `{}`；历史奖学金/荣誉（`getjxjls` / `getrychls`）与请假/申请（`getQjgljl` / `getwdsq`）支持 `pageNum`、`pageSize`、`nd`（学年度）与状态/类型筛选字段。
- **一站式服务大厅 (`i.hitsz.edu.cn/service`)**：`POST /service/a/service/center/list` 使用 `application/x-www-form-urlencoded`，支持 `pageNo`、`pageSize`、`serviceName`、`officeId`、`serviceType`、`handleWay`。
- **CAS 个人中心 (`ids.hit.edu.cn/personalInfo/*`)**：统一 `POST` + `application/json`，分页接口（`changeRecord`、`queryUserLogs`）使用 `pageNumber` / `pageSize`（以及可选 `appId`、`startTime`、`endTime`）。
- **本研招生 / 迎新 / 就业 (`zsb` / `yx` / `job.hitsz.edu.cn`)**：除空表单字典接口（`ndDmx`、`listTzgg`、`listLbtxx`）外，均采用 `application/x-www-form-urlencoded` 单键 `info=<JSON字符串>` 包装约定。

---

## 10. 深澜校园网认证与 8800 自助服务台 (`net.hitsz.edu.cn` & `:8800`)

校园网由两套互补服务组成，规范收录在 [`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json) 的 `CampusNetworkSrun` 分组，100% 脱敏样本见 [`fixtures/campus-net-srun.json`](../fixtures/campus-net-srun.json)。

### 10.1 深澜认证门户 (`https://net.hitsz.edu.cn` / `http://10.248.98.2`)

所有 `/cgi-bin/*` 端点均返回 **JSONP**（`callback({...})`），调用方须先剥离外层回调包裹再解析 JSON：

| 功能 | 方法与路径 | 关键查询参数 | 核心返回字段 |
| --- | --- | --- | --- |
| 当前在线状态/流量/余额 | `GET /cgi-bin/rad_user_info` | `callback` | `error`（`"ok"`/`"not_online_error"`）、`online_ip`、`user_mac`、`sum_bytes`、`sum_seconds`、`user_balance`、`products_name` |
| 获取登录挑战令牌 | `GET /cgi-bin/get_challenge` | `callback`, `username`, 可选 `ip` | `challenge`（64 位十六进制）、`client_ip` |
| 本地账号认证 / 注销 | `GET /cgi-bin/srun_portal` | `callback`, `action=login|logout`, `username`, `password={MD5}...`, `ac_id=1`, `chksum`, `info={SRBX1}...`, `n=200`, `type=1` | `res`（`"ok"`）、`suc_msg`、`ploy_msg` |
| DM 协议下线设备 | `GET /cgi-bin/rad_user_dm` | `callback`, `ip`, `username`, `time`, `unbind`, `sign` | `res`, `error_msg` |
| HIT CAS 单点登录入口 | `GET http://10.248.98.2/srun_portal_sso` | `ac_id=1` | 302 跳转至 `ids.hit.edu.cn/authserver/login` 后回落 `srun_portal_success` |

### 10.2 8800 自助服务台 (`https://net.hitsz.edu.cn:8800`)

实机 HAR 抓取确认 `:8800` 为 **Yii2 PHP 服务端渲染 + AJAX** 架构，会话 Cookie 为 `PHPSESSID_8800`、`_csrf-8800` 与 `lang`；全部 `POST` 表单与写操作须携带表单字段 `_csrf-8800`（取自页面 `<meta name="csrf-token">` 或隐藏域）：

| 功能 | 方法与路径 | 关键参数 / 表格列 | 说明 |
| --- | --- | --- | --- |
| CAS 单点登录 / 登出 | `GET /site/sso`、`POST /site/logout` | `data` / `_csrf-8800` | 建立或销毁 `PHPSESSID_8800` 会话 |
| 本地登录校验与验证码 | `GET /site/captcha`、`POST /site/validate-user` | `LoginForm[username/password/verifyCode]`, `_csrf-8800` | 本地账号登录备用链路 |
| **首页（在线设备与套餐余额）** | `GET /home` | 表 1：`用户名, IP地址, 上线时间, 已用时长, 产品名称, MAC地址, 操作`；表 2：`产品名称, 计费策略, 已用流量, 已用时长, 消费额, 产品余额, 结算日期` | 含 `<meta name="csrf-token">` 与每台设备的 `/home/delete?id=...&user_mac=...` 链接 |
| **踢指定在线设备下线** | `POST /home/delete` | Query：`id`, `user_mac`；Form：`_csrf-8800` | 成功返回 HTTP `302` 重定向回 `/home`（或 `200`） |
| 手动开通/恢复网络 | `POST /home/manual-open` | Form：`_csrf-8800` | 返回 JSON `{"success": true, "message": "..."}` |
| 上网明细（19 列） | `GET` / `POST /log/detail` | `DetailLogSearch[start_time/end_time]`, `_csrf-8800` | 含上下线时间、MAC、终端 OS、IPv4/IPv6、NAS IP、VLAN ID、总流量、时长、消费额 |
| 认证日志（5 列） | `GET` / `POST /log/auth` | `AuthLogSearch[start_time/end_time]`, `_csrf-8800` | 含用户名、IP、MAC、错误信息、记录时间 |
| 流量与时长统计 | `GET`/`POST /statistic/index`、`statistic/seconds`、`GET /statistic/flow` | `Statistics[start_time/end_time]`, `_csrf-8800` | 按天流量、按天在线时长与按月流量图表页 |
| 故障报修与 MAC 无感知 | `GET /faults`、`GET /user/mac-auth` | 报修列：`错误信息, 报修时间, 处理状态, 处理时间, 评价, 详情` | 报修新建入口位于 `/fault/create` |
| 用户档案（高敏只读） | `GET /users` | `用户名, 邮件, 用户类型, 证件类型, 证件号码, 手机号, 住址, 姓名, 用户组` | **隐私红线：严禁抓取、缓存、上报或落盘证件号、手机号与住址！** |

---

## 11. 哈尔滨工业大学智能体开发平台 (`https://agent.hit.edu.cn` / HiAgent)

平台为火山引擎 **HiAgent** 单租户私有化部署（Garfish 微前端 + NestJS BFF + 火山引擎 TOP 风格 RPC-over-HTTP），统一信封为 `{"ResponseMetadata": {...}, "Result": {...}}`，规范收录在 [`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json) 的 `HitAgent` 分组，合成样本见 [`fixtures/agent-hit-public.json`](../fixtures/agent-hit-public.json)。

### 11.1 双重提交 CSRF 握手与 CAS 强制单点登录

1. **CSRF 预取**：所有 `/api/*` 请求（含 `GET`）均受 NestJS `csurf` 保护；必须先请求 `GET https://agent.hit.edu.cn/` 获取 `_csrf` 与 `x-csrf-token` 两个 Cookie，随后在请求头携带：
   - `x-csrf-token: <Cookie 中的 x-csrf-token 值>`
   - `x-top-region: cn-north-1`
   - `accept-language: zh`
   缺失或不匹配会返回 `HTTP 403 {"code":"EBADCSRFTOKEN","message":"invalid csrf token"}`。
2. **强制 CAS 单点登录**：平台配置 `TENANT_MODE="single"`、`DEFAULT_TENANT="dev"`、`USE_SSO=true`、`IS_FORCE_SSO=true`；唯一启用身份源为 `cas-sso`（哈工大统一身份认证），登录后默认落地 `/product/llm`（会话策略 `ExpiredDurationTime=86400` 秒）。

### 11.2 已实测公开与基础鉴权端点

| 功能 | 方法与路径 | 查询参数 / JSON 体 | 关键响应 |
| --- | --- | --- | --- |
| 运行时基础路径脚本 | `GET /api/env.js` | 无 | `window.__HIA_ENV__.BASENAME=""` |
| 平台配置与环境开关 | `GET /api/platform/config` | `returnEnvs=true&returnSetting=true` | `Result.{Config, Env, Setting}` |
| 检查登录态 | `GET /api/auth/checkLogin` | 无 | 未登录返回 `Result: {}` |
| 检查强制 SSO 策略 | `POST /api/iam?Action=CheckForceSSO&Version=2024-12-25` | `{"TenantName":"dev"}` | `Result.ForceSSO: true` |
| 查询租户身份源列表 | `POST /api/iam?Action=ListTenantIDP&Version=2024-12-25` | `{"TenantName":"dev","Limit":10,"Offset":0}` | `Result.{Total, List[{Id, Name:"cas-sso", IDPType, Status, URL}]}` |
| 登录与会话策略 | `POST /api/iam/GetSystemLoginScheme?Action=GetScheme&Version=2024-12-25` | `{}` | `201`，`Result.Value` JSON 串含 `ExpiredDurationTime: 86400` |

### 11.3 后端 11 大微服务网关（静态分析映射，待登录态 HAR 实测补全）

| 网关前缀 | `Version` | 核心高频 Action |
| --- | --- | --- |
| `/api/auth` | — | `checkLogin`、`login`、`logout`、`updatePass` |
| `/api/iam` | `2024-12-25` | `GetSelfInfo`、`GetWorkspace`、`GetQuota`、`GetPresetTokenPackageUsage` |
| `/api/app` | `2023-08-01` | `BatchGetAppBasicInfo`、`GetAppCenterDetail`、`ChatQueryInAppCenter`、`CreateConversation`、`GetApiKey`、`GetAppMCPToolSchema` |
| `/api/maas` | `2023-08-01` | `ListModel`、`ListModelByPublic`、`ListModelByWorkspace`、`GetModelProvider` |
| `/api/aigw` | `2023-08-01` | `BatchGetTokenStatisticTotal`、`GetTokenStatisticDetail` |
| `/api/dataset` | `2025-02-01` | `ListDatasets`、`GetDataset`、`ListDocuments` |
| `/api/up` / `/api/proxy/up` / `/api/bypass` | — | 终端对话门户、App OpenAPI (`ChatQueryOpen` / `CompletionQueryOpen`) 与文件透传（单文件上限 50MB） |

### 11.4 登录态实测闭环（CAS 回调、学生角色权限与智能体广场）

通过真实登录态抓包（脱敏合成样本见 [`fixtures/agent-hit-authenticated.json`](../fixtures/agent-hit-authenticated.json)）已完成以下端到端实测核验：

1. **两步 CAS SSO 完整链路**：
   - `POST /api/auth/login`（Body `{"SSO":"CAS","IdpID":"1","RedirectUrl":"/product/llm"}`）→ HTTP `201` 返回 `{"redirect_uri":"https://ids.hit.edu.cn/authserver/login?service=https%3A%2F%2Fagent.hit.edu.cn%2Fapi%2Fauth%2Fcallback"}`。
   - CAS 认证完成后回调 `GET /api/auth/callback?ticket=ST-...` → 服务端签发已认证会话 Cookie 并 HTTP `302` 重定向至 `/login-success?redirect_uri=%2Fproduct%2Fllm`。
2. **学生默认角色与权限边界**：
   - 首次 CAS 登录会自动建号，调用 `POST /api/iam?Action=GetSelfInfo&Version=2024-12-25`（`{}`）返回 `Result.User.RoleName = "TenantVisitor"`、`Source = "CAS"`、`TenantID = "1000000000"`、`TenantName = "dev"`；同时 `CreatePersonalWorkspace` 会自动初始化个人空间 `personal-<userId>`。
   - `TenantVisitor` 默认可访问智能体中心（`/product/llm/mall/application`）、个人基础信息（`/me`）与文档站点（`/platform/doc/`）；若需开发者权限或创建自定义智能体，需走平台内部角色申请审批（`GetApprovalTodoCount`）。
3. **AI Gateway 短期 JWT 签发**：
   - `POST /api/bypass/app/aigw/v1/token?provider=volc`（Body `{"AppKey":""}`）→ 返回 `{"Token":"<HS256-JWT>"}`（负载含 `tenant_id`、`iat`、`exp`，有效期 1 小时）。
4. **智能体广场 7 大实测 Action（`POST /api/app?Action=...&Version=2023-08-01`）**：
   - `ListAppCenterCategory`：返回 4 类官方分类（`ywwd` 专项业务智能体、`jxfw` 教学服务智能体、`jgfw` 机构智能体、`test` 其他类别）。
   - `ListAttribute`：筛选属性标签字典。
   - `ListAppCenter`：Body `{"ListOpt":{"PageNumber":1,"PageSize":30},"Filter":{"CategoryCode"?,"Search"?}}`，实测全校已发布 16 个官方智能体，底层已接入大模型包括 **`DeepSeek-V3-2`**、**`Doubao-1-5-pro-32k`** 与 **`Doubao-Seed-2-0-mini`**。
   - `ListFavoriteAppCenter`：我的收藏智能体列表。
   - `GetAppCenterDetail`（`{"AppID":"..."}`）：返回 `ChatConfigInfo`（含开场白 `OpenMessage`、推荐提问 `OpenQuery[]`、`ModelName`、`HTTPRunnable`/`APIRunnable`/`WebsdkRunnable`/`MCPRunnable`、上传/语音/反馈标签配置）。
   - `GetAppCenterLastConversation`（`{"AppID":"..."}`）：恢复最近一次会话及消息列表。
   - `GetAppHTTPURL`（`{"AppID":"...","Update":false}`）：获取智能体独立访问 URL Slug。

---

## 12. 机构定制版雨课堂 Pro / 学堂云 (`https://course.hitsz.edu.cn`)

`https://course.hitsz.edu.cn/` 是哈尔滨工业大学（深圳）定制版**长江雨课堂 Pro / 学堂云**（`site_name: "yangtse"`、`ykt_host: "changjiang.yuketang.cn"`、租户 `university_id = 2734`、`platform_id = 3`、`xtbz = "cloud"`），规范收录在 [`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json) 的 `RainClassroomPro` 分组，100% 合成脱敏样本见 [`fixtures/course-yuketang-snapshot.json`](../fixtures/course-yuketang-snapshot.json)。

> **合规边界**：仅收录公开课程目录浏览与本人合法登录态下的只读教学元数据，严禁编写自动刷课、代签到或答题脚本。

### 12.1 后端 4 大 Envoy 微服务与通用请求约定

所有公开与已登录接口共享以下请求约定（未登录时 `X-CSRFToken` 可为 `undefined` 或省略）：

- **通用请求头**：`university-id: 2734`、`platform-id: 3`、`xtbz: cloud`、`terminal-type: web`、`x-client: web`（写操作/已登录态附带 `X-CSRFToken: <csrftoken>` 与 `sessionid` Cookie）。
- **通用查询参数**：`term=latest&uv_id=2734`。
- **统一响应信封**：`{"msg": "...", "data": ..., "success": true}`（未登录探测 `get_user_basic_info` 返回 HTTP `200`，`success: false`、`login_status: false`）。
- **Envoy 路由前缀**：
  1. `blended-learning-rain-django-http.yangtse`：`/edu_admin/*`、`/train_platform/*`、`/api/open/audiovideo/*`
  2. `courseware27-gunicorn-http.yangtse`：`/c27/api/v1/home_page_management/*`
  3. `new-xuetangx-http.yangtse`：`/mooc-api/v1/lms/*`
  4. `video-log-http.yangtse`：`/video-log/log/track/`

### 12.2 Phase 1 已实测公开与会话探测端点（21 条 `live-verified`）

| 分组 | 方法与路径 | 核心参数 | 说明 |
| --- | --- | --- | --- |
| 租户配置 | `GET /edu_admin/get_custom_university_info/` | `host_name=course.hitsz.edu.cn&no_loading=true` | 返回 `university_id=2734`、`current_year_term="202601"`、`ykt_host="changjiang.yuketang.cn"`、`login_type_list=[1,3]`、`bind_type_list=[1]`、AI 与知识图谱开关 |
| 登录态探测 | `GET /edu_admin/get_user_basic_info/` | `term=latest&uv_id=2734` | 未登录返回 `login_status: false`；已登录返回基础身份信息 |
| AI 横幅配置 | `GET /edu_admin/platform/ai_config/deepseek_banner/is_deepseek_integrated/`<br>`GET .../is_deepseek_banner_show/` | `term=latest&uv_id=2734` | DeepSeek 接入状态与横幅展示开关 |
| 门户 CMS | `GET /c27/api/v1/home_page_management/portal_style/`<br>`GET .../micro_page/lists/`<br>`GET .../micro_page/{micro_page_id}/details/`<br>`GET .../navigation/configuration/`<br>`GET .../module_management/modules/`<br>`GET .../banner/info/`<br>`GET .../pro_recommend_course_classification/info/`<br>`GET .../pro_recommended_classification_product/info/` | `micro_page`（`29`=首页、`250`=全部课程、`3104`=教师发展）、`position=1\|2`、`module_id=303`、`module_management=688\|2483` | 门户主题、微页面与筛选开关、顶部/底部导航、轮播图与推荐课程卡片 |
| 公开课程目录 | `GET /mooc-api/v1/lms/get_classify_list/`<br>`POST /mooc-api/v1/lms/get_product_list/` | `micro_id=250&has_product_classify=1`<br>JSON `{"page":1,"page_size":10,"appid":10000,"query":""}` | 9 类课程分类、开课状态枚举、22 个历史学期（`201901`–`202601`）与全校 **87 门** 公开 MOOC/SPOC 检索 |
| 课程与班次详情 | `GET /mooc-api/v1/lms/product/get_product_basic_info/`<br>`GET /mooc-api/v1/lms/product/classroom_list/`<br>`GET /mooc-api/v1/lms/product/get_course_detail/`<br>`GET /mooc-api/v1/lms/product/sku_pay_detail/`<br>`GET /train_platform/v1/classroom/train_classes/` | `sign=hitsz-...`、`cid=<classroom_id>` | 课程介绍、主讲教师、学分/学时、班次列表、SKU 免费/报名状态与关联培训班 |
| 公开导学片解析 | `GET /api/open/audiovideo/playurl` | `video_id=<32位HEX>&provider=cc&file_type=1&is_single=0` | 根据 `get_course_detail.data.basic_data.trailer` 解析带签名 `auth_key` 的阿里云 CDN MP4 播放地址（`quality20` / `quality10`） |
| 页面访问埋点 | `POST /video-log/log/track/` | JSON `{"uip":"","data":{"platform":3,"event":"page_view",...},"ts_ms":...}` | 前端路由切换埋点（只读业务客户端无需调用） |

### 12.3 Phase 2 待登录态补充范围（Issue #60）

上述 21 条端点为未登录公开门户与会话探测实测结果。学生个人**已选学期课程列表**、**章节/PPT 课件与回放列表**以及**课后作业/测验 DDL 端点**（`sessionid` + `csrftoken` 登录态）仍在 Issue `#60` 跟踪中，待后续登录态只读抓包后补齐并关闭 `#60`。
