# 02 — 教务系统接口协议（HITSZ EAS）

深圳校区教务系统同时提供两套互补的 HTTP 接口，OpenAPI 3.1 规范见 [`openapi/eas.openapi.json`](../openapi/eas.openapi.json)：

1. **移动端 SpringBoot 接口 (`https://mjw.hitsz.edu.cn/incoSpringBoot`)**：用于账号密码登录换取 Bearer 令牌、学期查询、按周课表矩阵、已选课程、成绩与学分绩、考试安排、教学楼与空教室、选课目录与选课动作。
2. **Web 教务接口 (`https://jw.hitsz.edu.cn` / 校外代理 `https://jw-hitsz-edu-cn.hitsz.edu.cn`)**：基于 CAS Web 会话 Cookie，提供用户信息、整学期总课表 (`xszykb`)、本科/研究生培养方案、课程简介与中英文教学大纲附件，以及学分进度解析。

---

## 1. 移动端接口 (`mjw.hitsz.edu.cn/incoSpringBoot`)

### 1.1 公共请求头

登录后全部业务请求携带：

```http
authorization: bearer <access_token>
rolecode: 06
_lang: cn
Accept: */*
Cookie: route=example-route-placeholder; JSESSIONID=example-session-placeholder
```

- `rolecode`：移动端默认 `"06"`，部分选课/已选课程接口可能需要回退尝试 `"01"`。
- 登录前三步接口使用 HTTP Basic 认证头（客户端由公开移动端配置构造，不可在代码仓库中硬编码凭据）。

### 1.2 三步认证流

1. `POST /component/queryApplicationSetting/rsa` (`rolecode: 01`) — 拉取系统 RSA 开关设置并建立初始 `route` / `JSESSIONID` Cookie。
2. `POST /c_raskey` (`rolecode: 06`) — 获取 RSA 公钥字段 `CLIENT_RSA_MODULUS` 与 `CLIENT_RSA_EXPONENT`。
   - **解析坑点**：`CLIENT_RSA_EXPONENT` 可能是 Base64 编码的 X.509 公钥字节，也可能是十六进制指数（常见 `"10001"` 表示 `0x10001 = 65537`），需同时兼容 X.509 与 `(modulus, exponent)` 两种构造方式，加密算法为 `RSA/ECB/PKCS1Padding` 后 Base64 无换行编码。
3. `POST /authentication/ldap` (`application/x-www-form-urlencoded`: `username`, `password`)：
   - 依次尝试 `rolecode=06` / `01` 及 RSA 加密形态；
   - 成功响应返回 `access_token`、`refresh_token`，以及用户信息 `data.{pylx, lxdh, yhxm, bmmc}`、`info.{xm, yhdm}`。
   - `pylx == "1"` 表示本科生，其余（`"2"`）为研究生。

### 1.3 移动端核心业务端点

| 功能 | 方法与路径 | 请求格式与关键字段 | 响应要点 |
| --- | --- | --- | --- |
| 登录态校验 / 学期列表 | `POST /app/commapp/queryxnxqlist` | 空表单 | `code == 200`；`content[].{XN, XQ, XNXQMC, SFDQXQ}`（`SFDQXQ == "1"` 为当前学期） |
| 学期周次列表 | `POST /app/commapp/queryzclistbyxnxq` | JSON `{"xn":"2025-2026","xq":"2"}` | `content[].{ZCMC, ZC}`（按周课表前置接口，通常返回 1~18 周，并可能刷新 `JSESSIONID`） |
| 按天课表 | `POST /app/kbrcbyapp/querykbrcbyday` | Form `nyr=2026-03-09` | `content[].{DJ, KSJC, JSJC, XJ, JTSJ, kbrc[{CDMC, XB, KCMC, KCMC_EN}]}` |
| 日期范围课表总览 | `POST /app/kbrcbyapp/querykbrczong` | Form `nyr=2026-03-09` | `content[].{XN, XQ, XQJ, RQ, kbrc[{XB, KCMC, KCMC_EN, RQ}]}` |
| 按周课表矩阵 & 开学日期 | `POST /app/Kbcx/query` | JSON `{"xn":"2025-2026","xq":"2","zc":"1","type":"json"}` | `content[]` 含 `rqList[].RQ`（第 1 周首项即学期开始周一）、`jcList[].{KSJC,JSJC,SJ}`、`kcxxList[]` |
| 已选课程 | `POST /app/Xsxk/queryYxkc?_lang=zh_CN` | JSON `{RoleCode, p_pylx, p_xn, p_xq, p_xnxq, p_gjz, p_kc_gjz, p_xkfsdm}` | 返回数组可能位于 `yxkcList`、`content`、`data` 或 `content.<动态键>`，字段含 `kcdm, kcmc, kkyxmc, xf, kcxzmc, DGJSMC/SKJS` |
| 课程成绩 | `POST /app/cjgl/xscjList?_lang=zh_CN` | JSON `{"xn","xq","qzqmFlag":"qm"\|"qz","type":"json"}` | `qm`=期末/总评，`qz`=期中/补考；`content[].{kcdm, kcmc, xf, zf, kcxz, kclb, xnxq, khfs}` |
| 学分绩与排名汇总 | `POST /app/cjgl/xfj` | JSON `{"type":"json","ksxnxq":"-1-1","jsxnxq":"-1-1","pylx":"1"}` | `content.xfj.{XFJ, RANK, ZYZRS}` |
| 教学楼列表 | `POST /app/commapp/queryjxllist` | 空表单 | `content[].{DM, MC}` |
| 按日空教室 / 场地占用 | `POST /app/kbrcbyapp/querycdzyxx` | Form `nyr=yyyy-MM-dd&jxl=<DM>` | `content[].{CDMC, DJ1..DJ6}`；每个大节 `DJk` 非 `"0"` 表示占用第 `2k-1` 和 `2k` 小节 |
| 考试安排 | `POST /app/kscx/queryKsxxByXs` | JSON `{type:"json", xn, xq, kssjddm:"", kcdmorkcmc:"", pageNum:1, pageSize:50}` | `content.list[].{KCMC, KSRQ, KSJTSJ, KSSJDMC, JXLMC, JXCDMC, XNXQMC, XIAOQUBMC}` |
| 可选课程目录 | `POST /app/Xsxk/queryKxrw?_lang=zh_CN` | JSON `{RoleCode:"01", p_pylx, p_xn, p_xq, p_xnxq, p_gjz, p_kc_gjz, p_xkfsdm, pageNum, pageSize}` | `yxkcList[].{id, kcid, rwh, kcdm, kcmc, kkyxmc, xf, kclbmc}` |
| 选课提交（加入选课车） | `POST /app/Xsxk/addGouwuche?_lang=zh_CN` | JSON `{RoleCode:"01", p_pylx, p_xn, p_xq, p_xkfsdm, p_xktjz:"rwtjzyx", p_id}` | `content.jg != "-1"` 视为成功，附带 `content.message` |

> **课表默认节次时间表**（深圳校区 12 节制，当 `jcList` 缺失或节次 <= 12 时使用）：
> `08:30-09:20`、`09:25-10:15`、`10:30-11:20`、`11:25-12:15`、`14:00-14:50`、`14:55-15:45`、`16:00-16:50`、`16:55-17:45`、`18:45-19:35`、`19:40-20:30`、`20:45-21:35`、`21:40-22:30`。

---

## 2. Web 教务接口 (`jw.hitsz.edu.cn` / `jw-hitsz-edu-cn.hitsz.edu.cn`)

### 2.1 必需请求头

```http
Accept: application/json, text/javascript, */*; q=0.01
Accept-Language: zh-CN,zh;q=0.9
X-Requested-With: XMLHttpRequest
RoleCode: 01
Origin: https://jw.hitsz.edu.cn
Referer: https://jw.hitsz.edu.cn/authentication/main
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
Cookie: SESSION=example-session-placeholder; JSESSIONID=example-session-placeholder; route=example-route-placeholder
```

> **重要**：`GET /authentication/main` 落地后当前主要下发 Spring Session 的 `SESSION` Cookie（部分集群/旧路由同时附带 `JSESSIONID` 或 `route`）；响应可能通过 `Set-Cookie` 轮换会话 Cookie，客户端应将新 Cookie 合并回当前会话快照。

> **⚠️ 双鉴权域隔离与 404 避坑（2026-12 实机核验）**：
> 1. **禁止调用 `/component/queryxnxqlist`**：在现网 `https://jw.hitsz.edu.cn` 上该历史路径已返回 **HTTP 404**（在 OpenAPI 中已降级为 `deprecated-reference`）。校验 Web 登录态应首选 `POST /UserManager/queryxsxx`，拉取学期列表应使用 Web 原生端点 **`POST /component/queryxnxqdata`**（`Referer: /authentication/main`），404 时再回退 **`POST /component/queryXnxq`**（`Referer: /Xsxk/query/1`）或 **`POST /component/dq_xnxq`** / `/kbfbsz/querydqxnxq`。
> 2. **严禁 Web `SESSION` Cookie 跨套回退至移动端 `/app/*`**：`/app/*` 端点（如 `/app/commapp/queryxnxqlist`、`/app/cjgl/xscjList`）仅认移动端 `mjw.hitsz.edu.cn/incoSpringBoot` 的 `Authorization: bearer <token>` + `rolecode: 06`，**完全不认网页 `SESSION` Cookie**，强行回退会直接返回 `{"code":401,"msg":"未登录，用户token错误"}`。Web 端成绩查询请使用 `POST /cjgl/grcjcx/grcjcx`。

### 2.2 Web 核心端点

| 功能 | 方法与路径 | Form 参数 | 关键返回字段 |
| --- | --- | --- | --- |
| 会话预热 | `GET /authentication/main` | 无 | 签发/刷新 `SESSION`（或 `JSESSIONID`）Cookie |
| 学生基本信息（登录态探针） | `POST /UserManager/queryxsxx` | 空表单 | `XM/xm`、`XH/xh`、`YXMC/yxmc`、`ZYMC/zymc`、`NJDM/NJMC`、`PYLX`（Web 会话连通性首选探针） |
| 学期列表（主 / 备） | `POST /component/queryxnxqdata`<br>备选 `POST /component/queryXnxq` | 空表单（`Referer: /authentication/main` 或 `/Xsxk/query/1`） | 数组或 `content`/`data` 内对象：`XN`, `XQ`, `XNXQMC`, `SFDQXQ`, `KSRQ`（原 `/component/queryxnxqlist` 实机已 404，已废弃） |
| 整学期总课表 | `POST /xszykb/queryxszykbzong` | `xn`, `xq`, `xnxq`（如 `2025-2026-2`），`Referer: /xszykb/queryxszykb` | 见 §3 课表解析坑点 |
| 培养方案列表 | `POST /faxq/query?sf_request_type=ajax` | `sf_request_type=ajax`, `falx`（本科 `3`/研究生 `2`）, `pylb`（`1`/`2`）, `njdm`, `bbh`, `pageNum`, `pageSize=500` 等 | `fah`, `bgid`, `famc`, `zydm`/`zyfxdm`, `zymc`, `yxmc`, `njdm`, `bbh`, `pages` |
| 本科培养方案课程 | `POST /Njpyfakc/queryList?sf_request_type=ajax` | `pylx=1`, `pylb=1`, `fah`, `bgid`, `pageNum`, `pageSize=500` | `kcdm`, `kcmc`, `kcmc_en`, `xf`, `xszxs`, `xsllxs`, `xssyxs`, `khfsmc`, `kcxzmc`, `kclbmc`, `tjkkxnxq` |
| 研究生课组树 | `POST /Zdxpyfakz/queryKzTree?sf_request_type=ajax` | `fah`, `bgid`, `pylb=2`, `sfcx=` | `kzid`, `fkzid`, `kzmc`, `kzlxmc`, `yqxdxf`, `yqxdms`, `yqxdxs` |
| 研究生课组课程 | `POST /Zdxpyfakz/queryFaKzkc?sf_request_type=ajax` | `pylx=2`, `pylb=2`, `fah`, `bgid`, `kzid=`, `zyfx`, `pageNum`, `pageSize=500` | 同上课程字段 + `kzid`、`kzmc` |
| 课程附件（简介/大纲） | `POST /kck/kcxxwh/xsckViewByxk?sf_request_type=ajax` | `kcid`, `kcsqid=`, `rwh`；`Referer: /Xsxk/query/1` | `content.kcxxbgbEntity.{kcjjfname, kcjjsname}`、`content.kcdgbentity.{kczwdgwjm, kczwdgurl, kcywdgwjm, kcywdgurl}` |

---

## 3. 课表与学分进度解析坑点

### 3.1 `xszykb/queryxszykbzong` 与 `Kbcx/query` 的双格式兼容

1. **键名大小写不统一**：同一字段在不同版本教务下可能为全大写或全小写（如 `KSJC`/`ksjc`、`SKSJ`/`sksj`、`XQJ`/`xqj`）。
2. **星期与节次推断**：`xszykb` 行中常通过 `KEY`（如 `"xq3_jc1"`）表达星期三第 1 节，解析器应优先正则提取 `xq(\d+)_` 与 `jc(\d+)`，再回退到 `XQJ` / `KSJC`。
3. **`ZC` 周次位掩码**：当 `ZC` 为纯 `0`/`1` 字符串（如 `"011111111111111110"`）时，**索引 0 为占位符，索引 `i >= 1` 为 `'1'` 表示第 `i` 周有课**；否则按文本周次表达式（`"1-8,10-16周"`、`"1-15单周"`、`"2-16双周"`）解析。
4. **`SKSJ` / `KBXX` 富文本拆解**：
   - 课程名位于首行（截断 `"备注:"` 与 `"["` 之前）；
   - 方括号 `[...]` 内依次混排教师、周次、节次与教室：跳过含 `周`/`week`/`节` 的片段，按教室模式（如 `T2301`、`G101`、`L201`、`A203`、含 `楼/馆/场/实验室/教室`）识别教室，其余为教师。
5. **任务号 `RWH` 提取课程代码**：形如 `2025-2026-2-COMP1001-01`，按 `-` 分割后第 4 段（索引 3）即课程代码。
6. **去重合并**：按 `课程名|星期|起节|节数|教师|教室` 聚合跨周记录，将 `weeks` 去重升序排列。

### 3.2 学分进度数据模型与真实端点群（`ShenzhenCreditProgressParser`）

Web 教务学分进度页面（`/cjgl/grcjcx/cjxqList`）由以下真实端点群驱动（原有 `/bysh/creditProgressSummary` 仅作历史参考 Schema）：

| 功能 | 方法与路径 | 说明与核心字段 |
| --- | --- | --- |
| 学分进度上下文 | `POST /cjgl/cjzhtjcx/cjcx/getXs` | 学生培养上下文（`xjid, yxmc, zymc, nj, rxny, xz`） |
| 培养方案号查询 | `POST /cjgl/cjzhtjcx/cjcx/queryfah` | 返回 `{BGID, FAH, PYFADM}` |
| 必修课进度汇总 | `POST /cjgl/cjzhtjcx/cjcx/queryBxkqk` | `content.yqmsxf.{YQXF, YQMS}` + `content.{ywcxf, wwcxf, ywcms, wwcms}` |
| 学分类别要求 | `POST /cjgl/cjzhtjcx/cjcx/queryXflbyq1` | 类别要求 `xflbyq` 及预加载课程 `xflbyqkc`（`yqwcxf, ywcxf, wwcxf, kcdm, kcmc, xf, zpcj, sfjg`） |
| 模块课组树 | `POST /cjgl/cjzhtjcx/cjcx/queryMkyq` | 递归课组树 `mkyq`（`kzid, fkzid, yqxdxf, wc_xf, yqxdms, wc_ms, sftg, mkkcset`） |
| 课组下属课程 | `POST /cjgl/cjzhtjcx/cjcx/queryFaKzkc` | 课组课程明细 `content.{total, list[{kcdm, kcmc, xf, zpcj, zzcj, sfjg, xfj}]}` |

---

## 4. 新增 Web 教务实测只读端点与工作流目录

### 4.1 成绩、GPA、校历、考试、空教室与全校课程

| 模块 | 方法与路径 | 核心返回字段 / 用途 |
| --- | --- | --- |
| Web 个人成绩查询 | `POST /cjgl/grcjcx/grcjcx` | 分页个人成绩（`kcdm, kcmc, xf, zzcj, zpcj, zzzscj, sfjg, bkcx, khfs, rwh` 等 40+ 字段） |
| Web GPA 与学分绩排名 | `POST /cjgl/grcjcx/getgpa` | `GPA, GPA_QBJQKC, GPA_QBJQKC_PM, PJXFJ, PJXFJ_PM, QBKCPJXFJ, HDXF, TGKC, PM, ZRS, BL` |
| 期中 / 学位 / 不合格 / 必修合格 / 补考重修字典 | `POST /cjgl/grcjcx/{qzcjcx, dyxwList, yxwbhgList, bxkhgcjList, bkcxbjList}` | **2026-12-20 实测补全**（样本见 [`eas-scores.json`](../fixtures/eas-scores.json)）：`qzcjcx` 传 JSON `{xn, xq, kcmc, pylx, current, pageSize}` 返回 `{code:200, content: PageInfo}`（48 字段）；`dyxwList`/`yxwbhgList`/`bxkhgcjList` 传 Form `{xnxq, kcxz, kclb, kcmc, pageNum, pageSize}` 返回 `{code:200, content: PageInfo}`（94 字段，无挂科时 `yxwbhgList` 返回 `total:0, list:[]`）；**坑点**：`bkcxbjList` 空 POST 直接返回**未包裹的原始数组** `[{DM:"0"|"1"|"2", MC, MC_EN}]`（正常/补考/重修） |
| 校历查询 | `POST /Xiaoli/queryMonthList` | 按学年学期返回 `xnxqList` 与按月周次/节假日矩阵 |
| 当前学期与节次时间表 | `POST /component/dq_xnxq`、`/kbfbsz/querydqxnxq`、`/component/queryKbjg`、`/xszykb/{querykbsffb, queryxskbbz}`、`/component/querysfxsbjkb` | 学期元信息、节次起止时间（`dj, xj, kssj, jssj, ksjc, jsjc`）与首页课表发布/展示开关（`querykbsffb`/`queryxskbbz` 实测返回 `"1"`；注意 `GET /xszykb/querykbsffb` 会 500，须 `POST`） |
| 个人日程浮动面板 | `POST /component/{queryrclbdata, querygrrclist, queryrcxxlist}` | 日程分类色标、按月打点与日程明细 |
| Web 个人考试安排 | `POST /kscxtj/queryXsksByxhList` | 含座位号 `ZWH`、周次 `DJZ`、教学楼 `JXLMC`、教室 `CDMC`、具体时间 `KSJTSJ` |
| Web 空闲教室查询 | `POST /cdkb/querycdzyleftzhou` | 配合 `/pksd/query{xiaoquList, jxlList, cdlbList}` 按周查询教学楼场地占用 |
| 全校课程库 / 全校课表 / 抽签结果 | `POST /kck/kcxxwh/queryKcxxwhList`、`/Xsxktz/{queryRwxxcxList, queryXlcxList}`、`/Xsxkcq/queryCqjgcxList` | **2026-12-20 实测补全**（脱敏样本见 [`eas-catalog-and-lottery.json`](../fixtures/eas-catalog-and-lottery.json)）：`queryRwxxcxList` 传 Form `p_xn, p_xq, p_xnxq, p_chaxunpylx, mxpylx, p_gjz, p_kkyx, p_zc, p_xqj, p_ksjc, p_jsjc, p_skjs, pageNum, pageSize` 返回 `{total, rwList: PageInfo, xkgzszList}`；`queryXlcxList` 返回 `{jclist, zclist}`；`queryKcxxwhList` 传 Form `pageNum, pageSize, kcmc, kkxys, kcxzdms, kclbdms, sfckkc=1` 返回 `{total, list[]}`；`queryCqjgcxList` 传 Form `p_pylx, mxpylx, p_xn, p_xq, p_xnxq, p_id` 返回 `{xkxxList[]}` |
| 动态菜单与首页状态 | `POST /user/mk`、`/user/getMknodeMore`、`/component/queryTongZhiGongGao`、`/UserManager/{queryxszcxx, querypdpj}` | 角色菜单树、教务通知、注册状态、待评教检查（非评教期 `querypdpj` 实测返回 HTTP 200 空正文 `""`） |

### 4.2 实测可逆写接口（我的收藏与个人日程）

以下 4 条首页快捷交互写接口已完成受控实测与原状复原（均为 `POST` + `application/x-www-form-urlencoded`）：

| 功能 | 路径 | 返回信封与交互要点 |
| --- | --- | --- |
| 添加首页收藏快捷项 | `POST /component/shouCang` | `{code: 200, content: null, msg: null}`；在 `⋮` 设置弹窗中点击功能项触发 |
| 移除首页收藏快捷项 | `POST /component/qxshouCang` | `{code: 200, content: null, msg: null}`；**坑点**：弹窗内再次点击不会取消，须将收藏项拖入卡片顶部垃圾桶图标触发 |
| 新增个人自定义日程 | `POST /component/rcxxAdd` | `{GJHCZZTM, jg}`；左侧浮动「日程」面板 `添加日程` 提交（支持 7 大日程分类） |
| 删除个人自定义日程 | `POST /component/rcxxdel` | `{GJHCZZTM, jg}`；展开对应日程分类后点击条目右侧删除按钮触发 |

### 4.3 业务办理与写接口目录 (`eas-workflows.openapi.json`)

通过只读列表探测 + 前端静态 JS 分析整理了退选课申请（`Xsxksq/*`）、成绩类申请（`xscjswsq/*`）、场地借用（`cdjy/*`）、学籍异动（`xjgl/xsydsq/*`）、社会实践（`Cxxf_wh/*`）、创新大赛（`cxcy/xjcxds/*`）、竞赛学籍（`jsgl/jsxj/*`）、实习行程与日志（`sxgl/{xclr,sxxsrz}/*`）、交流交换与返校认定（`jljh/jljhsqgl/*`）、学分认定（`Jljh/Wxcjrzgl/*`）以及毕业设计选导师题目（`bysj/xsxdstm/*`），统一收录在 [`openapi/eas-workflows.openapi.json`](../openapi/eas-workflows.openapi.json) 并明确标注 `x-verification-status`。其中通用审批流进度接口 `POST /gzlshywlc/queryShywlcShck` 与毕业设计保存/提交接口已完成实测核验（脱敏样本见 [`fixtures/eas-workflow-approval.json`](../fixtures/eas-workflow-approval.json)）。

---

## 9. Web 教务精确请求体与新增端点补充（对照 `HITA_Android v3.3.2` 核验）

1. **学分进度接口群（`POST` + `?sf_request_type=ajax`）**：
   - 先调 `POST /cjgl/cjzhtjcx/cjcx/getXs`（JSON `{"xjidorxh": "<学号或xjid>"}`）与主查 `POST /cjgl/cjzhtjcx/cjcx/queryfahHljdx`（Form `xh, pylx, falxdm=1`，失败回退 `queryfah`）；
   - `queryBxkqk`（JSON `{xjid, zyfxdm:null, pylx, fah, xh, nj, jzxnxq}`）、`queryXflbyq1`（JSON `{xjid, zyfxdm:null, pylx, fah, current, pageSize}`）、`queryMkyq`（JSON `{xjid, zyfxdm:null, pylx, fah}`）、`queryFaKzkc`（JSON 18 字段含 `kzid, kzlx="0", kzmc, xjid, nj, pylx, fah`）。
2. **成绩、校历与空教室精确请求体**：
   - `POST /cjgl/grcjcx/grcjcx`（JSON `{xn, xq, kcmc:null, cxbj:"-1", pylx, current, pageSize, xscjlb:null, sffx:null}`）；`qzcjcx` 与 `getgpa` 同样采用 JSON 请求体；
   - 成绩分项构成：`POST /cjgl/grcjcx/seeFx?sf_request_type=ajax`（Form `rwid, cjid`）；早期/未发布综合成绩：`POST /cjgl/cjzhtjcx/cjcx/queryZxcjPage`（JSON `{current, pageSize, xh, xjid, pylx}`）；
   - 校历：`POST /Xiaoli/queryMonthList`（Form `xn, xq`），第一教学周起始日：`POST /component/queryRlZcSj`（Form `xn, xq, djz=1`）；
   - Web 空教室左右联查：`POST /cdkb/querycdzyleftzhou?sf_request_type=ajax` 与 `POST /cdkb/querycdzyrightzhou?sf_request_type=ajax`（Form 含 34 字符周次位掩码 `zc`、`pxn`, `pxq`, `xiaoqu`, `jxl`, `cdlb` 等）。
3. **培养方案与课程大纲附件下载（脱敏样本见 [`eas-curriculum-plan.json`](../fixtures/eas-curriculum-plan.json)）**：
   - `POST /faxq/query`（Form `falx=3|2, pylb=1|2, njdm, bbh, pageNum, pageSize`）、`POST /Njpyfakc/queryList`（Form `pylx=1, pylb=1, fah, bgid, pageNum, pageSize`）；
   - 课程简介下载：`GET /kck/kcxxwh/downkcjjFj?sname=...&fname=...`；中英文大纲下载：`GET /kck/kcxxwh/downFj?kcid=...&fjflag=zwfj|ywfj&downFlag=`。
4. **选课关键前置依赖**：
   - 调用 Web `POST /Xsxk/queryKxrw`（或用户主动提交 `POST /Xsxk/addGouwuche`）前，**必须先对同学期、同选课模式调用一次 `POST /Xsxk/queryYxkc?sf_request_type=ajax`** 初始化服务端会话状态，否则 `queryKxrw` 会返回 `jg=-1` 或空列表。

---

## 10. 毕业设计选题、开放窗口与报表目录 (`/managelist/54` & `/bysj/*`)

通过实机抓包与前端页面静态分析，已梳理 Web 教务毕业设计模块（菜单根节点 `54`，100% 合成脱敏样本见 [`fixtures/eas-graduation-thesis.json`](../fixtures/eas-graduation-thesis.json)）：

### 10.1 二级菜单树与帆软报表 (`POST /user/mknode/54`)

`POST /user/mknode/54` 返回 25 项本科生毕业设计子菜单，包含 7 大业务页面与 16 张帆软 `.cpt` 报表：
- **业务页面**：`开放时间查询` (`/bysj/sygc/queryKgxx`)、`选导师题目申请(模式一)` (`/bysj/xsxdstm/queryXsxdsxx/XSDSXTB`)、`选导师申请(模式二)` (`/bysj/xsxds/queryXsxdsxx/XSDSB`)、`毕业设计申请` (`/bysj/sygc/sqyemian`)、`缓答辩申请` (`/bysj/yqsq/TBysjDbYqxssqb/query/sq/db_yqxssqb/1`)、`更改题目/导师申请` (`/bysj/rws/query/sq/LWTMBGSQB`)、`指导工作日志填写` (`/dsgl/dszdgzb/query/sq/bk_ds_dszdgzb/1`)。
- **帆软报表 (`/browserRedirect/queryReport?viewlet=byyt/bysj/...`)**：任务书查看 (`BYSJ_RWS_CX_XS.cpt`)、学生任务书附件 (`BYSJ_RWS_CX_fujianXS.cpt`)、更改题目/导师申请表、封皮/档案封皮/过程管理记录表封皮、一/二次开题检查记录表、中期检查记录表（含辅修）、结题验收记录表、答辩过程记录表、论文审查意见表及导师指导工作周志。

### 10.2 已实测只读与时间窗端点（`eas.openapi.json` → `GraduationThesis`）

| 功能 | 方法与路径 | 请求体格式与关键参数 | 核心返回字段 |
| --- | --- | --- | --- |
| 毕业设计开放窗与各阶段开关 | `POST /bysjcomponent/queryBynfxs` | Form `sffx=0\|1`, `kgzt=1`, 可选 `xsid=` | `{code: 200, content: [{bynf, pch, pcmc, kgzt, sfdqsqkg, xtsqsfkf, xtsqkssj, xtsqjssj, xdstmsh1..3fkf, xdstmshkssj1..3, xdstmshjssj1..3, ktsqsfkf, zqsqsfkf, jtsqsfkf, dbsqsfkf, ...}]}`；**开选对比实测**：14:00 开选瞬间 `xdstmsh1fkf` 由 `"0"` 翻转为 `"1"` |
| 查询本人已填报选题志愿 | `POST /bysj/xsxdstm/queryXssq` | Form `bynf`, `pch`, `sffx=0` 及当前窗口参数 | `BysjStudentApplication[]`（未填报 `[]`；已实测草稿→提交→导师通过全生命周期） |
| 校验志愿数是否已满 | `POST /bysj/xsxdstm/queryZyssfym` | `multipart/form-data`: `jsxm`, `bynf`, `pch`, `sffx` | `{code: 200, content: 0\|1}`（`0` 表示未满） |
| 提交前校验是否已有通过导师 | `POST /bysj/xsxdstm/queryXsdsSftg` | `multipart/form-data`: `jsxm`, `bynf`, `sffx`, `pageNum`, `pageSize` | `{code: 200, content: 0\|1}`（`0` 表示暂无已通过导师，允许提交） |
| 分页检索可选导师与题目 | `POST /bysj/xsxdstm/querydsListByyhyx` | Form `jsxm`, `yxdm`, `bynf`, `pch`, `sffx`, `pageNum`, `pageSize` | PageInfo `{total, list[{BYSJ_DSTMSQB_ID, XTLYID, LWTM, JSXM, ZGH, YXMC, TMLXMC, TMLYMC, XNXW, MXSFMZ, XDSZYSFKF1..3}]}`；14:00 开选后 `XDSZYSFKF1` 由 `"0"` 翻转为 `"1"` |
| 查询单个题目完整详情 | `POST /bysj/sygc/queryDssq` | `multipart/form-data`: `dstmsqb_id`（即 `BYSJ_DSTMSQB_ID`） | `{total: 1, list[{id, lwtm, lwyjfx1, lwyjfx2, lwgjz, kcjj, ktyq, gdbb_lwbalxmc, gdbb_lwzxyzmc, xklbmc, sqtjsj, shzt, shztmc}]}` |
| 查询指导教师简介（已实测） | `POST /bysj/xsxdstm/queryDsOne` | Form `zgh`（需请求头 `RoleCode: 01`） | `{zgh, jsxm, jsxm_en, xbm, yxdm, jsjj, ...}`；**注意**：`yxdm` 实测返回院系中文名称字符串而非数字代码 |
| 开关态 / 附件下载（静态 JS 提取） | `POST /bysj/xsxdstm/querykgzt`、`POST /bysj/sygc/downloadWj` | Form `{bynf, pch, sffx}` / `{savename, filename}` | 开关 `"1"`/`"0"` 与附件流 |

**实测 `queryXssq` 申请记录全生命周期状态机**：

| 业务阶段 | `SHZT` | `SHZTMC` / `SHZTMC_EN` | `SLSFYTJ` | `SLSFBKCH` | `DSHJDDM` | `_disabled` |
| --- | --- | --- | --- | --- | --- | --- |
| 保存草稿（`addXsds`, `bcortj=0`） | `"0"` | `"保存"` / `"Save"` | `"0"` | `"1"`（未提交无撤回） | `null` | `null` |
| 正式提交（`tjxssqds`） | `"1"` | `"提交"` / `"提交"` | `"1"` | `"0"`（待审期可撤回） | `"2"`（新导师审核） | `"true"` |
| 导师审核通过 | `"99"` | `"导师通过"` / `"导师通过"` | `"1"` | `"1"`（终态不可撤回） | `null` | `"true"` |

### 10.3 选题提交/撤回写接口（`eas-workflows.openapi.json` → `GraduationThesisWorkflow`）

以下写接口仅作协议归档与只读状态理解（**严禁用于自动化抢题/刷选脚本**）：
- `POST /bysj/xsxdstm/addXsds`（**已实测 `live-verified`**，保存志愿草稿；Form `ywlcdm=XSDSXTB`, `zgh`, `sffx=0`, `bynf`, `pch`, `bcortj=0`, `zyxh`, `xtlyid`，返回 `{code: 200, msg: "操作成功", msg_en: null, content: {changed: 0}}`）
- `POST /bysj/xsxdstm/tjxssqds`（**已实测 `live-verified`**，正式提交草稿；精确 Form 为 `id=<queryXssq.ID>&ywlcdm=XSDSXTB&zgh=<导师工号>`，返回 `{GJHCZZTM: "OPERATE.RESULT_SUCCESS", gjhczztm: "OPERATE.RESULT_SUCCESS", gxywsjfx: "0", message: "操作成功", jg: "1"}`）
- `POST /bysj/xsxdstm/tjxssqdsnew` / `Chxssqds` / `deletesq` / `updateLoad`（仍保持 `static-js-extracted` 静态目录状态）

### 10.4 教务通用审批流进度接口 (`POST /gzlshywlc/queryShywlcShck`)

教务系统多项申请（场地借用、学籍异动、成绩复核、退选课、毕业设计选导师题目）共用通用审批流进度查询接口 `POST /gzlshywlc/queryShywlcShck`（已实测升级为 `live-verified`，100% 合成脱敏样本见 [`fixtures/eas-workflow-approval.json`](../fixtures/eas-workflow-approval.json)）：
- **请求头与表单**：`Content-Type: application/x-www-form-urlencoded; charset=UTF-8`、`RoleCode: 01`、`X-Requested-With: XMLHttpRequest`；Body 为 `ywlcdm=<业务流程代码，如 XSDSXTB>&ywlcslid=<32位十六进制申请记录ID>`。
- **未提交草稿态**：返回 `{"gzlShywlcslModelOne": null, "gzlShywlclsjdModelList": [], "gzlShywlcjdModelList": []}`。
- **已提交审批态**：返回三段核心结构：
  1. `gzlShywlcslModelOne`：流程实例摘要，含 `ywlcdm`/`ywlcmc`/`ywlcslid`/`ywlcslcjsj`、已审节点 `yshjddm`（`"1"`）与 `yshjdztxsmc`（`"提交"`）、当前待审节点 `dshjddm`（`"2"`）与 `dshjdmc`（`"新导师审核"`）、终止标记 `sfyzz`（`"0"`/`"1"`）、业务表 `ywbm`（`"T_BYSJ_XSDSXTB"`）及终审结果字段（`zhshr`, `zhshyj`, `zzshzt`）。
  2. `gzlShywlclsjdModelList`：已办理历史节点数组，每项含 `lsjddm`, `lsjdmc`, `lsshr`, `lsshrxm`, `lsshrjsdm`, `lsshrjsmc`, `lsshsj`, `lsshyj`, `lsshzt`, `lsshztxsmc`。
  3. `gzlShywlcjdModelList`：按 `xssx` / `rn` 排序的完整配置审批链，每项含 `jddm`, `jdmc`, `jdlx`, `sybjddm`, `xybjddm`, `shryjsdm`, `shryjsmc`（如 `"01"` 本科生 → `"03"` 教师）, `shtgztxsmc`（`"导师通过"`）, `shbtgztxsmc`（`"导师未通过"`）。
