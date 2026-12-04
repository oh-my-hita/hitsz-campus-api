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
Cookie: JSESSIONID=example-session-placeholder; route=example-route-placeholder
```

> **重要**：响应可能通过 `Set-Cookie` 轮换 `JSESSIONID` 或 `SESSION`，客户端应将新 Cookie 合并回当前会话快照。

### 2.2 Web 核心端点

| 功能 | 方法与路径 | Form 参数 | 关键返回字段 |
| --- | --- | --- | --- |
| 会话预热 | `GET /authentication/main` | 无 | 刷新会话 Cookie |
| 学生基本信息 | `POST /UserManager/queryxsxx` | 空表单 | `XM/xm`、`XH/xh`、`YXMC/yxmc`、`ZYMC/zymc`、`NJDM/NJMC`、`PYLX`（部分环境返回 404 时可回退到 `/component/queryxnxqlist` 校验会话） |
| 学期列表 | `POST /component/queryxnxqlist` | 空表单 | 数组或 `content`/`data` 内对象：`XN`, `XQ`, `XNXQMC`, `SFDQXQ`, `KSRQ` |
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

### 3.2 学分进度数据模型（`ShenzhenCreditProgressParser`）

Web 教务学分进度接口群返回三类核心结构，解析时需兼容大小写键名：

- **汇总层**：`content.yqmsxf.{YQXF, YQMS, XFJ, PM, ZYRS}` + `content.{ywcxf, wwcxf, ywcms, wwcms}`；
- **类别要求层**：`content.xflbyq.list[]`（含 `kclbmc`, `zyfxmc`, `kcxzmc`, `skyymc`, `yqwcxf`, `ywcxf`, `wwcxf`, `moochdxf`, `moocsjhdxf`）；
- **模块课组树**：`content` / `mkyq` 递归树节点（`kzid`, `fkzid`, `title`/`kzmc`, `yqxdxf`, `wc_xf`, `yqxdms`, `wc_ms`, `sftg`, `children[]`）及每组下属课程（`kcdm`, `kcmc`, `xf`, `tjkkxnxq`, `sfyxkc`, `zpcj`）。
