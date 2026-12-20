# HITSZ Campus API 一页速查目录（API Index）

> 本文件由 [`scripts/generate_api_index.py`](../scripts/generate_api_index.py) 从 `openapi/*.openapi.json` 自动生成，请勿手工编辑。
> 当前共收录 **7 份 OpenAPI 3.1 规范**、**400 条唯一路径**、**408 个 HTTP 操作**。

## 快速导航

| 规范文件 | 覆盖系统 | 路径数 | 操作数 | 详细协议文档 |
| --- | --- | ---: | ---: | --- |
| [`eas.openapi.json`](#eas) | 教务系统 EAS（移动端 & Web 端核心） | 96 | 96 | [`02-eas-academic.md`](02-eas-academic.md) |
| [`eas-workflows.openapi.json`](#eas-workflows) | 教务系统业务办理与写接口（静态 JS 目录） | 41 | 41 | [`02-eas-academic.md`](02-eas-academic.md) |
| [`campus-portal.openapi.json`](#campus-portal) | 综合信息门户（校园卡/资讯/图书）、图书馆与实验中心 LIMS | 43 | 45 | [`03-campus-portal.md`](03-campus-portal.md) |
| [`campus-services.openapi.json`](#campus-services) | 学工系统、一站式服务大厅、信息网、教学云、公寓与学费 | 119 | 123 | [`06-student-affairs-and-services.md`](06-student-affairs-and-services.md) |
| [`utsz-miniapp.openapi.json`](#utsz-miniapp) | 深圳大学城一卡通与生活服务微信小程序生态（校园卡/水电/体育馆/热水/门锁） | 71 | 71 | [`07-utsz-wechat-miniapp.md`](07-utsz-wechat-miniapp.md) |
| [`homework.openapi.json`](#homework) | 作业与实验提交平台（Grader & GeniusTA） | 19 | 20 | [`04-homework-grader-geniusta.md`](04-homework-grader-geniusta.md) |
| [`teacher-resources.openapi.json`](#teacher-resources) | 教师主页目录 & HOA/HITCS 课程攻略 | 11 | 12 | [`05-teacher-and-resources.md`](05-teacher-and-resources.md) |

---

<a id="eas"></a>
## 教务系统 EAS（移动端 & Web 端核心）

- **OpenAPI 规范**：[`openapi/eas.openapi.json`](../openapi/eas.openapi.json)（v1.3.0）
- **协议与避坑文档**：[`docs/02-eas-academic.md`](02-eas-academic.md)
- **典型基址**：`https://mjw.hitsz.edu.cn/incoSpringBoot` / `https://jw.hitsz.edu.cn` / `https://jw-hitsz-edu-cn.hitsz.edu.cn`

### 移动端认证 (`mjw.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/component/queryApplicationSetting/rsa` | 公开 / 见文档 | 已确认 | 检查移动端教务 RSA 开关并预热会话 Cookie |
| `POST` | `/c_raskey` | 公开 / 见文档 | 已确认 | 获取移动端登录用 RSA 公钥（模数与指数） |
| `POST` | `/authentication/ldap` | 公开 / 见文档 | 已确认 | 移动端教务账号密码 LDAP 登录，换取 Bearer 令牌 |

### 移动端教务业务 (`mjw.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/app/commapp/queryxnxqlist` | `EasBearer` | 已确认 | 查询学期列表并校验移动端登录态 |
| `POST` | `/app/commapp/queryzclistbyxnxq` | `EasBearer` | 已确认 | 查询指定学期的教学周次列表（1~18 周，按周课表前置） |
| `POST` | `/app/kbrcbyapp/querykbrcbyday` | `EasBearer` | 已确认 | 按指定日期查询单日课表节次（同时刷新 JSESSIONID） |
| `POST` | `/app/kbrcbyapp/querykbrczong` | `EasBearer` | 已确认 | 按日期查询多日课表总览列表（移动端） |
| `POST` | `/app/Kbcx/query` | `EasBearer` | 已确认 | 查询按周课表矩阵、开学日期与节次时间 |
| `POST` | `/app/Xsxk/queryYxkc` | `EasBearer` | 已确认 | 查询某学期已选课程列表（移动端） |
| `POST` | `/app/cjgl/xscjList` | `EasBearer` | 已确认 | 查询个人期末/期中课程成绩（移动端） |
| `POST` | `/app/cjgl/xfj` | `EasBearer` | 已确认 | 查询累计学分绩（XFJ）与专业排名汇总（移动端） |
| `POST` | `/app/commapp/queryjxllist` | `EasBearer` | 已确认 | 查询教学楼列表（空教室查询前置） |
| `POST` | `/app/kbrcbyapp/querycdzyxx` | `EasBearer` | 已确认 | 按教学楼与日期查询大节占用情况（空教室） |
| `POST` | `/app/kscx/queryKsxxByXs` | `EasBearer` | 已确认 | 查询个人考试安排（移动端） |
| `POST` | `/app/Xsxk/queryKxrw` | `EasBearer` | 已确认 | 检索可选课程任务目录（移动端） |
| `POST` | `/app/Xsxk/addGouwuche` | `EasBearer` | 已确认 | 提交用户主动发起的选课动作（加入选课车） |

### Web 端教务业务 (`jw.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/UserManager/queryxsxx` | `EasWebCookie` | 已确认 | 获取学生基本信息并校验 Web 教务会话 |
| `POST` | `/component/queryxnxqlist` | `EasWebCookie` | 已废弃（见替代） | （已废弃，现网 404）旧版 Web 学期列表；请改用 /component/queryxnxqdata 或 /component/queryXnxq，严禁回退 /app/* |
| `POST` | `/xszykb/queryxszykbzong` | `EasWebCookie` | 已确认 | 获取整学期总课表（支持周次位掩码与富文本拆解） |
| `POST` | `/faxq/query` | `EasWebCookie` | 已确认 | 查询本科/研究生培养方案目录 |
| `POST` | `/Njpyfakc/queryList` | `EasWebCookie` | 已确认 | 查询本科培养方案课程列表 |
| `POST` | `/Zdxpyfakz/queryKzTree` | `EasWebCookie` | 已确认 | 查询研究生培养方案课组树 |
| `POST` | `/Zdxpyfakz/queryFaKzkc` | `EasWebCookie` | 已确认 | 按课组查询研究生培养方案课程 |
| `POST` | `/kck/kcxxwh/xsckViewByxk` | `EasWebCookie` | 已确认 | 查询课程简介与中英文教学大纲附件 |
| `POST` | `/bysh/creditProgressSummary` | `EasWebCookie` | 已废弃（见替代） | 学分进度历史参考 Schema（已由真实接口群替代） |
| `POST` | `/cjgl/cjzhtjcx/cjcx/getXs` | `EasWebCookie` | 已确认 | 获取学分进度页学生培养上下文 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryfah` | `EasWebCookie` | 已确认 | 查询当前学生培养方案号（FAH / BGID） |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryBxkqk` | `EasWebCookie` | 已确认 | 查询必修课要求/已完成/未完成学分与门数汇总 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryXflbyq1` | `EasWebCookie` | 已确认 | 查询学分类别要求（xflbyq）及预加载课程完成列表 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryMkyq` | `EasWebCookie` | 已确认 | 查询培养方案模块课组树（mkyq）达标状态 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryFaKzkc` | `EasWebCookie` | 已确认 | 查询单个课组下属课程完成与成绩明细 |
| `POST` | `/cjgl/grcjcx/grcjcx` | `EasWebCookie` | 已确认 | Web 个人成绩分页查询（40+ 字段，支持多维筛选） |
| `POST` | `/cjgl/grcjcx/getgpa` | `EasWebCookie` | 已确认 | 获取 Web 累计 GPA、平均学分绩（PJXFJ）与排名总览 |
| `POST` | `/cjgl/grcjcx/qzcjcx` | `EasWebCookie` | 已确认 | Web 期中成绩分页查询 |
| `POST` | `/cjgl/grcjcx/dyxwList` | `EasWebCookie` | 已确认 | 查询主修学位课程成绩列表 |
| `POST` | `/cjgl/grcjcx/yxwbhgList` | `EasWebCookie` | 已确认 | 查询主修已修未合格课程列表 |
| `POST` | `/cjgl/grcjcx/bxkhgcjList` | `EasWebCookie` | 已确认 | 查询必修课合格成绩列表 |
| `POST` | `/cjgl/grcjcx/bkcxbjList` | `EasWebCookie` | 已确认 | 获取补考/重修标记字典选项 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryqzcjlist` | `EasWebCookie` | 已确认 | 查询学分进度页期中成绩简表 |
| `POST` | `/Xiaoli/queryMonthList` | `EasWebCookie` | 已确认 | 查询学年学期校历（按月周次与节假日） |
| `POST` | `/component/dq_xnxq` | `EasWebCookie` | 已确认 | 获取当前生效学年学期 |
| `POST` | `/kbfbsz/querydqxnxq` | `EasWebCookie` | 已确认 | 获取当前已发布课表的学年学期 |
| `POST` | `/component/queryKbjg` | `EasWebCookie` | 已确认 | 查询课表结构与各节次起止时间表 |
| `POST` | `/component/queryrclbdata` | `EasWebCookie` | 已确认 | 获取个人日程分类与色标字典 |
| `POST` | `/component/querygrrclist` | `EasWebCookie` | 已确认 | 获取个人日程按月日期打点 |
| `POST` | `/component/queryrcxxlist` | `EasWebCookie` | 已确认 | 获取个人日程明细条目 |
| `POST` | `/kscxtj/queryXsksByxhList` | `EasWebCookie` | 已确认 | Web 个人考试安排结构化查询（含座位号 ZWH） |
| `POST` | `/component/queryKssjdByPylx` | `EasWebCookie` | 已确认 | 获取考试时间段下拉字典 |
| `POST` | `/cdkb/querycdzyleftzhou` | `EasWebCookie` | 已确认 | Web 按周空闲教室与场地占用分页查询 |
| `POST` | `/pksd/queryxiaoquList` | `EasWebCookie` | 已确认 | 获取校区字典列表 |
| `POST` | `/pksd/queryjxlList` | `EasWebCookie` | 已确认 | 获取 Web 教学楼字典列表 |
| `POST` | `/pksd/querycdlbList` | `EasWebCookie` | 已确认 | 获取场地类别字典列表 |
| `POST` | `/kck/kcxxwh/queryKcxxwhList` | `EasWebCookie` | 已确认 | 全校课程信息库分页检索 |
| `POST` | `/Xsxktz/queryRwxxcxList` | `EasWebCookie` | 已确认 | 全校课表（本/研）教学任务分页查询 |
| `POST` | `/Xsxktz/queryXlcxList` | `EasWebCookie` | 已确认 | 获取全校课表周次与节次筛选元数据 |
| `POST` | `/Xsxkcq/queryCqjgcxList` | `EasWebCookie` | 已确认 | 查询选课抽签结果（状态、优先级、容量与余量） |
| `POST` | `/Xsxk/queryXkdqXnxq` | `EasWebCookie` | 已确认 | 获取 Web 选课当前生效学期上下文 |
| `POST` | `/Xsxk/queryYxkc` | `EasWebCookie` | 已确认 | 查询 Web 选课已选课程与选课车 |
| `POST` | `/Xsxk/queryKxrw` | `EasWebCookie` | 已确认 | 查询 Web 选课可选课程任务列表 |
| `POST` | `/user/mk` | `EasWebCookie` | 已确认 | 获取当前用户角色的教务顶层菜单模块 |
| `POST` | `/user/getMknodeMore` | `EasWebCookie` | 已确认 | 按父节点获取教务嵌套功能菜单树 |
| `POST` | `/component/queryTongZhiGongGao` | `EasWebCookie` | 已确认 | 获取教务首页通知公告列表 |
| `POST` | `/component/queryShouCang` | `EasWebCookie` | 已确认 | 获取教务首页「我的收藏」快捷入口 |
| `POST` | `/component/shouCang` | `EasWebCookie` | 已确认 | 添加菜单项至教务首页「我的收藏」（已实测可逆写接口） |
| `POST` | `/component/qxshouCang` | `EasWebCookie` | 已确认 | 从教务首页「我的收藏」移除快捷项（拖入回收站，已实测） |
| `POST` | `/component/rcxxAdd` | `EasWebCookie` | 已确认 | 在教务左侧浮动日程面板新增个人自定义日程（已实测可逆写接口） |
| `POST` | `/component/rcxxdel` | `EasWebCookie` | 已确认 | 在教务左侧浮动日程面板删除个人自定义日程（已实测） |
| `POST` | `/UserManager/queryxszcxx` | `EasWebCookie` | 已确认 | 查询学期注册状态（非注册期返回暂未开放） |
| `POST` | `/UserManager/querypdpj` | `EasWebCookie` | 已确认 | 检查首页待评教任务列表 |
| `POST` | `/xjgl/xjxxxg/queryBkxgxsxx` | `EasWebCookie` | 已确认 | 获取详细学籍档案视图（高度敏感，仅只读） |
| `GET` | `/authentication/main` | `EasWebCookie` | 已确认 | 预热 Web 教务 Cookie 会话并加载门户主落地页 HTML |
| `POST` | `/user/me` | `EasWebCookie` | 已确认 | 获取当前 Web 教务登录用户基础身份（yhdm/xm/bmmc/pylx） |
| `POST` | `/component/queryXnxq` | `EasWebCookie` | 已确认 | 查询选课模块完整学年学期下拉列表（含新开选课学期，Web 备选） |
| `POST` | `/component/queryxnxqdata` | `EasWebCookie` | 已确认 | 查询 Web 教务学年学期列表（主推荐，替代已 404 的 queryxnxqlist） |
| `POST` | `/component/queryRlZcSj` | `EasWebCookie` | 已确认 | 获取指定学年学期第 1 教学周起始日期 |
| `POST` | `/Xsxk/addGouwuche` | `EasWebCookie` | 已确认 | 提交用户主动发起的 Web 端选课请求（42 字段表单） |
| `GET` | `/kck/kcxxwh/downkcjjFj` | `EasWebCookie` | 已确认 | 下载课程简介附件文档（sname/fname） |
| `GET` | `/kck/kcxxwh/downFj` | `EasWebCookie` | 已确认 | 下载课程中文（zwfj）或英文（ywfj）教学大纲附件 |
| `POST` | `/cdkb/querycdzyrightzhou` | `EasWebCookie` | 已确认 | Web 按周空闲教室与场地占用矩阵右栏查询（34 位周次掩码） |
| `POST` | `/cjgl/grcjcx/seeFx` | `EasWebCookie` | 已确认 | 查询个人单门课程成绩分项构成明细（需本人 cjid 与 rwid） |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryZxcjPage` | `EasWebCookie` | 已确认 | 分页查询综合成绩页个人早期/未公布课程成绩 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryqxnxq` | `EasWebCookie` | 已确认 | 获取当前成绩学年学期与个人总成绩条数 |
| `POST` | `/cjgl/cjzhtjcx/cjcx/queryfahHljdx` | `EasWebCookie` | 已确认 | 主查当前学生培养方案号 FAH（失败后回退 queryfah） |
| `POST` | `/user/mknode/{nodeId}` | `EasWebCookie` | 已确认 | 按模块编号查询 Web 教务二级子菜单与帆软报表入口（如 nodeId=54 毕业设计 25 项菜单） |
| `POST` | `/xszykb/querykbsffb` | `EasWebCookie` | 已确认 | 校验 Web 教务个人课表是否已发布（返回 '1' 已发布 / '0' 未发布） |
| `POST` | `/xszykb/queryxskbbz` | `EasWebCookie` | 已确认 | 查询首页课表浮窗的学生课表显示标志位（返回 '1'） |
| `POST` | `/component/querysfxsbjkb` | `EasWebCookie` | 已确认 | 查询首页课表浮窗是否展示班级课表开关 |

### 毕业设计选题、导师题目库与开放窗口 (`jw.hitsz.edu.cn/bysj`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/bysjcomponent/queryBynfxs` | `EasWebCookie` | 已确认 | 查询毕业设计学年批次与各环节开放开关/时间窗（选题、三轮志愿审核、开题/中期/结题/答辩） |
| `POST` | `/bysj/xsxdstm/queryXssq` | `EasWebCookie` | 已确认 | 查询学生本人已填报的毕业设计导师题目志愿与审核状态 |
| `POST` | `/bysj/xsxdstm/queryZyssfym` | `EasWebCookie` | 已确认 | 校验学生毕业设计志愿数是否已满（multipart/form-data，content=0 未满） |
| `POST` | `/bysj/xsxdstm/queryXsdsSftg` | `EasWebCookie` | 已确认 | 提交前校验学生是否已有导师审核通过的毕业设计选题（防重复提交） |
| `POST` | `/bysj/xsxdstm/querydsListByyhyx` | `EasWebCookie` | 已确认 | 分页检索毕业设计可选导师与论文题目列表（支持按导师姓名 jsxm、院系 yxdm 筛选） |
| `POST` | `/bysj/sygc/queryDssq` | `EasWebCookie` | 已确认 | 按题目申报 ID (dstmsqb_id) 查询毕业设计题目详情、研究方向、关键词与课题要求 |
| `POST` | `/bysj/xsxdstm/queryDsOne` | `EasWebCookie` | 已确认 | 按导师工号 (zgh) 查询毕业设计指导教师简介与科研方向 |
| `POST` | `/bysj/xsxdstm/querykgzt` | `EasWebCookie` | 静态分析（待验证） | 查询指定毕业年份与批次的选题开关状态（'1' 开放 / '0' 关闭，页面 JS 提取） |
| `POST` | `/bysj/sygc/downloadWj` | `EasWebCookie` | 静态分析（待验证） | 下载毕业设计课题或过程管理附件文件（页面 JS 静态提取） |

---

<a id="eas-workflows"></a>
## 教务系统业务办理与写接口（静态 JS 目录）

- **OpenAPI 规范**：[`openapi/eas-workflows.openapi.json`](../openapi/eas-workflows.openapi.json)（v1.1.0）
- **协议与避坑文档**：[`docs/02-eas-academic.md`](02-eas-academic.md)
- **典型基址**：`https://jw.hitsz.edu.cn` / `https://jw-hitsz-edu-cn.hitsz.edu.cn`

### 选退课与冲突选课申请 (`Xsxksq`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/Xsxksq/queryXksqList` | `EasWebCookie` | 已确认 | 查询已提交的退课/冲突选课申请列表 |
| `POST` | `/Xsxksq/queryXksqlyList` | `EasWebCookie` | 已确认 | 获取选退课申请原因字典与提示文案 |
| `POST` | `/Xsxksq/queryYxkcList` | `EasWebCookie` | 已确认 | 查询可发起退课申请的已选课程 |
| `POST` | `/Xsxksq/queryXsxksjsfct` | `EasWebCookie` | 静态分析（待验证） | 冲突选课申请前的时间冲突预检 |
| `POST` | `/Xsxksq/addXksq_tuixuanpanduanxuefen` | `EasWebCookie` | 静态分析（待验证） | 退课申请前的最低学分下限校验 |
| `POST` | `/Xsxksq/addXksq` | `EasWebCookie` | 静态分析（待验证） | 提交冲突/补修选课申请（multipart/form-data） |
| `POST` | `/Xsxksq/addXksq_tuixuan` | `EasWebCookie` | 静态分析（待验证） | 提交退课申请（multipart/form-data） |
| `POST` | `/Xsxksq/delXksq` | `EasWebCookie` | 静态分析（待验证） | 撤销/删除待审选退课申请 |

### 成绩类申请：缓考/免修/成绩复核 (`xscjswsq`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/cjgl/xscjswsq/queryAllSqkgList` | `EasWebCookie` | 已确认 | 查询缓考/免修/成绩复核等业务开放开关 |
| `POST` | `/cjgl/xscjswsq/queryYsqList` | `EasWebCookie` | 已确认 | 查询已提交的成绩类申请列表 |
| `POST` | `/cjgl/xscjswsq/addSq` | `EasWebCookie` | 静态分析（待验证） | 提交缓考/缓修/自修/免修/成绩复核申请 |
| `POST` | `/cjgl/xscjswsq/chehuiSq` | `EasWebCookie` | 静态分析（待验证） | 撤回已提交的成绩类申请 |
| `POST` | `/cjgl/xscjswsq/delSq` | `EasWebCookie` | 静态分析（待验证） | 删除草稿或已撤回的成绩类申请 |

### 教务场地借用与审批流 (`cdjy`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/cdjy/queryChangDiJieYong/1` | `EasWebCookie` | 已确认 | 分页查询个人教务场地借用记录 |
| `POST` | `/cdjy/queryKgzt` | `EasWebCookie` | 已确认 | 检查教务场地借用当前是否开放 |
| `POST` | `/cdjy/queryChangDiZhanYongShiJian` | `EasWebCookie` | 已确认 | 查询场地借用时段占用情况 |
| `POST` | `/gzlshywlc/queryShywlcShck` | `EasWebCookie` | 已确认 | 查询教务通用审批流进度与历史办理节点（场地借用/学籍异动/成绩复核/毕设选题共用） |

### 学籍异动申请 (`xjgl/xsydsq`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/xjgl/xsydsq/queryXsYdsqList` | `EasWebCookie` | 已确认 | 查询已提交的学籍异动申请列表 |
| `POST` | `/xjgl/xsydsq/addupdXsYdsq` | `EasWebCookie` | 静态分析（待验证） | 新建或修改学籍异动申请（multipart/form-data） |
| `POST` | `/xjgl/ydsq/deleteYdsqById` | `EasWebCookie` | 静态分析（待验证） | 按 ID 删除学籍异动申请 |

### 社会实践、创新大赛与竞赛学籍 (`Cxxf_wh` / `xjcxds` / `jsxj`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/Cxxf_wh/queryShsjSqList/sq/1` | `EasWebCookie` | 已确认 | 分页查询社会实践学分申请记录 |
| `POST` | `/Cxxf_wh/queryShsjZxf` | `EasWebCookie` | 已确认 | 查询社会实践累计已获学分汇总 |
| `POST` | `/cxcy/xjcxds/query/{czlx}/{lcbz}` | `EasWebCookie` | 已确认 | 分页查询中国国际大学生创新大赛报名记录 |
| `POST` | `/cxcy/xjcxds/add/{czlx}/{lcbz}` | `EasWebCookie` | 静态分析（待验证） | 提交大学生创新大赛报名（multipart/form-data） |
| `POST` | `/jsgl/jsxj/query` | `EasWebCookie` | 已确认 | 分页查询竞赛学籍审核申请记录 |
| `POST` | `/jsgl/jsxj/add` | `EasWebCookie` | 静态分析（待验证） | 提交竞赛学籍审核申请（FormData） |

### 实习行程日志、交流交换与学分认定 (`sxgl` / `jljh` / `Wxcjrzgl`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/sxgl/xclr/queryRwList` | `EasWebCookie` | 已确认 | 查询实习任务列表及行程申报开放时间窗 |
| `POST` | `/sxgl/xclr/addSxxc` | `EasWebCookie` | 静态分析（待验证） | 新增学生实习行程录入记录 |
| `POST` | `/sxgl/sxxsrz/queryRwList` | `EasWebCookie` | 已确认 | 查询需填报日志的实习任务列表 |
| `POST` | `/sxgl/sxxsrz/addUpdRz` | `EasWebCookie` | 静态分析（待验证） | 新增或修改学生实习日志（FormData） |
| `POST` | `/jljh/jljhsqgl/queryJljhxmList` | `EasWebCookie` | 已确认 | 查询开放中与已申报的交流交换项目列表 |
| `POST` | `/jljh/jljhsqgl/queryJljhfxrdsq` | `EasWebCookie` | 已确认 | 分页查询交流交换返校学分认定申请记录 |
| `POST` | `/jljh/jljhsqgl/addupdFxrdsq` | `EasWebCookie` | 静态分析（待验证） | 新建或修改交流返校学分认定申请 |
| `POST` | `/Jljh/Wxcjrzgl/queryxfrdsq_xin` | `EasWebCookie` | 已确认 | 分页查询本科生学分认定申请记录（新版流程） |
| `POST` | `/Jljh/Wxcjrzgl/xfrdsq_xin` | `EasWebCookie` | 静态分析（待验证） | 提交本科生学分认定申请（FormData） |

### 毕业设计选导师题目提交与撤回工作流 (`/bysj/xsxdstm`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/bysj/xsxdstm/addXsds` | `EasWebCookie` | 已确认 | 保存/填报毕业设计导师题目志愿（bcortj=0 保存草稿；严禁用于自动化抢题脚本） |
| `POST` | `/bysj/xsxdstm/tjxssqds` | `EasWebCookie` | 已确认 | 正式提交已保存的毕业设计导师题目志愿申请（精确入参 id, ywlcdm, zgh） |
| `POST` | `/bysj/xsxdstm/tjxssqdsnew` | `EasWebCookie` | 静态分析（待验证） | 新版毕业设计导师题目志愿批量/确认提交接口（页面 JS 静态提取） |
| `POST` | `/bysj/xsxdstm/Chxssqds` | `EasWebCookie` | 静态分析（待验证） | 撤回已提交的毕业设计导师题目志愿申请（页面 JS 静态提取） |
| `POST` | `/bysj/xsxdstm/deletesq` | `EasWebCookie` | 静态分析（待验证） | 批量删除未提交的毕业设计选题草稿记录（ids[]，页面 JS 静态提取） |
| `POST` | `/bysj/xsxdstm/updateLoad` | `EasWebCookie` | 静态分析（待验证） | 上传毕业设计选导师题目申请附件（multipart/form-data，bm=T_BYSJ_XSDSXTB） |

---

<a id="campus-portal"></a>
## 综合信息门户（校园卡/资讯/图书）、图书馆与实验中心 LIMS

- **OpenAPI 规范**：[`openapi/campus-portal.openapi.json`](../openapi/campus-portal.openapi.json)（v1.1.0）
- **协议与避坑文档**：[`docs/03-campus-portal.md`](03-campus-portal.md)
- **典型基址**：`https://dxcdp.hitsz.edu.cn` / `https://www.utszlib.edu.cn` / `https://www-utszlib-edu-cn-s.hitsz.edu.cn` / `https://lab.hitsz.edu.cn`

### 校园卡余额与消费流水 (`dxcdp.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/portal-api/ssologin` | 公开 / 见文档 | 已确认 | 用 CAS 落地票据 t 换取综合门户 token 请求头 |
| `GET` | `/portal-api/index/getBillSummaryBySno` | `PortalHeaderAuth` | 已确认 | 查询校园卡余额（单位：分）与卡状态 |
| `GET` | `/portal-api/index/getCountYkt` | `PortalHeaderAuth` | 已确认 | 查询昨日/本周/本月校园卡消费汇总 |
| `GET` | `/portal-api/index/getBillDetailList` | `PortalHeaderAuth` | 已确认 | 分页查询校园卡消费流水明细 |

### 综合门户资讯、图书借阅、应用目录与待办 (`dxcdp.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/portal-api/system/getUserInfo` | `PortalHeaderAuth` | 已确认 | 获取综合门户登录用户资料与部门层级 |
| `GET` | `/portal-api/system/getUserPic` | `PortalHeaderAuth` | 已确认 | 获取综合门户用户头像 |
| `GET` | `/portal-api/index/getAppEntrances` | `PortalHeaderAuth` | 已确认 | 获取全校 22+ 官方校园应用入口目录 |
| `GET` | `/portal-api/index/getHotAppEntrances` | `PortalHeaderAuth` | 已确认 | 获取按访问量排序的热门校园应用入口 |
| `GET` | `/portal-api/index/getBookDetailList` | `PortalHeaderAuth` | 已确认 | 分页查询个人图书借阅记录（经综合门户） |
| `GET` | `/portal-api/service/new/s` | `PortalHeaderAuth` | 已确认 | 分页获取最新上线校园办事服务与指南 |
| `GET` | `/portal-api/service/ranking/day` | `PortalHeaderAuth` | 已确认 | 获取每日热门校园办事服务排行 |
| `GET` | `/portal-api/personal/myApply` | `PortalHeaderAuth` | 已确认 | 分页查询门户进行中/已完成的办事申请 |
| `GET` | `/portal-api/info/workNotice` | `PortalHeaderAuth` | 已确认 | 获取校内「工作通知」JSON 列表 |
| `GET` | `/portal-api/info/news` | `PortalHeaderAuth` | 已确认 | 获取「校区要闻」JSON 列表 |
| `GET` | `/portal-api/info/synthesizeNews` | `PortalHeaderAuth` | 已确认 | 获取「综合新闻」JSON 列表 |
| `GET` | `/portal-api/info/meetingActivities` | `PortalHeaderAuth` | 已确认 | 获取「会议活动/讲座」JSON 列表 |
| `GET` | `/portal-api/info/announcementPublicity` | `PortalHeaderAuth` | 已确认 | 获取「公告公示」JSON 列表 |
| `GET` | `/portal-api/info/information` | `PortalHeaderAuth` | 已确认 | 获取「综合信息」JSON 列表 |
| `GET` | `/portal-api/personal/myTask` | `PortalHeaderAuth` | 已确认 | 查询综合门户「我的待办 / 已办」任务分页列表（status=0 待处理 / 1 已处理） |
| `GET` | `/portal-api/collect/mycollect` | `PortalHeaderAuth` | 已确认 | 查询综合门户「我的收藏」服务分页列表 |
| `GET` | `/portal-api/personal/category` | `PortalHeaderAuth` | 已确认 | 查询综合门户个人基础数据分类标签（#/basicTabs） |
| `GET` | `/portal-api/personal/MyMessage` | `PortalHeaderAuth` | 静态分析（待验证） | 查询综合门户「我的消息」分页列表（注意大小写 MyMessage；学生端隐藏，前端 JS 静态提取） |
| `GET` | `/portal-api/index/getCountBook` | `PortalHeaderAuth` | 静态分析（待验证） | 查询综合门户个人图书借阅/归还汇总计数（前端 JS 静态提取；学生借阅详情页实测走 getBookDetailList） |
| `GET` | `/portal-api/service/getServiceById` | `PortalHeaderAuth` | 静态分析（待验证） | 按 serviceId 查询办事指南与材料清单详情（HandleGuide 前端 JS 静态提取） |
| `GET` | `/portal-api/collect/save` | `PortalHeaderAuth` | 静态分析（待验证） | 收藏综合门户服务项（注意使用 GET + serviceId，前端 JS 静态提取） |
| `GET` | `/portal-api/collect/del` | `PortalHeaderAuth` | 静态分析（待验证） | 取消收藏综合门户服务项（注意使用 GET + serviceId，前端 JS 静态提取） |

### 图书馆智慧墙在馆人数 (`utszlib.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/smart-wall_api/smart-walls/peoples` | 公开 / 见文档 | 已确认 | 查询大学城图书馆当前在馆人数与今日累计入馆 |
| `GET` | `/smart-wall_api/smart-walls/room-nums` | 公开 / 见文档 | 已确认 | 查询图书馆静音仓已占用与可用数量 |

### 图书馆静音仓查询与预约 (`utszlib.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/space-reservation-fg/x-space-reservation-api/web/spaces` | `SilentPodCookie` | 已确认 | 查询指定日期全部静音仓及可用时间轴 |
| `GET` | `/space-reservation-fg/x-space-reservation-api/web/reservations` | `SilentPodCookie` | 已确认 | 查询个人静音仓预约列表 |
| `POST` | `/space-reservation-fg/x-space-reservation-api/web/reservations` | `SilentPodCookie` | 已确认 | 创建静音仓预约（顶层 JSON 字段参与 MD5 签名） |
| `POST` | `/space-reservation-fg/x-space-reservation-api/web/reservations/{reservationId}/cancel` | `SilentPodCookie` | 已确认 | 取消已发起的静音仓预约 |
| `GET` | `/space-reservation-fg/x-space-reservation-api/web/reservation-contacts` | `SilentPodCookie` | 已确认 | 查询已保存的多人仓同行联系人列表 |
| `POST` | `/space-reservation-fg/x-space-reservation-api/web/reservation-contacts` | `SilentPodCookie` | 已确认 | 新增多人仓同行联系人 |
| `POST` | `/space-reservation-fg/x-space-reservation-api/web/reservation-contacts/{contactId}/remove` | `SilentPodCookie` | 已确认 | 删除已保存的同行联系人 |
| `GET` | `/space-reservation-fg/x-bdc-service-api/commons/readers/{cardNo}` | `SilentPodCookie` | 已确认 | 新增同行人前核验图书馆读者证号与姓名 |

### 实验中心 LIMS 课表 (`lab.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/hitszlims/schedule/myScheduleInfo` | `LabLimsCookie` | 已确认 | 拉取实验中心 LIMS 课表 HTML 以提取 termId 与当前周 |
| `GET` | `/hitszlims/schedule/myScheduleInfoAjax` | `LabLimsCookie` | 已确认 | 拉取实验中心整学期裸二维 JSON 课表（禁用第 14 列） |

### 校内羽毛球场地查询与预约 (`dxcdp.hitsz.edu.cn/api`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/api/dspBdmResource/list` | `PortalHeaderAuth` | 已确认 | 查询哈工大（深圳）校内羽毛球场地列表（dxcdp /api） |
| `GET` | `/api/system/getUserInfo` | `PortalHeaderAuth` | 已确认 | 查询 dxcdp /api 业务侧当前登录用户基础信息（姓名 xm、学工号 zgh、院系 bmmc） |
| `GET` | `/api/dspApproveApplyBdm/getOptionalTime` | `PortalHeaderAuth` | 已确认 | 查询指定羽毛球场未来多日可预约时段、已占用时段与屏蔽区间（08:00–21:00） |
| `GET` | `/api/dspApproveApplyBdm/captcha` | `PortalHeaderAuth` | 已确认 | 获取羽毛球预约提交前的交互式滑块验证码挑战（仅协议记录，禁止自动识别或绕过） |
| `POST` | `/api/dspApproveApplyBdm/captchaVerify` | `PortalHeaderAuth` | 已确认 | 校验人工完成的滑块验证码偏移量（token 与 x 必须来自同一挑战） |
| `POST` | `/api/dspApproveApplyBdm/saveBdmInfo` | `PortalHeaderAuth` | 已确认 | 暂存羽毛球场地预约草稿（写接口，请遵守校方预约规则） |
| `POST` | `/api/dspApproveApplyBdm/confirmBdmInfo` | `PortalHeaderAuth` | 已确认 | 提交羽毛球场地最终预约申请（需附带已通过人工校验的 captchaToken 与 captchaX） |

---

<a id="campus-services"></a>
## 学工系统、一站式服务大厅、信息网、教学云、公寓与学费

- **OpenAPI 规范**：[`openapi/campus-services.openapi.json`](../openapi/campus-services.openapi.json)（v1.3.0）
- **协议与避坑文档**：[`docs/06-student-affairs-and-services.md`](06-student-affairs-and-services.md)
- **典型基址**：`https://xuegong.hitsz.edu.cn` / `https://i.hitsz.edu.cn` / `http://info.hitsz.edu.cn` / `https://jxypt.hitsz.edu.cn` / `https://gongyu.hitsz.edu.cn` / `https://xuefei.hitsz.edu.cn:8333` / `http://www.hitsz.edu.cn` / `https://fuwu.hit.edu.cn` / `https://labsafe.hitsz.edu.cn` / `https://zb.hit.edu.cn` / `https://ids.hit.edu.cn` / `https://zsb.hitsz.edu.cn` / `https://yzb.hitsz.edu.cn` / `https://yx.hitsz.edu.cn` / `http://youdu.hitsz.edu.cn:7081` / `https://job.hitsz.edu.cn` / `https://net.hitsz.edu.cn` / `https://net.hitsz.edu.cn:8800` / `http://10.248.98.2` / `https://agent.hit.edu.cn` / `https://course.hitsz.edu.cn`

### 统一身份认证个人中心 (`ids.hit.edu.cn/personalInfo`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/personalInfo/common/getUserConf` | `CasServiceCookie` | 已确认 | 获取 CAS 个人中心用户配置与功能展示开关 |
| `POST` | `/personalInfo/UserData/identity/basicInfo` | `CasServiceCookie` | 已确认 | 获取 CAS 数字身份概览（类别、学院与绑定渠道） |
| `GET` | `/personalInfo/UserData/identity/latestAccessApps` | `CasServiceCookie` | 已确认 | 查询最近访问过的 CAS 单点登录应用列表 |
| `POST` | `/personalInfo/UserData/identity/changeRecord` | `CasServiceCookie` | 已确认 | 查询数字身份生命周期变更记录（账号/机构/岗位） |
| `POST` | `/personalInfo/accountSecurity/accountSetting` | `CasServiceCookie` | 已确认 | 获取 CAS 账号安全配置与密码策略状态 |
| `POST` | `/personalInfo/accountRelation/combinedLoginSettingList` | `CasServiceCookie` | 已确认 | 查询微信/钉钉等第三方联合登录绑定状态 |
| `POST` | `/personalInfo/otpToken/isBind` | `CasServiceCookie` | 已确认 | 检查当前 CAS 账号是否已绑定 OTP 安全令牌 |
| `GET` | `/personalInfo/UserOnline/user/queryUserOnline` | `CasServiceCookie` | 已确认 | 查询当前在线的 CAS 登录会话列表 |
| `POST` | `/personalInfo/UserLogs/user/queryUserLogs` | `CasServiceCookie` | 已确认 | 分页查询 CAS 认证与应用访问审计日志 |
| `POST` | `/personalInfo/UserLogs/user/querySelectAppName` | `CasServiceCookie` | 已确认 | 获取认证日志筛选用应用 ID 与名称映射字典 |

### 本研招生与迎新公开接口 (`zsb` / `yzb` / `yx.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/zs_common/bkzn/ndDmx` | 公开 / 见文档 | 已确认 | 获取本科招生网可选招生年度列表（公开免登录） |
| `POST` | `/zs_common/bkzn/szsDmxByZsjh` | 公开 / 见文档 | 已确认 | 获取本科招生计划查询用省份字典（公开免登录） |
| `POST` | `/zs_common/bkzn/szsDmxBylnfs` | 公开 / 见文档 | 已确认 | 获取本科历年分数查询用省份字典（公开免登录） |
| `POST` | `/zs_common/bkzn/zylbDmx` | 公开 / 见文档 | 已确认 | 获取本科招生专业科类字典（公开免登录） |
| `POST` | `/zs_common/bkzn/creatZsjhArea` | 公开 / 见文档 | 已确认 | 按年度/省份/科类查询本科招生计划 JSON（公开免登录） |
| `POST` | `/zs_common/bkzn/creatLnfsArea` | 公开 / 见文档 | 已确认 | 查询本科历年分省分专业录取分数线（最低/平均/最高分，公开免登录） |
| `POST` | `/zs_common/bkzn/listLnfsTc` | 公开 / 见文档 | 已确认 | 按 info JSON 表单查询本科历年分数线汇总（nddm/sm，公开免登录） |
| `POST` | `/zs/listLbtxx` | 公开 / 见文档 | 已确认 | 获取研究生招生网首页轮播与公告 JSON（公开免登录） |
| `POST` | `/common/mxxzgl/getMxxzList` | 公开 / 见文档 | 已确认 | 获取迎新系统新生入学指南列表 HTML 片段（公开免登录） |

### 学工系统 (`xuegong.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/center/getjbxx` | `CasServiceCookie` | 已确认 | 获取学工系统学生资料与辅导员信息 |
| `POST` | `/center/getXsdb` | `CasServiceCookie` | 已确认 | 查询学工系统个人待办事项 |
| `POST` | `/center/gettsxx` | `CasServiceCookie` | 已确认 | 查询学工系统未读消息数量（XXSL） |
| `POST` | `/center/getwdsq` | `CasServiceCookie` | 已确认 | 查询学工系统「我的申请」实时审批流时间线 |
| `POST` | `/xs/jxjsqls/getjxjls` | `CasServiceCookie` | 已确认 | 查询历史奖学金申请记录 |
| `POST` | `/xs/rychsqls/getrychls` | `CasServiceCookie` | 已确认 | 查询历史荣誉称号申请记录 |
| `POST` | `/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl` | `CasServiceCookie` | 已确认 | 查询学生请假与销假审批记录 |
| `POST` | `/xtgl/nddmbgl/getndlist` | `CasServiceCookie` | 已确认 | 获取学工系统学年度筛选字典 |

### 一站式服务大厅 (`i.hitsz.edu.cn/service`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/service/a/service/center/list` | `CasServiceCookie` | 已确认 | 检索一站式服务大厅 12 部门 150 项服务目录 |
| `GET` | `/service/a/person/task/need` | `CasServiceCookie` | 已确认 | 分页查询一站式服务大厅「我的待办」 |
| `GET` | `/service/a/person/task/done` | `CasServiceCookie` | 已确认 | 分页查询一站式服务大厅「我的已办」 |
| `GET` | `/service/a/person/mytask` | `CasServiceCookie` | 已确认 | 分页查询一站式服务大厅「我发起的事项」 |
| `POST` | `/service/a/person/recommend` | `CasServiceCookie` | 已确认 | 获取一站式服务大厅推荐办事事项 |

### 校本部/联动网上办事大厅 (`fuwu.hit.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/site/user/baseinfo` | `CasServiceCookie` | 已确认 | 获取校本部网上办事大厅用户基本资料与部门信息 |
| `GET` | `/site/user/departs` | `CasServiceCookie` | 已确认 | 查询用户在网上办事大厅的所属部门列表 |
| `GET` | `/site/app/all` | `CasServiceCookie` | 已确认 | 分页获取网上办事大厅全部可办事项目录 |
| `GET` | `/site/session/list` | `CasServiceCookie` | 已确认 | 分页查询网上办事大厅「我的申请」办理进度 |
| `GET` | `/site/task/list` | `CasServiceCookie` | 已确认 | 分页查询网上办事大厅「我的任务」待办/已办事项 |
| `GET` | `/site/message/list` | `CasServiceCookie` | 已确认 | 分页查询网上办事大厅站内流程通知消息 |
| `GET` | `/site/department/tree` | `CasServiceCookie` | 已确认 | 获取网上办事大厅全校组织机构部门树 |
| `GET` | `/site/statistics-base/list` | `CasServiceCookie` | 已确认 | 查询网上办事大厅流程监控与统计列表 |

### 实验室安全与设备预约系统 (`labsafe.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/WebService/wxPublicInterface.asmx/IoControl` | `CasServiceCookie` | 已确认 | 实验室安全与设备平台统一 CryptoJS 加密 RPC 入口（安全准入/信誉分/设备预约） |

### 正版软件平台 (`zb.hit.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/soft` | 公开 / 见文档 | 已确认 | 浏览正版软件平台公开软件目录与分类页 HTML |
| `GET` | `/soft/detail/{softwareId}` | 公开 / 见文档 | 已确认 | 查看正版软件版本、MD5 校验值与激活指南 HTML |
| `GET` | `/profile` | `CasServiceCookie` | 已确认 | 查看正版软件平台 CAS 登录后个人资料页 HTML |

### 校内办公/综合信息网 (`info.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/list.jsp` | `CasServiceCookie` | 已确认 | 获取办公信息网指定栏目（wbtreeid）HTML 通知列表 |
| `GET` | `/content.jsp` | `CasServiceCookie` | 已确认 | 获取办公信息网指定文章（wbnewsid）HTML 正文 |
| `POST` | `/gjjslby.jsp` | `CasServiceCookie` | 已确认 | 执行办公信息网关键字与时间范围高级检索 |

### 校区官网公开学术讲座与新闻 (`www.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/article/id-78.html` | 公开 / 见文档 | 已确认 | 抓取校区官网旧版学术讲座列表 HTML（现已迁移至 /news/jzlt/list.htm） |
| `GET` | `/article/{articlePath}` | 公开 / 见文档 | 已确认 | 抓取校区官网公开讲座或新闻正文 HTML（免登录） |
| `GET` | `/userportal/check_agent_online` | 公开 / 见文档 | 已确认 | 检查有度校内 IM 代理在线状态（公开免登录） |
| `GET` | `/userportal/downloadshare_info` | 公开 / 见文档 | 已确认 | 获取有度校内 IM 服务器地址与客户端下载元数据（公开免登录） |
| `GET` | `/news/jzlt/list.htm` | 公开 / 见文档 | 已确认 | 抓取校区官网最新公开学术讲座与会议列表 HTML（免登录） |
| `GET` | `/` | 公开 / 见文档 | 已确认 | 抓取校区官网首页 HTML 以解析公开校历周历链接（免登录） |

### 一体化教学云平台 (`jxypt.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/ve/back/rp/common/rpIndex.shtml` | `CasServiceCookie` | 已确认 | 访问一体化教学云课程中心与视频/课件/作业/考勤子页 |
| `POST` | `/ve/back/evalManage.shtml` | `CasServiceCookie` | 已确认 | 查询教学云进行中与已完成的课程评价列表 |

### 宿管/公寓系统 (`gongyu.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/prod-api/cas/auth/callback` | 公开 / 见文档 | 已确认 | 宿管/公寓系统用 CAS 票据换取 Bearer 会话 |
| `GET` | `/prod-api/system/notice/getNewestOne` | `GongyuBearer` | 已确认 | 获取公寓系统最新公告横幅 |
| `GET` | `/prod-api/system/userMessage/listCurrent` | `GongyuBearer` | 已确认 | 分页查询公寓系统个人消息 |
| `GET` | `/prod-api/workflow/task/pageByTaskWait` | `GongyuBearer` | 已确认 | 分页查询公寓系统个人待办流程 |
| `GET` | `/prod-api/safetycheck/issue/myIssueCount` | `GongyuBearer` | 已确认 | 查询公寓安全检查问题计数 |

### 学费查询 (`xuefei.hitsz.edu.cn:8333`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/hgdrcm/a/casStu/payList` | `CasServiceCookie` | 已确认 | 查询学费系统历史缴费记录 HTML（严格只读） |

### 就业信息网公开接口 (`job.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/zhxy-szxszyfzpt/listTzgg` | 公开 / 见文档 | 已确认 | 获取哈工大（深圳）就业网公开通知公告 JSON（公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/listZpxx` | 公开 / 见文档 | 已确认 | 按 info 表单获取就业网校园招聘/实习招聘列表（zplx=0/1，公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/listZczphxx` | 公开 / 见文档 | 已确认 | 按月查询就业网专场宣讲会日历与全月清单（zphrq=YYYY-MM，公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/listZczph` | 公开 / 见文档 | 已确认 | 按具体日期查询就业网当日专场宣讲会（zphrq=YYYY-MM-DD，公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/listYwjj` | 公开 / 见文档 | 已确认 | 获取就业网首页「要闻聚焦」头条对象（公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/listTwxx` | 公开 / 见文档 | 已确认 | 获取就业网首页图文资讯列表（公开免登录） |
| `POST` | `/zhxy-szxszyfzpt/getLbtxx` | 公开 / 见文档 | 已确认 | 获取就业网首页轮播图配置列表（lmlxdm=0，公开免登录） |

### 深澜校园网认证与 8800 自助服务台 (`net.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/cgi-bin/rad_user_info` | 公开 / 见文档 | 已确认 | 查询深澜校园网当前在线状态、已用流量、在线时长与余额（JSONP） |
| `GET` | `/cgi-bin/get_challenge` | 公开 / 见文档 | 已确认 | 获取深澜校园网本地登录挑战令牌 challenge 与本机 IP（JSONP） |
| `GET` | `/cgi-bin/srun_portal` | 公开 / 见文档 | 已确认 | 提交深澜校园网本地登录或注销请求（action=login/logout，JSONP） |
| `GET` | `/cgi-bin/rad_user_dm` | 公开 / 见文档 | 已确认 | 按 IP 与签名下线当前校园网设备（Srun DM 协议，JSONP） |
| `GET` | `/srun_portal_sso` | 公开 / 见文档 | 已确认 | 触发校园网 HIT CAS 统一身份认证单点登录跳转（10.248.98.2） |
| `GET` | `/site/sso` | 公开 / 见文档 | 已确认 | 通过 CAS/Srun 票据登录 8800 校园网自助服务台 |
| `GET` | `/site/captcha` | 公开 / 见文档 | 已确认 | 获取 8800 校园网自助服务台本地登录图形验证码 |
| `POST` | `/site/validate-user` | 公开 / 见文档 | 已确认 | 校验 8800 校园网自助服务台本地账号与验证码 |
| `POST` | `/site/logout` | 公开 / 见文档 | 已确认 | 注销 8800 校园网自助服务台会话（需 _csrf-8800） |
| `GET` | `/home` | 公开 / 见文档 | 已确认 | 触发 Grader 校外 aTrust 网关（grader-hitsz-edu-cn-s）登录入口 |
| `POST` | `/home/delete` | 公开 / 见文档 | 已确认 | 在 8800 自助服务台按 id 与 user_mac 踢指定设备下线（需 _csrf-8800） |
| `POST` | `/home/manual-open` | 公开 / 见文档 | 已确认 | 在 8800 自助服务台触发手动开通/恢复网络状态（返回 JSON） |
| `GET` | `/users` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台用户档案 HTML（含证件号/手机号等高敏信息，严禁落盘） |
| `GET` | `/log/detail` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台 19 列上网明细与计费记录 HTML |
| `POST` | `/log/detail` | 公开 / 见文档 | 已确认 | 按起止时间筛选 8800 自助服务台上网明细 HTML（DetailLogSearch） |
| `GET` | `/log/auth` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台认证日志与失败原因 HTML |
| `POST` | `/log/auth` | 公开 / 见文档 | 已确认 | 按起止时间筛选 8800 自助服务台认证日志 HTML（AuthLogSearch） |
| `GET` | `/statistic/index` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台按天流量统计 HTML |
| `POST` | `/statistic/index` | 公开 / 见文档 | 已确认 | 按起止时间筛选 8800 自助服务台按天流量统计 HTML（Statistics） |
| `GET` | `/statistic/seconds` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台按天在线时长统计 HTML |
| `POST` | `/statistic/seconds` | 公开 / 见文档 | 已确认 | 按起止时间筛选 8800 自助服务台按天在线时长统计 HTML（Statistics） |
| `GET` | `/statistic/flow` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台月流量统计 HTML |
| `GET` | `/faults` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台校园网故障报修记录列表 HTML |
| `GET` | `/user/mac-auth` | 公开 / 见文档 | 已确认 | 获取 8800 自助服务台无感知/MAC 认证设备管理页 HTML |

### 哈工大智能体开发平台 (`agent.hit.edu.cn` / HiAgent)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/api/env.js` | 公开 / 见文档 | 已确认 | 获取哈工大智能体平台 (HiAgent) 运行时基础路径脚本（公开免登录） |
| `GET` | `/api/platform/config` | 公开 / 见文档 | 已确认 | 获取哈工大智能体平台环境开关、SSO 强制标志与站点配置（需 CSRF 头） |
| `GET` | `/api/auth/checkLogin` | 公开 / 见文档 | 已确认 | 检查哈工大智能体平台当前登录态（未登录返回空 Result，需 CSRF 头） |
| `POST` | `/api/iam/GetSystemLoginScheme` | 公开 / 见文档 | 已确认 | 获取哈工大智能体平台密码策略与 24h 会话过期配置（Action=GetScheme，需 CSRF 头） |
| `POST` | `/api/iam` | 公开 / 见文档 | 已确认 | 调用 HiAgent IAM TOP-RPC（CheckForceSSO / ListTenantIDP / GetSelfInfo / CreatePersonalWorkspace / GetIamConfig 等） |
| `POST` | `/api/auth/logout` | 公开 / 见文档 | 静态分析（待验证） | 注销哈工大智能体平台当前会话（需 CSRF 头） |
| `POST` | `/api/auth/login` | 公开 / 见文档 | 已确认 | 发起哈工大智能体平台 CAS 单点登录（返回 ids.hit.edu.cn redirect_uri） |
| `GET` | `/api/auth/callback` | 公开 / 见文档 | 已确认 | 用 CAS ticket 换取哈工大智能体平台已认证会话 Cookie 并 302 跳转 |
| `POST` | `/api/bypass/app/aigw/v1/token` | 公开 / 见文档 | 已确认 | 签发火山引擎 AI Gateway 短期 HS256 JWT 令牌（provider=volc） |
| `POST` | `/api/app` | 公开 / 见文档 | 已确认 | 调用 HiAgent 智能体广场 TOP-RPC（ListAppCenterCategory / ListAppCenter / GetAppCenterDetail / GetAppCenterLastConversation / GetAppHTTPURL 等） |

### 机构定制版雨课堂 Pro / 学堂云 (`course.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/edu_admin/get_custom_university_info/` | 公开 / 见文档 | 已确认 | 获取哈工大（深圳）机构版雨课堂 Pro 租户配置与登录方式（uv_id=2734） |
| `GET` | `/edu_admin/get_user_basic_info/` | `RainClassroomSessionCookie` | 已确认 | 检查雨课堂 Pro 当前登录态与用户基础信息（未登录返回 login_status=false） |
| `GET` | `/edu_admin/platform/ai_config/deepseek_banner/is_deepseek_integrated/` | 公开 / 见文档 | 已确认 | 查询机构版雨课堂是否已接入 DeepSeek AI 能力 |
| `GET` | `/edu_admin/platform/ai_config/deepseek_banner/is_deepseek_banner_show/` | 公开 / 见文档 | 已确认 | 查询雨课堂门户是否展示 DeepSeek 推广横幅 |
| `GET` | `/train_platform/v1/classroom/train_classes/` | 公开 / 见文档 | 已确认 | 查询指定雨课堂班次关联的培训班列表 |
| `GET` | `/api/open/audiovideo/playurl` | 公开 / 见文档 | 已确认 | 解析公开课程导学片/预告视频的签名 CDN 播放地址（quality20 / quality10） |
| `GET` | `/c27/api/v1/home_page_management/portal_style/` | 公开 / 见文档 | 已确认 | 获取雨课堂 Pro 机构门户主题样式配置 |
| `GET` | `/c27/api/v1/home_page_management/micro_page/lists/` | 公开 / 见文档 | 已确认 | 获取门户微页面列表（首页、全部课程、教师发展、一流课程申报） |
| `GET` | `/c27/api/v1/home_page_management/micro_page/{micro_page_id}/details/` | 公开 / 见文档 | 已确认 | 获取指定微页面详情与课程列表筛选开关配置 |
| `GET` | `/c27/api/v1/home_page_management/navigation/configuration/` | 公开 / 见文档 | 已确认 | 获取门户顶部（position=1）或底部（position=2）导航与校方联系配置 |
| `GET` | `/c27/api/v1/home_page_management/module_management/modules/` | 公开 / 见文档 | 已确认 | 获取指定微页面的模块编排列表（轮播图、推荐课程、教师发展栏目等） |
| `GET` | `/c27/api/v1/home_page_management/banner/info/` | 公开 / 见文档 | 已确认 | 获取门户首页轮播图配置列表 |
| `GET` | `/c27/api/v1/home_page_management/pro_recommend_course_classification/info/` | 公开 / 见文档 | 已确认 | 获取指定推荐模块下的课程子分类列表（如教师教学能力提升分类） |
| `GET` | `/c27/api/v1/home_page_management/pro_recommended_classification_product/info/` | 公开 / 见文档 | 已确认 | 获取首页推荐课程卡片或指定分类下的推荐课程列表 |
| `GET` | `/mooc-api/v1/lms/get_classify_list/` | 公开 / 见文档 | 已确认 | 获取全部课程页分类字典、开课状态枚举与历史学期列表（201901–202601） |
| `POST` | `/mooc-api/v1/lms/get_product_list/` | 公开 / 见文档 | 已确认 | 分页检索哈工大（深圳）机构版雨课堂公开课程目录（共 87 门课） |
| `GET` | `/mooc-api/v1/lms/product/get_product_basic_info/` | 公开 / 见文档 | 已确认 | 按课程标识 sign 获取公开课程基础元数据、主讲教师与浏览量 |
| `GET` | `/mooc-api/v1/lms/product/classroom_list/` | 公开 / 见文档 | 已确认 | 按课程标识 sign 获取该课程下的开课班次（classroom_id / sku_id / 学分学时） |
| `GET` | `/mooc-api/v1/lms/product/get_course_detail/` | 公开 / 见文档 | 已确认 | 按班次 ID (cid) 获取课程详细介绍 HTML、学分学时与导学片视频 ID |
| `GET` | `/mooc-api/v1/lms/product/sku_pay_detail/` | 公开 / 见文档 | 已确认 | 查询指定班次与课程的 SKU 报名状态、价格（免费/付费）与开放时间 |
| `POST` | `/video-log/log/track/` | 公开 / 见文档 | 已确认 | 上报雨课堂门户前端页面访问埋点事件（仅记录协议，非业务查询必需） |

---

<a id="utsz-miniapp"></a>
## 深圳大学城一卡通与生活服务微信小程序生态（校园卡/水电/体育馆/热水/门锁）

- **OpenAPI 规范**：[`openapi/utsz-miniapp.openapi.json`](../openapi/utsz-miniapp.openapi.json)（v1.0.0）
- **协议与避坑文档**：[`docs/07-utsz-wechat-miniapp.md`](07-utsz-wechat-miniapp.md)
- **典型基址**：`https://yktdt.utsz.edu.cn` / `https://ecampus.xzxpay.com.cn` / `https://yktline.utsz.edu.cn` / `https://yktwtt.utsz.edu.cn` / `https://yktsport.utsz.edu.cn` / `https://ykthot.utsz.edu.cn` / `https://yktrs.utsz.edu.cn` / `https://yktms-cs.utsz.edu.cn`

### 大学城小程序多校路由与认证 (`ecampus.xzxpay.com.cn` / `yktdt.utsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/cloud-api/uni/info/id` | 公开 / 见文档 | 已确认 | 按微信小程序 appId 解析深圳大学城一卡通服务地址 |
| `POST` | `/berserker-auth/wechat/token/mina/verify` | 公开 / 见文档 | 已确认 | 用微信 wx.login code 换取新中新 synjones-auth 令牌 |
| `GET` | `/berserker-auth/oauth/authorize` | `SynjonesAuth` | 已确认 | 大学城一卡通子应用 OAuth2 授权跳转 |
| `GET` | `/berserker-base/user` | `SynjonesAuth` | 已确认 | 获取当前一卡通用户档案（学号、卡号、院系） |
| `GET` | `/berserker-base/h5Auth` | `SynjonesAuth` | 已确认 | 校验打开小程序内置 H5 子应用前的登录会话 |
| `GET` | `/berserker-base/redirect` | `SynjonesAuth` | 已确认 | 小程序跳转第三方/内置 H5 子应用的单点重定向网关 |

### 大学城校园卡余额、付款码、消费账单与通知 (`yktdt.utsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/berserker-app/frontInfo` | `SynjonesAuth` | 已确认 | 获取一卡通小程序主题配色与前端模块开关配置 |
| `GET` | `/berserker-app/frontInit` | `SynjonesAuth` | 已确认 | 获取一卡通多语言 UI 文案字典（简/繁/英） |
| `GET` | `/berserker-app/app/listAppByType` | `SynjonesAuth` | 已确认 | 获取按分类分组的全部 17 项一卡通小程序服务入口 |
| `GET` | `/berserker-app/appScheme/info` | `SynjonesAuth` | 已确认 | 获取一卡通小程序首页布局方案配置 |
| `GET` | `/berserker-app/appScheme/singleNodeInfo` | `SynjonesAuth` | 已确认 | 获取首页单个布局节点元数据 |
| `GET` | `/berserker-app/cardStyle` | `SynjonesAuth` | 已确认 | 获取虚拟校园卡卡面视觉样式模板 |
| `GET` | `/berserker-app/ykt/tsm/queryCard` | `SynjonesAuth` | 已确认 | 查询校园卡主余额、过渡余额、电子账户与挂失/冻结状态 |
| `GET` | `/berserker-app/ykt/tsm/getCampusCards` | `SynjonesAuth` | 已确认 | 查询当前账号名下绑定的全部校园卡列表 |
| `GET` | `/berserker-app/ykt/tsm/codebarPayinfo` | `SynjonesAuth` | 已确认 | 查询付款码可用支付账户与凭证元数据 |
| `GET` | `/berserker-app/ykt/tsm/batchGetBarCodeGet` | `SynjonesAuth` | 已确认 | 批量获取短时有效在线校园卡付款条形码 |
| `GET` | `/berserker-app/ykt/tsm/offlienPar` | `SynjonesAuth` | 已确认 | 获取离线脱机付款码生成参数（注意上游拼写 offlienPar） |
| `GET` | `/berserker-app/ykt/tsm/getUserOfflienSwitch` | `SynjonesAuth` | 已确认 | 查询当前用户的脱机付款码开关状态 |
| `GET` | `/berserker-app/orderPay/getOrderPayinfoStatus` | `SynjonesAuth` | 已确认 | 查询支付订单当前状态 |
| `GET` | `/websocket/mobile_service_platform/qrcode_ykt/payCode` | `SynjonesAuth` | 已确认 | 付款码扫码状态回推端点（当前线上返回 404） |
| `GET` | `/berserker-search/search/personal/turnover` | `SynjonesAuth` | 已确认 | 分页查询校园卡消费账单流水（支持时间/分类/排序筛选） |
| `GET` | `/berserker-search/search/turnoverType` | `SynjonesAuth` | 已确认 | 获取校园卡账单交易分类字典 |
| `GET` | `/berserker-search/statistics/turnover/count` | `SynjonesAuth` | 已确认 | 按日期区间汇总校园卡总收入与总支出 |
| `GET` | `/berserker-search/statistics/turnover` | `SynjonesAuth` | 已确认 | 按消费分类统计账单支出金额占比 |
| `GET` | `/berserker-search/statistics/turnover/sum/user` | `SynjonesAuth` | 已确认 | 按天汇总消费趋势金额映射（折线图数据源） |
| `GET` | `/berserker-app/notice/page` | `SynjonesAuth` | 已确认 | 分页查询大学城一卡通公告与校园新闻列表 |
| `GET` | `/berserker-app/notice` | `SynjonesAuth` | 已确认 | 获取单篇大学城一卡通公告/新闻完整正文 |
| `GET` | `/berserker-app/notice/getBindNotice` | `SynjonesAuth` | 已确认 | 获取绑定至小程序指定组件的横幅通知 |
| `GET` | `/berserker-app/notice/protocol` | `SynjonesAuth` | 已确认 | 按协议编码查询 H5 子模块服务须知/用户协议 |
| `GET` | `/berserker-app/message/getMessageUnReadAmount` | `SynjonesAuth` | 已确认 | 查询一卡通未读消息角标数量 |
| `GET` | `/berserker-message/subscribe/user` | `SynjonesAuth` | 已确认 | 查询动账/消费推送消息订阅偏好配置 |
| `POST` | `/berserker-log/exception/save` | `SynjonesAuth` | 已确认 | 提交小程序内嵌 H5 客户端异常日志 |

### 宿舍水电费查询（5 种水电缴费项，`yktdt.utsz.edu.cn/charge`）

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/charge/feeitem/toAppitem` | `SynjonesAuth` | 已确认 | 校验会话并 302 跳转至宿舍水电费/充值 H5 页面 |
| `GET` | `/charge/user/caslogin_userxx` | `SynjonesAuth` | 已确认 | 获取水电缴费模块当前登录学生信息 |
| `GET` | `/charge/feeitem/singleFeeitem` | `SynjonesAuth` | 已确认 | 查询单个水电/充值缴费项元数据（feeitemid 201-221） |
| `POST` | `/charge/feeitem/getThirdData` | `SynjonesAuth` | 已确认 | 级联选择宿舍楼栋/楼层/房间或查询实时水电余额与分摊用量 |

### 校园卡延期服务 (`yktline.utsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/delay/index` | 公开 / 见文档 | 已确认 | 校园卡延期服务 OAuth2 回调落地页（yktline） |
| `POST` | `/apc/dictData` | 公开 / 见文档 | 已确认 | 获取校园卡延期院系、校区、身份与延期规则字典 |
| `POST` | `/apc/selectDelayReq` | 公开 / 见文档 | 已确认 | 查询当前学生的校园卡延期申请记录 |

### 大学城体育中心订场购票与历史账单 (`yktwtt.utsz.edu.cn` / `yktsport.utsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/oauth/authorize` | 公开 / 见文档 | 已确认 | 大学城体育中心 OAuth2 单点登录入口（yktwtt） |
| `GET` | `/m/api/app/banner/list` | `YktwttCookie` | 已确认 | 获取体育中心首页轮播图列表 |
| `GET` | `/m/api/news/article/list` | `YktwttCookie` | 已确认 | 获取体育中心场馆公告与资讯列表 |
| `GET` | `/m/api/user/entity/info` | `YktwttCookie` | 已确认 | 获取体育中心当前登录用户资料 |
| `POST` | `/m/api/user/playerstore/list` | `YktwttCookie` | 已确认 | 查询体育场馆常用入场人员/同行人列表 |
| `GET` | `/m/api/mch/venue/info` | `YktwttCookie` | 已确认 | 获取体育场馆地址、经纬度坐标与开放状态 |
| `GET` | `/m/api/sport/project/list` | `YktwttCookie` | 已确认 | 查询可预约运动项目列表（羽毛球/游泳/网球等） |
| `GET` | `/m/api/sport/project/info` | `YktwttCookie` | 已确认 | 获取运动项目详情、场地清单与订场须知 |
| `GET` | `/m/api/sport/calendar/list` | `YktwttCookie` | 已确认 | 查询项目可预约日期、开售时间与每日剩余开放片数 |
| `GET` | `/m/api/sport/slice/list` | `YktwttCookie` | 已确认 | 查询指定日期全部场地的实时空余时段、库存与单价矩阵 |
| `GET` | `/m/api/admission/ticket/list` | `YktwttCookie` | 已确认 | 查询散客入场门票列表（游泳/健身等） |
| `POST` | `/m/api/sport/order/list` | `YktwttCookie` | 已确认 | 分页查询个人体育订场订单列表 |
| `POST` | `/m/api/admission/order/list` | `YktwttCookie` | 已确认 | 分页查询个人体育馆门票订单列表 |
| `POST` | `/m/api/trade/order/list` | `YktwttCookie` | 已确认 | 分页查询体育中心综合交易订单列表 |
| `POST` | `/m/api/trade/receipt/list` | `YktwttCookie` | 已确认 | 分页查询体育中心电子收据/开票记录 |
| `POST` | `/m/api/card/owner/list` | `YktwttCookie` | 已确认 | 分页查询个人体育馆次卡/年卡列表 |
| `POST` | `/m/api/vip/member/list` | `YktwttCookie` | 已确认 | 查询体育中心会员卡与余额列表 |
| `POST` | `/m/api/vip/team/list` | `YktwttCookie` | 已确认 | 分页查询团体会员账户列表 |
| `POST` | `/m/api/vip/team/consumelist` | `YktwttCookie` | 已确认 | 分页查询团体会员消费明细 |
| `GET` | `/m/api/coupon/record/list` | `YktwttCookie` | 已确认 | 查询个人体育中心优惠券记录 |
| `GET` | `/DXC/AppDZ/SynjonesOAuth/OpenLoading` | 公开 / 见文档 | 已确认 | 旧版体育系统新中新 OAuth 引导跳转（yktsport） |
| `GET` | `/DXC/AppDZ/SynjonesOAuth/OAuth` | 公开 / 见文档 | 已确认 | 旧版体育系统 OAuth 授权码交换 |
| `GET` | `/DXC/AppDZ/SynjonesOAuth/OpenUser` | 公开 / 见文档 | 已确认 | 旧版体育系统建立 ABP 登录会话 |
| `GET` | `/DXC/AppBill/Bill/MyBill` | 公开 / 见文档 | 已确认 | 旧版体育中心我的账单 HTML 页面 |
| `POST` | `/DXC/api/services/app/Bill/GetMyBillListAsync` | 公开 / 见文档 | 已确认 | 分页查询旧版体育中心历史账单（ABP JSON） |

### 宿舍热水淋浴与蓝牙门锁 (`ykthot` / `yktrs` / `yktms-cs.utsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/applet/basisblock-service/api/v1/user/queryextend` | 公开 / 见文档 | 已确认 | 热水淋浴小程序会话鉴权并换取 accesstoken（ykthot） |
| `GET` | `/applet/basisblock-service/api/v1/merchant/query` | `YkthotAccessToken` | 已确认 | 查询学校热水淋浴设备运营商配置 |
| `POST` | `/applet/basisblock-service/api/v1/user/addinvestor` | `YkthotAccessToken` | 已确认 | 将热水用户会话关联至指定运营商（InvestorId） |
| `GET` | `/applet/equipment-service/api/v1/machineUseRecordCache/get` | `YkthotAccessToken` | 已确认 | 查询热水洗浴设备当前使用缓存状态 |
| `POST` | `/yktrsutsz/publicApi/loginByYKTProgram` | 公开 / 见文档 | 已确认 | 获取荔园 6-10 栋热水服务会话 token（yktrs） |
| `POST` | `/yktrsutsz/shareapp/business/recently` | 公开 / 见文档 | 已确认 | 查询荔园 6-10 栋热水预付余额与最近用水状态 |
| `POST` | `/v1/account/byNum/cardUser` | 公开 / 见文档 | 已确认 | 按学号/卡号查询宿舍蓝牙门锁绑定状态（yktms-cs） |

---

<a id="homework"></a>
## 作业与实验提交平台（Grader & GeniusTA）

- **OpenAPI 规范**：[`openapi/homework.openapi.json`](../openapi/homework.openapi.json)（v1.0.0）
- **协议与避坑文档**：[`docs/04-homework-grader-geniusta.md`](04-homework-grader-geniusta.md)
- **典型基址**：`https://grader.hitsz.edu.cn` / `https://grader-hitsz-edu-cn-s.hitsz.edu.cn` / `https://geniusta.hitsz.edu.cn:10086`

### Grader 作业与实验平台 (`grader.hitsz.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/api/auth/current_user/` | `GraderSessionCookie` | 已确认 | 校验 Grader 会话 Cookie 并返回当前用户信息 |
| `GET` | `/api/courses/` | `GraderSessionCookie` | 已确认 | 查询 Grader 课程列表 |
| `GET` | `/api/assignments/` | `GraderSessionCookie` | 已确认 | 按课程查询 Grader 作业列表 |
| `GET` | `/api/submissions/` | `GraderSessionCookie` | 已确认 | 查询个人全部提交记录（Grader 完成态唯一真相源） |
| `POST` | `/api/submissions/` | `GraderSessionCookie` | 已确认 | Grader 4 步上传 Step 4：用已完成的 file_ident 创建正式作业提交记录 |
| `POST` | `/api/assignments/{assignmentId}/submissions/` | `GraderSessionCookie` | 已废弃（见替代） | 旧版单步上传参考定义（已废弃，实际请使用 4 步 S3 预签名流） |
| `GET` | `/api/login/sso` | 公开 / 见文档 | 已确认 | 触发 Grader 校内直连 CAS OAuth2 登录（返回 303 + sso_state Cookie 跳转 ids.hit.edu.cn） |
| `GET` | `/api/auth/callback` | 公开 / 见文档 | 已确认 | 完成 Grader CAS OAuth2 回调（必须带回 sso_state Cookie 换取 sessionid） |
| `POST` | `/api/auth/login/` | 公开 / 见文档 | 已确认 | Grader 本地账号密码登录（缺参实测返回 HTTP 422） |
| `POST` | `/api/auth/logout/` | `GraderSessionCookie` | 静态分析（待验证） | 注销 Grader 当前登录会话（前端 user-*.js 静态提取） |
| `POST` | `/api/auth/change_password/` | `GraderSessionCookie` | 静态分析（待验证） | 修改 Grader 本地账号密码（前端 user-*.js 静态提取） |
| `GET` | `/home` | 公开 / 见文档 | 已确认 | 触发 Grader 校外 aTrust 网关（grader-hitsz-edu-cn-s）登录入口 |
| `GET` | `/api/assignments/{assignmentId}/` | `GraderSessionCookie` | 已确认 | 查询单条 Grader 作业详情（允许后缀、文件大小上限与提交开关） |
| `POST` | `/api/files/touch/` | `GraderSessionCookie` | 已确认 | Grader 4 步上传 Step 1：申请 S3 预签名上传地址与 file_ident |
| `POST` | `/api/files/finish/` | `GraderSessionCookie` | 已确认 | Grader 4 步上传 Step 3：确认内网 S3 直传文件完成 |

### GeniusTA 实验平台 (`geniusta.hitsz.edu.cn:10086`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/login` | 公开 / 见文档 | 已确认 | 使用账号密码登录 GeniusTA 获取 HttpOnly 会话 Cookie |
| `GET` | `/api/v1/auth/me` | `GeniusTaSessionHeader` | 已确认 | 校验 GeniusTA 会话并返回当前学生信息 |
| `GET` | `/api/v1/courses` | `GeniusTaSessionHeader` | 已确认 | 查询 GeniusTA 课程列表及所在实验分组 |
| `GET` | `/api/v1/courses/{courseId}/assignments` | `GeniusTaSessionHeader` | 已确认 | 查询 GeniusTA 课程作业（含分组截止时间覆盖规则） |
| `POST` | `/api/v1/courses/{courseId}/assignments/{assignmentId}/submissions` | `GeniusTaSessionHeader` | 已确认 | 向 GeniusTA 作业上传报告提交 |

---

<a id="teacher-resources"></a>
## 教师主页目录 & HOA/HITCS 课程攻略

- **OpenAPI 规范**：[`openapi/teacher-resources.openapi.json`](../openapi/teacher-resources.openapi.json)（v1.1.0）
- **协议与避坑文档**：[`docs/05-teacher-and-resources.md`](05-teacher-and-resources.md)
- **典型基址**：`https://homepage.hit.edu.cn` / `http://faculty.hitsz.edu.cn` / `https://hoa-api.example.edu.cn`

### 哈工大教师主页检索 (`homepage.hit.edu.cn`)

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `GET` | `/hompage/findTeachersByName.do` | 公开 / 见文档 | 已确认 | 按姓名检索哈工大教师列表（GET，注意上游拼写 hompage） |
| `POST` | `/hompage/findTeachersByName.do` | 公开 / 见文档 | 已确认 | 按姓名检索深圳教师列表（POST 表单，faculty.hitsz.edu.cn 变体） |
| `GET` | `/{teacherUrl}` | 公开 / 见文档 | 已确认 | 抓取教师个人主页 HTML 提取简介与联系方式 |
| `POST` | `/TeacherHome/teacherBody.do` | 公开 / 见文档 | 已确认 | 按栏目拉取教师主页分栏 HTML 内容 |
| `GET` | `/search-teacher-by-phoneticize` | 公开 / 见文档 | 已确认 | 打开哈工大教师拼音/关键字检索公开回退页 HTML |
| `GET` | `/file/showHP.do` | 公开 / 见文档 | 已确认 | 获取深圳教师官方头像图片（faculty.hitsz.edu.cn） |

### HOA / HITCS 课程攻略与 PR 共建

| 方法 | 路径 | 认证 | 状态 | 用途说明 |
| --- | --- | --- | --- | --- |
| `POST` | `/v1/courses:search` | `HoaOptionalHeader` | 已确认 | 搜索 HOA / HITCS 开源课程攻略仓库 |
| `POST` | `/v1/course:read` | `HoaOptionalHeader` | 已确认 | 读取课程攻略 README Markdown、TOML 与章节结构 |
| `POST` | `/v1/courses/readme/validate` | `HoaOptionalHeader` | 已确认 | 校验课程攻略 Markdown 并转换为标准 TOML |
| `POST` | `/v1/course:preview` | `HoaOptionalHeader` | 已确认 | 预览结构化课程攻略修订差异（Dry-Run，不创建 PR） |
| `POST` | `/v1/course:submit` | `HoaOptionalHeader` | 已确认 | 提交结构化课程攻略修订并自动发起社区 PR |
| `GET` | `/v1/pr:lookup` | `HoaOptionalHeader` | 已确认 | 查询已提交 HOA 攻略 PR 的审核与合并状态 |
