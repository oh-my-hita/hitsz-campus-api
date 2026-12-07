"""Zero-dependency generator for docs/API-INDEX.md from openapi/*.openapi.json.

Usage:
    python -B scripts/generate_api_index.py          # write docs/API-INDEX.md
    python -B scripts/generate_api_index.py --check  # fail if docs/API-INDEX.md is out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
OPENAPI_DIR = REPO_ROOT / "openapi"
OUTPUT_PATH = REPO_ROOT / "docs" / "API-INDEX.md"
HTTP_METHODS = ("get", "post", "put", "patch", "delete", "head", "options")

SPEC_ORDER = [
    "eas.openapi.json",
    "eas-workflows.openapi.json",
    "campus-portal.openapi.json",
    "campus-services.openapi.json",
    "utsz-miniapp.openapi.json",
    "homework.openapi.json",
    "teacher-resources.openapi.json",
]

SPEC_META: Dict[str, Tuple[str, str]] = {
    "eas.openapi.json": ("教务系统 EAS（移动端 & Web 端核心）", "02-eas-academic.md"),
    "eas-workflows.openapi.json": ("教务系统业务办理与写接口（静态 JS 目录）", "02-eas-academic.md"),
    "campus-portal.openapi.json": ("综合信息门户（校园卡/资讯/图书）、图书馆与实验中心 LIMS", "03-campus-portal.md"),
    "campus-services.openapi.json": ("学工系统、一站式服务大厅、信息网、教学云、公寓与学费", "06-student-affairs-and-services.md"),
    "utsz-miniapp.openapi.json": ("深圳大学城一卡通与生活服务微信小程序生态（校园卡/水电/体育馆/热水/门锁）", "07-utsz-wechat-miniapp.md"),
    "homework.openapi.json": ("作业与实验提交平台（Grader & GeniusTA）", "04-homework-grader-geniusta.md"),
    "teacher-resources.openapi.json": ("教师主页目录 & HOA/HITCS 课程攻略", "05-teacher-and-resources.md"),
}

TAG_ZH: Dict[str, str] = {
    "MobileAuth": "移动端认证 (`mjw.hitsz.edu.cn`)",
    "MobileAcademic": "移动端教务业务 (`mjw.hitsz.edu.cn`)",
    "WebAcademic": "Web 端教务业务 (`jw.hitsz.edu.cn`)",
    "GraduationThesis": "毕业设计选题、导师题目库与开放窗口 (`jw.hitsz.edu.cn/bysj`)",
    "GraduationThesisWorkflow": "毕业设计选导师题目提交与撤回工作流 (`/bysj/xsxdstm`)",
    "CourseSelectionWorkflow": "选退课与冲突选课申请 (`Xsxksq`)",
    "ScoreWorkflow": "成绩类申请：缓考/免修/成绩复核 (`xscjswsq`)",
    "RoomBookingWorkflow": "教务场地借用与审批流 (`cdjy`)",
    "StatusChangeWorkflow": "学籍异动申请 (`xjgl/xsydsq`)",
    "PracticeAndCompetitionWorkflow": "社会实践、创新大赛与竞赛学籍 (`Cxxf_wh` / `xjcxds` / `jsxj`)",
    "InternshipAndExchangeWorkflow": "实习行程日志、交流交换与学分认定 (`sxgl` / `jljh` / `Wxcjrzgl`)",
    "CampusCard": "校园卡余额与消费流水 (`dxcdp.hitsz.edu.cn`)",
    "PortalInfo": "综合门户资讯、图书借阅、应用目录与待办 (`dxcdp.hitsz.edu.cn`)",
    "CampusBadminton": "校内羽毛球场地查询与预约 (`dxcdp.hitsz.edu.cn/api`)",
    "LibrarySmartWall": "图书馆智慧墙在馆人数 (`utszlib.edu.cn`)",
    "LibrarySilentPod": "图书馆静音仓查询与预约 (`utszlib.edu.cn`)",
    "LabLims": "实验中心 LIMS 课表 (`lab.hitsz.edu.cn`)",
    "CasPersonalCenter": "统一身份认证个人中心 (`ids.hit.edu.cn/personalInfo`)",
    "Admissions": "本研招生与迎新公开接口 (`zsb` / `yzb` / `yx.hitsz.edu.cn`)",
    "Xuegong": "学工系统 (`xuegong.hitsz.edu.cn`)",
    "ServiceHall": "一站式服务大厅 (`i.hitsz.edu.cn/service`)",
    "FuwuHit": "校本部/联动网上办事大厅 (`fuwu.hit.edu.cn`)",
    "LabSafe": "实验室安全与设备预约系统 (`labsafe.hitsz.edu.cn`)",
    "LicensedSoftware": "正版软件平台 (`zb.hit.edu.cn`)",
    "CampusInfo": "校内办公/综合信息网 (`info.hitsz.edu.cn`)",
    "PublicCampus": "校区官网公开学术讲座与新闻 (`www.hitsz.edu.cn`)",
    "TeachingCloud": "一体化教学云平台 (`jxypt.hitsz.edu.cn`)",
    "Dormitory": "宿管/公寓系统 (`gongyu.hitsz.edu.cn`)",
    "Tuition": "学费查询 (`xuefei.hitsz.edu.cn:8333`)",
    "CareerEmployment": "就业信息网公开接口 (`job.hitsz.edu.cn`)",
    "CampusNetworkSrun": "深澜校园网认证与 8800 自助服务台 (`net.hitsz.edu.cn`)",
    "HitAgent": "哈工大智能体开发平台 (`agent.hit.edu.cn` / HiAgent)",
    "RainClassroomPro": "机构定制版雨课堂 Pro / 学堂云 (`course.hitsz.edu.cn`)",
    "Grader": "Grader 作业与实验平台 (`grader.hitsz.edu.cn`)",
    "GeniusTA": "GeniusTA 实验平台 (`geniusta.hitsz.edu.cn:10086`)",
    "TeacherHomepage": "哈工大教师主页检索 (`homepage.hit.edu.cn`)",
    "HoaResources": "HOA / HITCS 课程攻略与 PR 共建",
    "UtszCardAuth": "大学城小程序多校路由与认证 (`ecampus.xzxpay.com.cn` / `yktdt.utsz.edu.cn`)",
    "UtszCampusCard": "大学城校园卡余额、付款码、消费账单与通知 (`yktdt.utsz.edu.cn`)",
    "UtszUtilityBilling": "宿舍水电费查询（5 种水电缴费项，`yktdt.utsz.edu.cn/charge`）",
    "UtszCardExtension": "校园卡延期服务 (`yktline.utsz.edu.cn`)",
    "UtszSportsCenter": "大学城体育中心订场购票与历史账单 (`yktwtt.utsz.edu.cn` / `yktsport.utsz.edu.cn`)",
    "UtszHotWaterAndLock": "宿舍热水淋浴与蓝牙门锁 (`ykthot` / `yktrs` / `yktms-cs.utsz.edu.cn`)",
}

ZH_SUMMARIES: Dict[Tuple[str, str], str] = {
    # eas.openapi.json — Mobile
    ("POST", "/component/queryApplicationSetting/rsa"): "检查移动端教务 RSA 开关并预热会话 Cookie",
    ("POST", "/c_raskey"): "获取移动端登录用 RSA 公钥（模数与指数）",
    ("POST", "/authentication/ldap"): "移动端教务账号密码 LDAP 登录，换取 Bearer 令牌",
    ("POST", "/app/commapp/queryxnxqlist"): "查询学期列表并校验移动端登录态",
    ("POST", "/app/commapp/queryzclistbyxnxq"): "查询指定学期的教学周次列表（1~18 周，按周课表前置）",
    ("POST", "/app/kbrcbyapp/querykbrcbyday"): "按指定日期查询单日课表节次（同时刷新 JSESSIONID）",
    ("POST", "/app/kbrcbyapp/querykbrczong"): "按日期查询多日课表总览列表（移动端）",
    ("POST", "/app/Kbcx/query"): "查询按周课表矩阵、开学日期与节次时间",
    ("POST", "/app/Xsxk/queryYxkc"): "查询某学期已选课程列表（移动端）",
    ("POST", "/app/cjgl/xscjList"): "查询个人期末/期中课程成绩（移动端）",
    ("POST", "/app/cjgl/xfj"): "查询累计学分绩（XFJ）与专业排名汇总（移动端）",
    ("POST", "/app/commapp/queryjxllist"): "查询教学楼列表（空教室查询前置）",
    ("POST", "/app/kbrcbyapp/querycdzyxx"): "按教学楼与日期查询大节占用情况（空教室）",
    ("POST", "/app/kscx/queryKsxxByXs"): "查询个人考试安排（移动端）",
    ("POST", "/app/Xsxk/queryKxrw"): "检索可选课程任务目录（移动端）",
    ("POST", "/app/Xsxk/addGouwuche"): "提交用户主动发起的选课动作（加入选课车）",
    # eas.openapi.json — Web
    ("POST", "/UserManager/queryxsxx"): "获取学生基本信息并校验 Web 教务会话",
    ("GET", "/authentication/main"): "预热 Web 教务 Cookie 会话并加载门户主落地页 HTML",
    ("POST", "/user/me"): "获取当前 Web 教务登录用户基础身份（yhdm/xm/bmmc/pylx）",
    ("POST", "/component/queryXnxq"): "查询选课模块完整学年学期下拉列表（含新开选课学期，Web 备选）",
    ("POST", "/component/queryxnxqdata"): "查询 Web 教务学年学期列表（主推荐，替代已 404 的 queryxnxqlist）",
    ("POST", "/component/queryRlZcSj"): "获取指定学年学期第 1 教学周起始日期",
    ("POST", "/Xsxk/addGouwuche"): "提交用户主动发起的 Web 端选课请求（42 字段表单）",
    ("GET", "/kck/kcxxwh/downkcjjFj"): "下载课程简介附件文档（sname/fname）",
    ("GET", "/kck/kcxxwh/downFj"): "下载课程中文（zwfj）或英文（ywfj）教学大纲附件",
    ("POST", "/cdkb/querycdzyrightzhou"): "Web 按周空闲教室与场地占用矩阵右栏查询（34 位周次掩码）",
    ("POST", "/cjgl/grcjcx/seeFx"): "查询个人单门课程成绩分项构成明细（需本人 cjid 与 rwid）",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryZxcjPage"): "分页查询综合成绩页个人早期/未公布课程成绩",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryqxnxq"): "获取当前成绩学年学期与个人总成绩条数",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryfahHljdx"): "主查当前学生培养方案号 FAH（失败后回退 queryfah）",
    ("POST", "/component/queryxnxqlist"): "（已废弃，现网 404）旧版 Web 学期列表；请改用 /component/queryxnxqdata 或 /component/queryXnxq，严禁回退 /app/*",
    ("POST", "/xszykb/queryxszykbzong"): "获取整学期总课表（支持周次位掩码与富文本拆解）",
    ("POST", "/faxq/query"): "查询本科/研究生培养方案目录",
    ("POST", "/Njpyfakc/queryList"): "查询本科培养方案课程列表",
    ("POST", "/Zdxpyfakz/queryKzTree"): "查询研究生培养方案课组树",
    ("POST", "/Zdxpyfakz/queryFaKzkc"): "按课组查询研究生培养方案课程",
    ("POST", "/kck/kcxxwh/xsckViewByxk"): "查询课程简介与中英文教学大纲附件",
    ("POST", "/bysh/creditProgressSummary"): "学分进度历史参考 Schema（已由真实接口群替代）",
    ("POST", "/cjgl/cjzhtjcx/cjcx/getXs"): "获取学分进度页学生培养上下文",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryfah"): "查询当前学生培养方案号（FAH / BGID）",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryBxkqk"): "查询必修课要求/已完成/未完成学分与门数汇总",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryXflbyq1"): "查询学分类别要求（xflbyq）及预加载课程完成列表",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryMkyq"): "查询培养方案模块课组树（mkyq）达标状态",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryFaKzkc"): "查询单个课组下属课程完成与成绩明细",
    ("POST", "/cjgl/grcjcx/grcjcx"): "Web 个人成绩分页查询（40+ 字段，支持多维筛选）",
    ("POST", "/cjgl/grcjcx/getgpa"): "获取 Web 累计 GPA、平均学分绩（PJXFJ）与排名总览",
    ("POST", "/cjgl/grcjcx/qzcjcx"): "Web 期中成绩分页查询",
    ("POST", "/cjgl/grcjcx/dyxwList"): "查询主修学位课程成绩列表",
    ("POST", "/cjgl/grcjcx/yxwbhgList"): "查询主修已修未合格课程列表",
    ("POST", "/cjgl/grcjcx/bxkhgcjList"): "查询必修课合格成绩列表",
    ("POST", "/cjgl/grcjcx/bkcxbjList"): "获取补考/重修标记字典选项",
    ("POST", "/cjgl/cjzhtjcx/cjcx/queryqzcjlist"): "查询学分进度页期中成绩简表",
    ("POST", "/Xiaoli/queryMonthList"): "查询学年学期校历（按月周次与节假日）",
    ("POST", "/component/dq_xnxq"): "获取当前生效学年学期",
    ("POST", "/kbfbsz/querydqxnxq"): "获取当前已发布课表的学年学期",
    ("POST", "/component/queryKbjg"): "查询课表结构与各节次起止时间表",
    ("POST", "/component/queryrclbdata"): "获取个人日程分类与色标字典",
    ("POST", "/component/querygrrclist"): "获取个人日程按月日期打点",
    ("POST", "/component/queryrcxxlist"): "获取个人日程明细条目",
    ("POST", "/kscxtj/queryXsksByxhList"): "Web 个人考试安排结构化查询（含座位号 ZWH）",
    ("POST", "/component/queryKssjdByPylx"): "获取考试时间段下拉字典",
    ("POST", "/cdkb/querycdzyleftzhou"): "Web 按周空闲教室与场地占用分页查询",
    ("POST", "/pksd/queryxiaoquList"): "获取校区字典列表",
    ("POST", "/pksd/queryjxlList"): "获取 Web 教学楼字典列表",
    ("POST", "/pksd/querycdlbList"): "获取场地类别字典列表",
    ("POST", "/kck/kcxxwh/queryKcxxwhList"): "全校课程信息库分页检索",
    ("POST", "/Xsxktz/queryRwxxcxList"): "全校课表（本/研）教学任务分页查询",
    ("POST", "/Xsxktz/queryXlcxList"): "获取全校课表周次与节次筛选元数据",
    ("POST", "/Xsxkcq/queryCqjgcxList"): "查询选课抽签结果（状态、优先级、容量与余量）",
    ("POST", "/Xsxk/queryXkdqXnxq"): "获取 Web 选课当前生效学期上下文",
    ("POST", "/Xsxk/queryYxkc"): "查询 Web 选课已选课程与选课车",
    ("POST", "/Xsxk/queryKxrw"): "查询 Web 选课可选课程任务列表",
    ("POST", "/user/mk"): "获取当前用户角色的教务顶层菜单模块",
    ("POST", "/user/getMknodeMore"): "按父节点获取教务嵌套功能菜单树",
    ("POST", "/component/queryTongZhiGongGao"): "获取教务首页通知公告列表",
    ("POST", "/component/queryShouCang"): "获取教务首页「我的收藏」快捷入口",
    ("POST", "/component/shouCang"): "添加菜单项至教务首页「我的收藏」（已实测可逆写接口）",
    ("POST", "/component/qxshouCang"): "从教务首页「我的收藏」移除快捷项（拖入回收站，已实测）",
    ("POST", "/component/rcxxAdd"): "在教务左侧浮动日程面板新增个人自定义日程（已实测可逆写接口）",
    ("POST", "/component/rcxxdel"): "在教务左侧浮动日程面板删除个人自定义日程（已实测）",
    ("POST", "/UserManager/queryxszcxx"): "查询学期注册状态（非注册期返回暂未开放）",
    ("POST", "/UserManager/querypdpj"): "检查首页待评教任务列表",
    ("POST", "/xjgl/xjxxxg/queryBkxgxsxx"): "获取详细学籍档案视图（高度敏感，仅只读）",
    ("POST", "/bysjcomponent/queryBynfxs"): "查询毕业设计各阶段开放时间窗口",
    # eas-workflows.openapi.json
    ("POST", "/Xsxksq/queryXksqList"): "查询已提交的退课/冲突选课申请列表",
    ("POST", "/Xsxksq/queryXksqlyList"): "获取选退课申请原因字典与提示文案",
    ("POST", "/Xsxksq/queryYxkcList"): "查询可发起退课申请的已选课程",
    ("POST", "/Xsxksq/queryXsxksjsfct"): "冲突选课申请前的时间冲突预检",
    ("POST", "/Xsxksq/addXksq_tuixuanpanduanxuefen"): "退课申请前的最低学分下限校验",
    ("POST", "/Xsxksq/addXksq"): "提交冲突/补修选课申请（multipart/form-data）",
    ("POST", "/Xsxksq/addXksq_tuixuan"): "提交退课申请（multipart/form-data）",
    ("POST", "/Xsxksq/delXksq"): "撤销/删除待审选退课申请",
    ("POST", "/cjgl/xscjswsq/queryAllSqkgList"): "查询缓考/免修/成绩复核等业务开放开关",
    ("POST", "/cjgl/xscjswsq/queryYsqList"): "查询已提交的成绩类申请列表",
    ("POST", "/cjgl/xscjswsq/addSq"): "提交缓考/缓修/自修/免修/成绩复核申请",
    ("POST", "/cjgl/xscjswsq/chehuiSq"): "撤回已提交的成绩类申请",
    ("POST", "/cjgl/xscjswsq/delSq"): "删除草稿或已撤回的成绩类申请",
    ("POST", "/cdjy/queryChangDiJieYong/1"): "分页查询个人教务场地借用记录",
    ("POST", "/cdjy/queryKgzt"): "检查教务场地借用当前是否开放",
    ("POST", "/cdjy/queryChangDiZhanYongShiJian"): "查询场地借用时段占用情况",
    ("POST", "/gzlshywlc/queryShywlcShck"): "查看教务业务申请的审批流节点详情",
    ("POST", "/xjgl/xsydsq/queryXsYdsqList"): "查询已提交的学籍异动申请列表",
    ("POST", "/xjgl/xsydsq/addupdXsYdsq"): "新建或修改学籍异动申请（multipart/form-data）",
    ("POST", "/xjgl/ydsq/deleteYdsqById"): "按 ID 删除学籍异动申请",
    ("POST", "/Cxxf_wh/queryShsjSqList/sq/1"): "分页查询社会实践学分申请记录",
    ("POST", "/Cxxf_wh/queryShsjZxf"): "查询社会实践累计已获学分汇总",
    ("POST", "/cxcy/xjcxds/query/{czlx}/{lcbz}"): "分页查询中国国际大学生创新大赛报名记录",
    ("POST", "/cxcy/xjcxds/add/{czlx}/{lcbz}"): "提交大学生创新大赛报名（multipart/form-data）",
    ("POST", "/jsgl/jsxj/query"): "分页查询竞赛学籍审核申请记录",
    ("POST", "/jsgl/jsxj/add"): "提交竞赛学籍审核申请（FormData）",
    ("POST", "/sxgl/xclr/queryRwList"): "查询实习任务列表及行程申报开放时间窗",
    ("POST", "/sxgl/xclr/addSxxc"): "新增学生实习行程录入记录",
    ("POST", "/sxgl/sxxsrz/queryRwList"): "查询需填报日志的实习任务列表",
    ("POST", "/sxgl/sxxsrz/addUpdRz"): "新增或修改学生实习日志（FormData）",
    ("POST", "/jljh/jljhsqgl/queryJljhxmList"): "查询开放中与已申报的交流交换项目列表",
    ("POST", "/jljh/jljhsqgl/queryJljhfxrdsq"): "分页查询交流交换返校学分认定申请记录",
    ("POST", "/jljh/jljhsqgl/addupdFxrdsq"): "新建或修改交流返校学分认定申请",
    ("POST", "/Jljh/Wxcjrzgl/queryxfrdsq_xin"): "分页查询本科生学分认定申请记录（新版流程）",
    ("POST", "/Jljh/Wxcjrzgl/xfrdsq_xin"): "提交本科生学分认定申请（FormData）",
    # campus-portal.openapi.json
    ("GET", "/portal-api/ssologin"): "用 CAS 落地票据 t 换取综合门户 token 请求头",
    ("GET", "/portal-api/index/getBillSummaryBySno"): "查询校园卡余额（单位：分）与卡状态",
    ("GET", "/portal-api/index/getCountYkt"): "查询昨日/本周/本月校园卡消费汇总",
    ("GET", "/portal-api/index/getBillDetailList"): "分页查询校园卡消费流水明细",
    ("GET", "/portal-api/system/getUserInfo"): "获取综合门户登录用户资料与部门层级",
    ("GET", "/portal-api/system/getUserPic"): "获取综合门户用户头像",
    ("GET", "/portal-api/index/getAppEntrances"): "获取全校 22+ 官方校园应用入口目录",
    ("GET", "/portal-api/index/getHotAppEntrances"): "获取按访问量排序的热门校园应用入口",
    ("GET", "/portal-api/index/getBookDetailList"): "分页查询个人图书借阅记录（经综合门户）",
    ("GET", "/portal-api/service/new/s"): "分页获取最新上线校园办事服务与指南",
    ("GET", "/portal-api/service/ranking/day"): "获取每日热门校园办事服务排行",
    ("GET", "/portal-api/personal/myApply"): "分页查询门户进行中/已完成的办事申请",
    ("GET", "/portal-api/info/workNotice"): "获取校内「工作通知」JSON 列表",
    ("GET", "/portal-api/info/news"): "获取「校区要闻」JSON 列表",
    ("GET", "/portal-api/info/synthesizeNews"): "获取「综合新闻」JSON 列表",
    ("GET", "/portal-api/info/meetingActivities"): "获取「会议活动/讲座」JSON 列表",
    ("GET", "/portal-api/info/announcementPublicity"): "获取「公告公示」JSON 列表",
    ("GET", "/portal-api/info/information"): "获取「综合信息」JSON 列表",
    ("GET", "/smart-wall_api/smart-walls/peoples"): "查询大学城图书馆当前在馆人数与今日累计入馆",
    ("GET", "/smart-wall_api/smart-walls/room-nums"): "查询图书馆静音仓已占用与可用数量",
    ("GET", "/space-reservation-fg/x-space-reservation-api/web/spaces"): "查询指定日期全部静音仓及可用时间轴",
    ("GET", "/space-reservation-fg/x-space-reservation-api/web/reservations"): "查询个人静音仓预约列表",
    ("POST", "/space-reservation-fg/x-space-reservation-api/web/reservations"): "创建静音仓预约（顶层 JSON 字段参与 MD5 签名）",
    ("POST", "/space-reservation-fg/x-space-reservation-api/web/reservations/{reservationId}/cancel"): "取消已发起的静音仓预约",
    ("GET", "/space-reservation-fg/x-space-reservation-api/web/reservation-contacts"): "查询已保存的多人仓同行联系人列表",
    ("POST", "/space-reservation-fg/x-space-reservation-api/web/reservation-contacts"): "新增多人仓同行联系人",
    ("POST", "/space-reservation-fg/x-space-reservation-api/web/reservation-contacts/{contactId}/remove"): "删除已保存的同行联系人",
    ("GET", "/space-reservation-fg/x-bdc-service-api/commons/readers/{cardNo}"): "新增同行人前核验图书馆读者证号与姓名",
    ("GET", "/hitszlims/schedule/myScheduleInfo"): "拉取实验中心 LIMS 课表 HTML 以提取 termId 与当前周",
    ("GET", "/hitszlims/schedule/myScheduleInfoAjax"): "拉取实验中心整学期裸二维 JSON 课表（禁用第 14 列）",
    # campus-services.openapi.json
    ("POST", "/center/getjbxx"): "获取学工系统学生资料与辅导员信息",
    ("POST", "/center/getXsdb"): "查询学工系统个人待办事项",
    ("POST", "/center/gettsxx"): "查询学工系统未读消息数量（XXSL）",
    ("POST", "/center/getwdsq"): "查询学工系统「我的申请」实时审批流时间线",
    ("POST", "/xs/jxjsqls/getjxjls"): "查询历史奖学金申请记录",
    ("POST", "/xs/rychsqls/getrychls"): "查询历史荣誉称号申请记录",
    ("POST", "/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl"): "查询学生请假与销假审批记录",
    ("POST", "/xtgl/nddmbgl/getndlist"): "获取学工系统学年度筛选字典",
    ("POST", "/service/a/service/center/list"): "检索一站式服务大厅 12 部门 150 项服务目录",
    ("GET", "/service/a/person/task/need"): "分页查询一站式服务大厅「我的待办」",
    ("GET", "/service/a/person/task/done"): "分页查询一站式服务大厅「我的已办」",
    ("GET", "/service/a/person/mytask"): "分页查询一站式服务大厅「我发起的事项」",
    ("POST", "/service/a/person/recommend"): "获取一站式服务大厅推荐办事事项",
    ("GET", "/list.jsp"): "获取办公信息网指定栏目（wbtreeid）HTML 通知列表",
    ("GET", "/content.jsp"): "获取办公信息网指定文章（wbnewsid）HTML 正文",
    ("POST", "/gjjslby.jsp"): "执行办公信息网关键字与时间范围高级检索",
    ("GET", "/article/id-78.html"): "抓取校区官网旧版学术讲座列表 HTML（现已迁移至 /news/jzlt/list.htm）",
    ("GET", "/news/jzlt/list.htm"): "抓取校区官网最新公开学术讲座与会议列表 HTML（免登录）",
    ("GET", "/"): "抓取校区官网首页 HTML 以解析公开校历周历链接（免登录）",
    ("GET", "/article/{articlePath}"): "抓取校区官网公开讲座或新闻正文 HTML（免登录）",
    ("GET", "/ve/back/rp/common/rpIndex.shtml"): "访问一体化教学云课程中心与视频/课件/作业/考勤子页",
    ("POST", "/ve/back/evalManage.shtml"): "查询教学云进行中与已完成的课程评价列表",
    ("POST", "/prod-api/cas/auth/callback"): "宿管/公寓系统用 CAS 票据换取 Bearer 会话",
    ("GET", "/prod-api/system/notice/getNewestOne"): "获取公寓系统最新公告横幅",
    ("GET", "/prod-api/system/userMessage/listCurrent"): "分页查询公寓系统个人消息",
    ("GET", "/prod-api/workflow/task/pageByTaskWait"): "分页查询公寓系统个人待办流程",
    ("GET", "/prod-api/safetycheck/issue/myIssueCount"): "查询公寓安全检查问题计数",
    ("POST", "/hgdrcm/a/casStu/payList"): "查询学费系统历史缴费记录 HTML（严格只读）",
    ("GET", "/site/user/baseinfo"): "获取校本部网上办事大厅用户基本资料与部门信息",
    ("GET", "/site/user/departs"): "查询用户在网上办事大厅的所属部门列表",
    ("GET", "/site/app/all"): "分页获取网上办事大厅全部可办事项目录",
    ("GET", "/site/session/list"): "分页查询网上办事大厅「我的申请」办理进度",
    ("GET", "/site/task/list"): "分页查询网上办事大厅「我的任务」待办/已办事项",
    ("GET", "/site/message/list"): "分页查询网上办事大厅站内流程通知消息",
    ("GET", "/site/department/tree"): "获取网上办事大厅全校组织机构部门树",
    ("GET", "/site/statistics-base/list"): "查询网上办事大厅流程监控与统计列表",
    ("POST", "/WebService/wxPublicInterface.asmx/IoControl"): "实验室安全与设备平台统一 CryptoJS 加密 RPC 入口（安全准入/信誉分/设备预约）",
    ("GET", "/soft"): "浏览正版软件平台公开软件目录与分类页 HTML",
    ("GET", "/soft/detail/{softwareId}"): "查看正版软件版本、MD5 校验值与激活指南 HTML",
    ("GET", "/profile"): "查看正版软件平台 CAS 登录后个人资料页 HTML",
    ("POST", "/personalInfo/common/getUserConf"): "获取 CAS 个人中心用户配置与功能展示开关",
    ("POST", "/personalInfo/UserData/identity/basicInfo"): "获取 CAS 数字身份概览（类别、学院与绑定渠道）",
    ("GET", "/personalInfo/UserData/identity/latestAccessApps"): "查询最近访问过的 CAS 单点登录应用列表",
    ("POST", "/personalInfo/UserData/identity/changeRecord"): "查询数字身份生命周期变更记录（账号/机构/岗位）",
    ("POST", "/personalInfo/accountSecurity/accountSetting"): "获取 CAS 账号安全配置与密码策略状态",
    ("POST", "/personalInfo/accountRelation/combinedLoginSettingList"): "查询微信/钉钉等第三方联合登录绑定状态",
    ("POST", "/personalInfo/otpToken/isBind"): "检查当前 CAS 账号是否已绑定 OTP 安全令牌",
    ("GET", "/personalInfo/UserOnline/user/queryUserOnline"): "查询当前在线的 CAS 登录会话列表",
    ("POST", "/personalInfo/UserLogs/user/queryUserLogs"): "分页查询 CAS 认证与应用访问审计日志",
    ("POST", "/personalInfo/UserLogs/user/querySelectAppName"): "获取认证日志筛选用应用 ID 与名称映射字典",
    ("POST", "/zs_common/bkzn/ndDmx"): "获取本科招生网可选招生年度列表（公开免登录）",
    ("POST", "/zs_common/bkzn/szsDmxByZsjh"): "获取本科招生计划查询用省份字典（公开免登录）",
    ("POST", "/zs_common/bkzn/szsDmxBylnfs"): "获取本科历年分数查询用省份字典（公开免登录）",
    ("POST", "/zs_common/bkzn/zylbDmx"): "获取本科招生专业科类字典（公开免登录）",
    ("POST", "/zs_common/bkzn/creatZsjhArea"): "按年度/省份/科类查询本科招生计划 JSON（公开免登录）",
    ("POST", "/zs_common/bkzn/creatLnfsArea"): "查询本科历年分省分专业录取分数线（最低/平均/最高分，公开免登录）",
    ("POST", "/zs_common/bkzn/listLnfsTc"): "按 info JSON 表单查询本科历年分数线汇总（nddm/sm，公开免登录）",
    ("POST", "/zs/listLbtxx"): "获取研究生招生网首页轮播与公告 JSON（公开免登录）",
    ("POST", "/common/mxxzgl/getMxxzList"): "获取迎新系统新生入学指南列表 HTML 片段（公开免登录）",
    ("GET", "/userportal/check_agent_online"): "检查有度校内 IM 代理在线状态（公开免登录）",
    ("GET", "/userportal/downloadshare_info"): "获取有度校内 IM 服务器地址与客户端下载元数据（公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listTzgg"): "获取哈工大（深圳）就业网公开通知公告 JSON（公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listZpxx"): "按 info 表单获取就业网校园招聘/实习招聘列表（zplx=0/1，公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listZczphxx"): "按月查询就业网专场宣讲会日历与全月清单（zphrq=YYYY-MM，公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listZczph"): "按具体日期查询就业网当日专场宣讲会（zphrq=YYYY-MM-DD，公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listYwjj"): "获取就业网首页「要闻聚焦」头条对象（公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/listTwxx"): "获取就业网首页图文资讯列表（公开免登录）",
    ("POST", "/zhxy-szxszyfzpt/getLbtxx"): "获取就业网首页轮播图配置列表（lmlxdm=0，公开免登录）",
    ("GET", "/cgi-bin/rad_user_info"): "查询深澜校园网当前在线状态、已用流量、在线时长与余额（JSONP）",
    ("GET", "/cgi-bin/get_challenge"): "获取深澜校园网本地登录挑战令牌 challenge 与本机 IP（JSONP）",
    ("GET", "/cgi-bin/srun_portal"): "提交深澜校园网本地登录或注销请求（action=login/logout，JSONP）",
    ("GET", "/cgi-bin/rad_user_dm"): "按 IP 与签名下线当前校园网设备（Srun DM 协议，JSONP）",
    ("GET", "/srun_portal_sso"): "触发校园网 HIT CAS 统一身份认证单点登录跳转（10.248.98.2）",
    ("GET", "/site/sso"): "通过 CAS/Srun 票据登录 8800 校园网自助服务台",
    ("GET", "/site/captcha"): "获取 8800 校园网自助服务台本地登录图形验证码",
    ("POST", "/site/validate-user"): "校验 8800 校园网自助服务台本地账号与验证码",
    ("POST", "/site/logout"): "注销 8800 校园网自助服务台会话（需 _csrf-8800）",
    ("GET", "/home"): "获取 8800 自助服务台首页 HTML（在线设备列表、套餐余额与 CSRF 令牌）",
    ("POST", "/home/delete"): "在 8800 自助服务台按 id 与 user_mac 踢指定设备下线（需 _csrf-8800）",
    ("POST", "/home/manual-open"): "在 8800 自助服务台触发手动开通/恢复网络状态（返回 JSON）",
    ("GET", "/users"): "获取 8800 自助服务台用户档案 HTML（含证件号/手机号等高敏信息，严禁落盘）",
    ("GET", "/log/detail"): "获取 8800 自助服务台 19 列上网明细与计费记录 HTML",
    ("POST", "/log/detail"): "按起止时间筛选 8800 自助服务台上网明细 HTML（DetailLogSearch）",
    ("GET", "/log/auth"): "获取 8800 自助服务台认证日志与失败原因 HTML",
    ("POST", "/log/auth"): "按起止时间筛选 8800 自助服务台认证日志 HTML（AuthLogSearch）",
    ("GET", "/statistic/index"): "获取 8800 自助服务台按天流量统计 HTML",
    ("POST", "/statistic/index"): "按起止时间筛选 8800 自助服务台按天流量统计 HTML（Statistics）",
    ("GET", "/statistic/seconds"): "获取 8800 自助服务台按天在线时长统计 HTML",
    ("POST", "/statistic/seconds"): "按起止时间筛选 8800 自助服务台按天在线时长统计 HTML（Statistics）",
    ("GET", "/statistic/flow"): "获取 8800 自助服务台月流量统计 HTML",
    ("GET", "/faults"): "获取 8800 自助服务台校园网故障报修记录列表 HTML",
    ("GET", "/user/mac-auth"): "获取 8800 自助服务台无感知/MAC 认证设备管理页 HTML",
    ("GET", "/api/env.js"): "获取哈工大智能体平台 (HiAgent) 运行时基础路径脚本（公开免登录）",
    ("GET", "/api/platform/config"): "获取哈工大智能体平台环境开关、SSO 强制标志与站点配置（需 CSRF 头）",
    ("GET", "/api/auth/checkLogin"): "检查哈工大智能体平台当前登录态（未登录返回空 Result，需 CSRF 头）",
    ("POST", "/api/auth/login"): "发起哈工大智能体平台 CAS 单点登录（返回 ids.hit.edu.cn redirect_uri）",
    ("GET", "/api/auth/callback"): "用 CAS ticket 换取哈工大智能体平台已认证会话 Cookie 并 302 跳转",
    ("POST", "/api/iam/GetSystemLoginScheme"): "获取哈工大智能体平台密码策略与 24h 会话过期配置（Action=GetScheme，需 CSRF 头）",
    ("POST", "/api/iam"): "调用 HiAgent IAM TOP-RPC（CheckForceSSO / ListTenantIDP / GetSelfInfo / CreatePersonalWorkspace / GetIamConfig 等）",
    ("POST", "/api/app"): "调用 HiAgent 智能体广场 TOP-RPC（ListAppCenterCategory / ListAppCenter / GetAppCenterDetail / GetAppCenterLastConversation / GetAppHTTPURL 等）",
    ("POST", "/api/bypass/app/aigw/v1/token"): "签发火山引擎 AI Gateway 短期 HS256 JWT 令牌（provider=volc）",
    ("POST", "/api/auth/logout"): "注销哈工大智能体平台当前会话（需 CSRF 头）",
    # homework.openapi.json
    ("GET", "/api/login/sso"): "触发 Grader 校内直连 CAS SSO 登录重定向",
    ("GET", "/home"): "触发 Grader 校外 aTrust 网关（grader-hitsz-edu-cn-s）登录入口",
    ("GET", "/api/auth/current_user/"): "校验 Grader 会话 Cookie 并返回当前用户信息",
    ("GET", "/api/courses/"): "查询 Grader 课程列表",
    ("GET", "/api/assignments/"): "按课程查询 Grader 作业列表",
    ("GET", "/api/assignments/{assignmentId}/"): "查询单条 Grader 作业详情（允许后缀、文件大小上限与提交开关）",
    ("POST", "/api/files/touch/"): "Grader 4 步上传 Step 1：申请 S3 预签名上传地址与 file_ident",
    ("POST", "/api/files/finish/"): "Grader 4 步上传 Step 3：确认内网 S3 直传文件完成",
    ("GET", "/api/submissions/"): "查询个人全部提交记录（Grader 完成态唯一真相源）",
    ("POST", "/api/submissions/"): "Grader 4 步上传 Step 4：用已完成的 file_ident 创建正式作业提交记录",
    ("POST", "/api/assignments/{assignmentId}/submissions/"): "旧版单步上传参考定义（已废弃，实际请使用 4 步 S3 预签名流）",
    ("POST", "/api/v1/auth/login"): "使用账号密码登录 GeniusTA 获取 HttpOnly 会话 Cookie",
    ("GET", "/api/v1/auth/me"): "校验 GeniusTA 会话并返回当前学生信息",
    ("GET", "/api/v1/courses"): "查询 GeniusTA 课程列表及所在实验分组",
    ("GET", "/api/v1/courses/{courseId}/assignments"): "查询 GeniusTA 课程作业（含分组截止时间覆盖规则）",
    ("POST", "/api/v1/courses/{courseId}/assignments/{assignmentId}/submissions"): "向 GeniusTA 作业上传报告提交",
    # teacher-resources.openapi.json
    ("GET", "/hompage/findTeachersByName.do"): "按姓名检索哈工大教师列表（GET，注意上游拼写 hompage）",
    ("POST", "/hompage/findTeachersByName.do"): "按姓名检索深圳教师列表（POST 表单，faculty.hitsz.edu.cn 变体）",
    ("GET", "/file/showHP.do"): "获取深圳教师官方头像图片（faculty.hitsz.edu.cn）",
    ("GET", "/{teacherUrl}"): "抓取教师个人主页 HTML 提取简介与联系方式",
    ("POST", "/TeacherHome/teacherBody.do"): "按栏目拉取教师主页分栏 HTML 内容",
    ("GET", "/search-teacher-by-phoneticize"): "打开哈工大教师拼音/关键字检索公开回退页 HTML",
    ("POST", "/v1/courses:search"): "搜索 HOA / HITCS 开源课程攻略仓库",
    ("POST", "/v1/course:read"): "读取课程攻略 README Markdown、TOML 与章节结构",
    ("POST", "/v1/courses/readme/validate"): "校验课程攻略 Markdown 并转换为标准 TOML",
    ("POST", "/v1/course:preview"): "预览结构化课程攻略修订差异（Dry-Run，不创建 PR）",
    ("POST", "/v1/course:submit"): "提交结构化课程攻略修订并自动发起社区 PR",
    ("GET", "/v1/pr:lookup"): "查询已提交 HOA 攻略 PR 的审核与合并状态",
    # utsz-miniapp.openapi.json
    ("GET", "/cloud-api/uni/info/id"): "按微信小程序 appId 解析深圳大学城一卡通服务地址",
    ("POST", "/berserker-auth/wechat/token/mina/verify"): "用微信 wx.login code 换取新中新 synjones-auth 令牌",
    ("GET", "/berserker-auth/oauth/authorize"): "大学城一卡通子应用 OAuth2 授权跳转",
    ("GET", "/berserker-base/user"): "获取当前一卡通用户档案（学号、卡号、院系）",
    ("GET", "/berserker-base/h5Auth"): "校验打开小程序内置 H5 子应用前的登录会话",
    ("GET", "/berserker-base/redirect"): "小程序跳转第三方/内置 H5 子应用的单点重定向网关",
    ("GET", "/berserker-app/frontInfo"): "获取一卡通小程序主题配色与前端模块开关配置",
    ("GET", "/berserker-app/frontInit"): "获取一卡通多语言 UI 文案字典（简/繁/英）",
    ("GET", "/berserker-app/app/listAppByType"): "获取按分类分组的全部 17 项一卡通小程序服务入口",
    ("GET", "/berserker-app/appScheme/info"): "获取一卡通小程序首页布局方案配置",
    ("GET", "/berserker-app/appScheme/singleNodeInfo"): "获取首页单个布局节点元数据",
    ("GET", "/berserker-app/cardStyle"): "获取虚拟校园卡卡面视觉样式模板",
    ("GET", "/berserker-app/ykt/tsm/queryCard"): "查询校园卡主余额、过渡余额、电子账户与挂失/冻结状态",
    ("GET", "/berserker-app/ykt/tsm/getCampusCards"): "查询当前账号名下绑定的全部校园卡列表",
    ("GET", "/berserker-app/ykt/tsm/codebarPayinfo"): "查询付款码可用支付账户与凭证元数据",
    ("GET", "/berserker-app/ykt/tsm/batchGetBarCodeGet"): "批量获取短时有效在线校园卡付款条形码",
    ("GET", "/berserker-app/ykt/tsm/offlienPar"): "获取离线脱机付款码生成参数（注意上游拼写 offlienPar）",
    ("GET", "/berserker-app/ykt/tsm/getUserOfflienSwitch"): "查询当前用户的脱机付款码开关状态",
    ("GET", "/berserker-app/orderPay/getOrderPayinfoStatus"): "查询支付订单当前状态",
    ("GET", "/websocket/mobile_service_platform/qrcode_ykt/payCode"): "付款码扫码状态回推端点（当前线上返回 404）",
    ("GET", "/berserker-search/search/personal/turnover"): "分页查询校园卡消费账单流水（支持时间/分类/排序筛选）",
    ("GET", "/berserker-search/search/turnoverType"): "获取校园卡账单交易分类字典",
    ("GET", "/berserker-search/statistics/turnover/count"): "按日期区间汇总校园卡总收入与总支出",
    ("GET", "/berserker-search/statistics/turnover"): "按消费分类统计账单支出金额占比",
    ("GET", "/berserker-search/statistics/turnover/sum/user"): "按天汇总消费趋势金额映射（折线图数据源）",
    ("GET", "/berserker-app/notice/page"): "分页查询大学城一卡通公告与校园新闻列表",
    ("GET", "/berserker-app/notice"): "获取单篇大学城一卡通公告/新闻完整正文",
    ("GET", "/berserker-app/notice/getBindNotice"): "获取绑定至小程序指定组件的横幅通知",
    ("GET", "/berserker-app/notice/protocol"): "按协议编码查询 H5 子模块服务须知/用户协议",
    ("GET", "/berserker-app/message/getMessageUnReadAmount"): "查询一卡通未读消息角标数量",
    ("GET", "/berserker-message/subscribe/user"): "查询动账/消费推送消息订阅偏好配置",
    ("POST", "/berserker-log/exception/save"): "提交小程序内嵌 H5 客户端异常日志",
    ("GET", "/charge/feeitem/toAppitem"): "校验会话并 302 跳转至宿舍水电费/充值 H5 页面",
    ("GET", "/charge/user/caslogin_userxx"): "获取水电缴费模块当前登录学生信息",
    ("GET", "/charge/feeitem/singleFeeitem"): "查询单个水电/充值缴费项元数据（feeitemid 201-221）",
    ("POST", "/charge/feeitem/getThirdData"): "级联选择宿舍楼栋/楼层/房间或查询实时水电余额与分摊用量",
    ("GET", "/delay/index"): "校园卡延期服务 OAuth2 回调落地页（yktline）",
    ("POST", "/apc/dictData"): "获取校园卡延期院系、校区、身份与延期规则字典",
    ("POST", "/apc/selectDelayReq"): "查询当前学生的校园卡延期申请记录",
    ("GET", "/oauth/authorize"): "大学城体育中心 OAuth2 单点登录入口（yktwtt）",
    ("GET", "/m/api/app/banner/list"): "获取体育中心首页轮播图列表",
    ("GET", "/m/api/news/article/list"): "获取体育中心场馆公告与资讯列表",
    ("GET", "/m/api/user/entity/info"): "获取体育中心当前登录用户资料",
    ("POST", "/m/api/user/playerstore/list"): "查询体育场馆常用入场人员/同行人列表",
    ("GET", "/m/api/mch/venue/info"): "获取体育场馆地址、经纬度坐标与开放状态",
    ("GET", "/m/api/sport/project/list"): "查询可预约运动项目列表（羽毛球/游泳/网球等）",
    ("GET", "/m/api/sport/project/info"): "获取运动项目详情、场地清单与订场须知",
    ("GET", "/m/api/sport/calendar/list"): "查询项目可预约日期、开售时间与每日剩余开放片数",
    ("GET", "/m/api/sport/slice/list"): "查询指定日期全部场地的实时空余时段、库存与单价矩阵",
    ("GET", "/m/api/admission/ticket/list"): "查询散客入场门票列表（游泳/健身等）",
    ("POST", "/m/api/sport/order/list"): "分页查询个人体育订场订单列表",
    ("POST", "/m/api/admission/order/list"): "分页查询个人体育馆门票订单列表",
    ("POST", "/m/api/trade/order/list"): "分页查询体育中心综合交易订单列表",
    ("POST", "/m/api/trade/receipt/list"): "分页查询体育中心电子收据/开票记录",
    ("POST", "/m/api/card/owner/list"): "分页查询个人体育馆次卡/年卡列表",
    ("POST", "/m/api/vip/member/list"): "查询体育中心会员卡与余额列表",
    ("POST", "/m/api/vip/team/list"): "分页查询团体会员账户列表",
    ("POST", "/m/api/vip/team/consumelist"): "分页查询团体会员消费明细",
    ("GET", "/m/api/coupon/record/list"): "查询个人体育中心优惠券记录",
    ("GET", "/DXC/AppDZ/SynjonesOAuth/OpenLoading"): "旧版体育系统新中新 OAuth 引导跳转（yktsport）",
    ("GET", "/DXC/AppDZ/SynjonesOAuth/OAuth"): "旧版体育系统 OAuth 授权码交换",
    ("GET", "/DXC/AppDZ/SynjonesOAuth/OpenUser"): "旧版体育系统建立 ABP 登录会话",
    ("GET", "/DXC/AppBill/Bill/MyBill"): "旧版体育中心我的账单 HTML 页面",
    ("POST", "/DXC/api/services/app/Bill/GetMyBillListAsync"): "分页查询旧版体育中心历史账单（ABP JSON）",
    ("GET", "/applet/basisblock-service/api/v1/user/queryextend"): "热水淋浴小程序会话鉴权并换取 accesstoken（ykthot）",
    ("GET", "/applet/basisblock-service/api/v1/merchant/query"): "查询学校热水淋浴设备运营商配置",
    ("POST", "/applet/basisblock-service/api/v1/user/addinvestor"): "将热水用户会话关联至指定运营商（InvestorId）",
    ("GET", "/applet/equipment-service/api/v1/machineUseRecordCache/get"): "查询热水洗浴设备当前使用缓存状态",
    ("POST", "/yktrsutsz/publicApi/loginByYKTProgram"): "获取荔园 6-10 栋热水服务会话 token（yktrs）",
    ("POST", "/yktrsutsz/shareapp/business/recently"): "查询荔园 6-10 栋热水预付余额与最近用水状态",
    ("POST", "/v1/account/byNum/cardUser"): "按学号/卡号查询宿舍蓝牙门锁绑定状态（yktms-cs）",
}


def format_auth(op: Dict[str, Any]) -> str:
    sec = op.get("security")
    if not sec:
        return "公开 / 见文档"
    names: List[str] = []
    for item in sec:
        if isinstance(item, dict):
            names.extend(item.keys())
    return ", ".join(f"`{n}`" for n in names) if names else "公开 / 见文档"


def format_status(op: Dict[str, Any]) -> str:
    if op.get("deprecated"):
        return "已废弃（见替代）"
    v = op.get("x-verification-status")
    if v == "static-js-extracted":
        return "静态分析（待验证）"
    return "已确认"


def generate_markdown() -> str:
    available = {p.name: p for p in sorted(OPENAPI_DIR.glob("*.openapi.json"))}
    ordered_names = [n for n in SPEC_ORDER if n in available] + [n for n in sorted(available) if n not in SPEC_ORDER]

    spec_docs: List[Tuple[str, Dict[str, Any]]] = []
    total_paths = 0
    total_ops = 0
    for name in ordered_names:
        doc = json.loads(available[name].read_text(encoding="utf-8"))
        paths = doc.get("paths", {})
        total_paths += len(paths)
        for item in paths.values():
            if isinstance(item, dict):
                total_ops += sum(1 for m in HTTP_METHODS if m in item)
        spec_docs.append((name, doc))

    lines: List[str] = [
        "# HITSZ Campus API 一页速查目录（API Index）",
        "",
        "> 本文件由 [`scripts/generate_api_index.py`](../scripts/generate_api_index.py) 从 `openapi/*.openapi.json` 自动生成，请勿手工编辑。",
        f"> 当前共收录 **{len(spec_docs)} 份 OpenAPI 3.1 规范**、**{total_paths} 条唯一路径**、**{total_ops} 个 HTTP 操作**。",
        "",
        "## 快速导航",
        "",
        "| 规范文件 | 覆盖系统 | 路径数 | 操作数 | 详细协议文档 |",
        "| --- | --- | ---: | ---: | --- |",
    ]

    for name, doc in spec_docs:
        zh_title, doc_file = SPEC_META.get(name, (doc.get("info", {}).get("title", name), "01-cas-sso.md"))
        paths = doc.get("paths", {})
        p_cnt = len(paths)
        o_cnt = sum(sum(1 for m in HTTP_METHODS if m in item) for item in paths.values() if isinstance(item, dict))
        anchor = name.replace(".openapi.json", "").replace(".", "")
        lines.append(
            f"| [`{name}`](#{anchor}) | {zh_title} | {p_cnt} | {o_cnt} | [`{doc_file}`]({doc_file}) |"
        )

    lines.append("")

    for name, doc in spec_docs:
        zh_title, doc_file = SPEC_META.get(name, (doc.get("info", {}).get("title", name), "01-cas-sso.md"))
        anchor = name.replace(".openapi.json", "").replace(".", "")
        servers = [s.get("url", "") for s in doc.get("servers", []) if isinstance(s, dict) and s.get("url")]

        lines.extend(
            [
                "---",
                "",
                f"<a id=\"{anchor}\"></a>",
                f"## {zh_title}",
                "",
                f"- **OpenAPI 规范**：[`openapi/{name}`](../openapi/{name})（v{doc.get('info', {}).get('version', '1.0.0')}）",
                f"- **协议与避坑文档**：[`docs/{doc_file}`]({doc_file})",
                f"- **典型基址**：" + " / ".join(f"`{u}`" for u in servers),
                "",
            ]
        )

        grouped: Dict[str, List[Tuple[str, str, Dict[str, Any]]]] = {}
        tag_order = [t["name"] for t in doc.get("tags", []) if isinstance(t, dict) and "name" in t]

        for route, path_item in doc.get("paths", {}).items():
            if not isinstance(path_item, dict):
                continue
            for method in HTTP_METHODS:
                if method not in path_item:
                    continue
                op = path_item[method]
                tag = (op.get("tags") or ["General"])[0]
                grouped.setdefault(tag, []).append((method.upper(), route, op))

        final_tags = [t for t in tag_order if t in grouped] + [t for t in grouped if t not in tag_order]
        for tag in final_tags:
            tag_heading = TAG_ZH.get(tag, tag)
            lines.extend(
                [
                    f"### {tag_heading}",
                    "",
                    "| 方法 | 路径 | 认证 | 状态 | 用途说明 |",
                    "| --- | --- | --- | --- | --- |",
                ]
            )
            for method_u, route, op in grouped[tag]:
                desc = (
                    op.get("x-summary-zh")
                    or ZH_SUMMARIES.get((method_u, route))
                    or op.get("summary", "")
                ).replace("|", "\\|")
                lines.append(
                    f"| `{method_u}` | `{route}` | {format_auth(op)} | {format_status(op)} | {desc} |"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate or verify docs/API-INDEX.md from OpenAPI specs.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if docs/API-INDEX.md is out of date.")
    args = parser.parse_args()

    rendered = generate_markdown()
    if args.check:
        if not OUTPUT_PATH.is_file():
            print("ERROR: docs/API-INDEX.md is missing. Run: python -B scripts/generate_api_index.py", file=sys.stderr)
            return 1
        current = OUTPUT_PATH.read_text(encoding="utf-8").replace("\r\n", "\n")
        if current != rendered:
            print("ERROR: docs/API-INDEX.md is out of sync with openapi/*.openapi.json.", file=sys.stderr)
            print("Run: python -B scripts/generate_api_index.py", file=sys.stderr)
            return 1
        print("OK: docs/API-INDEX.md is up to date.")
        return 0

    OUTPUT_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"WROTE: {OUTPUT_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
