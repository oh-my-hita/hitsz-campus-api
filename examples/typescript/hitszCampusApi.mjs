/**
 * Lightweight zero-dependency Node >= 18 ESM reference clients for HITSZ / HIT campus APIs.
 * Uses only built-in `fetch` and `node:crypto` with `redirect: "manual"` to detect CAS 302s.
 */

import crypto from "node:crypto";

export class CampusApiError extends Error {
  constructor(message) {
    super(message);
    this.name = "CampusApiError";
  }
}

export class SessionExpiredError extends CampusApiError {
  constructor(message) {
    super(message);
    this.name = "SessionExpiredError";
  }
}

export function sanitizeCookieHeader(cookieHeader) {
  if (typeof cookieHeader !== "string" || cookieHeader.trim().length === 0) {
    throw new Error("Cookie header must be a non-empty string");
  }
  for (let i = 0; i < cookieHeader.length; i += 1) {
    const code = cookieHeader.charCodeAt(i);
    if (code < 0x20 || code === 0x7f) {
      throw new Error("Cookie header contains illegal control characters");
    }
  }
  return cookieHeader.trim();
}

export function parseEasWeeks(zcRaw) {
  const zc = String(zcRaw ?? "").trim();
  if (zc.length >= 2 && /^[01]+$/.test(zc)) {
    const out = [];
    for (let i = 1; i < zc.length; i += 1) {
      if (zc[i] === "1") out.push(i);
    }
    return out;
  }
  const cleaned = zc.replace(/[第周]/g, "");
  const weeks = new Set();
  for (const rawPart of cleaned.split(/[,，、;；]/)) {
    const part = rawPart.trim();
    if (!part) continue;
    const oddOnly = part.includes("单");
    const evenOnly = part.includes("双");
    const rangeMatch = part.match(/(\d+)\s*[-~—–至]\s*(\d+)/);
    if (rangeMatch) {
      const start = Number(rangeMatch[1]);
      const end = Number(rangeMatch[2]);
      for (let w = start; w <= end; w += 1) {
        if (oddOnly && w % 2 === 0) continue;
        if (evenOnly && w % 2 !== 0) continue;
        if (w >= 1 && w <= 30) weeks.add(w);
      }
      continue;
    }
    const singleMatch = part.match(/^(\d+)$/);
    if (singleMatch) {
      const w = Number(singleMatch[1]);
      if (w >= 1 && w <= 30) weeks.add(w);
    }
  }
  return Array.from(weeks).sort((a, b) => a - b);
}

export class HitszEasWebClient {
  constructor(baseUrl, cookieHeader, fallbackBaseUrl = null) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.fallbackBaseUrl = fallbackBaseUrl ? fallbackBaseUrl.replace(/\/+$/, "") : null;
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
  }

  async _postFormOnce(targetBase, path, form, refererPath) {
    const body = new URLSearchParams(form).toString();
    const resp = await fetch(`${targetBase}${path}`, {
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Origin: targetBase,
        Referer: `${targetBase}${refererPath}`,
        RoleCode: "01",
        "X-Requested-With": "XMLHttpRequest",
        Cookie: this.cookieHeader,
      },
      body,
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`EAS web session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) {
      throw new CampusApiError(`EAS request failed (HTTP ${resp.status})`);
    }
    const text = await resp.text();
    if (/^\s*<(?:!doctype|html)/i.test(text)) {
      throw new SessionExpiredError("EAS returned login HTML page");
    }
    return JSON.parse(text);
  }

  async _postForm(path, form, refererPath = "/authentication/main") {
    try {
      return await this._postFormOnce(this.baseUrl, path, form, refererPath);
    } catch (err) {
      if (err instanceof SessionExpiredError && this.fallbackBaseUrl && this.fallbackBaseUrl !== this.baseUrl) {
        const res = await this._postFormOnce(this.fallbackBaseUrl, path, form, refererPath);
        this.baseUrl = this.fallbackBaseUrl;
        return res;
      }
      throw err;
    }
  }

  async fetchProfile() {
    const payload = await this._postForm("/UserManager/queryxsxx", {});
    return payload.content ?? payload;
  }

  async fetchTerms() {
    // Live jw.hitsz.edu.cn returns HTTP 404 on legacy /component/queryxnxqlist.
    // Use Web-native /component/queryxnxqdata and fall back only to Web /component/queryXnxq
    // (never to Mobile /app/commapp/queryxnxqlist, which rejects Web SESSION cookies with 401).
    let payload;
    try {
      payload = await this._postForm("/component/queryxnxqdata", {}, "/authentication/main");
    } catch (err) {
      if (!(err instanceof CampusApiError) || !String(err.message).includes("HTTP 404")) {
        throw err;
      }
      payload = await this._postForm("/component/queryXnxq", {}, "/Xsxk/query/1");
    }
    if (Array.isArray(payload)) return payload;
    return payload.content ?? payload.data ?? [];
  }

  async fetchTimetable(yearCode, termCode) {
    const rows = await this._postForm(
      "/xszykb/queryxszykbzong",
      { xn: yearCode, xq: termCode, xnxq: `${yearCode}-${termCode}` },
      "/xszykb/queryxszykb",
    );
    const items = Array.isArray(rows) ? rows : rows.content ?? [];
    return items.map((row) => {
      const key = String(row.KEY ?? row.key ?? "");
      const dowMatch = key.match(/xq(\d+)_/i);
      const dayOfWeek = dowMatch ? Number(dowMatch[1]) : Number(row.XQJ ?? 0);
      const sksj = String(row.SKSJ ?? "").trim();
      const firstLine = sksj ? sksj.split(/\r?\n/)[0] : "";
      const name = firstLine ? firstLine.split("备注:")[0].split("[")[0].trim() : String(row.KCMC ?? "");
      return {
        code: String(row.KCDM ?? ""),
        name,
        dayOfWeek,
        beginPeriod: Number(row.KSJC ?? 1),
        endPeriod: Number(row.JSJC ?? 1),
        weeks: parseEasWeeks(row.ZC ?? ""),
      };
    });
  }

  async _postJson(path, payload, refererPath = "/cjgl/grcjcx/cjxqList") {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Content-Type": "application/json; charset=UTF-8",
        Origin: this.baseUrl,
        Referer: `${this.baseUrl}${refererPath}`,
        RoleCode: "01",
        "X-Requested-With": "XMLHttpRequest",
        Cookie: this.cookieHeader,
      },
      body: JSON.stringify(payload),
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`EAS web session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) {
      throw new CampusApiError(`EAS request failed (HTTP ${resp.status})`);
    }
    const text = await resp.text();
    if (/^\s*<(?:!doctype|html)/i.test(text)) {
      throw new SessionExpiredError("EAS returned login HTML page");
    }
    return JSON.parse(text);
  }

  async fetchGpa() {
    return this._postForm("/cjgl/grcjcx/getgpa", {}, "/cjgl/grcjcx/go/1");
  }

  async fetchRequiredCreditProgress({ pylx = "1", pyfah = "", xh = "" } = {}) {
    const payload = await this._postJson(
      "/cjgl/cjzhtjcx/cjcx/queryBxkqk?sf_request_type=ajax",
      { pylx, pyfah, xh },
      "/cjgl/grcjcx/cjxqList",
    );
    return payload.content ?? payload;
  }

  async fetchCreditCategoryRequirements({ pylx = "1", pyfah = "", xh = "", kclb = "", kcxz = "" } = {}) {
    const payload = await this._postJson(
      "/cjgl/cjzhtjcx/cjcx/queryXflbyq1?sf_request_type=ajax",
      { pylx, pyfah, xh, kclb, kcxz },
      "/cjgl/grcjcx/cjxqList",
    );
    const content = payload.content ?? payload;
    return content?.xflbyq?.list ?? content?.list ?? (Array.isArray(content) ? content : []);
  }

  async fetchCreditModuleRequirements({ pylx = "1", pyfah = "", xh = "" } = {}) {
    const payload = await this._postJson(
      "/cjgl/cjzhtjcx/cjcx/queryMkyq?sf_request_type=ajax",
      { pylx, pyfah, xh },
      "/cjgl/grcjcx/cjxqList",
    );
    const content = payload.content ?? payload;
    return content?.mkyq?.list ?? content?.list ?? (Array.isArray(content) ? content : []);
  }

  async fetchCreditPlanCourses({ pylx = "1", pyfah = "", xh = "", kclb = "", kcxz = "" } = {}) {
    const payload = await this._postJson(
      "/cjgl/cjzhtjcx/cjcx/queryFaKzkc?sf_request_type=ajax",
      { pylx, pyfah, xh, kclb, kcxz },
      "/cjgl/grcjcx/cjxqList",
    );
    const content = payload.content ?? payload;
    return content?.fakzkc?.list ?? content?.list ?? (Array.isArray(content) ? content : []);
  }

  async fetchCalendarMonths(yearCode, termCode) {
    const payload = await this._postForm(
      "/Xiaoli/queryMonthList",
      { xn: yearCode, xq: termCode },
      "/Xiaoli/xlcx",
    );
    const content = payload.content ?? payload;
    return Array.isArray(content) ? content : [];
  }

  async fetchExams(yearCode = "", termCode = "") {
    const form = {};
    if (yearCode) form.xn = yearCode;
    if (termCode) form.xq = termCode;
    const payload = await this._postForm("/kscxtj/queryXsksByxhList", form, "/kscxtj/queryXskscxByXh");
    return payload.list ?? [];
  }

  async addFavorite(permissionCode) {
    return this._postForm("/component/shouCang", { qxdm: String(permissionCode) }, "/student_index");
  }

  async removeFavorite(permissionCode) {
    return this._postForm("/component/qxshouCang", { qxdm: String(permissionCode) }, "/student_index");
  }

  async addScheduleItem(title, content, timeStr, categoryCode, visible = "1") {
    return this._postForm(
      "/component/rcxxAdd",
      { bt: title, nr: content, sj: timeStr, lb: categoryCode, sfxs: visible },
      "/authentication/main",
    );
  }

  async deleteScheduleItem(scheduleId) {
    return this._postForm("/component/rcxxdel", { id: String(scheduleId) }, "/authentication/main");
  }

  async fetchGraduationWindows(sffx = "0", kgzt = "1", xsid = "") {
    const payload = await this._postForm(
      "/bysjcomponent/queryBynfxs",
      { sffx, kgzt, xsid },
      "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
    );
    const content = Array.isArray(payload) ? payload : payload?.content;
    return Array.isArray(content) ? content : [];
  }

  async fetchGraduationApplications(bynf, pch = "01", sffx = "0") {
    const payload = await this._postForm(
      "/bysj/xsxdstm/queryXssq",
      { bynf: String(bynf), pch, sffx },
      "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
    );
    if (Array.isArray(payload)) return payload;
    return payload?.content ?? payload?.list ?? [];
  }

  async searchGraduationTopics({ bynf, pch = "01", sffx = "0", jsxm = "", yxdm = "", pageNum = 1, pageSize = 10 }) {
    return this._postForm(
      "/bysj/xsxdstm/querydsListByyhyx",
      {
        jsxm,
        yxdm,
        bynf: String(bynf),
        pch,
        sffx,
        pageNum: String(pageNum),
        pageSize: String(pageSize),
      },
      "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
    );
  }

  async fetchGraduationTopicDetail(dstmsqbId) {
    const form = new FormData();
    form.append("dstmsqb_id", String(dstmsqbId));
    const resp = await fetch(`${this.baseUrl}/bysj/sygc/queryDssq`, {
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "application/json, text/javascript, */*; q=0.01",
        Origin: this.baseUrl,
        Referer: `${this.baseUrl}/bysj/xsxdstm/queryXsxdsxx/XSDSXTB`,
        RoleCode: "01",
        "X-Requested-With": "XMLHttpRequest",
        Cookie: this.cookieHeader,
      },
      body: form,
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`EAS web session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`EAS bysj topic detail failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    return Array.isArray(parsed?.list) && parsed.list.length > 0 ? parsed.list[0] : {};
  }

  async fetchGraduationAdvisorProfile(zgh) {
    return this._postForm(
      "/bysj/xsxdstm/queryDsOne",
      { zgh: String(zgh) },
      "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
    );
  }

  async fetchWorkflowApprovalTimeline(ywlcdm, ywlcslid) {
    return this._postForm(
      "/gzlshywlc/queryShywlcShck",
      { ywlcdm: String(ywlcdm), ywlcslid: String(ywlcslid) },
      "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
    );
  }

  async fetchRetakeFlags() {
    const payload = await this._postForm("/cjgl/grcjcx/bkcxbjList", {}, "/cjgl/grcjcx/go/1");
    return Array.isArray(payload) ? payload : [];
  }

  async fetchMidtermScores({ xn = "", xq = "", kcmc = "", pylx = "1", current = 1, pageSize = 16 } = {}) {
    const payload = await this._postJson(
      "/cjgl/grcjcx/qzcjcx",
      { xn, xq, kcmc, pylx, current, pageSize },
      "/cjgl/grcjcx/goqz/1",
    );
    return payload?.content ?? {};
  }

  async searchCourseCatalog({ kcmc = "", pageNum = 1, pageSize = 20 } = {}) {
    return this._postForm(
      "/kck/kcxxwh/queryKcxxwhList",
      { pageNum: String(pageNum), pageSize: String(pageSize), kcmc, sfckkc: "1" },
      "/kck/kcxxwh/getXsck",
    );
  }

  async fetchLotteryResults(xn, xq, pylx = "1") {
    const payload = await this._postForm(
      "/Xsxkcq/queryCqjgcxList",
      {
        p_pylx: pylx,
        mxpylx: pylx,
        p_xn: xn,
        p_xq: xq,
        p_xnxq: `${xn}${xq}`,
        p_id: "",
        p_sfcqjgxqcx: "",
      },
      `/Xsxkcq/queryCqjgcxList/${pylx}`,
    );
    return Array.isArray(payload?.xkxxList) ? payload.xkxxList : [];
  }
}

export class HitszEasMobileClient {
  constructor(baseUrl, bearerValue = "", cookieHeader = "", roleCode = "06") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.bearerValue = String(bearerValue).trim();
    this.cookieHeader = cookieHeader.trim() ? sanitizeCookieHeader(cookieHeader) : "";
    this.roleCode = roleCode;
  }

  _baseHeaders(authHeader, roleCode = this.roleCode) {
    const headers = {
      Accept: "*/*",
      _lang: "cn",
      rolecode: roleCode,
      authorization: authHeader,
    };
    if (this.cookieHeader) headers.Cookie = this.cookieHeader;
    return headers;
  }

  async _postForm(path, form, authHeader, roleCode = this.roleCode) {
    const headers = {
      ...this._baseHeaders(authHeader, roleCode),
      "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    };
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      redirect: "manual",
      headers,
      body: new URLSearchParams(form).toString(),
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`Mobile EAS session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`Mobile EAS request failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async _postJson(path, body, roleCode = this.roleCode) {
    const headers = {
      ...this._baseHeaders(`bearer ${this.bearerValue}`, roleCode),
      "Content-Type": "application/json; charset=UTF-8",
    };
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      redirect: "manual",
      headers,
      body: JSON.stringify(body),
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`Mobile EAS session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`Mobile EAS request failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async queryRsaSetting(preloginBasicAuth) {
    return this._postForm("/component/queryApplicationSetting/rsa", {}, preloginBasicAuth, "01");
  }

  async fetchRsaKey(preloginBasicAuth) {
    return this._postForm("/c_raskey", {}, preloginBasicAuth, "06");
  }

  async loginLdap(username, password, preloginBasicAuth) {
    const resp = await this._postForm("/authentication/ldap", { username, password }, preloginBasicAuth, "06");
    if (resp && resp.access_token) this.bearerValue = String(resp.access_token).trim();
    return resp;
  }

  async fetchTerms() {
    const payload = await this._postForm("/app/commapp/queryxnxqlist", {}, `bearer ${this.bearerValue}`);
    return payload.content ?? [];
  }

  async fetchWeeks(yearCode, termCode) {
    const payload = await this._postJson("/app/commapp/queryzclistbyxnxq", { xn: yearCode, xq: termCode });
    return payload.content ?? [];
  }

  async fetchDaySchedule(dateStr) {
    const payload = await this._postForm("/app/kbrcbyapp/querykbrcbyday", { nyr: dateStr }, `bearer ${this.bearerValue}`);
    return payload.content ?? [];
  }

  async fetchScheduleOverview(dateStr) {
    const payload = await this._postForm("/app/kbrcbyapp/querykbrczong", { nyr: dateStr }, `bearer ${this.bearerValue}`);
    return payload.content ?? [];
  }

  async fetchScores(yearCode, termCode, flag = "qm") {
    const payload = await this._postJson("/app/cjgl/xscjList?_lang=zh_CN", {
      xn: yearCode,
      xq: termCode,
      qzqmFlag: flag,
      type: "json",
    });
    return payload.content ?? [];
  }

  async fetchGpaSummary(pylx = "1") {
    const payload = await this._postJson("/app/cjgl/xfj", {
      type: "json",
      ksxnxq: "-1-1",
      jsxnxq: "-1-1",
      pylx,
    });
    return payload.content ?? payload;
  }

  async fetchClassroomOccupancy(dateStr, buildingCode) {
    const payload = await this._postForm(
      "/app/kbrcbyapp/querycdzyxx",
      { nyr: dateStr, jxl: buildingCode },
      `bearer ${this.bearerValue}`,
    );
    return payload.content ?? [];
  }
}

export class CampusCardClient {
  constructor(baseUrl, portalHeaderValue) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.portalHeaderValue = String(portalHeaderValue).trim();
  }

  async _get(pathAndQuery) {
    const resp = await fetch(`${this.baseUrl}${pathAndQuery}`, {
      method: "GET",
      redirect: "manual",
      headers: {
        Accept: "application/json, text/plain, */*",
        Referer: `${this.baseUrl}/portal/`,
        token: this.portalHeaderValue,
      },
    });
    if (resp.status === 401 || resp.status === 403) {
      throw new SessionExpiredError(`Portal session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) {
      throw new CampusApiError(`Portal request failed (HTTP ${resp.status})`);
    }
    const payload = await resp.json();
    if (payload.code === 401 || (payload.code === 500 && String(payload.msg ?? "").includes("参数缺失"))) {
      throw new SessionExpiredError("Portal header credential rejected");
    }
    if (payload.code !== 0) {
      throw new CampusApiError(`Portal error: ${payload.msg}`);
    }
    return payload;
  }

  async fetchBalanceCents() {
    const payload = await this._get("/portal-api/index/getBillSummaryBySno");
    return Number.parseInt(String(payload.data.cardbalance).trim(), 10);
  }

  async fetchTransactions(page = 1, pageSize = 20) {
    const qs = new URLSearchParams({
      status: "1",
      pageNum: String(page),
      pageSize: String(pageSize),
    }).toString();
    return this._get(`/portal-api/index/getBillDetailList?${qs}`);
  }

  async fetchWorkNotices(page = 1, pageSize = 10) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    const payload = await this._get(`/portal-api/info/workNotice?${qs}`);
    return payload.data ?? [];
  }

  async fetchAppEntrances() {
    const payload = await this._get("/portal-api/index/getAppEntrances");
    return payload.data ?? [];
  }

  async fetchBookBorrows(page = 1, pageSize = 10) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    return this._get(`/portal-api/index/getBookDetailList?${qs}`);
  }

  async fetchInfoFeed(feedType = "workNotice", page = 1, pageSize = 10) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    const payload = await this._get(`/portal-api/info/${feedType}?${qs}`);
    const rows = Array.isArray(payload.data) ? payload.data : [];
    return rows
      .filter((item) => Array.isArray(item) && item.length >= 3)
      .map((item) => ({
        url: String(item[0]),
        title: String(item[1]),
        publishTime: String(item[2]),
        sourceDept: item.length >= 4 ? String(item[3]) : "",
      }));
  }

  async fetchHotAppEntrances() {
    const payload = await this._get("/portal-api/index/getHotAppEntrances");
    return payload.data ?? [];
  }

  async fetchNewServices(page = 1, pageSize = 10) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    const payload = await this._get(`/portal-api/service/new/s?${qs}`);
    return payload.data ?? [];
  }

  async fetchDailyServiceRanking(page = 1, pageSize = 10) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    const payload = await this._get(`/portal-api/service/ranking/day?${qs}`);
    return payload.data ?? [];
  }

  async fetchMyTasks(status = 0, page = 1, pageSize = 50) {
    const qs = new URLSearchParams({
      status: String(status),
      pageNum: String(page),
      pageSize: String(pageSize),
    }).toString();
    return (await this._get(`/portal-api/personal/myTask?${qs}`)).data ?? {};
  }

  async fetchMyApplications(status = 0, page = 1, pageSize = 50) {
    const qs = new URLSearchParams({
      status: String(status),
      pageNum: String(page),
      pageSize: String(pageSize),
    }).toString();
    return (await this._get(`/portal-api/personal/myApply?${qs}`)).data ?? {};
  }

  async fetchMyCollections(page = 1, pageSize = 50) {
    const qs = new URLSearchParams({ pageNum: String(page), pageSize: String(pageSize) }).toString();
    return (await this._get(`/portal-api/collect/mycollect?${qs}`)).data ?? {};
  }
}

export const LibrarySmartWallSigner = {
  SIGN_SALT: "wm-receive-confirm",
  LANG: "zh_CN",
  md5Hex(value) {
    return crypto.createHash("md5").update(value, "utf8").digest("hex");
  },
  signedUrl(baseUrl, path, seed) {
    const nonce = this.md5Hex(seed);
    const signature = this.md5Hex(`lang=${this.LANG}nonce=${nonce}${this.SIGN_SALT}`);
    const cleanBase = baseUrl.replace(/\/+$/, "");
    const cleanPath = path.replace(/^\/+/, "");
    return `${cleanBase}/${cleanPath}?lang=${this.LANG}&nonce=${nonce}&signature=${signature}`;
  },
};

export const SilentPodSigner = {
  SIGN_SALT: "pima_space_reservation_fg",
  LANG: "zh_CN",
  signedUrl(baseUrl, path, queryPairs, nonce, trackingId, bodyFields = {}) {
    const pairs = new Map();
    for (const [k, v] of queryPairs) {
      if (k && v && !pairs.has(k)) pairs.set(k, v);
    }
    for (const [k, v] of Object.entries(bodyFields)) {
      if (k && !pairs.has(k)) pairs.set(k, String(v));
    }
    pairs.set("lang", this.LANG);
    pairs.set("nonce", nonce);
    pairs.set("trackingId", trackingId);

    const canonical = Array.from(pairs.entries())
      .sort(([a], [b]) => Buffer.compare(Buffer.from(a, "utf8"), Buffer.from(b, "utf8")))
      .map(([k, v]) => `${k}=${v}`)
      .join("");
    const signature = crypto
      .createHash("md5")
      .update(canonical + this.SIGN_SALT, "utf8")
      .digest("hex");

    const params = [
      ...queryPairs.filter(([k, v]) => k && v),
      ["lang", this.LANG],
      ["nonce", nonce],
      ["trackingId", trackingId],
      ["signature", signature],
    ];
    const encoded = params.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join("&");
    return `${baseUrl.replace(/\/+$/, "")}/${path.replace(/^\/+/, "")}?${encoded}`;
  },
};

export class GraderClient {
  constructor(baseUrl, sessionIdValue) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookie = sanitizeCookieHeader(`sessionid=${String(sessionIdValue).trim()}`);
  }

  async _getJson(path) {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "GET",
      redirect: "manual",
      headers: { Cookie: this.cookie, Accept: "application/json" },
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`Grader session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) {
      throw new CampusApiError(`Grader request failed (HTTP ${resp.status})`);
    }
    return resp.json();
  }

  static normalizeStatus(rawStatus) {
    if (rawStatus === 0 || rawStatus === "0") return "ungraded";
    if (rawStatus === 1 || rawStatus === "1") return "graded";
    if (rawStatus === null || rawStatus === undefined) return "unknown";
    return String(rawStatus);
  }

  async fetchSnapshot() {
    const user = await this._getJson("/api/auth/current_user/");
    const courses = await this._getJson("/api/courses/?all=true");
    const assignments = [];
    for (const course of courses) {
      const items = await this._getJson(`/api/assignments/?course=${Number(course.id)}`);
      assignments.push(...items);
    }
    const submissions = await this._getJson("/api/submissions/");
    const latestByAssignment = new Map();
    for (const sub of submissions) {
      latestByAssignment.set(Number(sub.assignment), sub);
    }
    return {
      user,
      courses,
      assignments: assignments.map((item) => {
        const sub = latestByAssignment.get(Number(item.id));
        return {
          ...item,
          submitted: Boolean(sub),
          submissionStatus: sub ? GraderClient.normalizeStatus(sub.status) : "not_submitted",
        };
      }),
    };
  }
}

export class GeniusTaClient {
  static UNSUBMITTED = new Set([
    "not_submitted",
    "late_unsubmitted",
    "makeup_unsubmitted",
    "closed_unsubmitted",
  ]);

  constructor(baseUrl, sessionId, cookieValue) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.sessionId = String(sessionId).trim();
    this.cookie = sanitizeCookieHeader(`gta_prod_session_${this.sessionId}=${String(cookieValue).trim()}`);
  }

  async _getData(path) {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "GET",
      redirect: "manual",
      headers: {
        "X-GeniusTA-Session": this.sessionId,
        Cookie: this.cookie,
        Accept: "application/json",
      },
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`GeniusTA session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) {
      throw new CampusApiError(`GeniusTA request failed (HTTP ${resp.status})`);
    }
    const payload = await resp.json();
    return payload.data;
  }

  async fetchAssignments() {
    const courses = (await this._getData("/api/v1/courses")).filter(
      (c) => c.current_user_role === "student",
    );
    const out = [];
    for (const course of courses) {
      const raw = await this._getData(`/api/v1/courses/${course.public_id}/assignments`);
      for (const item of raw) {
        if (!item.is_released) continue;
        const schedule =
          course.current_user_section_id != null
            ? (item.section_schedules ?? []).find((s) => s.section_id === course.current_user_section_id) ?? null
            : item.ungrouped_schedule ?? null;
        const effectiveDue = schedule !== null ? schedule.due_date : item.due_date;
        const status = item.submission_state.status;
        out.push({
          id: item.public_id,
          courseId: course.public_id,
          title: item.title,
          dueDate: effectiveDue,
          status,
          submitted: !GeniusTaClient.UNSUBMITTED.has(status),
        });
      }
    }
    return out;
  }
}

export class TeacherHoaClient {
  constructor(teacherBaseUrl, hoaBaseUrl) {
    this.teacherBaseUrl = teacherBaseUrl.replace(/\/+$/, "");
    this.hoaBaseUrl = hoaBaseUrl.replace(/\/+$/, "");
  }

  async searchTeachers(name) {
    const qs = new URLSearchParams({ userName: name }).toString();
    const resp = await fetch(`${this.teacherBaseUrl}/hompage/findTeachersByName.do?${qs}`, {
      headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
    });
    if (!resp.ok) throw new CampusApiError(`Teacher search failed (HTTP ${resp.status})`);
    const data = await resp.json();
    return data.rows ?? [];
  }

  async searchHoaCourses(keyword, campus = "") {
    const resp = await fetch(`${this.hoaBaseUrl}/v1/courses:search`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ keyword, campus }),
    });
    if (!resp.ok) throw new CampusApiError(`HOA search failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (!parsed.ok) throw new CampusApiError(parsed.error?.message ?? "HOA error");
    return parsed.data.results;
  }

  async previewHoaCourse(courseCode, ops, campus = "shenzhen") {
    const resp = await fetch(`${this.hoaBaseUrl}/v1/course:preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ target: { campus, course_code: courseCode }, ops }),
    });
    if (!resp.ok) throw new CampusApiError(`HOA preview failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (!parsed.ok) throw new CampusApiError(parsed.error?.message ?? "HOA preview error");
    return parsed.data;
  }
}

export class XuegongClient {
  constructor(baseUrl, cookieHeader) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
  }

  async _postJson(path, body = {}) {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "application/json, text/plain, */*",
        "Content-Type": "application/json;charset=UTF-8",
        Origin: this.baseUrl,
        Referer: `${this.baseUrl}/xs/mh`,
        Cookie: this.cookieHeader,
      },
      body: JSON.stringify(body),
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`Xuegong session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`Xuegong request failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (parsed && parsed.isSuccess === false) {
      throw new CampusApiError(String(parsed.msg || "Xuegong request failed"));
    }
    return parsed && "module" in parsed ? parsed.module : parsed;
  }

  async fetchProfile() {
    return this._postJson("/center/getjbxx");
  }

  async fetchApplications() {
    return (await this._postJson("/center/getwdsq")) ?? [];
  }

  async fetchScholarshipHistory() {
    const mod = (await this._postJson("/xs/jxjsqls/getjxjls")) ?? {};
    return mod.data ?? [];
  }

  async fetchLeaveRecords() {
    const mod = (await this._postJson("/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl")) ?? {};
    return mod.data ?? [];
  }
}

export class ServiceHallClient {
  constructor(baseUrl, cookieHeader) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
  }

  async _requestJson(method, path, form = null) {
    const headers = {
      Accept: "application/json, text/javascript, */*; q=0.01",
      "X-Requested-With": "XMLHttpRequest",
      Cookie: this.cookieHeader,
    };
    const init = { method, redirect: "manual", headers };
    if (form !== null) {
      headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8";
      init.body = new URLSearchParams(form).toString();
    }
    const resp = await fetch(`${this.baseUrl}${path}`, init);
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`ServiceHall session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`ServiceHall request failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async listServices(pageNo = 1, pageSize = 10) {
    const payload = await this._requestJson("POST", "/service/a/service/center/list", {
      pageNo: String(pageNo),
      pageSize: String(pageSize),
    });
    return payload.content ?? {};
  }

  async fetchPendingTasks(pageNo = 1) {
    const payload = await this._requestJson("GET", `/service/a/person/task/need?pageNo=${Number(pageNo)}`);
    return payload.content ?? {};
  }
}

export class FuwuHitClient {
  constructor(baseUrl, cookieHeader, signKey = "") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
    this.signKey = String(signKey).trim();
  }

  async _get(pathAndQuery) {
    const headers = {
      Accept: "application/json, text/plain, */*",
      Cookie: this.cookieHeader,
    };
    if (this.signKey) headers["sign-key"] = this.signKey;
    const resp = await fetch(`${this.baseUrl}${pathAndQuery}`, {
      method: "GET",
      redirect: "manual",
      headers,
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`FuwuHit session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`FuwuHit request failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (parsed.e) throw new CampusApiError(String(parsed.m || parsed.e));
    return parsed.d;
  }

  async fetchBaseinfo() {
    return (await this._get("/site/user/baseinfo")) ?? {};
  }

  async listSessions(status = "", page = 1) {
    const qs = new URLSearchParams({ status, p: String(page) }).toString();
    return (await this._get(`/site/session/list?${qs}`)) ?? {};
  }

  async listTasks(taskType = 1, queryType = 1, page = 1) {
    const qs = new URLSearchParams({
      task_type: String(taskType),
      query_type: String(queryType),
      p: String(page),
    }).toString();
    return (await this._get(`/site/task/list?${qs}`)) ?? {};
  }
}

export class CasPersonalCenterClient {
  constructor(baseUrl, cookieHeader, refererHeader = "") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
    this.refererHeader = String(refererHeader).trim();
  }

  async _request(method, path, payload = null) {
    const headers = {
      Accept: "application/json, text/plain, */*",
      Cookie: this.cookieHeader,
    };
    if (this.refererHeader) headers.referertoken = this.refererHeader;
    const init = { method, redirect: "manual", headers };
    if (method === "POST") {
      headers["Content-Type"] = "application/json; charset=UTF-8";
      init.body = JSON.stringify(payload ?? {});
    }
    const resp = await fetch(`${this.baseUrl}${path}`, init);
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`CAS personal center session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`CAS personal center request failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    return "datas" in parsed ? parsed.datas : parsed.data;
  }

  async fetchBasicInfo() {
    return (await this._request("POST", "/personalInfo/UserData/identity/basicInfo", {})) ?? {};
  }

  async fetchLatestApps() {
    return (await this._request("GET", "/personalInfo/UserData/identity/latestAccessApps")) ?? [];
  }

  async isOtpBound() {
    return Boolean(await this._request("POST", "/personalInfo/otpToken/isBind", {}));
  }
}

export class ZsbAdmissionsClient {
  constructor(baseUrl = "https://zsb.hitsz.edu.cn") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  async _postForm(path, form = {}) {
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: {
        Accept: "application/json, text/javascript, */*; q=0.01",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
      },
      body: new URLSearchParams(form).toString(),
    });
    if (!resp.ok) throw new CampusApiError(`ZSB request failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async fetchYears() {
    return this._postForm("/zs_common/bkzn/ndDmx");
  }

  async fetchProvinces(ndId) {
    return this._postForm("/zs_common/bkzn/szsDmxBylnfs", { info: JSON.stringify({ ndm: ndId }) });
  }

  async fetchEnrollmentPlans(form = {}) {
    const payload = await this._postForm("/zs_common/bkzn/creatZsjhArea", form);
    return payload.module?.data ?? [];
  }

  async fetchHistoricalScores(form = {}) {
    const payload = await this._postForm("/zs_common/bkzn/creatLnfsArea", form);
    return payload.module?.data ?? [];
  }

  async fetchHistoricalScoreSummary(ndId, provinceCode = "") {
    const payload = await this._postForm("/zs_common/bkzn/listLnfsTc", {
      info: JSON.stringify({ nddm: ndId, sm: provinceCode }),
    });
    return payload.module?.data ?? [];
  }
}

export class UtszMiniAppClient {
  constructor(baseUrl = "https://yktdt.utsz.edu.cn", synjonesAuth = "", accessSource = "wechat-mina") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    const trimmed = String(synjonesAuth ?? "").trim();
    this.synjonesAuth = trimmed && !trimmed.toLowerCase().startsWith("bearer ") ? `bearer ${trimmed}` : trimmed;
    this.accessSource = accessSource;
  }

  _headers(extra = {}) {
    const headers = {
      Accept: "application/json, text/plain, */*",
      synAccessSource: this.accessSource,
      ...extra,
    };
    if (this.synjonesAuth) headers["synjones-auth"] = this.synjonesAuth;
    return headers;
  }

  async _getJson(path, query = {}) {
    const params = new URLSearchParams({ synAccessSource: this.accessSource });
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined && v !== null && v !== "") params.set(k, String(v));
    }
    const resp = await fetch(`${this.baseUrl}${path}?${params.toString()}`, {
      headers: this._headers(),
    });
    if (resp.status === 401 || resp.status === 403) {
      throw new SessionExpiredError(`UTSZ mini-app session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`UTSZ mini-app request failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async queryCard() {
    const payload = await this._getJson("/berserker-app/ykt/tsm/queryCard");
    return payload.data?.card ?? [];
  }

  async fetchTurnover(current = 1, size = 10, filters = {}) {
    const payload = await this._getJson("/berserker-search/search/personal/turnover", {
      current,
      size,
      timeFrom: filters.timeFrom,
      timeTo: filters.timeTo,
      type: filters.type,
      sortFields: filters.sortFields,
      sortType: filters.sortType,
    });
    return payload.data ?? {};
  }

  async fetchTurnoverTypes() {
    const payload = await this._getJson("/berserker-search/search/turnoverType");
    return payload.data ?? [];
  }

  async fetchTurnoverCount(timeFrom, timeTo) {
    const payload = await this._getJson("/berserker-search/statistics/turnover/count", { timeFrom, timeTo });
    return payload.data ?? {};
  }

  async fetchDailySpending(dateStr, dateType = "month", statType = "2") {
    const payload = await this._getJson("/berserker-search/statistics/turnover/sum/user", {
      dateStr,
      dateType,
      statisticsDateStr: dateStr,
      type: statType,
    });
    return payload.data ?? {};
  }

  async fetchNotices(current = 1, size = 10, sendType = "2") {
    const payload = await this._getJson("/berserker-app/notice/page", {
      current,
      size,
      isPublish: "1",
      sendType,
    });
    return payload.data ?? {};
  }

  async fetchUnreadMessageCount() {
    const payload = await this._getJson("/berserker-app/message/getMessageUnReadAmount");
    return Number(payload.data ?? 0);
  }

  async fetchSubscriptions() {
    const payload = await this._getJson("/berserker-message/subscribe/user");
    return payload.data ?? [];
  }

  async queryUtilityBalance(feeitemid, building, floor, room) {
    const resp = await fetch(`${this.baseUrl}/charge/feeitem/getThirdData`, {
      method: "POST",
      headers: this._headers({ "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8" }),
      body: new URLSearchParams({
        feeitemid: String(feeitemid),
        type: "IEC",
        level: "3",
        building,
        floor,
        room,
      }).toString(),
    });
    if (resp.status === 401 || resp.status === 403) {
      throw new SessionExpiredError(`UTSZ utility billing session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`UTSZ utility query failed (HTTP ${resp.status})`);
    return (await resp.json()).map ?? {};
  }
}

export class UtszSportsCenterClient {
  constructor(baseUrl = "https://yktwtt.utsz.edu.cn", cookieHeader = "", consoleAppid = "d3d4at566n42vmcpjdl0") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = sanitizeCookieHeader(cookieHeader);
    this.consoleAppid = consoleAppid;
  }

  _headers(jsonBody = false) {
    const headers = {
      Accept: "*/*",
      "Console-Apptype": "WEB_H5",
      "Console-Appid": this.consoleAppid,
      Cookie: this.cookieHeader,
    };
    if (jsonBody) headers["Content-Type"] = "application/json; charset=UTF-8";
    return headers;
  }

  async listProjects(projecttype = 1, page = 1, pagesize = 20) {
    const qs = new URLSearchParams({
      projecttype: String(projecttype),
      page: String(page),
      pagesize: String(pagesize),
    }).toString();
    const resp = await fetch(`${this.baseUrl}/m/api/sport/project/list?${qs}`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`Sports project list failed (HTTP ${resp.status})`);
    return (await resp.json()).data?.list ?? [];
  }

  async fetchCalendar(projectid) {
    const qs = new URLSearchParams({ projectid }).toString();
    const resp = await fetch(`${this.baseUrl}/m/api/sport/calendar/list?${qs}`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`Sports calendar failed (HTTP ${resp.status})`);
    return (await resp.json()).data?.list ?? [];
  }

  async fetchSlices(projectid, slicedate, paytype = "2", scene = "11") {
    const qs = new URLSearchParams({ projectid, slicedate, paytype, scene }).toString();
    const resp = await fetch(`${this.baseUrl}/m/api/sport/slice/list?${qs}`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`Sports slice list failed (HTTP ${resp.status})`);
    return (await resp.json()).data ?? {};
  }

  async listAdmissionTickets(projectid, page = 1, pagesize = 100) {
    const qs = new URLSearchParams({ projectid, page: String(page), pagesize: String(pagesize) }).toString();
    const resp = await fetch(`${this.baseUrl}/m/api/admission/ticket/list?${qs}`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`Sports ticket list failed (HTTP ${resp.status})`);
    return (await resp.json()).data ?? {};
  }

  async listSportOrders(page = 1, pagesize = 10) {
    const resp = await fetch(`${this.baseUrl}/m/api/sport/order/list`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify({ page, pagesize }),
    });
    if (!resp.ok) throw new CampusApiError(`Sports order list failed (HTTP ${resp.status})`);
    return (await resp.json()).data ?? {};
  }

  async listCoupons(statusCode = 100, coupontypes = "120,130,150", page = 1, pagesize = 100) {
    const qs = new URLSearchParams({
      status: String(statusCode),
      coupontypes,
      page: String(page),
      pagesize: String(pagesize),
    }).toString();
    const resp = await fetch(`${this.baseUrl}/m/api/coupon/record/list?${qs}`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`Sports coupons list failed (HTTP ${resp.status})`);
    return (await resp.json()).data ?? [];
  }

  async listVipMembers(ispay = 1) {
    const resp = await fetch(`${this.baseUrl}/m/api/vip/member/list`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify({ ispay }),
    });
    if (!resp.ok) throw new CampusApiError(`Sports VIP list failed (HTTP ${resp.status})`);
    return (await resp.json()).data?.list ?? [];
  }
}

export class LibrarySmartWallClient {
  constructor(baseUrl = "https://www.utszlib.edu.cn/smart-wall_api") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  async _getSigned(path, nonceSeed = null) {
    const seed = nonceSeed ?? `smartwall-${Date.now()}`;
    const url = LibrarySmartWallSigner.signedUrl(this.baseUrl, path, seed);
    const resp = await fetch(url, { headers: { Accept: "application/json" } });
    if (!resp.ok) throw new CampusApiError(`Library SmartWall request failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (parsed && parsed.success === false) {
      throw new CampusApiError(String(parsed.errorMsg || "Library SmartWall error"));
    }
    return parsed && typeof parsed.model === "object" && parsed.model !== null ? parsed.model : parsed;
  }

  async fetchPeopleStats(nonceSeed = null) {
    return this._getSigned("smart-walls/peoples", nonceSeed);
  }

  async fetchRoomNums(nonceSeed = null) {
    return this._getSigned("smart-walls/room-nums", nonceSeed);
  }
}

export class PublicCampusClient {
  constructor(wwwBaseUrl = "https://www.hitsz.edu.cn", youduBaseUrl = "http://youdu.hitsz.edu.cn:7081") {
    this.wwwBaseUrl = wwwBaseUrl.replace(/\/+$/, "");
    this.youduBaseUrl = youduBaseUrl.replace(/\/+$/, "");
  }

  async fetchAcademicLectures() {
    const resp = await fetch(`${this.wwwBaseUrl}/news/jzlt/list.htm`, {
      headers: { Accept: "text/html,application/xhtml+xml" },
    });
    if (!resp.ok) throw new CampusApiError(`Public lectures fetch failed (HTTP ${resp.status})`);
    const html = await resp.text();
    const items = [];
    const seen = new Set();
    const re = /<a[^>]+href="(\/news\/\d{4}\/\d{4}\/c\d+a\d+\/page\.htm)"[^>]*>([\s\S]*?)<\/a>/gi;
    let m;
    while ((m = re.exec(html)) !== null) {
      const relPath = m[1];
      if (seen.has(relPath)) continue;
      seen.add(relPath);
      const title = m[2].replace(/<[^>]+>/g, "").trim();
      items.push({ path: relPath, title });
    }
    return items;
  }

  async fetchYouduDownloadInfo() {
    const resp = await fetch(`${this.youduBaseUrl}/userportal/downloadshare_info`, {
      headers: { Accept: "application/json" },
    });
    if (!resp.ok) throw new CampusApiError(`Youdu download info fetch failed (HTTP ${resp.status})`);
    return resp.json();
  }
}

export class JobHitszClient {
  constructor(baseUrl = "https://job.hitsz.edu.cn") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  async _postInfo(path, infoObj = null) {
    const body = infoObj === null ? "" : new URLSearchParams({ info: JSON.stringify(infoObj) }).toString();
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
      },
      body,
    });
    if (!resp.ok) throw new CampusApiError(`JobHitsz request failed (HTTP ${resp.status})`);
    const parsed = await resp.json();
    if (parsed && parsed.isSuccess === false) {
      throw new CampusApiError(String(parsed.msg || "JobHitsz error"));
    }
    return parsed?.module ?? parsed;
  }

  async fetchNotices() {
    const res = await this._postInfo("/zhxy-szxszyfzpt/listTzgg", null);
    return Array.isArray(res) ? res : [];
  }

  async fetchRecruitments(jobType = "0") {
    const res = await this._postInfo("/zhxy-szxszyfzpt/listZpxx", { zplx: String(jobType) });
    return Array.isArray(res) ? res : [];
  }

  async fetchCampusTalksByMonth(yearMonth) {
    const res = await this._postInfo("/zhxy-szxszyfzpt/listZczphxx", { zphrq: String(yearMonth) });
    return res && typeof res === "object" ? res : { date: [], zczph: [] };
  }
}

export class CampusNetSrunClient {
  constructor(
    portalBaseUrl = "https://net.hitsz.edu.cn",
    selfServiceBaseUrl = "https://net.hitsz.edu.cn:8800",
    cookieHeader = "",
  ) {
    this.portalBaseUrl = portalBaseUrl.replace(/\/+$/, "");
    this.selfServiceBaseUrl = selfServiceBaseUrl.replace(/\/+$/, "");
    this.cookieHeader = cookieHeader.trim() ? sanitizeCookieHeader(cookieHeader) : "";
  }

  static unwrapJsonp(raw) {
    const text = String(raw).trim();
    const m = text.match(/^[a-zA-Z0-9_$.]+\(([\s\S]*)\)\s*;?$/);
    return JSON.parse((m ? m[1] : text).trim());
  }

  static parseHomeOnlineDevices(html) {
    const csrfMatch = html.match(/<meta[^>]+name=["']csrf-token["'][^>]+content=["']([^"']+)["']/i);
    const csrfToken = csrfMatch ? csrfMatch[1] : "";
    const devices = [];
    const trRe = /<tr[^>]*>([\s\S]*?)<\/tr>/gi;
    let m;
    while ((m = trRe.exec(html)) !== null) {
      const tr = m[1];
      const link = tr.match(/\/home\/delete\?id=([^&"']+)&(?:amp;)?user_mac=([^"']+)/i);
      if (!link) continue;
      const cells = [...tr.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/gi)].map((c) =>
        c[1].replace(/<[^>]+>|\s+/g, " ").trim(),
      );
      devices.push({
        id: decodeURIComponent(link[1]),
        userMac: decodeURIComponent(link[2]),
        ip: cells[1] ?? "",
        onlineTime: cells[2] ?? "",
        product: cells[4] ?? "",
      });
    }
    return { csrfToken, devices };
  }

  async fetchOnlineStatus(callback = "jQuery11240000000000000000_1700000000000") {
    const qs = new URLSearchParams({ callback }).toString();
    const resp = await fetch(`${this.portalBaseUrl}/cgi-bin/rad_user_info?${qs}`);
    if (!resp.ok) throw new CampusApiError(`Srun rad_user_info failed (HTTP ${resp.status})`);
    return CampusNetSrunClient.unwrapJsonp(await resp.text());
  }

  async fetchChallenge(username, ip = "", callback = "jQuery11240000000000000000_1700000000001") {
    const params = { callback, username };
    if (ip) params.ip = ip;
    const resp = await fetch(`${this.portalBaseUrl}/cgi-bin/get_challenge?${new URLSearchParams(params).toString()}`);
    if (!resp.ok) throw new CampusApiError(`Srun get_challenge failed (HTTP ${resp.status})`);
    return CampusNetSrunClient.unwrapJsonp(await resp.text());
  }

  async fetchSelfServiceDevices() {
    const resp = await fetch(`${this.selfServiceBaseUrl}/home`, {
      redirect: "manual",
      headers: { Accept: "text/html,application/xhtml+xml", Cookie: this.cookieHeader },
    });
    if ([301, 302, 303, 307, 308, 401, 403].includes(resp.status)) {
      throw new SessionExpiredError(`Srun 8800 session expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`Srun 8800 /home failed (HTTP ${resp.status})`);
    return CampusNetSrunClient.parseHomeOnlineDevices(await resp.text());
  }

  async kickDevice(onlineId, userMac, csrfToken) {
    const qs = new URLSearchParams({ id: onlineId, user_mac: userMac }).toString();
    const resp = await fetch(`${this.selfServiceBaseUrl}/home/delete?${qs}`, {
      method: "POST",
      redirect: "manual",
      headers: {
        Accept: "text/html,application/xhtml+xml",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Referer: `${this.selfServiceBaseUrl}/home`,
        Cookie: this.cookieHeader,
      },
      body: new URLSearchParams({ "_csrf-8800": csrfToken }).toString(),
    });
    if (![200, 302].includes(resp.status)) {
      throw new CampusApiError(`Srun 8800 kickDevice failed (HTTP ${resp.status})`);
    }
    return resp.status;
  }
}

export class HitAgentClient {
  constructor(baseUrl = "https://agent.hit.edu.cn", cookieHeader = "", csrfToken = "") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = cookieHeader.trim() ? sanitizeCookieHeader(cookieHeader) : "";
    this.csrfToken = csrfToken.trim();
  }

  _headers(isJson = false) {
    const h = {
      Accept: "application/json, text/plain, */*",
      "x-csrf-token": this.csrfToken,
      "x-top-region": "cn-north-1",
      "accept-language": "zh",
    };
    if (isJson) h["Content-Type"] = "application/json; charset=UTF-8";
    if (this.cookieHeader) h.Cookie = this.cookieHeader;
    return h;
  }

  async fetchPlatformConfig() {
    const resp = await fetch(`${this.baseUrl}/api/platform/config?returnEnvs=true&returnSetting=true`, {
      headers: this._headers(),
    });
    if (resp.status === 401) throw new SessionExpiredError("HitAgent session expired (HTTP 401)");
    if (!resp.ok) throw new CampusApiError(`HitAgent platform/config failed (HTTP ${resp.status})`);
    return (await resp.json())?.Result ?? {};
  }

  async checkLogin() {
    const resp = await fetch(`${this.baseUrl}/api/auth/checkLogin`, { headers: this._headers() });
    if (!resp.ok) throw new CampusApiError(`HitAgent checkLogin failed (HTTP ${resp.status})`);
    return (await resp.json())?.Result ?? {};
  }

  async invokeIamAction(action, payload = {}, version = "2024-12-25") {
    const qs = new URLSearchParams({ Action: action, Version: version }).toString();
    const resp = await fetch(`${this.baseUrl}/api/iam?${qs}`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify(payload),
    });
    if (resp.status === 401) throw new SessionExpiredError("HitAgent IAM request requires login (HTTP 401)");
    if (!resp.ok) throw new CampusApiError(`HitAgent IAM ${action} failed (HTTP ${resp.status})`);
    return (await resp.json())?.Result ?? {};
  }

  async checkForceSso(tenantName = "dev") {
    return Boolean((await this.invokeIamAction("CheckForceSSO", { TenantName: tenantName })).ForceSSO);
  }

  async listTenantIdps(tenantName = "dev", limit = 10, offset = 0) {
    const res = await this.invokeIamAction("ListTenantIDP", { TenantName: tenantName, Limit: limit, Offset: offset });
    return Array.isArray(res.List) ? res.List : [];
  }

  async initiateCasLogin(idpId = "1", redirectUrl = "/product/llm") {
    const resp = await fetch(`${this.baseUrl}/api/auth/login`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify({ SSO: "CAS", IdpID: String(idpId), RedirectUrl: redirectUrl }),
    });
    if (!resp.ok) throw new CampusApiError(`HitAgent CAS login initiation failed (HTTP ${resp.status})`);
    return String((await resp.json())?.redirect_uri ?? "");
  }

  async fetchSelfInfo() {
    return (await this.invokeIamAction("GetSelfInfo", {}))?.User ?? {};
  }

  async createPersonalWorkspace() {
    return String((await this.invokeIamAction("CreatePersonalWorkspace", {}))?.ID ?? "");
  }

  async invokeAppAction(action, payload = {}, version = "2023-08-01") {
    const qs = new URLSearchParams({ Action: action, Version: version }).toString();
    const resp = await fetch(`${this.baseUrl}/api/app?${qs}`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify(payload),
    });
    if (resp.status === 401) throw new SessionExpiredError("HitAgent App request requires login (HTTP 401)");
    if (!resp.ok) throw new CampusApiError(`HitAgent App ${action} failed (HTTP ${resp.status})`);
    return (await resp.json())?.Result ?? {};
  }

  async listAppCategories() {
    const cats = (await this.invokeAppAction("ListAppCenterCategory", {}))?.Categories;
    return Array.isArray(cats) ? cats : [];
  }

  async listAppCenter({ pageNumber = 1, pageSize = 30, categoryCode = "", search = "" } = {}) {
    const filter = {};
    if (categoryCode) filter.CategoryCode = categoryCode;
    if (search) filter.Search = search;
    return this.invokeAppAction("ListAppCenter", {
      ListOpt: { PageNumber: pageNumber, PageSize: pageSize },
      Filter: filter,
    });
  }

  async fetchAppDetail(appId) {
    return this.invokeAppAction("GetAppCenterDetail", { AppID: String(appId) });
  }

  async fetchAigwToken(provider = "volc") {
    const qs = new URLSearchParams({ provider }).toString();
    const resp = await fetch(`${this.baseUrl}/api/bypass/app/aigw/v1/token?${qs}`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify({ AppKey: "" }),
    });
    if (resp.status === 401) throw new SessionExpiredError("HitAgent AIGW token requires login (HTTP 401)");
    if (!resp.ok) throw new CampusApiError(`HitAgent AIGW token failed (HTTP ${resp.status})`);
    return String((await resp.json())?.Token ?? "");
  }
}

export class RainClassroomClient {
  constructor(
    baseUrl = "https://course.hitsz.edu.cn",
    cookieHeader = "",
    csrfToken = "",
    universityId = 2734,
    platformId = 3,
  ) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.cookieHeader = cookieHeader.trim() ? sanitizeCookieHeader(cookieHeader) : "";
    this.csrfToken = csrfToken.trim();
    this.universityId = universityId;
    this.platformId = platformId;
  }

  _headers(isJson = false) {
    const h = {
      Accept: "application/json, text/plain, */*",
      "university-id": String(this.universityId),
      "platform-id": String(this.platformId),
      xtbz: "cloud",
      "terminal-type": "web",
      "x-client": "web",
    };
    if (this.csrfToken) h["X-CSRFToken"] = this.csrfToken;
    if (isJson) h["Content-Type"] = "application/json; charset=UTF-8";
    if (this.cookieHeader) h.Cookie = this.cookieHeader;
    return h;
  }

  async _get(path, query = {}) {
    const params = new URLSearchParams({ term: "latest", uv_id: String(this.universityId) });
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined && v !== null) params.set(k, String(v));
    }
    const resp = await fetch(`${this.baseUrl}${path}?${params.toString()}`, { headers: this._headers() });
    if (resp.status === 401 || resp.status === 403) {
      throw new SessionExpiredError(`RainClassroomPro auth required (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`RainClassroomPro GET ${path} failed (HTTP ${resp.status})`);
    return resp.json();
  }

  async fetchUniversityInfo(hostName = "course.hitsz.edu.cn") {
    return (await this._get("/edu_admin/get_custom_university_info/", { host_name: hostName, no_loading: "true" }))?.data ?? {};
  }

  async fetchUserBasicInfo() {
    return this._get("/edu_admin/get_user_basic_info/");
  }

  async listMicroPages() {
    const data = (await this._get("/c27/api/v1/home_page_management/micro_page/lists/"))?.data;
    return Array.isArray(data) ? data : [];
  }

  async fetchClassifyList(microId = 250) {
    return (await this._get("/mooc-api/v1/lms/get_classify_list/", { micro_id: microId, has_product_classify: 1 }))?.data ?? {};
  }

  async listProducts({ page = 1, pageSize = 10, query = "", appid = 10000 } = {}) {
    const qs = new URLSearchParams({ term: "latest", uv_id: String(this.universityId) }).toString();
    const resp = await fetch(`${this.baseUrl}/mooc-api/v1/lms/get_product_list/?${qs}`, {
      method: "POST",
      headers: this._headers(true),
      body: JSON.stringify({ page, page_size: pageSize, appid, query }),
    });
    if (!resp.ok) throw new CampusApiError(`RainClassroomPro get_product_list failed (HTTP ${resp.status})`);
    return (await resp.json())?.data ?? {};
  }

  async fetchProductBasicInfo(sign) {
    return (await this._get("/mooc-api/v1/lms/product/get_product_basic_info/", { sign }))?.data ?? {};
  }

  async listProductClassrooms(sign) {
    const data = (await this._get("/mooc-api/v1/lms/product/classroom_list/", { sign }))?.data;
    return Array.isArray(data) ? data : [];
  }

  async fetchCourseDetail(classroomId) {
    return (await this._get("/mooc-api/v1/lms/product/get_course_detail/", { cid: classroomId }))?.data ?? {};
  }

  async fetchSkuPayDetail(classroomId, sign) {
    return (await this._get("/mooc-api/v1/lms/product/sku_pay_detail/", { cid: classroomId, sign }))?.data ?? {};
  }

  async fetchOpenVideoPlayurl(videoId, provider = "cc") {
    return (
      await this._get("/api/open/audiovideo/playurl", {
        video_id: videoId,
        provider,
        file_type: 1,
        is_single: 0,
      })
    )?.data ?? {};
  }
}

export function isBadmintonSlotAvailable(day, hour) {
  if (!day?.isAvail) return false;
  const slot = `${String(hour).padStart(2, "0")}:00:00`;
  const occupied = new Set((day.data ?? []).map((item) => String(item?.occupationTime ?? "")));
  if (occupied.has(slot)) return false;
  const slotStart = hour * 60;
  const slotEnd = (hour + 1) * 60;
  for (const block of day.timeBlocks ?? []) {
    const [sh, sm] = String(block?.startTime ?? "").split(":").map(Number);
    const [eh, em] = String(block?.endTime ?? "").split(":").map(Number);
    if (!Number.isFinite(sh) || !Number.isFinite(sm) || !Number.isFinite(eh) || !Number.isFinite(em)) continue;
    if (sh * 60 + sm < slotEnd && eh * 60 + em > slotStart) return false;
  }
  return true;
}

export function listAvailableBadmintonSlots(day, hours = Array.from({ length: 14 }, (_, i) => i + 8)) {
  return hours
    .filter((h) => isBadmintonSlotAvailable(day, h))
    .map((h) => `${String(h).padStart(2, "0")}:00-${String(h + 1).padStart(2, "0")}:00`);
}

export class BadmintonBookingClient {
  constructor(baseUrl = "https://dxcdp.hitsz.edu.cn", token = "") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    let raw = String(token ?? "").trim();
    if (raw.startsWith("{")) {
      try {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object" && "value" in parsed) {
          raw = String(parsed.value).trim();
        }
      } catch {
        // Keep raw token string if not JSON.
      }
    }
    this.token = raw;
  }

  async _get(path, query = null) {
    const qs = query ? `?${new URLSearchParams(query).toString()}` : "";
    const resp = await fetch(`${this.baseUrl}${path}${qs}`, {
      headers: {
        Accept: "application/json",
        Origin: this.baseUrl,
        Referer: `${this.baseUrl}/biz/`,
        token: this.token,
      },
    });
    if (resp.status === 401 || resp.status === 403) {
      throw new SessionExpiredError(`dxcdp badminton token expired (HTTP ${resp.status})`);
    }
    if (!resp.ok) throw new CampusApiError(`dxcdp badminton request failed (HTTP ${resp.status})`);
    const data = await resp.json();
    if (data?.code === 401 || (data?.code === 500 && String(data?.msg ?? "").includes("参数缺失"))) {
      throw new SessionExpiredError(`dxcdp badminton token rejected: ${data?.msg}`);
    }
    if (data?.code !== 0) throw new CampusApiError(`dxcdp badminton API error: ${JSON.stringify(data)}`);
    return data;
  }

  async listCourts() {
    const rows = (await this._get("/api/dspBdmResource/list"))?.rows;
    return Array.isArray(rows) ? rows : [];
  }

  async fetchUserInfo() {
    const data = (await this._get("/api/system/getUserInfo"))?.data;
    return data && typeof data === "object" ? data : {};
  }

  async fetchOptionalTimes(bdmId) {
    const data = (await this._get("/api/dspApproveApplyBdm/getOptionalTime", { bdmId: String(bdmId) }))?.data;
    return Array.isArray(data) ? data : [];
  }
}
