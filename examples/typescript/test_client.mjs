import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  BadmintonBookingClient,
  CampusCardClient,
  CampusNetSrunClient,
  CasPersonalCenterClient,
  FuwuHitClient,
  GeniusTaClient,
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
  isBadmintonSlotAvailable,
  listAvailableBadmintonSlots,
  parseEasWeeks,
} from "./hitszCampusApi.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const fixturesDir = path.resolve(__dirname, "../../fixtures");

function loadFixture(name) {
  return JSON.parse(fs.readFileSync(path.join(fixturesDir, name), "utf8"));
}

const fixtures = {
  easProfile: loadFixture("eas-profile.json"),
  easTerms: loadFixture("eas-terms.json"),
  easTimetable: loadFixture("eas-timetable-web.json"),
  easGpaWeb: loadFixture("eas-gpa-web.json"),
  easCredits: loadFixture("eas-credits.json"),
  easCalendarWeb: loadFixture("eas-calendar-web.json"),
  easExamsWeb: loadFixture("eas-exams-web.json"),
  easMobile: loadFixture("eas-mobile-snapshot.json"),
  easFavRc: loadFixture("eas-favorites-and-schedule.json"),
  fuwuHit: loadFixture("fuwu-hit-snapshot.json"),
  casCenter: loadFixture("cas-personal-center.json"),
  zsb: loadFixture("zsb-admissions.json"),
  easScores: loadFixture("eas-scores.json"),
  easClassrooms: loadFixture("eas-classrooms.json"),
  hoaPreview: loadFixture("hoa-preview.json"),
  cardSummary: loadFixture("campus-card-summary.json"),
  cardTx: loadFixture("campus-card-transactions.json"),
  portalInfo: loadFixture("portal-info-and-apps.json"),
  xuegong: loadFixture("xuegong-snapshot.json"),
  ihitsz: loadFixture("ihitsz-services.json"),
  grader: loadFixture("grader-snapshot.json"),
  geniusta: loadFixture("geniusta-snapshot.json"),
  teacherHoa: loadFixture("teacher-hoa-search.json"),
  utszCard: loadFixture("utsz-campus-card-miniapp.json"),
  utszUtility: loadFixture("utsz-utility-and-water.json"),
  utszSports: loadFixture("utsz-sports-center.json"),
  smartwall: loadFixture("library-smartwall.json"),
  timetableEdges: loadFixture("eas-timetable-edge-cases.json"),
  jobHitsz: loadFixture("job-hitsz-public.json"),
  campusNetSrun: loadFixture("campus-net-srun.json"),
  agentHit: loadFixture("agent-hit-public.json"),
  agentHitAuth: loadFixture("agent-hit-authenticated.json"),
  courseYkt: loadFixture("course-yuketang-snapshot.json"),
  dxcdpBadminton: loadFixture("dxcdp-badminton-booking.json"),
  easBysj: loadFixture("eas-graduation-thesis.json"),
  easWorkflow: loadFixture("eas-workflow-approval.json"),
  easCatalog: loadFixture("eas-catalog-and-lottery.json"),
};

function sendJson(res, status, data) {
  const raw = JSON.stringify(data);
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  res.end(raw);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://127.0.0.1");
  const p = url.pathname;

  if (req.method === "POST") {
    let body = "";
    req.setEncoding("utf8");
    req.on("data", (chunk) => {
      body += chunk;
    });
    req.on("end", () => {
      if (p === "/wrong-channel/UserManager/queryxsxx") {
        res.writeHead(302, { Location: "https://ids.hit.edu.cn/authserver/login" });
        res.end();
        return;
      }
      if (p === "/UserManager/queryxsxx") {
        const cookieVal = String(req.headers.cookie ?? "");
        if (!cookieVal.includes("JSESSIONID=example-session-placeholder") && !cookieVal.includes("SESSION=example-session-placeholder")) {
          res.writeHead(302, { Location: "https://ids.hit.edu.cn/authserver/login" });
          res.end();
          return;
        }
        return sendJson(res, 200, fixtures.easProfile);
      }
      if (p === "/component/queryxnxqlist") {
        return sendJson(res, 404, { error: "not found", detail: "deprecated on live jw.hitsz.edu.cn" });
      }
      if (p === "/component/queryxnxqdata") {
        if (String(req.headers.cookie ?? "").includes("fallback-xnxq=1")) {
          return sendJson(res, 404, { error: "not found" });
        }
        return sendJson(res, 200, fixtures.easTerms);
      }
      if (p === "/component/queryXnxq") return sendJson(res, 200, fixtures.easTerms);
      if (p === "/xszykb/queryxszykbzong") return sendJson(res, 200, fixtures.easTimetable);
      if (p === "/cjgl/grcjcx/getgpa") return sendJson(res, 200, fixtures.easGpaWeb.gpa);
      if (p === "/cjgl/cjzhtjcx/cjcx/queryBxkqk") return sendJson(res, 200, fixtures.easGpaWeb.requiredProgress);
      if (p === "/cjgl/cjzhtjcx/cjcx/queryXflbyq1") return sendJson(res, 200, fixtures.easCredits);
      if (p === "/cjgl/cjzhtjcx/cjcx/queryMkyq") return sendJson(res, 200, fixtures.easCredits);
      if (p === "/cjgl/cjzhtjcx/cjcx/queryFaKzkc") return sendJson(res, 200, fixtures.easCredits);
      if (p === "/Xiaoli/queryMonthList") return sendJson(res, 200, fixtures.easCalendarWeb.monthList);
      if (p === "/kscxtj/queryXsksByxhList") return sendJson(res, 200, fixtures.easExamsWeb);
      if (p === "/component/shouCang") return sendJson(res, 200, fixtures.easFavRc.favoritesAdd);
      if (p === "/component/qxshouCang") return sendJson(res, 200, fixtures.easFavRc.favoritesRemove);
      if (p === "/component/rcxxAdd") return sendJson(res, 200, fixtures.easFavRc.scheduleAdd);
      if (p === "/component/rcxxdel") return sendJson(res, 200, fixtures.easFavRc.scheduleDelete);
      if (p === "/center/getjbxx") return sendJson(res, 200, fixtures.xuegong.profile);
      if (p === "/center/getwdsq") return sendJson(res, 200, fixtures.xuegong.applications);
      if (p === "/xs/jxjsqls/getjxjls") return sendJson(res, 200, fixtures.xuegong.scholarships);
      if (p === "/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl") return sendJson(res, 200, fixtures.xuegong.leaveRecords);
      if (p === "/service/a/service/center/list") return sendJson(res, 200, fixtures.ihitsz.catalog);
      if (p === "/component/queryApplicationSetting/rsa") return sendJson(res, 200, fixtures.easMobile.rsaSetting);
      if (p === "/c_raskey") return sendJson(res, 200, fixtures.easMobile.rsaKey);
      if (p === "/authentication/ldap") return sendJson(res, 200, fixtures.easMobile.login);
      if (p === "/app/commapp/queryxnxqlist") {
        if (req.headers.authorization !== "bearer example-access-placeholder") {
          return sendJson(res, 401, { error: "unauthorized" });
        }
        return sendJson(res, 200, fixtures.easTerms);
      }
      if (p === "/app/commapp/queryzclistbyxnxq") return sendJson(res, 200, fixtures.easMobile.weeks);
      if (p === "/app/kbrcbyapp/querykbrcbyday") return sendJson(res, 200, fixtures.easMobile.daySchedule);
      if (p === "/app/kbrcbyapp/querykbrczong") return sendJson(res, 200, fixtures.easMobile.scheduleOverview);
      if (p === "/app/cjgl/xscjList") return sendJson(res, 200, fixtures.easScores.scores);
      if (p === "/app/cjgl/xfj") return sendJson(res, 200, fixtures.easScores.summary);
      if (p === "/app/kbrcbyapp/querycdzyxx") return sendJson(res, 200, fixtures.easClassrooms.occupancy);
      if (p === "/v1/course:preview") return sendJson(res, 200, fixtures.hoaPreview);
      if (p === "/personalInfo/UserData/identity/basicInfo") return sendJson(res, 200, fixtures.casCenter.basicInfo);
      if (p === "/personalInfo/otpToken/isBind") return sendJson(res, 200, fixtures.casCenter.otpIsBind);
      if (p === "/zs_common/bkzn/ndDmx") return sendJson(res, 200, fixtures.zsb.years);
      if (p === "/zs_common/bkzn/creatZsjhArea") return sendJson(res, 200, fixtures.zsb.plans);
      if (p === "/zs_common/bkzn/creatLnfsArea") return sendJson(res, 200, fixtures.zsb.scores);
      if (p === "/zhxy-szxszyfzpt/listTzgg") return sendJson(res, 200, fixtures.jobHitsz.notices);
      if (p === "/zhxy-szxszyfzpt/listZpxx") return sendJson(res, 200, fixtures.jobHitsz.recruitments);
      if (p === "/zhxy-szxszyfzpt/listZczphxx") return sendJson(res, 200, fixtures.jobHitsz.campusTalksMonth);
      if (p === "/home/delete") {
        res.writeHead(302, { Location: "/home" });
        res.end();
        return;
      }
      if (p === "/api/iam") {
        const act = url.searchParams.get("Action") ?? "";
        if (act === "CheckForceSSO") return sendJson(res, 200, fixtures.agentHit.checkForceSso);
        if (act === "ListTenantIDP") return sendJson(res, 200, fixtures.agentHit.listTenantIdp);
        if (act === "GetSelfInfo") return sendJson(res, 200, fixtures.agentHitAuth.selfInfo);
        if (act === "CreatePersonalWorkspace") return sendJson(res, 200, fixtures.agentHitAuth.personalWorkspace);
      }
      if (p === "/api/auth/login") return sendJson(res, 201, fixtures.agentHitAuth.authLoginCas);
      if (p === "/api/bypass/app/aigw/v1/token") return sendJson(res, 200, fixtures.agentHitAuth.aigwToken);
      if (p === "/api/app") {
        const act = url.searchParams.get("Action") ?? "";
        if (act === "ListAppCenterCategory") return sendJson(res, 200, fixtures.agentHitAuth.categories);
        if (act === "ListAppCenter") return sendJson(res, 200, fixtures.agentHitAuth.appCenterList);
        if (act === "GetAppCenterDetail") return sendJson(res, 200, fixtures.agentHitAuth.appCenterDetail);
      }
      if (p === "/mooc-api/v1/lms/get_product_list/") return sendJson(res, 200, fixtures.courseYkt.product_list);
      if (p === "/bysjcomponent/queryBynfxs") return sendJson(res, 200, fixtures.easBysj.batchWindows);
      if (p === "/bysj/xsxdstm/queryXssq") return sendJson(res, 200, fixtures.easBysj.studentApplications);
      if (p === "/bysj/xsxdstm/querydsListByyhyx") return sendJson(res, 200, fixtures.easBysj.topicSearch);
      if (p === "/bysj/sygc/queryDssq") return sendJson(res, 200, fixtures.easBysj.topicDetail);
      if (p === "/bysj/xsxdstm/queryDsOne") return sendJson(res, 200, fixtures.easBysj.advisorProfile);
      if (p === "/gzlshywlc/queryShywlcShck") {
        if (body.includes("DRAFT_ONLY")) {
          return sendJson(res, 200, fixtures.easWorkflow.preSubmitEmptyResponse);
        }
        return sendJson(res, 200, fixtures.easWorkflow.submittedTimelineResponse);
      }
      if (p === "/cjgl/grcjcx/bkcxbjList") return sendJson(res, 200, fixtures.easScores.retakeFlags);
      if (p === "/cjgl/grcjcx/qzcjcx") return sendJson(res, 200, fixtures.easScores.midtermScores);
      if (p === "/kck/kcxxwh/queryKcxxwhList") return sendJson(res, 200, fixtures.easCatalog.courseCatalog);
      if (p === "/Xsxkcq/queryCqjgcxList") return sendJson(res, 200, fixtures.easCatalog.lotteryResultsSample);
      if (p === "/zs_common/bkzn/szsDmxBylnfs") return sendJson(res, 200, fixtures.zsb.provinces);
      if (p === "/zs_common/bkzn/listLnfsTc") return sendJson(res, 200, fixtures.zsb.scores);
      if (p === "/v1/courses:search") return sendJson(res, 200, fixtures.teacherHoa.hoaSearch);
      if (p === "/charge/feeitem/getThirdData") return sendJson(res, 200, fixtures.utszUtility.utilityBalanceIec);
      if (p === "/m/api/vip/member/list") return sendJson(res, 200, fixtures.utszSports.vipMemberList);
      if (p === "/m/api/sport/order/list") return sendJson(res, 200, fixtures.utszSports.sportOrderList);
      return sendJson(res, 404, { error: "not found" });
    });
    return;
  }

  if (p === "/portal-api/index/getBillSummaryBySno") {
    if (req.headers.token !== "example-portal-session-placeholder") {
      return sendJson(res, 200, { code: 500, msg: "参数缺失" });
    }
    return sendJson(res, 200, fixtures.cardSummary.balance);
  }
  if (p === "/portal-api/index/getBillDetailList") return sendJson(res, 200, fixtures.cardTx);
  if (p === "/portal-api/info/workNotice") return sendJson(res, 200, fixtures.portalInfo.workNotice);
  if (p === "/portal-api/info/news") return sendJson(res, 200, fixtures.portalInfo.news);
  if (p === "/portal-api/index/getAppEntrances") return sendJson(res, 200, fixtures.portalInfo.appEntrances);
  if (p === "/portal-api/index/getHotAppEntrances") return sendJson(res, 200, fixtures.portalInfo.hotAppEntrances);
  if (p === "/portal-api/service/new/s") return sendJson(res, 200, fixtures.portalInfo.newServices);
  if (p === "/portal-api/service/ranking/day") return sendJson(res, 200, fixtures.portalInfo.dailyServiceRankingEmpty);
  if (p === "/portal-api/personal/myTask") return sendJson(res, 200, fixtures.portalInfo.myTask);
  if (p === "/portal-api/personal/myApply") return sendJson(res, 200, fixtures.portalInfo.myApply);
  if (p === "/portal-api/collect/mycollect") return sendJson(res, 200, fixtures.portalInfo.myCollect);
  if (p === "/portal-api/index/getBookDetailList") return sendJson(res, 200, fixtures.portalInfo.bookBorrows);
  if (p === "/service/a/person/task/need") return sendJson(res, 200, fixtures.ihitsz.pendingTasks);
  if (p === "/site/user/baseinfo") return sendJson(res, 200, fixtures.fuwuHit.baseinfo);
  if (p === "/site/session/list") return sendJson(res, 200, fixtures.fuwuHit.sessions);
  if (p === "/site/task/list") return sendJson(res, 200, fixtures.fuwuHit.tasks);
  if (p === "/personalInfo/UserData/identity/latestAccessApps") return sendJson(res, 200, fixtures.casCenter.latestAccessApps);
  if (p === "/api/auth/current_user/") {
    if (req.headers.cookie !== "sessionid=example-grader-placeholder") {
      res.writeHead(302, { Location: "https://ids.hit.edu.cn/authserver/login" });
      res.end();
      return;
    }
    return sendJson(res, 200, fixtures.grader.currentUser);
  }
  if (p === "/api/courses/") return sendJson(res, 200, fixtures.grader.courses);
  if (p === "/api/assignments/") {
    const cid = url.searchParams.get("course") ?? "";
    return sendJson(res, 200, fixtures.grader.assignmentsByCourse[cid] ?? []);
  }
  if (p === "/api/submissions/") return sendJson(res, 200, fixtures.grader.submissions);
  if (p === "/api/v1/courses") {
    if (req.headers["x-geniusta-session"] !== "sess_example_001") {
      return sendJson(res, 401, { message: "unauthorized" });
    }
    return sendJson(res, 200, fixtures.geniusta.courses);
  }
  if (p === "/api/v1/courses/crs_os_2026/assignments") {
    return sendJson(res, 200, fixtures.geniusta.assignmentsByCourse.crs_os_2026);
  }
  if (p === "/hompage/findTeachersByName.do") {
    return sendJson(res, 200, fixtures.teacherHoa.teacherSearch);
  }
  if (p === "/cgi-bin/rad_user_info") {
    res.writeHead(200, { "Content-Type": "application/javascript; charset=utf-8" });
    res.end(fixtures.campusNetSrun.radUserInfoJsonp);
    return;
  }
  if (p === "/cgi-bin/get_challenge") {
    res.writeHead(200, { "Content-Type": "application/javascript; charset=utf-8" });
    res.end(fixtures.campusNetSrun.getChallengeJsonp);
    return;
  }
  if (p === "/home") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(fixtures.campusNetSrun.selfServiceHomeHtml);
    return;
  }
  if (p === "/api/platform/config") {
    if (req.headers["x-csrf-token"] !== "example-hiagent-csrf-placeholder") {
      return sendJson(res, 403, { code: "EBADCSRFTOKEN", message: "invalid csrf token" });
    }
    return sendJson(res, 200, fixtures.agentHit.platformConfig);
  }
  if (p === "/api/auth/checkLogin") {
    return sendJson(res, 200, fixtures.agentHit.checkLoginAnonymous);
  }
  if (p === "/berserker-app/ykt/tsm/queryCard") {
    if (req.headers["synjones-auth"] !== "bearer example-synjones-placeholder") {
      return sendJson(res, 401, { code: 401, msg: "unauthorized" });
    }
    return sendJson(res, 200, fixtures.utszCard.queryCard);
  }
  if (p === "/berserker-search/search/personal/turnover") {
    return sendJson(res, 200, fixtures.utszCard.turnover);
  }
  if (p === "/berserker-search/search/turnoverType") {
    return sendJson(res, 200, fixtures.utszCard.turnoverType);
  }
  if (p === "/berserker-search/statistics/turnover/count") {
    return sendJson(res, 200, fixtures.utszCard.turnoverCount);
  }
  if (p === "/berserker-search/statistics/turnover/sum/user") {
    return sendJson(res, 200, fixtures.utszCard.turnoverDailySum);
  }
  if (p === "/berserker-app/notice/page") {
    return sendJson(res, 200, fixtures.utszCard.noticePage);
  }
  if (p === "/berserker-app/message/getMessageUnReadAmount") {
    return sendJson(res, 200, fixtures.utszCard.unreadAmount);
  }
  if (p === "/berserker-message/subscribe/user") {
    return sendJson(res, 200, fixtures.utszCard.subscribeUser);
  }
  if (p === "/m/api/sport/project/list") return sendJson(res, 200, fixtures.utszSports.projectList);
  if (p === "/m/api/sport/calendar/list") return sendJson(res, 200, fixtures.utszSports.calendarList);
  if (p === "/m/api/sport/slice/list") return sendJson(res, 200, fixtures.utszSports.sliceList);
  if (p === "/m/api/admission/ticket/list") return sendJson(res, 200, fixtures.utszSports.admissionTicketList);
  if (p === "/m/api/coupon/record/list") return sendJson(res, 200, fixtures.utszSports.couponRecordList);
  if (p === "/smart-walls/peoples") return sendJson(res, 200, fixtures.smartwall.peoples);
  if (p === "/smart-walls/room-nums") return sendJson(res, 200, fixtures.smartwall.roomNums);
  if (p === "/news/jzlt/list.htm") {
    const html =
      '<ul><li><a href="/news/2026/1204/c15a00001/page.htm">示例学术前沿讲座</a></li>' +
      '<li><a href="/news/2026/1202/c15a00002/page.htm"><span>示例跨学科论坛</span></a></li></ul>';
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(html);
    return;
  }
  if (p === "/userportal/downloadshare_info") {
    return sendJson(res, 200, { code: 0, entName: "示例校区", serverInfo: { host: "youdu.example.edu.cn" } });
  }
  if (p === "/edu_admin/get_custom_university_info/") return sendJson(res, 200, fixtures.courseYkt.university_info);
  if (p === "/edu_admin/get_user_basic_info/") return sendJson(res, 200, fixtures.courseYkt.user_basic_info_unauthenticated);
  if (p === "/c27/api/v1/home_page_management/micro_page/lists/") return sendJson(res, 200, fixtures.courseYkt.micro_pages);
  if (p === "/mooc-api/v1/lms/get_classify_list/") return sendJson(res, 200, fixtures.courseYkt.classify_list);
  if (p === "/mooc-api/v1/lms/product/get_product_basic_info/") return sendJson(res, 200, fixtures.courseYkt.product_basic_info);
  if (p === "/mooc-api/v1/lms/product/classroom_list/") return sendJson(res, 200, fixtures.courseYkt.classroom_list);
  if (p === "/mooc-api/v1/lms/product/get_course_detail/") return sendJson(res, 200, fixtures.courseYkt.course_detail);
  if (p === "/mooc-api/v1/lms/product/sku_pay_detail/") return sendJson(res, 200, fixtures.courseYkt.sku_pay_detail);
  if (p === "/api/open/audiovideo/playurl") return sendJson(res, 200, fixtures.courseYkt.video_playurl);
  if (p === "/api/dspBdmResource/list" || p === "/api/system/getUserInfo" || p === "/api/dspApproveApplyBdm/getOptionalTime") {
    if (req.headers.token !== "example-dxcdp-token-placeholder") {
      return sendJson(res, 200, fixtures.dxcdpBadminton.unauthenticatedError);
    }
    if (p === "/api/dspBdmResource/list") return sendJson(res, 200, fixtures.dxcdpBadminton.courts);
    if (p === "/api/system/getUserInfo") return sendJson(res, 200, fixtures.dxcdpBadminton.userInfo);
    return sendJson(res, 200, fixtures.dxcdpBadminton.optionalTimes);
  }
  return sendJson(res, 404, { error: "not found" });
});

await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const { port } = server.address();
const baseUrl = `http://127.0.0.1:${port}`;

try {
  // 1. EAS Web
  const eas = new HitszEasWebClient(
    baseUrl,
    "SESSION=example-session-placeholder",
  );
  const profile = await eas.fetchProfile();
  assert.equal(profile.XM, "示例同学");
  const easChannelFallback = new HitszEasWebClient(
    `${baseUrl}/wrong-channel`,
    "SESSION=example-session-placeholder",
    baseUrl,
  );
  assert.equal((await easChannelFallback.fetchProfile()).XM, "示例同学");
  assert.equal(easChannelFallback.baseUrl, baseUrl);
  const terms = await eas.fetchTerms();
  assert.equal(terms.length, 2);
  const easFallback = new HitszEasWebClient(baseUrl, "SESSION=example-session-placeholder; fallback-xnxq=1");
  assert.equal((await easFallback.fetchTerms()).length, 2);
  const courses = await eas.fetchTimetable("2025-2026", "2");
  assert.equal(courses.length, 2);
  assert.equal(courses[0].name, "高等数学（上）");
  assert.equal(courses[0].weeks.length, 16);
  assert.deepEqual(courses[1].weeks, [1, 3, 5, 7, 9, 11, 13, 15]);

  const expiredEas = new HitszEasWebClient(baseUrl, "JSESSIONID=expired-placeholder");
  await assert.rejects(() => expiredEas.fetchProfile(), SessionExpiredError);

  // 2. Campus Card & Library Signers
  const card = new CampusCardClient(baseUrl, "example-portal-session-placeholder");
  assert.equal(await card.fetchBalanceCents(), 12580);
  const tx = await card.fetchTransactions(1, 20);
  assert.equal(tx.total, 2);

  const swUrl = LibrarySmartWallSigner.signedUrl("https://www.utszlib.edu.cn/smart-wall_api", "smart-walls/peoples", "seed-1");
  assert.match(swUrl, /lang=zh_CN&nonce=[0-9a-f]{32}&signature=[0-9a-f]{32}$/);

  const podUrl = SilentPodSigner.signedUrl(
    "https://www.utszlib.edu.cn/space-reservation-fg/x-space-reservation-api",
    "web/spaces",
    [["selectedDate", "2026-03-16"]],
    "0123456789abcdef0123456789abcdef",
    "fedcba9876543210fedcba9876543210",
  );
  assert.match(podUrl, /signature=[0-9a-f]{32}$/);

  // 3. Grader & GeniusTA
  const grader = new GraderClient(baseUrl, "example-grader-placeholder");
  const graderSnap = await grader.fetchSnapshot();
  assert.equal(graderSnap.user.real_name, "示例同学");
  assert.equal(graderSnap.assignments.find((a) => a.id === 3001).submitted, true);
  assert.equal(graderSnap.assignments.find((a) => a.id === 3002).submitted, false);
  assert.equal(graderSnap.assignments.find((a) => a.id === 3001).submissionStatus, "graded");
  assert.equal(graderSnap.assignments.find((a) => a.id === 3002).submissionStatus, "not_submitted");
  assert.equal(GraderClient.normalizeStatus(0), "ungraded");
  assert.equal(GraderClient.normalizeStatus(1), "graded");

  const gta = new GeniusTaClient(baseUrl, "sess_example_001", "example-gta-placeholder");
  const gtaItems = await gta.fetchAssignments();
  assert.equal(gtaItems.length, 2);
  assert.equal(gtaItems.find((i) => i.id === "asg_lab1_001").dueDate, "2026-04-15T23:59:00+08:00");
  assert.equal(gtaItems.find((i) => i.id === "asg_lab2_002").dueDate, null);

  // 4. Teacher & HOA
  const teacherHoa = new TeacherHoaClient(baseUrl, baseUrl);
  const teachers = await teacherHoa.searchTeachers("王示例");
  assert.equal(teachers[0].userName, "王示例");
  const hoa = await teacherHoa.searchHoaCourses("数据结构");
  assert.equal(hoa[0].code, "COMP1001");

  // 5. Expanded EAS, Portal Info, Xuegong & Service Hall
  const gpa = await eas.fetchGpa();
  assert.equal(gpa.GPA, 3.85);
  const reqProgress = await eas.fetchRequiredCreditProgress({ pylx: "1", pyfah: "FA2026CS01", xh: "2026000001" });
  assert.equal(reqProgress.yqmsxf.YQXF, "160.0");
  const creditCategories = await eas.fetchCreditCategoryRequirements({ pylx: "1", pyfah: "FA2026CS01", xh: "2026000001" });
  assert.equal(creditCategories.length, 2);
  assert.equal(creditCategories[0].kclbdm, "GGJC");
  const creditModules = await eas.fetchCreditModuleRequirements({ pylx: "1", pyfah: "FA2026CS01", xh: "2026000001" });
  assert.equal(creditModules.length, 2);
  assert.equal(creditModules[0].mkdm, "MK-CS-SYS");
  const planCourses = await eas.fetchCreditPlanCourses({ pylx: "1", pyfah: "FA2026CS01", xh: "2026000001" });
  assert.equal(planCourses.length, 2);
  assert.equal(planCourses[0].kcdm, "COMP2026");
  const calendarMonths = await eas.fetchCalendarMonths("2025-2026", "2");
  assert.equal(calendarMonths.length, 2);
  assert.equal(calendarMonths[0].yf, "2026-02");
  const exams = await eas.fetchExams("2025-2026", "2");
  assert.equal(exams.length, 2);

  const bysjWindows = await eas.fetchGraduationWindows();
  assert.equal(bysjWindows[0].bynf, "2028");
  assert.equal(bysjWindows[0].xtsqsfkf, "1");
  assert.deepEqual(await eas.fetchGraduationApplications("2028"), []);
  const bysjTopics = await eas.searchGraduationTopics({ bynf: "2028", jsxm: "王示例" });
  assert.equal(bysjTopics.total, 2);
  const bysjDetail = await eas.fetchGraduationTopicDetail(bysjTopics.list[0].BYSJ_DSTMSQB_ID);
  assert.equal(bysjDetail.lwyjfx1, "操作系统");
  const bysjAdvisor = await eas.fetchGraduationAdvisorProfile("2026000099");
  assert.equal(bysjAdvisor.jsxm, "王示例");
  assert.equal(bysjAdvisor.yxdm, "计算机科学与技术学院");
  const wfEmpty = await eas.fetchWorkflowApprovalTimeline("XSDSXTB", "DRAFT_ONLY");
  assert.equal(wfEmpty.gzlShywlcslModelOne, null);
  assert.deepEqual(wfEmpty.gzlShywlcjdModelList, []);
  const wfSubmitted = await eas.fetchWorkflowApprovalTimeline("XSDSXTB", "EXAMPLEBYSJAPPLY0000000000000001");
  assert.equal(wfSubmitted.gzlShywlcslModelOne.dshjddm, "2");
  assert.equal(wfSubmitted.gzlShywlcslModelOne.dshjdmc, "新导师审核");
  assert.equal(wfSubmitted.gzlShywlcjdModelList.length, 2);
  const retakeFlags = await eas.fetchRetakeFlags();
  assert.equal(retakeFlags.length, 3);
  assert.equal(retakeFlags[0].DM, "0");
  const midterm = await eas.fetchMidtermScores({ xn: "2025-2026", xq: "2" });
  assert.equal(midterm.total, 1);
  const catalog = await eas.searchCourseCatalog({ kcmc: "数据结构" });
  assert.equal(catalog.total, 2);
  const lottery = await eas.fetchLotteryResults("2025-2026", "2");
  assert.equal(lottery[0].cqzt, "中签");
  assert.equal(exams[0].ZWH, "18");

  assert.equal((await card.fetchWorkNotices()).length, 2);
  const workFeed = await card.fetchInfoFeed("workNotice");
  assert.equal(workFeed[0].sourceDept, "教务部");
  assert.ok(workFeed[0].url.startsWith("http://"));
  const newsFeed = await card.fetchInfoFeed("news");
  assert.equal(newsFeed[0].sourceDept, "");
  assert.equal((await card.fetchHotAppEntrances())[0].visitsCount, 12500);
  assert.equal((await card.fetchNewServices())[0].id, "svc-001");
  assert.deepEqual(await card.fetchDailyServiceRanking(), []);
  assert.equal((await card.fetchMyTasks()).total, 0);
  assert.equal((await card.fetchMyApplications()).total, 0);
  assert.equal((await card.fetchMyCollections()).total, 0);
  assert.equal((await card.fetchAppEntrances())[0].name, "本研教学管理与服务");
  assert.equal((await card.fetchBookBorrows()).total, 1);

  const xg = new XuegongClient(baseUrl, "JSESSIONID=example-xg-placeholder");
  assert.equal((await xg.fetchProfile()).XM, "示例同学");
  assert.equal((await xg.fetchApplications()).length, 1);
  assert.equal((await xg.fetchScholarshipHistory()).length, 1);
  assert.equal((await xg.fetchLeaveRecords()).length, 1);

  const hall = new ServiceHallClient(baseUrl, "JSESSIONID=example-hall-placeholder");
  assert.equal((await hall.listServices()).count, 2);
  assert.equal((await hall.fetchPendingTasks()).count, 1);

  // 6. Mobile EAS & HOA Preview
  const mobile = new HitszEasMobileClient(baseUrl, "", "route=example-route-placeholder");
  assert.equal((await mobile.queryRsaSetting("Basic example-basic-placeholder")).code, 0);
  assert.equal((await mobile.fetchRsaKey("Basic example-basic-placeholder")).CLIENT_RSA_MODULUS, "10001");
  const login = await mobile.loginLdap("2026000001", "example-pass-placeholder", "Basic example-basic-placeholder");
  assert.equal(login.data.yhxm, "示例同学");
  assert.equal((await mobile.fetchTerms()).length, 2);
  assert.equal((await mobile.fetchWeeks("2025-2026", "2")).length, 3);
  assert.equal((await mobile.fetchDaySchedule("2026-03-09")).length, 2);
  assert.equal((await mobile.fetchScheduleOverview("2026-03-09"))[0].RQ, "2026-03-09");
  assert.equal((await mobile.fetchScores("2025-2026", "1")).length, 2);
  assert.ok((await mobile.fetchGpaSummary()).xfj);
  assert.equal((await mobile.fetchClassroomOccupancy("2026-03-02", "T2")).length, 2);

  const preview = await teacherHoa.previewHoaCourse("COMP1001", [{ op: "append", section: "advice", text: "示例" }]);
  assert.equal(preview.result.valid, true);

  // 7. EAS Reversible Writes & FuwuHit
  assert.equal((await eas.addFavorite("1803")).code, 200);
  assert.equal((await eas.removeFavorite("1803")).code, 200);
  assert.equal((await eas.addScheduleItem("示例日程", "示例内容", "2026-12-04 14:00:00", "04")).jg, "1");
  assert.equal((await eas.deleteScheduleItem("rc-2026-0001")).jg, "1");

  const fuwu = new FuwuHitClient(baseUrl, "SESSION=example-fuwu-placeholder", "example-sign-placeholder");
  assert.equal((await fuwu.fetchBaseinfo()).name, "示例同学");
  assert.equal((await fuwu.listSessions()).total, 1);
  assert.equal((await fuwu.listTasks()).total, 1);

  const casCenter = new CasPersonalCenterClient(baseUrl, "SESSION=example-cas-placeholder", "example-ref-placeholder");
  assert.equal((await casCenter.fetchBasicInfo()).userAccount, "2026000001");
  assert.equal((await casCenter.fetchLatestApps()).length, 2);
  assert.equal(await casCenter.isOtpBound(), false);

  const zsb = new ZsbAdmissionsClient(baseUrl);
  assert.equal((await zsb.fetchYears()).length, 2);
  assert.equal((await zsb.fetchProvinces("nd-2026"))[0].dmz, "44");
  assert.equal((await zsb.fetchEnrollmentPlans())[0].zymc, "计算机类");
  assert.equal((await zsb.fetchHistoricalScores())[0].zdf, 655);
  assert.equal((await zsb.fetchHistoricalScoreSummary("nd-2026", "44"))[0].zgf, 674);

  // 8. UTSZ WeChat Mini Program & Sports Center
  const utsz = new UtszMiniAppClient(baseUrl, "example-synjones-placeholder");
  assert.equal((await utsz.queryCard())[0].db_balance, 12560);
  assert.equal((await utsz.fetchTurnover(1, 10, { type: "2", sortFields: "tranamt", sortType: "desc" })).total, 1);
  assert.equal((await utsz.fetchTurnoverTypes()).length, 5);
  assert.equal((await utsz.fetchTurnoverCount("2026-12-01", "2026-12-31")).expenses, 142.5);
  assert.equal((await utsz.fetchDailySpending("2026-12"))["2026-12-01"], 28.5);
  assert.equal((await utsz.fetchNotices()).total, 1);
  assert.equal(await utsz.fetchUnreadMessageCount(), 0);
  assert.equal((await utsz.fetchSubscriptions())[0].templateCode, "user_ykt");
  assert.equal((await utsz.queryUtilityBalance(205, "example-bldg-06", "01", "0001")).surplusCharge, "68.50");

  const expiredUtsz = new UtszMiniAppClient(baseUrl, "expired-placeholder");
  await assert.rejects(() => expiredUtsz.queryCard(), SessionExpiredError);

  const sports = new UtszSportsCenterClient(baseUrl, "session=example-wtt-placeholder");
  const projects = await sports.listProjects();
  assert.equal(projects[0].name, "羽毛球(主馆)");
  assert.equal(projects[0].openstatus, 200);
  const cal = await sports.fetchCalendar(projects[0].id);
  assert.equal(cal[0].issale, 200);
  const slices = await sports.fetchSlices(projects[0].id, "2026-12-05");
  assert.equal(slices.placelist.length, 2);
  assert.equal(slices.slicelist[0].status, 200);
  assert.equal(slices.slicelist[1].status, 300);
  assert.equal((await sports.listAdmissionTickets(projects[0].id)).count, 0);
  assert.equal((await sports.listSportOrders()).count, 0);
  assert.deepEqual(await sports.listCoupons(), []);
  assert.equal((await sports.listVipMembers())[0].balancepricey, 50);

  // 9. Public Clients & Timetable Golden Test Suite
  const wall = new LibrarySmartWallClient(baseUrl);
  assert.equal(String((await wall.fetchPeopleStats("seed-1")).curInNum), "642");
  assert.equal((await wall.fetchRoomNums("seed-2")).haveUse, 14);

  const pub = new PublicCampusClient(baseUrl, baseUrl);
  const lectures = await pub.fetchAcademicLectures();
  assert.equal(lectures.length, 2);
  assert.equal(lectures[0].title, "示例学术前沿讲座");
  assert.equal((await pub.fetchYouduDownloadInfo()).code, 0);

  const job = new JobHitszClient(baseUrl);
  assert.equal((await job.fetchNotices()).length, 2);
  assert.equal((await job.fetchRecruitments("0"))[0].dwmc, "示例科技有限公司");
  assert.equal((await job.fetchCampusTalksByMonth("2026-10")).zczph.length, 1);

  const srun = new CampusNetSrunClient(baseUrl, baseUrl, "PHPSESSID_8800=example-srun-placeholder");
  assert.equal((await srun.fetchOnlineStatus()).online_ip, "10.0.0.1");
  assert.equal((await srun.fetchChallenge("2026000001")).res, "ok");
  const homeInfo = await srun.fetchSelfServiceDevices();
  assert.equal(homeInfo.csrfToken, "example-csrf-8800-placeholder");
  assert.equal(homeInfo.devices[0].id, "990001");
  assert.equal(homeInfo.devices[0].userMac, "00:11:22:33:44:55");
  assert.equal(await srun.kickDevice("990001", "00:11:22:33:44:55", homeInfo.csrfToken), 302);

  const agent = new HitAgentClient(
    baseUrl,
    "_csrf=example-csrf; x-csrf-token=example-hiagent-csrf-placeholder",
    "example-hiagent-csrf-placeholder",
  );
  assert.equal((await agent.fetchPlatformConfig()).Env.DEFAULT_TENANT, "dev");
  assert.deepEqual(await agent.checkLogin(), {});
  assert.equal(await agent.checkForceSso("dev"), true);
  assert.equal((await agent.listTenantIdps("dev"))[0].Name, "cas-sso");
  assert.match(await agent.initiateCasLogin(), /ids\.hit\.edu\.cn/);
  assert.equal((await agent.fetchSelfInfo()).RoleName, "TenantVisitor");
  assert.equal(await agent.createPersonalWorkspace(), "personal-user-example-0001");
  assert.equal(await agent.fetchAigwToken(), "example-aigw-jwt-placeholder");
  assert.equal((await agent.listAppCategories()).length, 4);
  assert.equal((await agent.listAppCenter()).Total, 2);
  assert.equal((await agent.fetchAppDetail("app-example-001")).ChatConfigInfo.ModelName, "Doubao-Seed-2-0-mini");

  const ykt = new RainClassroomClient(baseUrl);
  assert.equal((await ykt.fetchUniversityInfo()).university_id, 2734);
  assert.equal((await ykt.fetchUserBasicInfo()).login_status, false);
  assert.equal((await ykt.listMicroPages()).length, 2);
  assert.equal((await ykt.fetchClassifyList()).term_list.length, 3);
  assert.equal((await ykt.listProducts()).count, 87);
  assert.equal((await ykt.fetchProductBasicInfo("hitsz-EXAMPLE0000001")).course_id, 1000001);
  assert.equal((await ykt.listProductClassrooms("hitsz-EXAMPLE0000001"))[0].classroom_id, 4000001);
  const yktDetail = await ykt.fetchCourseDetail(4000001);
  assert.equal(yktDetail.basic_data.credit, 5.0);
  assert.equal((await ykt.fetchSkuPayDetail(4000001, "hitsz-EXAMPLE0000001")).sku_info[0].price, 0);
  const yktPlay = await ykt.fetchOpenVideoPlayurl(yktDetail.basic_data.trailer);
  assert.equal(yktPlay.group, "ali");
  assert.match(yktPlay.playurl.sources.quality20[0], /^https:\/\//);

  const bdm = new BadmintonBookingClient(
    baseUrl,
    '{"value":"example-dxcdp-token-placeholder","expire":1999999999999}',
  );
  const bdmCourts = await bdm.listCourts();
  assert.equal(bdmCourts.length, 2);
  assert.equal(bdmCourts[0].bdmName, "1号羽毛球场");
  assert.equal((await bdm.fetchUserInfo()).zgh, "2026000001");
  const bdmDays = await bdm.fetchOptionalTimes(bdmCourts[0].id);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 8), true);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 9), false);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 12), false);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 18), false);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 19), false);
  assert.equal(isBadmintonSlotAvailable(bdmDays[0], 20), true);
  assert.deepEqual(listAvailableBadmintonSlots(bdmDays[1]), []);
  await assert.rejects(() => new BadmintonBookingClient(baseUrl, "expired-placeholder").listCourts(), SessionExpiredError);

  for (const tc of fixtures.timetableEdges.weekCases) {
    assert.deepEqual(parseEasWeeks(tc.raw), tc.expected, `Golden week case failed: ${tc.name}`);
  }

  console.log("PASS: TypeScript/ESM client mock integration tests (all 15 domains + 10 golden week cases verified)");
} finally {
  server.close();
}
