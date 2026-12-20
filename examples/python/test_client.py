"""Offline Mock-HTTP integration tests for hitsz_campus_api.py using fixtures/."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Dict

from hitsz_campus_api import (
    BadmintonBookingClient,
    CampusCardClient,
    CampusNetSrunClient,
    CasPersonalCenterClient,
    FuwuHitClient,
    GeniusTaClient,
    GeniusTaSessionRef,
    GraderClient,
    HitAgentClient,
    HitszEasMobileClient,
    HitszEasWebClient,
    JobHitszClient,
    LibrarySmartWallClient,
    LibrarySmartWallSigner,
    PublicCampusClient,
    RainClassroomClient,
    ServiceHallClient,
    SessionExpiredError,
    SilentPodSigner,
    TeacherHoaClient,
    UtszMiniAppClient,
    UtszSportsCenterClient,
    XuegongClient,
    ZsbAdmissionsClient,
    is_badminton_slot_available,
    list_available_badminton_slots,
    parse_eas_weeks,
    parse_lims_schedule_rows,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = REPO_ROOT / "fixtures"


def load_fixture(name: str) -> Any:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


class _MockCampusHandler(BaseHTTPRequestHandler):
    fixtures: Dict[str, Any] = {}

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, code: int, data: Any) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        path = parsed.path

        if path == "/portal-api/index/getBillSummaryBySno":
            if self.headers.get("token") != "example-portal-session-placeholder":
                self._send_json(200, {"code": 500, "msg": "参数缺失"})
                return
            self._send_json(200, self.fixtures["card_summary"]["balance"])
            return
        if path == "/portal-api/index/getBillDetailList":
            self._send_json(200, self.fixtures["card_tx"])
            return
        if path == "/portal-api/info/workNotice":
            self._send_json(200, self.fixtures["portal_info"]["workNotice"])
            return
        if path == "/portal-api/info/news":
            self._send_json(200, self.fixtures["portal_info"]["news"])
            return
        if path == "/portal-api/index/getAppEntrances":
            self._send_json(200, self.fixtures["portal_info"]["appEntrances"])
            return
        if path == "/portal-api/index/getHotAppEntrances":
            self._send_json(200, self.fixtures["portal_info"]["hotAppEntrances"])
            return
        if path == "/portal-api/service/new/s":
            self._send_json(200, self.fixtures["portal_info"]["newServices"])
            return
        if path == "/portal-api/service/ranking/day":
            self._send_json(200, self.fixtures["portal_info"]["dailyServiceRankingEmpty"])
            return
        if path == "/portal-api/personal/myTask":
            self._send_json(200, self.fixtures["portal_info"]["myTask"])
            return
        if path == "/portal-api/personal/myApply":
            self._send_json(200, self.fixtures["portal_info"]["myApply"])
            return
        if path == "/portal-api/collect/mycollect":
            self._send_json(200, self.fixtures["portal_info"]["myCollect"])
            return
        if path == "/portal-api/index/getBookDetailList":
            self._send_json(200, self.fixtures["portal_info"]["bookBorrows"])
            return
        if path == "/service/a/person/task/need":
            self._send_json(200, self.fixtures["ihitsz"]["pendingTasks"])
            return
        if path == "/site/user/baseinfo":
            self._send_json(200, self.fixtures["fuwu_hit"]["baseinfo"])
            return
        if path == "/site/session/list":
            self._send_json(200, self.fixtures["fuwu_hit"]["sessions"])
            return
        if path == "/site/task/list":
            self._send_json(200, self.fixtures["fuwu_hit"]["tasks"])
            return
        if path == "/personalInfo/UserData/identity/latestAccessApps":
            self._send_json(200, self.fixtures["cas_center"]["latestAccessApps"])
            return
        if path == "/api/auth/current_user/":
            if self.headers.get("Cookie") != "sessionid=example-grader-placeholder":
                self.send_response(302)
                self.send_header("Location", "https://ids.hit.edu.cn/authserver/login")
                self.end_headers()
                return
            self._send_json(200, self.fixtures["grader"]["currentUser"])
            return
        if path == "/api/courses/":
            self._send_json(200, self.fixtures["grader"]["courses"])
            return
        if path == "/api/assignments/":
            cid = qs.get("course", [""])[0]
            self._send_json(200, self.fixtures["grader"]["assignmentsByCourse"].get(cid, []))
            return
        if path == "/api/submissions/":
            self._send_json(200, self.fixtures["grader"]["submissions"])
            return
        if path == "/api/v1/courses":
            if self.headers.get("X-GeniusTA-Session") != "sess_example_001":
                self._send_json(401, {"message": "unauthorized"})
                return
            self._send_json(200, self.fixtures["geniusta"]["courses"])
            return
        if path == "/api/v1/courses/crs_os_2026/assignments":
            self._send_json(200, self.fixtures["geniusta"]["assignmentsByCourse"]["crs_os_2026"])
            return
        if path == "/hompage/findTeachersByName.do":
            self._send_json(200, self.fixtures["teacher_hoa"]["teacherSearch"])
            return
        if path == "/berserker-app/ykt/tsm/queryCard":
            if self.headers.get("synjones-auth") != "bearer example-synjones-placeholder":
                self._send_json(401, {"code": 401, "msg": "unauthorized"})
                return
            self._send_json(200, self.fixtures["utsz_card"]["queryCard"])
            return
        if path == "/berserker-search/search/personal/turnover":
            self._send_json(200, self.fixtures["utsz_card"]["turnover"])
            return
        if path == "/berserker-search/search/turnoverType":
            self._send_json(200, self.fixtures["utsz_card"]["turnoverType"])
            return
        if path == "/berserker-search/statistics/turnover/count":
            self._send_json(200, self.fixtures["utsz_card"]["turnoverCount"])
            return
        if path == "/berserker-search/statistics/turnover/sum/user":
            self._send_json(200, self.fixtures["utsz_card"]["turnoverDailySum"])
            return
        if path == "/berserker-app/notice/page":
            self._send_json(200, self.fixtures["utsz_card"]["noticePage"])
            return
        if path == "/berserker-app/message/getMessageUnReadAmount":
            self._send_json(200, self.fixtures["utsz_card"]["unreadAmount"])
            return
        if path == "/berserker-message/subscribe/user":
            self._send_json(200, self.fixtures["utsz_card"]["subscribeUser"])
            return
        if path == "/m/api/sport/project/list":
            self._send_json(200, self.fixtures["utsz_sports"]["projectList"])
            return
        if path == "/m/api/sport/calendar/list":
            self._send_json(200, self.fixtures["utsz_sports"]["calendarList"])
            return
        if path == "/m/api/sport/slice/list":
            self._send_json(200, self.fixtures["utsz_sports"]["sliceList"])
            return
        if path == "/m/api/admission/ticket/list":
            self._send_json(200, self.fixtures["utsz_sports"]["admissionTicketList"])
            return
        if path == "/m/api/coupon/record/list":
            self._send_json(200, self.fixtures["utsz_sports"]["couponRecordList"])
            return
        if path == "/smart-walls/peoples":
            self._send_json(200, self.fixtures["smartwall"]["peoples"])
            return
        if path == "/smart-walls/room-nums":
            self._send_json(200, self.fixtures["smartwall"]["roomNums"])
            return
        if path == "/news/jzlt/list.htm":
            html = (
                '<ul><li><a href="/news/2026/1204/c15a00001/page.htm">示例学术前沿讲座</a></li>'
                '<li><a href="/news/2026/1202/c15a00002/page.htm"><span>示例跨学科论坛</span></a></li></ul>'
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if path == "/userportal/downloadshare_info":
            self._send_json(200, {"code": 0, "entName": "示例校区", "serverInfo": {"host": "youdu.example.edu.cn"}})
            return
        if path == "/cgi-bin/rad_user_info":
            raw = self.fixtures["campus_net_srun"]["radUserInfoJsonp"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/cgi-bin/get_challenge":
            raw = self.fixtures["campus_net_srun"]["getChallengeJsonp"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/home":
            raw = self.fixtures["campus_net_srun"]["selfServiceHomeHtml"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if path == "/api/platform/config":
            if self.headers.get("x-csrf-token") != "example-hiagent-csrf-placeholder":
                self._send_json(403, {"code": "EBADCSRFTOKEN", "message": "invalid csrf token"})
                return
            self._send_json(200, self.fixtures["agent_hit"]["platformConfig"])
            return
        if path == "/api/auth/checkLogin":
            self._send_json(200, self.fixtures["agent_hit"]["checkLoginAnonymous"])
            return
        if path == "/edu_admin/get_custom_university_info/":
            self._send_json(200, self.fixtures["course_ykt"]["university_info"])
            return
        if path == "/edu_admin/get_user_basic_info/":
            self._send_json(200, self.fixtures["course_ykt"]["user_basic_info_unauthenticated"])
            return
        if path == "/c27/api/v1/home_page_management/micro_page/lists/":
            self._send_json(200, self.fixtures["course_ykt"]["micro_pages"])
            return
        if path == "/mooc-api/v1/lms/get_classify_list/":
            self._send_json(200, self.fixtures["course_ykt"]["classify_list"])
            return
        if path == "/mooc-api/v1/lms/product/get_product_basic_info/":
            self._send_json(200, self.fixtures["course_ykt"]["product_basic_info"])
            return
        if path == "/mooc-api/v1/lms/product/classroom_list/":
            self._send_json(200, self.fixtures["course_ykt"]["classroom_list"])
            return
        if path == "/mooc-api/v1/lms/product/get_course_detail/":
            self._send_json(200, self.fixtures["course_ykt"]["course_detail"])
            return
        if path == "/mooc-api/v1/lms/product/sku_pay_detail/":
            self._send_json(200, self.fixtures["course_ykt"]["sku_pay_detail"])
            return
        if path == "/api/open/audiovideo/playurl":
            self._send_json(200, self.fixtures["course_ykt"]["video_playurl"])
            return
        if path in ("/api/dspBdmResource/list", "/api/system/getUserInfo", "/api/dspApproveApplyBdm/getOptionalTime"):
            if self.headers.get("token") != "example-dxcdp-token-placeholder":
                self._send_json(200, self.fixtures["dxcdp_badminton"]["unauthenticatedError"])
                return
            if path == "/api/dspBdmResource/list":
                self._send_json(200, self.fixtures["dxcdp_badminton"]["courts"])
                return
            if path == "/api/system/getUserInfo":
                self._send_json(200, self.fixtures["dxcdp_badminton"]["userInfo"])
                return
            self._send_json(200, self.fixtures["dxcdp_badminton"]["optionalTimes"])
            return

        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body_bytes = self.rfile.read(length) if length > 0 else b""
        body_str = body_bytes.decode("utf-8", errors="ignore")
        path = urllib.parse.urlparse(self.path).path

        if path == "/wrong-channel/UserManager/queryxsxx":
            self.send_response(302)
            self.send_header("Location", "https://ids.hit.edu.cn/authserver/login")
            self.end_headers()
            return
        if path == "/UserManager/queryxsxx":
            cookie_val = self.headers.get("Cookie", "")
            if "JSESSIONID=example-session-placeholder" not in cookie_val and "SESSION=example-session-placeholder" not in cookie_val:
                self.send_response(302)
                self.send_header("Location", "https://ids.hit.edu.cn/authserver/login")
                self.end_headers()
                return
            self._send_json(200, self.fixtures["eas_profile"])
            return
        if path == "/component/queryxnxqlist":
            self._send_json(404, {"error": "not found", "detail": "deprecated on live jw.hitsz.edu.cn"})
            return
        if path == "/component/queryxnxqdata":
            if "fallback-xnxq=1" in self.headers.get("Cookie", ""):
                self._send_json(404, {"error": "not found"})
                return
            self._send_json(200, self.fixtures["eas_terms"])
            return
        if path == "/component/queryXnxq":
            self._send_json(200, self.fixtures["eas_terms"])
            return
        if path == "/xszykb/queryxszykbzong":
            self._send_json(200, self.fixtures["eas_timetable"])
            return
        if path == "/cjgl/grcjcx/getgpa":
            self._send_json(200, self.fixtures["eas_gpa_web"]["gpa"])
            return
        if path == "/cjgl/cjzhtjcx/cjcx/queryBxkqk":
            self._send_json(200, self.fixtures["eas_gpa_web"]["requiredProgress"])
            return
        if path == "/cjgl/cjzhtjcx/cjcx/queryXflbyq1":
            self._send_json(200, self.fixtures["eas_credits"])
            return
        if path == "/cjgl/cjzhtjcx/cjcx/queryMkyq":
            self._send_json(200, self.fixtures["eas_credits"])
            return
        if path == "/cjgl/cjzhtjcx/cjcx/queryFaKzkc":
            self._send_json(200, self.fixtures["eas_credits"])
            return
        if path == "/Xiaoli/queryMonthList":
            self._send_json(200, self.fixtures["eas_calendar_web"]["monthList"])
            return
        if path == "/kscxtj/queryXsksByxhList":
            self._send_json(200, self.fixtures["eas_exams_web"])
            return
        if path == "/component/shouCang":
            self._send_json(200, self.fixtures["eas_fav_rc"]["favoritesAdd"])
            return
        if path == "/component/qxshouCang":
            self._send_json(200, self.fixtures["eas_fav_rc"]["favoritesRemove"])
            return
        if path == "/component/rcxxAdd":
            self._send_json(200, self.fixtures["eas_fav_rc"]["scheduleAdd"])
            return
        if path == "/component/rcxxdel":
            self._send_json(200, self.fixtures["eas_fav_rc"]["scheduleDelete"])
            return
        if path == "/center/getjbxx":
            self._send_json(200, self.fixtures["xuegong"]["profile"])
            return
        if path == "/center/getwdsq":
            self._send_json(200, self.fixtures["xuegong"]["applications"])
            return
        if path == "/xs/jxjsqls/getjxjls":
            self._send_json(200, self.fixtures["xuegong"]["scholarships"])
            return
        if path == "/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl":
            self._send_json(200, self.fixtures["xuegong"]["leaveRecords"])
            return
        if path == "/service/a/service/center/list":
            self._send_json(200, self.fixtures["ihitsz"]["catalog"])
            return
        if path == "/component/queryApplicationSetting/rsa":
            self._send_json(200, self.fixtures["eas_mobile"]["rsaSetting"])
            return
        if path == "/c_raskey":
            self._send_json(200, self.fixtures["eas_mobile"]["rsaKey"])
            return
        if path == "/authentication/ldap":
            self._send_json(200, self.fixtures["eas_mobile"]["login"])
            return
        if path == "/app/commapp/queryxnxqlist":
            if self.headers.get("authorization") != "bearer example-access-placeholder":
                self._send_json(401, {"error": "unauthorized"})
                return
            self._send_json(200, self.fixtures["eas_terms"])
            return
        if path == "/app/commapp/queryzclistbyxnxq":
            self._send_json(200, self.fixtures["eas_mobile"]["weeks"])
            return
        if path == "/app/kbrcbyapp/querykbrcbyday":
            self._send_json(200, self.fixtures["eas_mobile"]["daySchedule"])
            return
        if path == "/app/kbrcbyapp/querykbrczong":
            self._send_json(200, self.fixtures["eas_mobile"]["scheduleOverview"])
            return
        if path == "/app/cjgl/xscjList":
            self._send_json(200, self.fixtures["eas_scores"]["scores"])
            return
        if path == "/app/cjgl/xfj":
            self._send_json(200, self.fixtures["eas_scores"]["summary"])
            return
        if path == "/app/kbrcbyapp/querycdzyxx":
            self._send_json(200, self.fixtures["eas_classrooms"]["occupancy"])
            return
        if path == "/v1/course:preview":
            self._send_json(200, self.fixtures["hoa_preview"])
            return
        if path == "/personalInfo/UserData/identity/basicInfo":
            self._send_json(200, self.fixtures["cas_center"]["basicInfo"])
            return
        if path == "/personalInfo/otpToken/isBind":
            self._send_json(200, self.fixtures["cas_center"]["otpIsBind"])
            return
        if path == "/zs_common/bkzn/ndDmx":
            self._send_json(200, self.fixtures["zsb"]["years"])
            return
        if path == "/zs_common/bkzn/creatZsjhArea":
            self._send_json(200, self.fixtures["zsb"]["plans"])
            return
        if path == "/zs_common/bkzn/creatLnfsArea":
            self._send_json(200, self.fixtures["zsb"]["scores"])
            return
        if path == "/zs_common/bkzn/szsDmxBylnfs":
            self._send_json(200, self.fixtures["zsb"]["provinces"])
            return
        if path == "/zs_common/bkzn/listLnfsTc":
            self._send_json(200, self.fixtures["zsb"]["scores"])
            return
        if path == "/v1/courses:search":
            self._send_json(200, self.fixtures["teacher_hoa"]["hoaSearch"])
            return
        if path == "/charge/feeitem/getThirdData":
            self._send_json(200, self.fixtures["utsz_utility"]["utilityBalanceIec"])
            return
        if path == "/m/api/vip/member/list":
            self._send_json(200, self.fixtures["utsz_sports"]["vipMemberList"])
            return
        if path == "/m/api/sport/order/list":
            self._send_json(200, self.fixtures["utsz_sports"]["sportOrderList"])
            return
        if path == "/zhxy-szxszyfzpt/listTzgg":
            self._send_json(200, self.fixtures["job_hitsz"]["notices"])
            return
        if path == "/zhxy-szxszyfzpt/listZpxx":
            self._send_json(200, self.fixtures["job_hitsz"]["recruitments"])
            return
        if path == "/zhxy-szxszyfzpt/listZczphxx":
            self._send_json(200, self.fixtures["job_hitsz"]["campusTalksMonth"])
            return
        if path == "/home/delete":
            self.send_response(302)
            self.send_header("Location", "/home")
            self.end_headers()
            return
        if path == "/api/iam":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            act = (qs.get("Action") or [""])[0]
            if act == "CheckForceSSO":
                self._send_json(200, self.fixtures["agent_hit"]["checkForceSso"])
                return
            if act == "ListTenantIDP":
                self._send_json(200, self.fixtures["agent_hit"]["listTenantIdp"])
                return
            if act == "GetSelfInfo":
                self._send_json(200, self.fixtures["agent_hit_auth"]["selfInfo"])
                return
            if act == "CreatePersonalWorkspace":
                self._send_json(200, self.fixtures["agent_hit_auth"]["personalWorkspace"])
                return
        if path == "/api/auth/login":
            self._send_json(201, self.fixtures["agent_hit_auth"]["authLoginCas"])
            return
        if path == "/api/bypass/app/aigw/v1/token":
            self._send_json(200, self.fixtures["agent_hit_auth"]["aigwToken"])
            return
        if path == "/api/app":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            act = (qs.get("Action") or [""])[0]
            if act == "ListAppCenterCategory":
                self._send_json(200, self.fixtures["agent_hit_auth"]["categories"])
                return
            if act == "ListAppCenter":
                self._send_json(200, self.fixtures["agent_hit_auth"]["appCenterList"])
                return
            if act == "GetAppCenterDetail":
                self._send_json(200, self.fixtures["agent_hit_auth"]["appCenterDetail"])
                return
        if path == "/mooc-api/v1/lms/get_product_list/":
            self._send_json(200, self.fixtures["course_ykt"]["product_list"])
            return
        if path == "/bysjcomponent/queryBynfxs":
            self._send_json(200, self.fixtures["eas_bysj"]["batchWindows"])
            return
        if path == "/bysj/xsxdstm/queryXssq":
            self._send_json(200, self.fixtures["eas_bysj"]["studentApplications"])
            return
        if path == "/bysj/xsxdstm/querydsListByyhyx":
            self._send_json(200, self.fixtures["eas_bysj"]["topicSearch"])
            return
        if path == "/bysj/sygc/queryDssq":
            self._send_json(200, self.fixtures["eas_bysj"]["topicDetail"])
            return
        if path == "/bysj/xsxdstm/queryDsOne":
            self._send_json(200, self.fixtures["eas_bysj"]["advisorProfile"])
            return
        if path == "/gzlshywlc/queryShywlcShck":
            if "DRAFT_ONLY" in body_str:
                self._send_json(200, self.fixtures["eas_workflow"]["preSubmitEmptyResponse"])
            else:
                self._send_json(200, self.fixtures["eas_workflow"]["submittedTimelineResponse"])
            return
        if path == "/cjgl/grcjcx/bkcxbjList":
            self._send_json(200, self.fixtures["eas_scores"]["retakeFlags"])
            return
        if path == "/cjgl/grcjcx/qzcjcx":
            self._send_json(200, self.fixtures["eas_scores"]["midtermScores"])
            return
        if path == "/kck/kcxxwh/queryKcxxwhList":
            self._send_json(200, self.fixtures["eas_catalog"]["courseCatalog"])
            return
        if path == "/Xsxkcq/queryCqjgcxList":
            self._send_json(200, self.fixtures["eas_catalog"]["lotteryResultsSample"])
            return

        self._send_json(404, {"error": "not found"})


class HitszCampusApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _MockCampusHandler.fixtures = {
            "eas_profile": load_fixture("eas-profile.json"),
            "eas_terms": load_fixture("eas-terms.json"),
            "eas_timetable": load_fixture("eas-timetable-web.json"),
            "eas_gpa_web": load_fixture("eas-gpa-web.json"),
            "eas_credits": load_fixture("eas-credits.json"),
            "eas_calendar_web": load_fixture("eas-calendar-web.json"),
            "eas_exams_web": load_fixture("eas-exams-web.json"),
            "eas_mobile": load_fixture("eas-mobile-snapshot.json"),
            "eas_fav_rc": load_fixture("eas-favorites-and-schedule.json"),
            "fuwu_hit": load_fixture("fuwu-hit-snapshot.json"),
            "cas_center": load_fixture("cas-personal-center.json"),
            "zsb": load_fixture("zsb-admissions.json"),
            "eas_scores": load_fixture("eas-scores.json"),
            "eas_classrooms": load_fixture("eas-classrooms.json"),
            "hoa_preview": load_fixture("hoa-preview.json"),
            "card_summary": load_fixture("campus-card-summary.json"),
            "card_tx": load_fixture("campus-card-transactions.json"),
            "portal_info": load_fixture("portal-info-and-apps.json"),
            "xuegong": load_fixture("xuegong-snapshot.json"),
            "ihitsz": load_fixture("ihitsz-services.json"),
            "lims": load_fixture("lab-lims-schedule.json"),
            "grader": load_fixture("grader-snapshot.json"),
            "geniusta": load_fixture("geniusta-snapshot.json"),
            "teacher_hoa": load_fixture("teacher-hoa-search.json"),
            "utsz_card": load_fixture("utsz-campus-card-miniapp.json"),
            "utsz_utility": load_fixture("utsz-utility-and-water.json"),
            "utsz_sports": load_fixture("utsz-sports-center.json"),
            "smartwall": load_fixture("library-smartwall.json"),
            "timetable_edges": load_fixture("eas-timetable-edge-cases.json"),
            "job_hitsz": load_fixture("job-hitsz-public.json"),
            "campus_net_srun": load_fixture("campus-net-srun.json"),
            "agent_hit": load_fixture("agent-hit-public.json"),
            "agent_hit_auth": load_fixture("agent-hit-authenticated.json"),
            "course_ykt": load_fixture("course-yuketang-snapshot.json"),
            "dxcdp_badminton": load_fixture("dxcdp-badminton-booking.json"),
            "eas_bysj": load_fixture("eas-graduation-thesis.json"),
            "eas_workflow": load_fixture("eas-workflow-approval.json"),
            "eas_catalog": load_fixture("eas-catalog-and-lottery.json"),
        }
        cls.server = HTTPServer(("127.0.0.1", 0), _MockCampusHandler)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_eas_web_profile_terms_and_timetable(self) -> None:
        client = HitszEasWebClient(
            self.base_url,
            "SESSION=example-session-placeholder",
        )
        profile = client.fetch_profile()
        self.assertEqual(profile["XM"], "示例同学")
        # Verify single-retry DIRECT <-> PROXY fallback when primary channel returns 302
        channel_fallback = HitszEasWebClient(
            f"{self.base_url}/wrong-channel",
            "SESSION=example-session-placeholder",
            fallback_base_url=self.base_url,
        )
        self.assertEqual(channel_fallback.fetch_profile()["XM"], "示例同学")
        self.assertEqual(channel_fallback.base_url, self.base_url)
        terms = client.fetch_terms()
        self.assertEqual(len(terms), 2)
        self.assertEqual(terms[0]["SFDQXQ"], "1")
        fallback_client = HitszEasWebClient(
            self.base_url,
            "SESSION=example-session-placeholder; fallback-xnxq=1",
        )
        self.assertEqual(len(fallback_client.fetch_terms()), 2)
        courses = client.fetch_timetable("2025-2026", "2")
        self.assertEqual(len(courses), 2)
        self.assertEqual(courses[0]["name"], "高等数学（上）")
        self.assertEqual(courses[0]["weeks"], list(range(1, 17)))
        self.assertEqual(courses[1]["weeks"], [1, 3, 5, 7, 9, 11, 13, 15])

    def test_eas_detects_302_session_expiry(self) -> None:
        client = HitszEasWebClient(self.base_url, "JSESSIONID=expired-placeholder")
        with self.assertRaises(SessionExpiredError):
            client.fetch_profile()

    def test_campus_card_balance_and_transactions(self) -> None:
        client = CampusCardClient(self.base_url, "example-portal-session-placeholder")
        self.assertEqual(client.fetch_balance_cents(), 12580)
        tx = client.fetch_transactions(page=1, page_size=20)
        self.assertEqual(tx["total"], 2)
        self.assertEqual(len(tx["rows"]), 2)

    def test_library_signers_and_lims_parser(self) -> None:
        url = LibrarySmartWallSigner.signed_url("https://www.utszlib.edu.cn/smart-wall_api", "smart-walls/peoples", "seed-1")
        self.assertIn("lang=zh_CN&nonce=", url)
        self.assertIn("&signature=", url)

        pod_url = SilentPodSigner.signed_url(
            "https://www.utszlib.edu.cn/space-reservation-fg/x-space-reservation-api",
            "web/spaces",
            [("selectedDate", "2026-03-16"), ("page", "1")],
            nonce="0123456789abcdef0123456789abcdef",
            tracking_id="fedcba9876543210fedcba9876543210",
        )
        self.assertIn("selectedDate=2026-03-16", pod_url)
        self.assertIn("trackingId=fedcba9876543210fedcba9876543210", pod_url)

        sessions = parse_lims_schedule_rows(load_fixture("lab-lims-schedule.json"))
        # Must exclude -paikao exam and [理] theory course, expanding weeks 3,5,7,8,9 -> 5 items
        self.assertEqual(len(sessions), 5)
        self.assertTrue(all(s["course_name"] == "数字逻辑设计实验" for s in sessions))

    def test_grader_and_geniusta_clients(self) -> None:
        grader = GraderClient(self.base_url, "example-grader-placeholder")
        snap = grader.fetch_snapshot()
        self.assertEqual(snap["user"]["real_name"], "示例同学")
        submitted_map = {a["id"]: a["submitted"] for a in snap["assignments"]}
        status_map = {a["id"]: a["submission_status"] for a in snap["assignments"]}
        self.assertTrue(submitted_map[3001])
        self.assertFalse(submitted_map[3002])
        self.assertEqual(status_map[3001], "graded")
        self.assertEqual(status_map[3002], "not_submitted")
        self.assertEqual(GraderClient.normalize_status(0), "ungraded")
        self.assertEqual(GraderClient.normalize_status(1), "graded")

        gta = GeniusTaClient(
            self.base_url,
            GeniusTaSessionRef(session_id="sess_example_001", cookie_value="example-gta-placeholder"),
        )
        items = gta.fetch_assignments()
        self.assertEqual(len(items), 2)
        by_id = {item["id"]: item for item in items}
        # sec_02 overrides lab1 due_date and explicitly clears lab2 due_date to None
        self.assertEqual(by_id["asg_lab1_001"]["due_date"], "2026-04-15T23:59:00+08:00")
        self.assertFalse(by_id["asg_lab1_001"]["submitted"])
        self.assertIsNone(by_id["asg_lab2_002"]["due_date"])
        self.assertTrue(by_id["asg_lab2_002"]["submitted"])

    def test_teacher_and_hoa_search(self) -> None:
        client = TeacherHoaClient(self.base_url, self.base_url)
        teachers = client.search_teachers("王示例")
        self.assertEqual(teachers[0]["userName"], "王示例")
        courses = client.search_hoa_courses("数据结构")
        self.assertEqual(courses[0]["code"], "COMP1001")

    def test_expanded_eas_portal_xuegong_and_service_hall(self) -> None:
        eas = HitszEasWebClient(
            self.base_url,
            "JSESSIONID=example-session-placeholder; route=example-route-placeholder",
        )
        gpa = eas.fetch_gpa()
        self.assertAlmostEqual(gpa["GPA"], 3.85)
        progress = eas.fetch_required_credit_progress(pylx="1", pyfah="FA2026CS01", xh="2026000001")
        self.assertEqual(progress["yqmsxf"]["YQXF"], "160.0")
        categories = eas.fetch_credit_category_requirements(pylx="1", pyfah="FA2026CS01", xh="2026000001")
        self.assertEqual(len(categories), 2)
        self.assertEqual(categories[0]["kclbdm"], "GGJC")
        modules = eas.fetch_credit_module_requirements(pylx="1", pyfah="FA2026CS01", xh="2026000001")
        self.assertEqual(len(modules), 2)
        self.assertEqual(modules[0]["mkdm"], "MK-CS-SYS")
        plan_courses = eas.fetch_credit_plan_courses(pylx="1", pyfah="FA2026CS01", xh="2026000001")
        self.assertEqual(len(plan_courses), 2)
        self.assertEqual(plan_courses[0]["kcdm"], "COMP2026")
        calendar_months = eas.fetch_calendar_months("2025-2026", "2")
        self.assertEqual(len(calendar_months), 2)
        self.assertEqual(calendar_months[0]["yf"], "2026-02")
        exams = eas.fetch_exams("2025-2026", "2")
        self.assertEqual(len(exams), 2)
        self.assertEqual(exams[0]["ZWH"], "18")

        bysj_windows = eas.fetch_graduation_windows()
        self.assertEqual(bysj_windows[0]["bynf"], "2028")
        self.assertEqual(bysj_windows[0]["xtsqsfkf"], "1")
        self.assertEqual(eas.fetch_graduation_applications("2028"), [])
        bysj_topics = eas.search_graduation_topics("2028", jsxm="王示例")
        self.assertEqual(bysj_topics["total"], 2)
        bysj_detail = eas.fetch_graduation_topic_detail(bysj_topics["list"][0]["BYSJ_DSTMSQB_ID"])
        self.assertEqual(bysj_detail["lwyjfx1"], "操作系统")
        bysj_advisor = eas.fetch_graduation_advisor_profile("2026000099")
        self.assertEqual(bysj_advisor["jsxm"], "王示例")
        self.assertEqual(bysj_advisor["yxdm"], "计算机科学与技术学院")
        wf_empty = eas.fetch_workflow_approval_timeline("XSDSXTB", "DRAFT_ONLY")
        self.assertIsNone(wf_empty["gzlShywlcslModelOne"])
        self.assertEqual(wf_empty["gzlShywlcjdModelList"], [])
        wf_submitted = eas.fetch_workflow_approval_timeline("XSDSXTB", "EXAMPLEBYSJAPPLY0000000000000001")
        self.assertEqual(wf_submitted["gzlShywlcslModelOne"]["dshjddm"], "2")
        self.assertEqual(wf_submitted["gzlShywlcslModelOne"]["dshjdmc"], "新导师审核")
        self.assertEqual(len(wf_submitted["gzlShywlcjdModelList"]), 2)
        retake_flags = eas.fetch_retake_flags()
        self.assertEqual(len(retake_flags), 3)
        self.assertEqual(retake_flags[0]["DM"], "0")
        midterm = eas.fetch_midterm_scores(xn="2025-2026", xq="2")
        self.assertEqual(midterm["total"], 1)
        catalog = eas.search_course_catalog(kcmc="数据结构")
        self.assertEqual(catalog["total"], 2)
        lottery = eas.fetch_lottery_results("2025-2026", "2")
        self.assertEqual(lottery[0]["cqzt"], "中签")

        portal = CampusCardClient(self.base_url, "example-portal-session-placeholder")
        self.assertEqual(len(portal.fetch_work_notices()), 2)
        work_feed = portal.fetch_info_feed("workNotice")
        self.assertEqual(work_feed[0]["source_dept"], "教务部")
        self.assertTrue(work_feed[0]["url"].startswith("http://"))
        news_feed = portal.fetch_info_feed("news")
        self.assertEqual(news_feed[0]["source_dept"], "")
        self.assertEqual(portal.fetch_hot_app_entrances()[0]["visitsCount"], 12500)
        self.assertEqual(portal.fetch_new_services()[0]["id"], "svc-001")
        self.assertEqual(portal.fetch_daily_service_ranking(), [])
        self.assertEqual(portal.fetch_my_tasks()["total"], 0)
        self.assertEqual(portal.fetch_my_applications()["total"], 0)
        self.assertEqual(portal.fetch_my_collections()["total"], 0)
        self.assertEqual(portal.fetch_app_entrances()[0]["name"], "本研教学管理与服务")
        self.assertEqual(portal.fetch_book_borrows()["total"], 1)

        xg = XuegongClient(self.base_url, "JSESSIONID=example-xg-placeholder")
        self.assertEqual(xg.fetch_profile()["XM"], "示例同学")
        self.assertEqual(len(xg.fetch_applications()), 1)
        self.assertEqual(len(xg.fetch_scholarship_history()), 1)
        self.assertEqual(len(xg.fetch_leave_records()), 1)

        hall = ServiceHallClient(self.base_url, "JSESSIONID=example-hall-placeholder")
        self.assertEqual(hall.list_services()["count"], 2)
        self.assertEqual(hall.fetch_pending_tasks()["count"], 1)

    def test_mobile_eas_client_and_hoa_preview(self) -> None:
        mobile = HitszEasMobileClient(self.base_url, cookie_header="route=example-route-placeholder")
        self.assertEqual(mobile.query_rsa_setting("Basic example-basic-placeholder")["code"], 0)
        self.assertEqual(mobile.fetch_rsa_key("Basic example-basic-placeholder")["CLIENT_RSA_MODULUS"], "10001")
        login = mobile.login_ldap("2026000001", "example-pass-placeholder", "Basic example-basic-placeholder")
        self.assertEqual(login["data"]["yhxm"], "示例同学")
        self.assertEqual(len(mobile.fetch_terms()), 2)
        self.assertEqual(len(mobile.fetch_weeks("2025-2026", "2")), 3)
        self.assertEqual(len(mobile.fetch_day_schedule("2026-03-09")), 2)
        self.assertEqual(mobile.fetch_schedule_overview("2026-03-09")[0]["RQ"], "2026-03-09")
        self.assertEqual(len(mobile.fetch_scores("2025-2026", "1")), 2)
        self.assertIn("xfj", mobile.fetch_gpa_summary())
        self.assertEqual(len(mobile.fetch_classroom_occupancy("2026-03-02", "T2")), 2)

        hoa = TeacherHoaClient(self.base_url, self.base_url)
        preview = hoa.preview_hoa_course("COMP1001", [{"op": "append", "section": "advice", "text": "示例"}])
        self.assertTrue(preview["result"]["valid"])

    def test_eas_reversible_writes_and_fuwu_hit(self) -> None:
        eas = HitszEasWebClient(
            self.base_url,
            "JSESSIONID=example-session-placeholder; route=example-route-placeholder",
        )
        self.assertEqual(eas.add_favorite("1803")["code"], 200)
        self.assertEqual(eas.remove_favorite("1803")["code"], 200)
        self.assertEqual(eas.add_schedule_item("示例日程", "示例内容", "2026-12-04 14:00:00", "04")["jg"], "1")
        self.assertEqual(eas.delete_schedule_item("rc-2026-0001")["jg"], "1")

        fuwu = FuwuHitClient(self.base_url, "SESSION=example-fuwu-placeholder", sign_key="example-sign-placeholder")
        self.assertEqual(fuwu.fetch_baseinfo()["name"], "示例同学")
        self.assertEqual(fuwu.list_sessions()["total"], 1)
        self.assertEqual(fuwu.list_tasks()["total"], 1)

        cas_center = CasPersonalCenterClient(
            self.base_url,
            "SESSION=example-cas-placeholder",
            referer_header="example-ref-placeholder",
        )
        self.assertEqual(cas_center.fetch_basic_info()["userAccount"], "2026000001")
        self.assertEqual(len(cas_center.fetch_latest_apps()), 2)
        self.assertFalse(cas_center.is_otp_bound())

        zsb = ZsbAdmissionsClient(self.base_url)
        self.assertEqual(len(zsb.fetch_years()), 2)
        self.assertEqual(zsb.fetch_provinces("nd-2026")[0]["dmz"], "44")
        self.assertEqual(zsb.fetch_enrollment_plans()[0]["zymc"], "计算机类")
        self.assertEqual(zsb.fetch_historical_scores()[0]["zdf"], 655)
        self.assertEqual(zsb.fetch_historical_score_summary("nd-2026", "44")[0]["zgf"], 674)

    def test_utsz_miniapp_and_sports_center(self) -> None:
        utsz = UtszMiniAppClient(self.base_url, "example-synjones-placeholder")
        cards = utsz.query_card()
        self.assertEqual(cards[0]["db_balance"], 12560)
        turnover = utsz.fetch_turnover(current=1, size=10, turnover_type="2", sort_fields="tranamt", sort_type="desc")
        self.assertEqual(turnover["total"], 1)
        self.assertEqual(len(utsz.fetch_turnover_types()), 5)
        self.assertAlmostEqual(utsz.fetch_turnover_count("2026-12-01", "2026-12-31")["expenses"], 142.5)
        daily = utsz.fetch_daily_spending("2026-12")
        self.assertAlmostEqual(daily["2026-12-01"], 28.5)
        self.assertEqual(utsz.fetch_notices()["total"], 1)
        self.assertEqual(utsz.fetch_unread_message_count(), 0)
        self.assertEqual(utsz.fetch_subscriptions()[0]["templateCode"], "user_ykt")
        utility = utsz.query_utility_balance(205, "example-bldg-06", "01", "0001")
        self.assertEqual(utility["surplusCharge"], "68.50")

        expired_utsz = UtszMiniAppClient(self.base_url, "expired-placeholder")
        with self.assertRaises(SessionExpiredError):
            expired_utsz.query_card()

        sports = UtszSportsCenterClient(self.base_url, "session=example-wtt-placeholder")
        projects = sports.list_projects()
        self.assertEqual(projects[0]["name"], "羽毛球(主馆)")
        self.assertEqual(projects[0]["openstatus"], 200)
        cal = sports.fetch_calendar(projects[0]["id"])
        self.assertEqual(cal[0]["issale"], 200)
        slices = sports.fetch_slices(projects[0]["id"], "2026-12-05")
        self.assertEqual(len(slices["placelist"]), 2)
        self.assertEqual(slices["slicelist"][0]["status"], 200)
        self.assertEqual(slices["slicelist"][1]["status"], 300)
        self.assertEqual(sports.list_admission_tickets(projects[0]["id"])["count"], 0)
        self.assertEqual(sports.list_sport_orders()["count"], 0)
        self.assertEqual(sports.list_coupons(), [])
        vips = sports.list_vip_members()
        self.assertEqual(vips[0]["balancepricey"], 50)

    def test_public_clients_and_timetable_golden_cases(self) -> None:
        wall = LibrarySmartWallClient(self.base_url)
        self.assertEqual(str(wall.fetch_people_stats("seed-1")["curInNum"]), "642")
        self.assertEqual(wall.fetch_room_nums("seed-2")["haveUse"], 14)

        pub = PublicCampusClient(self.base_url, self.base_url)
        lectures = pub.fetch_academic_lectures()
        self.assertEqual(len(lectures), 2)
        self.assertEqual(lectures[0]["title"], "示例学术前沿讲座")
        self.assertEqual(pub.fetch_youdu_download_info()["code"], 0)

        job = JobHitszClient(self.base_url)
        self.assertEqual(len(job.fetch_notices()), 2)
        self.assertEqual(job.fetch_recruitments("0")[0]["dwmc"], "示例科技有限公司")
        self.assertEqual(len(job.fetch_campus_talks_by_month("2026-10")["zczph"]), 1)

        srun = CampusNetSrunClient(self.base_url, self.base_url, "PHPSESSID_8800=example-srun-placeholder")
        self.assertEqual(srun.fetch_online_status()["online_ip"], "10.0.0.1")
        self.assertEqual(srun.fetch_challenge("2026000001")["res"], "ok")
        home_info = srun.fetch_self_service_devices()
        self.assertEqual(home_info["csrf_token"], "example-csrf-8800-placeholder")
        self.assertEqual(home_info["devices"][0]["id"], "990001")
        self.assertEqual(home_info["devices"][0]["user_mac"], "00:11:22:33:44:55")
        self.assertEqual(srun.kick_device("990001", "00:11:22:33:44:55", home_info["csrf_token"]), 302)

        agent = HitAgentClient(
            self.base_url,
            cookie_header="_csrf=example-csrf; x-csrf-token=example-hiagent-csrf-placeholder",
            csrf_token="example-hiagent-csrf-placeholder",
        )
        cfg = agent.fetch_platform_config()
        self.assertEqual(cfg["Env"]["DEFAULT_TENANT"], "dev")
        self.assertEqual(agent.check_login(), {})
        self.assertTrue(agent.check_force_sso("dev"))
        self.assertEqual(agent.list_tenant_idps("dev")[0]["Name"], "cas-sso")
        self.assertIn("ids.hit.edu.cn", agent.initiate_cas_login())
        self.assertEqual(agent.fetch_self_info()["RoleName"], "TenantVisitor")
        self.assertEqual(agent.create_personal_workspace(), "personal-user-example-0001")
        self.assertEqual(agent.fetch_aigw_token(), "example-aigw-jwt-placeholder")
        self.assertEqual(len(agent.list_app_categories()), 4)
        self.assertEqual(agent.list_app_center()["Total"], 2)
        self.assertEqual(agent.fetch_app_detail("app-example-001")["ChatConfigInfo"]["ModelName"], "Doubao-Seed-2-0-mini")

        ykt = RainClassroomClient(self.base_url)
        self.assertEqual(ykt.fetch_university_info()["university_id"], 2734)
        self.assertFalse(ykt.fetch_user_basic_info()["login_status"])
        self.assertEqual(len(ykt.list_micro_pages()), 2)
        self.assertEqual(len(ykt.fetch_classify_list()["term_list"]), 3)
        self.assertEqual(ykt.list_products()["count"], 87)
        self.assertEqual(ykt.fetch_product_basic_info("hitsz-EXAMPLE0000001")["course_id"], 1000001)
        self.assertEqual(ykt.list_product_classrooms("hitsz-EXAMPLE0000001")[0]["classroom_id"], 4000001)
        detail = ykt.fetch_course_detail(4000001)
        self.assertEqual(detail["basic_data"]["credit"], 5.0)
        self.assertEqual(ykt.fetch_sku_pay_detail(4000001, "hitsz-EXAMPLE0000001")["sku_info"][0]["price"], 0)
        play = ykt.fetch_open_video_playurl(detail["basic_data"]["trailer"])
        self.assertEqual(play["group"], "ali")
        self.assertTrue(play["playurl"]["sources"]["quality20"][0].startswith("https://"))

        bdm = BadmintonBookingClient(
            self.base_url,
            '{"value":"example-dxcdp-token-placeholder","expire":1999999999999}',
        )
        courts = bdm.list_courts()
        self.assertEqual(len(courts), 2)
        self.assertEqual(courts[0]["bdmName"], "1号羽毛球场")
        self.assertEqual(bdm.fetch_user_info()["zgh"], "2026000001")
        days = bdm.fetch_optional_times(courts[0]["id"])
        self.assertTrue(is_badminton_slot_available(days[0], 8))
        self.assertFalse(is_badminton_slot_available(days[0], 9))   # occupied
        self.assertFalse(is_badminton_slot_available(days[0], 12))  # timeBlock 12:00-14:00
        self.assertFalse(is_badminton_slot_available(days[0], 18))  # overlaps 18:30-20:00
        self.assertFalse(is_badminton_slot_available(days[0], 19))  # overlaps 18:30-20:00
        self.assertTrue(is_badminton_slot_available(days[0], 20))
        self.assertEqual(list_available_badminton_slots(days[1]), [])
        with self.assertRaises(SessionExpiredError):
            BadmintonBookingClient(self.base_url, "expired-placeholder").list_courts()

        for case in _MockCampusHandler.fixtures["timetable_edges"]["weekCases"]:
            with self.subTest(case=case["name"]):
                self.assertEqual(parse_eas_weeks(case["raw"]), case["expected"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
