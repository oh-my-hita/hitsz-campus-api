"""Lightweight zero-dependency Python 3 reference clients for HITSZ / HIT campus APIs.

Uses only the Python standard library (`urllib.request`, `hashlib`, `json`, `re`).
Disables automatic HTTP redirects so 302 redirects to CAS login are reliably detected.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


class CampusApiError(RuntimeError):
    """Base error for campus API protocol failures."""


class SessionExpiredError(CampusApiError):
    """Raised when the upstream service returns 3xx/401/403 or a login HTML page."""


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


def _build_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(_NoRedirectHandler())


def _sanitize_cookie_header(cookie_header: str) -> str:
    if not cookie_header or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in cookie_header):
        raise ValueError("Cookie header must be non-empty and free of control characters")
    return cookie_header.strip()


def _http_request(
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    body: Optional[bytes] = None,
    timeout: float = 15.0,
) -> Tuple[int, Dict[str, str], str]:
    req = urllib.request.Request(url=url, data=body, headers=headers or {}, method=method)
    opener = _build_opener()
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, dict(resp.headers.items()), raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return exc.code, dict(exc.headers.items()), raw


def parse_eas_weeks(zc_raw: str) -> List[int]:
    """Parse EAS ZC field: either 1-based bitmask ('0111...') or Chinese week ranges."""
    zc = zc_raw.strip()
    if len(zc) >= 2 and set(zc).issubset({"0", "1"}):
        return [idx for idx in range(1, len(zc)) if zc[idx] == "1"]
    cleaned = re.sub(r"[第周]", "", zc)
    weeks = set()
    for seg in re.split(r"[,，、;；]", cleaned):
        part = seg.strip()
        if not part:
            continue
        odd_only = "单" in part
        even_only = "双" in part
        m_range = re.search(r"(\d+)\s*[-~—–至]\s*(\d+)", part)
        if m_range:
            start, end = int(m_range.group(1)), int(m_range.group(2))
            for w in range(start, end + 1):
                if odd_only and w % 2 == 0:
                    continue
                if even_only and w % 2 != 0:
                    continue
                if 1 <= w <= 30:
                    weeks.add(w)
            continue
        m_single = re.match(r"^(\d+)$", part)
        if m_single:
            w = int(m_single.group(1))
            if 1 <= w <= 30:
                weeks.add(w)
    return sorted(weeks)


class HitszEasWebClient:
    """Reference client for HITSZ Web EAS (jw.hitsz.edu.cn / jw-hitsz-edu-cn.hitsz.edu.cn)."""

    def __init__(
        self,
        base_url: str,
        cookie_header: str,
        timeout: float = 15.0,
        fallback_base_url: Optional[str] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.fallback_base_url = fallback_base_url.rstrip("/") if fallback_base_url else None
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.timeout = timeout

    def _post_form_once(self, target_base: str, path: str, form: Dict[str, str], referer_path: str) -> Any:
        encoded = urllib.parse.urlencode(form).encode("utf-8")
        status, _, body = _http_request(
            "POST",
            f"{target_base}{path}",
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Origin": target_base,
                "Referer": f"{target_base}{referer_path}",
                "RoleCode": "01",
                "X-Requested-With": "XMLHttpRequest",
                "Cookie": self.cookie_header,
            },
            body=encoded,
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"EAS web session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"EAS request failed (HTTP {status})")
        if body.lstrip().lower().startswith(("<!doctype", "<html")):
            raise SessionExpiredError("EAS returned login HTML page")
        return json.loads(body)

    def _post_form(self, path: str, form: Dict[str, str], referer_path: str = "/authentication/main") -> Any:
        # Respect the cookie's origin / user-selected channel first (direct jw.hitsz.edu.cn now also
        # issues Spring Session SESSION cookies). Only on session redirect, retry once across DIRECT <-> PROXY.
        try:
            return self._post_form_once(self.base_url, path, form, referer_path)
        except SessionExpiredError:
            if self.fallback_base_url and self.fallback_base_url != self.base_url:
                res = self._post_form_once(self.fallback_base_url, path, form, referer_path)
                self.base_url = self.fallback_base_url
                return res
            raise

    def fetch_profile(self) -> Dict[str, Any]:
        payload = self._post_form("/UserManager/queryxsxx", {})
        return payload.get("content", payload)

    def fetch_terms(self) -> List[Dict[str, Any]]:
        # Live jw.hitsz.edu.cn returns HTTP 404 on legacy /component/queryxnxqlist.
        # Use Web-native /component/queryxnxqdata and fall back only to Web /component/queryXnxq
        # (never to Mobile /app/commapp/queryxnxqlist, which rejects Web SESSION cookies with 401).
        try:
            payload = self._post_form("/component/queryxnxqdata", {}, referer_path="/authentication/main")
        except CampusApiError as exc:
            if "HTTP 404" not in str(exc):
                raise
            payload = self._post_form("/component/queryXnxq", {}, referer_path="/Xsxk/query/1")
        if isinstance(payload, list):
            return payload
        return payload.get("content") or payload.get("data") or []

    def fetch_timetable(self, year_code: str, term_code: str) -> List[Dict[str, Any]]:
        rows = self._post_form(
            "/xszykb/queryxszykbzong",
            {"xn": year_code, "xq": term_code, "xnxq": f"{year_code}-{term_code}"},
            referer_path="/xszykb/queryxszykb",
        )
        items = rows if isinstance(rows, list) else rows.get("content", [])
        parsed: List[Dict[str, Any]] = []
        for row in items:
            key = str(row.get("KEY") or row.get("key") or "")
            dow_match = re.search(r"xq(\d+)_", key, re.IGNORECASE)
            dow = int(dow_match.group(1)) if dow_match else int(row.get("XQJ") or 0)
            sksj = str(row.get("SKSJ") or "").strip()
            name = sksj.splitlines()[0].split("备注:")[0].split("[")[0].strip() if sksj else str(row.get("KCMC") or "")
            parsed.append(
                {
                    "code": row.get("KCDM", ""),
                    "name": name,
                    "day_of_week": dow,
                    "begin_period": int(row.get("KSJC") or 1),
                    "end_period": int(row.get("JSJC") or 1),
                    "weeks": parse_eas_weeks(str(row.get("ZC") or "")),
                }
            )
        return parsed

    def _post_json(self, path: str, payload: Dict[str, Any], referer_path: str = "/cjgl/grcjcx/cjxqList") -> Any:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        status, _, body = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Content-Type": "application/json; charset=UTF-8",
                "Origin": self.base_url,
                "Referer": f"{self.base_url}{referer_path}",
                "RoleCode": "01",
                "X-Requested-With": "XMLHttpRequest",
                "Cookie": self.cookie_header,
            },
            body=encoded,
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"EAS web session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"EAS request failed (HTTP {status})")
        if body.lstrip().lower().startswith(("<!doctype", "<html")):
            raise SessionExpiredError("EAS returned login HTML page")
        return json.loads(body)

    def fetch_gpa(self) -> Dict[str, Any]:
        return self._post_form("/cjgl/grcjcx/getgpa", {}, referer_path="/cjgl/grcjcx/go/1")

    def fetch_required_credit_progress(
        self,
        pylx: str = "1",
        pyfah: str = "",
        xh: str = "",
    ) -> Dict[str, Any]:
        payload = self._post_json(
            "/cjgl/cjzhtjcx/cjcx/queryBxkqk?sf_request_type=ajax",
            {"pylx": pylx, "pyfah": pyfah, "xh": xh},
            referer_path="/cjgl/grcjcx/cjxqList",
        )
        return payload.get("content", payload)

    def fetch_credit_category_requirements(
        self,
        pylx: str = "1",
        pyfah: str = "",
        xh: str = "",
        kclb: str = "",
        kcxz: str = "",
    ) -> List[Dict[str, Any]]:
        payload = self._post_json(
            "/cjgl/cjzhtjcx/cjcx/queryXflbyq1?sf_request_type=ajax",
            {"pylx": pylx, "pyfah": pyfah, "xh": xh, "kclb": kclb, "kcxz": kcxz},
            referer_path="/cjgl/grcjcx/cjxqList",
        )
        content = payload.get("content", payload) if isinstance(payload, dict) else payload
        if isinstance(content, dict) and isinstance(content.get("xflbyq"), dict):
            return content["xflbyq"].get("list", [])
        return content.get("list", []) if isinstance(content, dict) else (content if isinstance(content, list) else [])

    def fetch_credit_module_requirements(
        self,
        pylx: str = "1",
        pyfah: str = "",
        xh: str = "",
    ) -> List[Dict[str, Any]]:
        payload = self._post_json(
            "/cjgl/cjzhtjcx/cjcx/queryMkyq?sf_request_type=ajax",
            {"pylx": pylx, "pyfah": pyfah, "xh": xh},
            referer_path="/cjgl/grcjcx/cjxqList",
        )
        content = payload.get("content", payload) if isinstance(payload, dict) else payload
        if isinstance(content, dict) and isinstance(content.get("mkyq"), dict):
            return content["mkyq"].get("list", [])
        return content.get("list", []) if isinstance(content, dict) else (content if isinstance(content, list) else [])

    def fetch_credit_plan_courses(
        self,
        pylx: str = "1",
        pyfah: str = "",
        xh: str = "",
        kclb: str = "",
        kcxz: str = "",
    ) -> List[Dict[str, Any]]:
        payload = self._post_json(
            "/cjgl/cjzhtjcx/cjcx/queryFaKzkc?sf_request_type=ajax",
            {"pylx": pylx, "pyfah": pyfah, "xh": xh, "kclb": kclb, "kcxz": kcxz},
            referer_path="/cjgl/grcjcx/cjxqList",
        )
        content = payload.get("content", payload) if isinstance(payload, dict) else payload
        if isinstance(content, dict) and isinstance(content.get("fakzkc"), dict):
            return content["fakzkc"].get("list", [])
        return content.get("list", []) if isinstance(content, dict) else (content if isinstance(content, list) else [])

    def fetch_calendar_months(self, year_code: str, term_code: str) -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/Xiaoli/queryMonthList",
            {"xn": year_code, "xq": term_code},
            referer_path="/Xiaoli/xlcx",
        )
        content = payload.get("content", payload) if isinstance(payload, dict) else payload
        return content if isinstance(content, list) else []

    def fetch_exams(self, year_code: str = "", term_code: str = "") -> List[Dict[str, Any]]:
        form: Dict[str, str] = {}
        if year_code:
            form["xn"] = year_code
        if term_code:
            form["xq"] = term_code
        payload = self._post_form(
            "/kscxtj/queryXsksByxhList",
            form,
            referer_path="/kscxtj/queryXskscxByXh",
        )
        return payload.get("list", []) if isinstance(payload, dict) else []

    def add_favorite(self, permission_code: str) -> Dict[str, Any]:
        return self._post_form("/component/shouCang", {"qxdm": permission_code}, referer_path="/student_index")

    def remove_favorite(self, permission_code: str) -> Dict[str, Any]:
        return self._post_form("/component/qxshouCang", {"qxdm": permission_code}, referer_path="/student_index")

    def add_schedule_item(self, title: str, content: str, time_str: str, category_code: str, visible: str = "1") -> Dict[str, Any]:
        return self._post_form(
            "/component/rcxxAdd",
            {"bt": title, "nr": content, "sj": time_str, "lb": category_code, "sfxs": visible},
            referer_path="/authentication/main",
        )

    def delete_schedule_item(self, schedule_id: str) -> Dict[str, Any]:
        return self._post_form("/component/rcxxdel", {"id": schedule_id}, referer_path="/authentication/main")

    def fetch_graduation_windows(self, sffx: str = "0", kgzt: str = "1", xsid: str = "") -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/bysjcomponent/queryBynfxs",
            {"sffx": sffx, "kgzt": kgzt, "xsid": xsid},
            referer_path="/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
        )
        content = payload.get("content") if isinstance(payload, dict) else payload
        return content if isinstance(content, list) else []

    def fetch_graduation_applications(self, bynf: str, pch: str = "01", sffx: str = "0") -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/bysj/xsxdstm/queryXssq",
            {"bynf": bynf, "pch": pch, "sffx": sffx},
            referer_path="/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
        )
        if isinstance(payload, list):
            return payload
        return payload.get("content") or payload.get("list") or []

    def search_graduation_topics(
        self,
        bynf: str,
        pch: str = "01",
        sffx: str = "0",
        jsxm: str = "",
        yxdm: str = "",
        page_num: int = 1,
        page_size: int = 10,
    ) -> Dict[str, Any]:
        return self._post_form(
            "/bysj/xsxdstm/querydsListByyhyx",
            {
                "jsxm": jsxm,
                "yxdm": yxdm,
                "bynf": bynf,
                "pch": pch,
                "sffx": sffx,
                "pageNum": str(page_num),
                "pageSize": str(page_size),
            },
            referer_path="/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
        )

    def fetch_graduation_topic_detail(self, dstmsqb_id: str) -> Dict[str, Any]:
        boundary = "----HitszCampusApiBysjBoundary"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="dstmsqb_id"\r\n\r\n'
            f"{dstmsqb_id}\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/bysj/sygc/queryDssq",
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Origin": self.base_url,
                "Referer": f"{self.base_url}/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
                "RoleCode": "01",
                "X-Requested-With": "XMLHttpRequest",
                "Cookie": self.cookie_header,
            },
            body=body,
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"EAS web session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"EAS bysj topic detail failed (HTTP {status})")
        parsed = json.loads(raw)
        items = parsed.get("list") if isinstance(parsed, dict) else []
        return items[0] if isinstance(items, list) and items else {}

    def fetch_graduation_advisor_profile(self, zgh: str) -> Dict[str, Any]:
        payload = self._post_form(
            "/bysj/xsxdstm/queryDsOne",
            {"zgh": zgh},
            referer_path="/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
        )
        return payload if isinstance(payload, dict) else {}

    def fetch_workflow_approval_timeline(self, ywlcdm: str, ywlcslid: str) -> Dict[str, Any]:
        payload = self._post_form(
            "/gzlshywlc/queryShywlcShck",
            {"ywlcdm": ywlcdm, "ywlcslid": ywlcslid},
            referer_path="/bysj/xsxdstm/queryXsxdsxx/XSDSXTB",
        )
        return payload if isinstance(payload, dict) else {}

    def fetch_retake_flags(self) -> List[Dict[str, Any]]:
        payload = self._post_form("/cjgl/grcjcx/bkcxbjList", {}, referer_path="/cjgl/grcjcx/go/1")
        return payload if isinstance(payload, list) else []

    def fetch_midterm_scores(
        self,
        xn: str = "",
        xq: str = "",
        kcmc: str = "",
        pylx: str = "1",
        current: int = 1,
        page_size: int = 16,
    ) -> Dict[str, Any]:
        payload = self._post_json(
            "/cjgl/grcjcx/qzcjcx",
            {"xn": xn, "xq": xq, "kcmc": kcmc, "pylx": pylx, "current": current, "pageSize": page_size},
            referer_path="/cjgl/grcjcx/goqz/1",
        )
        return payload.get("content", {}) if isinstance(payload, dict) else {}

    def search_course_catalog(
        self,
        kcmc: str = "",
        page_num: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        payload = self._post_form(
            "/kck/kcxxwh/queryKcxxwhList",
            {"pageNum": str(page_num), "pageSize": str(page_size), "kcmc": kcmc, "sfckkc": "1"},
            referer_path="/kck/kcxxwh/getXsck",
        )
        return payload if isinstance(payload, dict) else {"total": 0, "list": []}

    def fetch_lottery_results(self, xn: str, xq: str, pylx: str = "1") -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/Xsxkcq/queryCqjgcxList",
            {
                "p_pylx": pylx,
                "mxpylx": pylx,
                "p_xn": xn,
                "p_xq": xq,
                "p_xnxq": f"{xn}{xq}",
                "p_id": "",
                "p_sfcqjgxqcx": "",
            },
            referer_path=f"/Xsxkcq/queryCqjgcxList/{pylx}",
        )
        items = payload.get("xkxxList") if isinstance(payload, dict) else []
        return items if isinstance(items, list) else []


class HitszEasMobileClient:
    """Reference client for HITSZ Mobile EAS (mjw.hitsz.edu.cn/incoSpringBoot)."""

    def __init__(
        self,
        base_url: str,
        bearer_value: str = "",
        cookie_header: str = "",
        role_code: str = "06",
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.bearer_value = bearer_value.strip()
        self.cookie_header = _sanitize_cookie_header(cookie_header) if cookie_header.strip() else ""
        self.role_code = role_code
        self.timeout = timeout

    def _base_headers(self, auth_header: str, role_code: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Accept": "*/*",
            "_lang": "cn",
            "rolecode": role_code or self.role_code,
            "authorization": auth_header,
        }
        if self.cookie_header:
            headers["Cookie"] = self.cookie_header
        return headers

    def _post_form(self, path: str, form: Dict[str, str], auth_header: str, role_code: Optional[str] = None) -> Any:
        headers = self._base_headers(auth_header, role_code)
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        status, _, body = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers=headers,
            body=urllib.parse.urlencode(form).encode("utf-8"),
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"Mobile EAS session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Mobile EAS request failed (HTTP {status})")
        return json.loads(body)

    def _post_json(self, path: str, payload: Dict[str, Any], role_code: Optional[str] = None) -> Any:
        headers = self._base_headers(f"bearer {self.bearer_value}", role_code)
        headers["Content-Type"] = "application/json; charset=UTF-8"
        status, _, body = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers=headers,
            body=json.dumps(payload).encode("utf-8"),
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"Mobile EAS session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Mobile EAS request failed (HTTP {status})")
        return json.loads(body)

    def query_rsa_setting(self, prelogin_basic_auth: str) -> Dict[str, Any]:
        return self._post_form("/component/queryApplicationSetting/rsa", {}, prelogin_basic_auth, role_code="01")

    def fetch_rsa_key(self, prelogin_basic_auth: str) -> Dict[str, Any]:
        return self._post_form("/c_raskey", {}, prelogin_basic_auth, role_code="06")

    def login_ldap(self, username: str, password: str, prelogin_basic_auth: str) -> Dict[str, Any]:
        resp = self._post_form(
            "/authentication/ldap",
            {"username": username, "password": password},
            prelogin_basic_auth,
            role_code="06",
        )
        if isinstance(resp, dict) and resp.get("access_token"):
            self.bearer_value = str(resp["access_token"]).strip()
        return resp

    def fetch_terms(self) -> List[Dict[str, Any]]:
        payload = self._post_form("/app/commapp/queryxnxqlist", {}, f"bearer {self.bearer_value}")
        return payload.get("content", []) if isinstance(payload, dict) else []

    def fetch_weeks(self, year_code: str, term_code: str) -> List[Dict[str, Any]]:
        payload = self._post_json("/app/commapp/queryzclistbyxnxq", {"xn": year_code, "xq": term_code})
        return payload.get("content", []) if isinstance(payload, dict) else []

    def fetch_day_schedule(self, date_str: str) -> List[Dict[str, Any]]:
        payload = self._post_form("/app/kbrcbyapp/querykbrcbyday", {"nyr": date_str}, f"bearer {self.bearer_value}")
        return payload.get("content", []) if isinstance(payload, dict) else []

    def fetch_schedule_overview(self, date_str: str) -> List[Dict[str, Any]]:
        payload = self._post_form("/app/kbrcbyapp/querykbrczong", {"nyr": date_str}, f"bearer {self.bearer_value}")
        return payload.get("content", []) if isinstance(payload, dict) else []

    def fetch_scores(self, year_code: str, term_code: str, flag: str = "qm") -> List[Dict[str, Any]]:
        payload = self._post_json(
            "/app/cjgl/xscjList?_lang=zh_CN",
            {"xn": year_code, "xq": term_code, "qzqmFlag": flag, "type": "json"},
        )
        return payload.get("content", []) if isinstance(payload, dict) else []

    def fetch_gpa_summary(self, pylx: str = "1") -> Dict[str, Any]:
        payload = self._post_json(
            "/app/cjgl/xfj",
            {"type": "json", "ksxnxq": "-1-1", "jsxnxq": "-1-1", "pylx": pylx},
        )
        return payload.get("content", payload) if isinstance(payload, dict) else {}

    def fetch_classroom_occupancy(self, date_str: str, building_code: str) -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/app/kbrcbyapp/querycdzyxx",
            {"nyr": date_str, "jxl": building_code},
            f"bearer {self.bearer_value}",
        )
        return payload.get("content", []) if isinstance(payload, dict) else []


class CampusCardClient:
    """Reference client for HITSZ Info Portal Campus Card (dxcdp.hitsz.edu.cn/portal-api)."""

    def __init__(self, base_url: str, portal_header_value: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.portal_header_value = portal_header_value.strip()
        self.timeout = timeout

    def _get(self, path_and_query: str) -> Dict[str, Any]:
        status, _, body = _http_request(
            "GET",
            f"{self.base_url}{path_and_query}",
            headers={
                "Accept": "application/json, text/plain, */*",
                "Referer": f"{self.base_url}/portal/",
                "token": self.portal_header_value,
            },
            timeout=self.timeout,
        )
        if status in (401, 403):
            raise SessionExpiredError(f"Portal session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Portal returned HTTP {status}")
        payload = json.loads(body)
        code = payload.get("code")
        if code == 401 or (code == 500 and "参数缺失" in str(payload.get("msg", ""))):
            raise SessionExpiredError("Portal header credential rejected")
        if code != 0:
            raise CampusApiError(f"Portal business error: {payload.get('msg')}")
        return payload

    def fetch_balance_cents(self) -> int:
        payload = self._get("/portal-api/index/getBillSummaryBySno")
        return int(str(payload["data"]["cardbalance"]).strip())

    def fetch_transactions(self, page: int = 1, page_size: int = 20) -> Dict[str, Any]:
        query = urllib.parse.urlencode({"status": "1", "pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/index/getBillDetailList?{query}")

    def fetch_work_notices(self, page: int = 1, page_size: int = 10) -> List[Any]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/info/workNotice?{query}").get("data", [])

    def fetch_app_entrances(self) -> List[Dict[str, Any]]:
        return self._get("/portal-api/index/getAppEntrances").get("data", [])

    def fetch_book_borrows(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/index/getBookDetailList?{query}")

    def fetch_info_feed(
        self,
        feed_type: str = "workNotice",
        page: int = 1,
        page_size: int = 10,
    ) -> List[Dict[str, str]]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        rows = self._get(f"/portal-api/info/{feed_type}?{query}").get("data", [])
        normalized: List[Dict[str, str]] = []
        for item in rows if isinstance(rows, list) else []:
            if isinstance(item, list) and len(item) >= 3:
                normalized.append(
                    {
                        "url": str(item[0]),
                        "title": str(item[1]),
                        "publish_time": str(item[2]),
                        "source_dept": str(item[3]) if len(item) >= 4 else "",
                    }
                )
        return normalized

    def fetch_hot_app_entrances(self) -> List[Dict[str, Any]]:
        return self._get("/portal-api/index/getHotAppEntrances").get("data", [])

    def fetch_new_services(self, page: int = 1, page_size: int = 10) -> List[Dict[str, Any]]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/service/new/s?{query}").get("data", [])

    def fetch_daily_service_ranking(self, page: int = 1, page_size: int = 10) -> List[Dict[str, Any]]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/service/ranking/day?{query}").get("data", [])

    def fetch_my_tasks(self, status: int = 0, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        query = urllib.parse.urlencode({"status": str(status), "pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/personal/myTask?{query}").get("data", {})

    def fetch_my_applications(self, status: int = 0, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        query = urllib.parse.urlencode({"status": str(status), "pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/personal/myApply?{query}").get("data", {})

    def fetch_my_collections(self, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        query = urllib.parse.urlencode({"pageNum": str(page), "pageSize": str(page_size)})
        return self._get(f"/portal-api/collect/mycollect?{query}").get("data", {})


class LibrarySmartWallSigner:
    """MD5 request signer for utszlib.edu.cn/smart-wall_api."""

    SIGN_SALT = "wm-receive-confirm"
    LANG = "zh_CN"

    @staticmethod
    def md5_hex(text: str) -> str:
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    @classmethod
    def signed_url(cls, base_url: str, path: str, seed: str) -> str:
        nonce = cls.md5_hex(seed)
        signature = cls.md5_hex(f"lang={cls.LANG}nonce={nonce}{cls.SIGN_SALT}")
        endpoint = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
        return f"{endpoint}?lang={cls.LANG}&nonce={nonce}&signature={signature}"


class SilentPodSigner:
    """MD5 request signer for utszlib.edu.cn/space-reservation-fg/x-space-reservation-api."""

    SIGN_SALT = "pima_space_reservation_fg"
    LANG = "zh_CN"

    @classmethod
    def canonical_string(
        cls,
        query: Sequence[Tuple[str, str]],
        nonce: str,
        tracking_id: str,
        body_fields: Optional[Dict[str, str]] = None,
    ) -> str:
        pairs: Dict[str, str] = {}
        for k, v in query:
            if k and v and k not in pairs:
                pairs[k] = v
        for k, v in (body_fields or {}).items():
            if k and k not in pairs:
                pairs[k] = v
        pairs["lang"] = cls.LANG
        pairs["nonce"] = nonce
        pairs["trackingId"] = tracking_id
        ordered = sorted(pairs.items(), key=lambda kv: kv[0].encode("utf-8"))
        return "".join(f"{k}={v}" for k, v in ordered)

    @classmethod
    def signed_url(
        cls,
        base_url: str,
        path: str,
        query: Sequence[Tuple[str, str]],
        nonce: str,
        tracking_id: str,
        body_fields: Optional[Dict[str, str]] = None,
    ) -> str:
        canonical = cls.canonical_string(query, nonce, tracking_id, body_fields)
        signature = hashlib.md5((canonical + cls.SIGN_SALT).encode("utf-8")).hexdigest()
        items: List[Tuple[str, str]] = [(k, v) for k, v in query if k and v]
        items.extend([("lang", cls.LANG), ("nonce", nonce), ("trackingId", tracking_id), ("signature", signature)])
        encoded = "&".join(
            f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}" for k, v in items
        )
        return f"{base_url.rstrip('/')}/{path.lstrip('/')}?{encoded}"


def parse_lims_schedule_rows(rows: Sequence[Sequence[Any]]) -> List[Dict[str, Any]]:
    """Parse LIMS 2D JSON rows, excluding exam (-paikao), theory ([理]), and column 14 (student IDs)."""
    seen = set()
    sessions: List[Dict[str, Any]] = []
    for row in rows:
        if len(row) <= 7:
            continue
        code = str(row[0] or "").strip()
        course_name = str(row[1] or "").strip()
        if not code or not course_name:
            continue
        if code.lower().endswith("-paikao") or course_name.startswith("[理]"):
            continue
        weekday = int(row[4])
        start_sec = int(row[5])
        end_sec = max(start_sec, int(row[6]))
        room = str(row[11]).strip() if len(row) > 11 and row[11] is not None else None
        for week in parse_eas_weeks(str(row[7] or "")):
            dedup = f"{code}|{week}|{weekday}|{start_sec}"
            if dedup in seen:
                continue
            seen.add(dedup)
            sessions.append(
                {
                    "id": dedup,
                    "course_name": course_name,
                    "week": week,
                    "weekday": weekday,
                    "start_section": start_sec,
                    "end_section": end_sec,
                    "room": room,
                }
            )
    return sorted(sessions, key=lambda x: (x["week"], x["weekday"], x["start_section"]))


class GraderClient:
    """Reference client for HITSZ Grader (grader.hitsz.edu.cn)."""

    def __init__(self, base_url: str, session_id_value: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie = _sanitize_cookie_header(f"sessionid={session_id_value.strip()}")
        self.timeout = timeout

    def _get_json(self, path: str) -> Any:
        status, _, body = _http_request(
            "GET",
            f"{self.base_url}{path}",
            headers={"Cookie": self.cookie, "Accept": "application/json"},
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"Grader session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Grader request failed (HTTP {status})")
        return json.loads(body)

    @staticmethod
    def normalize_status(raw_status: Any) -> str:
        """Map live Grader integer status enum (0=ungraded, 1=graded) or legacy strings."""
        if raw_status == 0 or raw_status == "0":
            return "ungraded"
        if raw_status == 1 or raw_status == "1":
            return "graded"
        if raw_status is None:
            return "unknown"
        return str(raw_status)

    def fetch_snapshot(self) -> Dict[str, Any]:
        user = self._get_json("/api/auth/current_user/")
        courses = self._get_json("/api/courses/?all=true")
        assignments: List[Dict[str, Any]] = []
        for course in courses:
            cid = int(course["id"])
            assignments.extend(self._get_json(f"/api/assignments/?course={cid}"))
        submissions = self._get_json("/api/submissions/")
        latest_by_assignment: Dict[int, Dict[str, Any]] = {}
        for sub in submissions:
            latest_by_assignment[int(sub["assignment"])] = sub
        for item in assignments:
            sub = latest_by_assignment.get(int(item["id"]))
            item["submitted"] = sub is not None
            item["submission_status"] = self.normalize_status(sub.get("status")) if sub is not None else "not_submitted"
        return {"user": user, "courses": courses, "assignments": assignments}


@dataclass
class GeniusTaSessionRef:
    session_id: str
    cookie_value: str

    @property
    def cookie_header(self) -> str:
        return f"gta_prod_session_{self.session_id}={self.cookie_value}"


class GeniusTaClient:
    """Reference client for HITSZ GeniusTA (geniusta.hitsz.edu.cn:10086)."""

    UNSUBMITTED = {"not_submitted", "late_unsubmitted", "makeup_unsubmitted", "closed_unsubmitted"}

    def __init__(self, base_url: str, session: GeniusTaSessionRef, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.session = session
        self.timeout = timeout

    def _get_data(self, path: str) -> Any:
        status, _, body = _http_request(
            "GET",
            f"{self.base_url}{path}",
            headers={
                "X-GeniusTA-Session": self.session.session_id,
                "Cookie": _sanitize_cookie_header(self.session.cookie_header),
                "Accept": "application/json",
            },
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"GeniusTA session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"GeniusTA request failed (HTTP {status})")
        return json.loads(body)["data"]

    def fetch_assignments(self) -> List[Dict[str, Any]]:
        courses = [c for c in self._get_data("/api/v1/courses") if c.get("current_user_role") == "student"]
        results: List[Dict[str, Any]] = []
        for course in courses:
            section_id = course.get("current_user_section_id")
            raw_items = self._get_data(f"/api/v1/courses/{course['public_id']}/assignments")
            for item in raw_items:
                if not item.get("is_released"):
                    continue
                schedule = None
                if section_id is not None:
                    matches = [s for s in item.get("section_schedules", []) if s.get("section_id") == section_id]
                    schedule = matches[0] if matches else None
                else:
                    schedule = item.get("ungrouped_schedule")
                # Explicit null inside matching schedule intentionally clears base due_date
                effective_due = schedule["due_date"] if schedule is not None else item["due_date"]
                status_text = item["submission_state"]["status"]
                results.append(
                    {
                        "id": item["public_id"],
                        "course_id": course["public_id"],
                        "title": item["title"],
                        "due_date": effective_due,
                        "status": status_text,
                        "submitted": status_text not in self.UNSUBMITTED,
                    }
                )
        return results


class TeacherHoaClient:
    """Reference client for homepage.hit.edu.cn teacher search and HOA course resources."""

    def __init__(self, teacher_base_url: str, hoa_base_url: str, timeout: float = 15.0) -> None:
        self.teacher_base_url = teacher_base_url.rstrip("/")
        self.hoa_base_url = hoa_base_url.rstrip("/")
        self.timeout = timeout

    def search_teachers(self, name: str) -> List[Dict[str, Any]]:
        query = urllib.parse.urlencode({"userName": name})
        status, _, body = _http_request(
            "GET",
            f"{self.teacher_base_url}/hompage/findTeachersByName.do?{query}",
            headers={"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"},
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Teacher search failed (HTTP {status})")
        return json.loads(body).get("rows", [])

    def search_hoa_courses(self, keyword: str, campus: str = "") -> List[Dict[str, Any]]:
        payload = json.dumps({"keyword": keyword, "campus": campus}).encode("utf-8")
        status, _, body = _http_request(
            "POST",
            f"{self.hoa_base_url}/v1/courses:search",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            body=payload,
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"HOA search failed (HTTP {status})")
        parsed = json.loads(body)
        if not parsed.get("ok"):
            raise CampusApiError(parsed.get("error", {}).get("message", "HOA error"))
        return parsed["data"]["results"]

    def preview_hoa_course(self, course_code: str, ops: Sequence[Dict[str, Any]], campus: str = "shenzhen") -> Dict[str, Any]:
        payload = json.dumps(
            {"target": {"campus": campus, "course_code": course_code}, "ops": list(ops)}
        ).encode("utf-8")
        status, _, body = _http_request(
            "POST",
            f"{self.hoa_base_url}/v1/course:preview",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            body=payload,
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"HOA preview failed (HTTP {status})")
        parsed = json.loads(body)
        if not parsed.get("ok"):
            raise CampusApiError((parsed.get("error") or {}).get("message", "HOA preview error"))
        return parsed["data"]


class XuegongClient:
    """Reference client for HITSZ Student Affairs System (xuegong.hitsz.edu.cn)."""

    def __init__(self, base_url: str, cookie_header: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.timeout = timeout

    def _post_json(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        raw_body = json.dumps(payload or {}).encode("utf-8")
        status, _, body = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers={
                "Accept": "application/json, text/plain, */*",
                "Content-Type": "application/json;charset=UTF-8",
                "Origin": self.base_url,
                "Referer": f"{self.base_url}/xs/mh",
                "Cookie": self.cookie_header,
            },
            body=raw_body,
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"Xuegong session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Xuegong request failed (HTTP {status})")
        parsed = json.loads(body)
        if isinstance(parsed, dict) and parsed.get("isSuccess") is False:
            raise CampusApiError(str(parsed.get("msg") or "Xuegong request failed"))
        return parsed.get("module") if isinstance(parsed, dict) and "module" in parsed else parsed

    def fetch_profile(self) -> Dict[str, Any]:
        return self._post_json("/center/getjbxx")

    def fetch_applications(self) -> List[Dict[str, Any]]:
        return self._post_json("/center/getwdsq") or []

    def fetch_scholarship_history(self) -> List[Dict[str, Any]]:
        mod = self._post_json("/xs/jxjsqls/getjxjls") or {}
        return mod.get("data", []) if isinstance(mod, dict) else []

    def fetch_leave_records(self) -> List[Dict[str, Any]]:
        mod = self._post_json("/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl") or {}
        return mod.get("data", []) if isinstance(mod, dict) else []


class ServiceHallClient:
    """Reference client for HITSZ One-Stop Service Hall (i.hitsz.edu.cn/service)."""

    def __init__(self, base_url: str, cookie_header: str, timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.timeout = timeout

    def _request_json(self, method: str, path: str, form: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With": "XMLHttpRequest",
            "Cookie": self.cookie_header,
        }
        body: Optional[bytes] = None
        if form is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
            body = urllib.parse.urlencode(form).encode("utf-8")
        status, _, raw = _http_request(method, f"{self.base_url}{path}", headers=headers, body=body, timeout=self.timeout)
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"ServiceHall session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"ServiceHall request failed (HTTP {status})")
        return json.loads(raw)

    def list_services(self, page_no: int = 1, page_size: int = 10) -> Dict[str, Any]:
        return self._request_json(
            "POST",
            "/service/a/service/center/list",
            {"pageNo": str(page_no), "pageSize": str(page_size)},
        ).get("content", {})

    def fetch_pending_tasks(self, page_no: int = 1) -> Dict[str, Any]:
        return self._request_json("GET", f"/service/a/person/task/need?pageNo={int(page_no)}").get("content", {})


class FuwuHitClient:
    """Reference client for HIT Unified Online Service Hall (fuwu.hit.edu.cn)."""

    def __init__(self, base_url: str, cookie_header: str, sign_key: str = "", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.sign_key = sign_key.strip()
        self.timeout = timeout

    def _get(self, path_and_query: str) -> Any:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Cookie": self.cookie_header,
        }
        if self.sign_key:
            headers["sign-key"] = self.sign_key
        status, _, body = _http_request("GET", f"{self.base_url}{path_and_query}", headers=headers, timeout=self.timeout)
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"FuwuHit session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"FuwuHit request failed (HTTP {status})")
        parsed = json.loads(body)
        if parsed.get("e"):
            raise CampusApiError(str(parsed.get("m") or parsed["e"]))
        return parsed.get("d")

    def fetch_baseinfo(self) -> Dict[str, Any]:
        return self._get("/site/user/baseinfo") or {}

    def list_sessions(self, status: str = "", page: int = 1) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"status": status, "p": str(page)})
        return self._get(f"/site/session/list?{qs}") or {}

    def list_tasks(self, task_type: int = 1, query_type: int = 1, page: int = 1) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"task_type": str(task_type), "query_type": str(query_type), "p": str(page)})
        return self._get(f"/site/task/list?{qs}") or {}


class CasPersonalCenterClient:
    """Reference client for HIT CAS Personal Identity Center (ids.hit.edu.cn/personalInfo)."""

    def __init__(self, base_url: str, cookie_header: str, referer_header: str = "", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.referer_header = referer_header.strip()
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Cookie": self.cookie_header,
        }
        if self.referer_header:
            headers["referertoken"] = self.referer_header
        body: Optional[bytes] = None
        if method == "POST":
            headers["Content-Type"] = "application/json; charset=UTF-8"
            body = json.dumps(payload or {}).encode("utf-8")
        status, _, raw = _http_request(method, f"{self.base_url}{path}", headers=headers, body=body, timeout=self.timeout)
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"CAS personal center session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"CAS personal center request failed (HTTP {status})")
        parsed = json.loads(raw)
        return parsed.get("datas") if "datas" in parsed else parsed.get("data")

    def fetch_basic_info(self) -> Dict[str, Any]:
        return self._request("POST", "/personalInfo/UserData/identity/basicInfo", {}) or {}

    def fetch_latest_apps(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/personalInfo/UserData/identity/latestAccessApps") or []

    def is_otp_bound(self) -> bool:
        return bool(self._request("POST", "/personalInfo/otpToken/isBind", {}))


class ZsbAdmissionsClient:
    """Reference client for public HITSZ Undergraduate Admissions JSON APIs (zsb.hitsz.edu.cn)."""

    def __init__(self, base_url: str = "https://zsb.hitsz.edu.cn", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post_form(self, path: str, form: Optional[Dict[str, str]] = None) -> Any:
        encoded = urllib.parse.urlencode(form or {}).encode("utf-8")
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers={
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
            },
            body=encoded,
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"ZSB request failed (HTTP {status})")
        return json.loads(raw)

    def fetch_years(self) -> List[Dict[str, Any]]:
        return self._post_form("/zs_common/bkzn/ndDmx")

    def fetch_provinces(self, nd_id: str) -> List[Dict[str, Any]]:
        return self._post_form("/zs_common/bkzn/szsDmxBylnfs", {"info": json.dumps({"ndm": nd_id})})

    def fetch_enrollment_plans(self, form: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        payload = self._post_form("/zs_common/bkzn/creatZsjhArea", form)
        return (payload.get("module") or {}).get("data", [])

    def fetch_historical_scores(self, form: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        payload = self._post_form("/zs_common/bkzn/creatLnfsArea", form)
        return (payload.get("module") or {}).get("data", [])

    def fetch_historical_score_summary(self, nd_id: str, province_code: str = "") -> List[Dict[str, Any]]:
        payload = self._post_form(
            "/zs_common/bkzn/listLnfsTc",
            {"info": json.dumps({"nddm": nd_id, "sm": province_code})},
        )
        return (payload.get("module") or {}).get("data", [])


class UtszMiniAppClient:
    """Reference client for Shenzhen University Town (UTSZ) Campus Card & Utility Mini Program (yktdt.utsz.edu.cn)."""

    def __init__(
        self,
        base_url: str = "https://yktdt.utsz.edu.cn",
        synjones_auth: str = "",
        access_source: str = "wechat-mina",
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        auth = synjones_auth.strip()
        if auth and not auth.lower().startswith("bearer "):
            auth = f"bearer {auth}"
        self.synjones_auth = auth
        self.access_source = access_source
        self.timeout = timeout

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "synAccessSource": self.access_source,
        }
        if self.synjones_auth:
            headers["synjones-auth"] = self.synjones_auth
        if extra:
            headers.update(extra)
        return headers

    def _get_json(self, path: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        params = {"synAccessSource": self.access_source}
        if query:
            for k, v in query.items():
                if v is not None and v != "":
                    params[k] = str(v)
        qs = urllib.parse.urlencode(params)
        status, _, raw = _http_request(
            "GET", f"{self.base_url}{path}?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if status in (401, 403):
            raise SessionExpiredError(f"UTSZ mini-app session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"UTSZ mini-app request failed (HTTP {status})")
        return json.loads(raw)

    def query_card(self) -> List[Dict[str, Any]]:
        payload = self._get_json("/berserker-app/ykt/tsm/queryCard")
        return (payload.get("data") or {}).get("card", [])

    def fetch_turnover(
        self,
        current: int = 1,
        size: int = 10,
        time_from: str = "",
        time_to: str = "",
        turnover_type: str = "",
        sort_fields: str = "",
        sort_type: str = "",
    ) -> Dict[str, Any]:
        payload = self._get_json(
            "/berserker-search/search/personal/turnover",
            {
                "current": current,
                "size": size,
                "timeFrom": time_from,
                "timeTo": time_to,
                "type": turnover_type,
                "sortFields": sort_fields,
                "sortType": sort_type,
            },
        )
        return payload.get("data") or {}

    def fetch_turnover_types(self) -> List[Dict[str, Any]]:
        payload = self._get_json("/berserker-search/search/turnoverType")
        return payload.get("data") or []

    def fetch_turnover_count(self, time_from: str, time_to: str) -> Dict[str, Any]:
        payload = self._get_json(
            "/berserker-search/statistics/turnover/count",
            {"timeFrom": time_from, "timeTo": time_to},
        )
        return payload.get("data") or {}

    def fetch_daily_spending(self, date_str: str, date_type: str = "month", stat_type: str = "2") -> Dict[str, Any]:
        payload = self._get_json(
            "/berserker-search/statistics/turnover/sum/user",
            {"dateStr": date_str, "dateType": date_type, "statisticsDateStr": date_str, "type": stat_type},
        )
        return payload.get("data") or {}

    def fetch_notices(self, current: int = 1, size: int = 10, send_type: str = "2") -> Dict[str, Any]:
        payload = self._get_json(
            "/berserker-app/notice/page",
            {"current": current, "size": size, "isPublish": "1", "sendType": send_type},
        )
        return payload.get("data") or {}

    def fetch_unread_message_count(self) -> int:
        payload = self._get_json("/berserker-app/message/getMessageUnReadAmount")
        return int(payload.get("data") or 0)

    def fetch_subscriptions(self) -> List[Dict[str, Any]]:
        payload = self._get_json("/berserker-message/subscribe/user")
        return payload.get("data") or []

    def query_utility_balance(self, feeitemid: int, building: str, floor: str, room: str) -> Dict[str, Any]:
        form = {
            "feeitemid": str(feeitemid),
            "type": "IEC",
            "level": "3",
            "building": building,
            "floor": floor,
            "room": room,
        }
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/charge/feeitem/getThirdData",
            headers=self._headers({"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}),
            body=urllib.parse.urlencode(form).encode("utf-8"),
            timeout=self.timeout,
        )
        if status in (401, 403):
            raise SessionExpiredError(f"UTSZ utility billing session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"UTSZ utility query failed (HTTP {status})")
        return json.loads(raw).get("map") or {}


class UtszSportsCenterClient:
    """Reference client for Shenzhen University Town Sports Center (yktwtt.utsz.edu.cn)."""

    def __init__(
        self,
        base_url: str = "https://yktwtt.utsz.edu.cn",
        cookie_header: str = "",
        console_appid: str = "d3d4at566n42vmcpjdl0",
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header)
        self.console_appid = console_appid
        self.timeout = timeout

    def _headers(self, json_body: bool = False) -> Dict[str, str]:
        headers = {
            "Accept": "*/*",
            "Console-Apptype": "WEB_H5",
            "Console-Appid": self.console_appid,
            "Cookie": self.cookie_header,
        }
        if json_body:
            headers["Content-Type"] = "application/json; charset=UTF-8"
        return headers

    def list_projects(self, projecttype: int = 1, page: int = 1, pagesize: int = 20) -> List[Dict[str, Any]]:
        qs = urllib.parse.urlencode({"projecttype": projecttype, "page": page, "pagesize": pagesize})
        status, _, raw = _http_request(
            "GET", f"{self.base_url}/m/api/sport/project/list?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports project list failed (HTTP {status})")
        return (json.loads(raw).get("data") or {}).get("list", [])

    def fetch_calendar(self, projectid: str) -> List[Dict[str, Any]]:
        qs = urllib.parse.urlencode({"projectid": projectid})
        status, _, raw = _http_request(
            "GET", f"{self.base_url}/m/api/sport/calendar/list?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports calendar failed (HTTP {status})")
        return (json.loads(raw).get("data") or {}).get("list", [])

    def fetch_slices(self, projectid: str, slicedate: str, paytype: str = "2", scene: str = "11") -> Dict[str, Any]:
        qs = urllib.parse.urlencode(
            {"projectid": projectid, "slicedate": slicedate, "paytype": paytype, "scene": scene}
        )
        status, _, raw = _http_request(
            "GET", f"{self.base_url}/m/api/sport/slice/list?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports slice list failed (HTTP {status})")
        return json.loads(raw).get("data") or {}

    def list_admission_tickets(self, projectid: str, page: int = 1, pagesize: int = 100) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"projectid": projectid, "page": page, "pagesize": pagesize})
        status, _, raw = _http_request(
            "GET", f"{self.base_url}/m/api/admission/ticket/list?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports ticket list failed (HTTP {status})")
        return json.loads(raw).get("data") or {}

    def list_sport_orders(self, page: int = 1, pagesize: int = 10) -> Dict[str, Any]:
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/m/api/sport/order/list",
            headers=self._headers(json_body=True),
            body=json.dumps({"page": page, "pagesize": pagesize}).encode("utf-8"),
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports order list failed (HTTP {status})")
        return json.loads(raw).get("data") or {}

    def list_coupons(self, status_code: int = 100, coupontypes: str = "120,130,150", page: int = 1, pagesize: int = 100) -> List[Dict[str, Any]]:
        qs = urllib.parse.urlencode(
            {"status": status_code, "coupontypes": coupontypes, "page": page, "pagesize": pagesize}
        )
        status, _, raw = _http_request(
            "GET", f"{self.base_url}/m/api/coupon/record/list?{qs}", headers=self._headers(), timeout=self.timeout
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports coupons list failed (HTTP {status})")
        return json.loads(raw).get("data") or []

    def list_vip_members(self, ispay: int = 1) -> List[Dict[str, Any]]:
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/m/api/vip/member/list",
            headers=self._headers(json_body=True),
            body=json.dumps({"ispay": ispay}).encode("utf-8"),
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Sports VIP list failed (HTTP {status})")
        return (json.loads(raw).get("data") or {}).get("list", [])


class LibrarySmartWallClient:
    """Reference client for Shenzhen University Town Library SmartWall public stats (utszlib.edu.cn)."""

    def __init__(self, base_url: str = "https://www.utszlib.edu.cn/smart-wall_api", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _get_signed(self, path: str, nonce_seed: Optional[str] = None) -> Dict[str, Any]:
        seed = nonce_seed if nonce_seed is not None else f"smartwall-{int(time.time() * 1000)}"
        url = LibrarySmartWallSigner.signed_url(self.base_url, path, seed)
        status, _, raw = _http_request("GET", url, headers={"Accept": "application/json"}, timeout=self.timeout)
        if not (200 <= status < 300):
            raise CampusApiError(f"Library SmartWall request failed (HTTP {status})")
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and parsed.get("success") is False:
            raise CampusApiError(str(parsed.get("errorMsg") or "Library SmartWall error"))
        return parsed.get("model") if isinstance(parsed, dict) and isinstance(parsed.get("model"), dict) else parsed

    def fetch_people_stats(self, nonce_seed: Optional[str] = None) -> Dict[str, Any]:
        return self._get_signed("smart-walls/peoples", nonce_seed=nonce_seed)

    def fetch_room_nums(self, nonce_seed: Optional[str] = None) -> Dict[str, Any]:
        return self._get_signed("smart-walls/room-nums", nonce_seed=nonce_seed)


class PublicCampusClient:
    """Reference client for unauthenticated public HITSZ academic lectures and Youdu IM portal metadata."""

    def __init__(
        self,
        www_base_url: str = "https://www.hitsz.edu.cn",
        youdu_base_url: str = "http://youdu.hitsz.edu.cn:7081",
        timeout: float = 15.0,
    ) -> None:
        self.www_base_url = www_base_url.rstrip("/")
        self.youdu_base_url = youdu_base_url.rstrip("/")
        self.timeout = timeout

    def fetch_academic_lectures(self) -> List[Dict[str, str]]:
        status, _, html = _http_request(
            "GET",
            f"{self.www_base_url}/news/jzlt/list.htm",
            headers={"Accept": "text/html,application/xhtml+xml"},
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Public lectures fetch failed (HTTP {status})")
        items: List[Dict[str, str]] = []
        seen: set[str] = set()
        for m in re.finditer(
            r'<a[^>]+href="(/news/\d{4}/\d{4}/c\d+a\d+/page\.htm)"[^>]*>(.*?)</a>',
            html,
            re.IGNORECASE | re.DOTALL,
        ):
            rel_path = m.group(1)
            if rel_path in seen:
                continue
            seen.add(rel_path)
            title = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            items.append({"path": rel_path, "title": title})
        return items

    def fetch_youdu_download_info(self) -> Dict[str, Any]:
        status, _, raw = _http_request(
            "GET",
            f"{self.youdu_base_url}/userportal/downloadshare_info",
            headers={"Accept": "application/json"},
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Youdu download info fetch failed (HTTP {status})")
        return json.loads(raw)


class JobHitszClient:
    """Reference client for public HITSZ Career & Employment Portal JSON APIs (job.hitsz.edu.cn)."""

    def __init__(self, base_url: str = "https://job.hitsz.edu.cn", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post_info(self, path: str, info_obj: Optional[Dict[str, Any]] = None) -> Any:
        body = (
            b""
            if info_obj is None
            else urllib.parse.urlencode({"info": json.dumps(info_obj, ensure_ascii=False)}).encode("utf-8")
        )
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}{path}",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
            },
            body=body,
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"JobHitsz request failed (HTTP {status})")
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and parsed.get("isSuccess") is False:
            raise CampusApiError(str(parsed.get("msg") or "JobHitsz error"))
        return parsed.get("module") if isinstance(parsed, dict) else parsed

    def fetch_notices(self) -> List[Dict[str, Any]]:
        res = self._post_info("/zhxy-szxszyfzpt/listTzgg", None)
        return res if isinstance(res, list) else []

    def fetch_recruitments(self, job_type: str = "0") -> List[Dict[str, Any]]:
        res = self._post_info("/zhxy-szxszyfzpt/listZpxx", {"zplx": job_type})
        return res if isinstance(res, list) else []

    def fetch_campus_talks_by_month(self, year_month: str) -> Dict[str, Any]:
        res = self._post_info("/zhxy-szxszyfzpt/listZczphxx", {"zphrq": year_month})
        return res if isinstance(res, dict) else {"date": [], "zczph": []}


class CampusNetSrunClient:
    """Reference client for HITSZ Srun Campus Network (net.hitsz.edu.cn & :8800 self-service)."""

    def __init__(
        self,
        portal_base_url: str = "https://net.hitsz.edu.cn",
        self_service_base_url: str = "https://net.hitsz.edu.cn:8800",
        cookie_header: str = "",
        timeout: float = 15.0,
    ) -> None:
        self.portal_base_url = portal_base_url.rstrip("/")
        self.self_service_base_url = self_service_base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header) if cookie_header.strip() else ""
        self.timeout = timeout

    @staticmethod
    def unwrap_jsonp(raw: str) -> Dict[str, Any]:
        text = raw.strip()
        m = re.match(r"^[a-zA-Z0-9_$.]+\((.*)\)\s*;?$", text, re.DOTALL)
        if m:
            text = m.group(1).strip()
        return json.loads(text)

    @staticmethod
    def parse_home_online_devices(html: str) -> Dict[str, Any]:
        csrf_m = re.search(r'<meta[^>]+name=["\']csrf-token["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
        csrf_token = csrf_m.group(1) if csrf_m else ""
        devices: List[Dict[str, str]] = []
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.IGNORECASE | re.DOTALL):
            link = re.search(r'/home/delete\?id=([^&"\']+)&(?:amp;)?user_mac=([^"\']+)', tr, re.IGNORECASE)
            if not link:
                continue
            cells = [re.sub(r"<[^>]+>|\s+", " ", td).strip() for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.IGNORECASE | re.DOTALL)]
            devices.append(
                {
                    "id": urllib.parse.unquote(link.group(1)),
                    "user_mac": urllib.parse.unquote(link.group(2)),
                    "ip": cells[1] if len(cells) > 1 else "",
                    "online_time": cells[2] if len(cells) > 2 else "",
                    "product": cells[4] if len(cells) > 4 else "",
                }
            )
        return {"csrf_token": csrf_token, "devices": devices}

    def fetch_online_status(self, callback: str = "jQuery11240000000000000000_1700000000000") -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"callback": callback})
        status, _, raw = _http_request(
            "GET",
            f"{self.portal_base_url}/cgi-bin/rad_user_info?{qs}",
            headers={"Accept": "*/*"},
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Srun rad_user_info failed (HTTP {status})")
        return self.unwrap_jsonp(raw)

    def fetch_challenge(self, username: str, ip: str = "", callback: str = "jQuery11240000000000000000_1700000000001") -> Dict[str, Any]:
        params = {"callback": callback, "username": username}
        if ip:
            params["ip"] = ip
        status, _, raw = _http_request(
            "GET",
            f"{self.portal_base_url}/cgi-bin/get_challenge?{urllib.parse.urlencode(params)}",
            headers={"Accept": "*/*"},
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"Srun get_challenge failed (HTTP {status})")
        return self.unwrap_jsonp(raw)

    def fetch_self_service_devices(self) -> Dict[str, Any]:
        status, _, html = _http_request(
            "GET",
            f"{self.self_service_base_url}/home",
            headers={"Accept": "text/html,application/xhtml+xml", "Cookie": self.cookie_header},
            timeout=self.timeout,
        )
        if status in (301, 302, 303, 307, 308, 401, 403):
            raise SessionExpiredError(f"Srun 8800 session expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"Srun 8800 /home failed (HTTP {status})")
        return self.parse_home_online_devices(html)

    def kick_device(self, online_id: str, user_mac: str, csrf_token: str) -> int:
        qs = urllib.parse.urlencode({"id": online_id, "user_mac": user_mac})
        body = urllib.parse.urlencode({"_csrf-8800": csrf_token}).encode("utf-8")
        status, _, _ = _http_request(
            "POST",
            f"{self.self_service_base_url}/home/delete?{qs}",
            headers={
                "Accept": "text/html,application/xhtml+xml",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": f"{self.self_service_base_url}/home",
                "Cookie": self.cookie_header,
            },
            body=body,
            timeout=self.timeout,
        )
        if status not in (200, 302):
            raise CampusApiError(f"Srun 8800 kick_device failed (HTTP {status})")
        return status


class HitAgentClient:
    """Reference client for HIT Intelligent Agent Platform (agent.hit.edu.cn / HiAgent)."""

    def __init__(
        self,
        base_url: str = "https://agent.hit.edu.cn",
        cookie_header: str = "",
        csrf_token: str = "",
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header) if cookie_header.strip() else ""
        self.csrf_token = csrf_token.strip()
        self.timeout = timeout

    def _headers(self, json_body: bool = False) -> Dict[str, str]:
        hdrs = {
            "Accept": "application/json, text/plain, */*",
            "x-csrf-token": self.csrf_token,
            "x-top-region": "cn-north-1",
            "accept-language": "zh",
        }
        if json_body:
            hdrs["Content-Type"] = "application/json; charset=UTF-8"
        if self.cookie_header:
            hdrs["Cookie"] = self.cookie_header
        return hdrs

    def fetch_platform_config(self) -> Dict[str, Any]:
        status, _, raw = _http_request(
            "GET",
            f"{self.base_url}/api/platform/config?returnEnvs=true&returnSetting=true",
            headers=self._headers(),
            timeout=self.timeout,
        )
        if status == 401:
            raise SessionExpiredError("HitAgent session expired (HTTP 401)")
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent platform/config failed (HTTP {status})")
        return json.loads(raw).get("Result", {})

    def check_login(self) -> Dict[str, Any]:
        status, _, raw = _http_request(
            "GET",
            f"{self.base_url}/api/auth/checkLogin",
            headers=self._headers(),
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent checkLogin failed (HTTP {status})")
        return json.loads(raw).get("Result", {})

    def invoke_iam_action(self, action: str, payload: Dict[str, Any], version: str = "2024-12-25") -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"Action": action, "Version": version})
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/api/iam?{qs}",
            headers=self._headers(json_body=True),
            body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=self.timeout,
        )
        if status == 401:
            raise SessionExpiredError("HitAgent IAM request requires login (HTTP 401)")
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent IAM {action} failed (HTTP {status})")
        return json.loads(raw).get("Result", {})

    def check_force_sso(self, tenant_name: str = "dev") -> bool:
        return bool(self.invoke_iam_action("CheckForceSSO", {"TenantName": tenant_name}).get("ForceSSO"))

    def list_tenant_idps(self, tenant_name: str = "dev", limit: int = 10, offset: int = 0) -> List[Dict[str, Any]]:
        res = self.invoke_iam_action("ListTenantIDP", {"TenantName": tenant_name, "Limit": limit, "Offset": offset})
        items = res.get("List", [])
        return items if isinstance(items, list) else []

    def initiate_cas_login(self, idp_id: str = "1", redirect_url: str = "/product/llm") -> str:
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/api/auth/login",
            headers=self._headers(json_body=True),
            body=json.dumps({"SSO": "CAS", "IdpID": idp_id, "RedirectUrl": redirect_url}).encode("utf-8"),
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent CAS login initiation failed (HTTP {status})")
        return str(json.loads(raw).get("redirect_uri") or "")

    def fetch_self_info(self) -> Dict[str, Any]:
        return self.invoke_iam_action("GetSelfInfo", {}).get("User", {})

    def create_personal_workspace(self) -> str:
        return str(self.invoke_iam_action("CreatePersonalWorkspace", {}).get("ID") or "")

    def invoke_app_action(self, action: str, payload: Optional[Dict[str, Any]] = None, version: str = "2023-08-01") -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"Action": action, "Version": version})
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/api/app?{qs}",
            headers=self._headers(json_body=True),
            body=json.dumps(payload if payload is not None else {}, ensure_ascii=False).encode("utf-8"),
            timeout=self.timeout,
        )
        if status == 401:
            raise SessionExpiredError("HitAgent App request requires login (HTTP 401)")
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent App {action} failed (HTTP {status})")
        return json.loads(raw).get("Result", {})

    def list_app_categories(self) -> List[Dict[str, Any]]:
        cats = self.invoke_app_action("ListAppCenterCategory", {}).get("Categories", [])
        return cats if isinstance(cats, list) else []

    def list_app_center(self, page_number: int = 1, page_size: int = 30, category_code: str = "", search: str = "") -> Dict[str, Any]:
        flt: Dict[str, str] = {}
        if category_code:
            flt["CategoryCode"] = category_code
        if search:
            flt["Search"] = search
        return self.invoke_app_action("ListAppCenter", {"ListOpt": {"PageNumber": page_number, "PageSize": page_size}, "Filter": flt})

    def fetch_app_detail(self, app_id: str) -> Dict[str, Any]:
        return self.invoke_app_action("GetAppCenterDetail", {"AppID": app_id})

    def fetch_aigw_token(self, provider: str = "volc") -> str:
        qs = urllib.parse.urlencode({"provider": provider})
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/api/bypass/app/aigw/v1/token?{qs}",
            headers=self._headers(json_body=True),
            body=b'{"AppKey":""}',
            timeout=self.timeout,
        )
        if status == 401:
            raise SessionExpiredError("HitAgent AIGW token requires login (HTTP 401)")
        if not (200 <= status < 300):
            raise CampusApiError(f"HitAgent AIGW token failed (HTTP {status})")
        return str(json.loads(raw).get("Token") or "")


class RainClassroomClient:
    """Reference client for HITSZ institutional Rain Classroom Pro / Xuetang Cloud (course.hitsz.edu.cn)."""

    def __init__(
        self,
        base_url: str = "https://course.hitsz.edu.cn",
        cookie_header: str = "",
        csrf_token: str = "",
        university_id: int = 2734,
        platform_id: int = 3,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cookie_header = _sanitize_cookie_header(cookie_header) if cookie_header.strip() else ""
        self.csrf_token = csrf_token.strip()
        self.university_id = university_id
        self.platform_id = platform_id
        self.timeout = timeout

    def _headers(self, json_body: bool = False) -> Dict[str, str]:
        hdrs = {
            "Accept": "application/json, text/plain, */*",
            "university-id": str(self.university_id),
            "platform-id": str(self.platform_id),
            "xtbz": "cloud",
            "terminal-type": "web",
            "x-client": "web",
        }
        if self.csrf_token:
            hdrs["X-CSRFToken"] = self.csrf_token
        if json_body:
            hdrs["Content-Type"] = "application/json; charset=UTF-8"
        if self.cookie_header:
            hdrs["Cookie"] = self.cookie_header
        return hdrs

    def _get(self, path: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        params: Dict[str, Any] = {"term": "latest", "uv_id": self.university_id}
        if query:
            params.update({k: v for k, v in query.items() if v is not None})
        qs = urllib.parse.urlencode(params)
        status, _, raw = _http_request(
            "GET",
            f"{self.base_url}{path}?{qs}",
            headers=self._headers(),
            timeout=self.timeout,
        )
        if status in (401, 403):
            raise SessionExpiredError(f"RainClassroomPro auth required (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"RainClassroomPro GET {path} failed (HTTP {status})")
        return json.loads(raw)

    def fetch_university_info(self, host_name: str = "course.hitsz.edu.cn") -> Dict[str, Any]:
        return self._get("/edu_admin/get_custom_university_info/", {"host_name": host_name, "no_loading": "true"}).get("data", {})

    def fetch_user_basic_info(self) -> Dict[str, Any]:
        return self._get("/edu_admin/get_user_basic_info/")

    def list_micro_pages(self) -> List[Dict[str, Any]]:
        data = self._get("/c27/api/v1/home_page_management/micro_page/lists/").get("data", [])
        return data if isinstance(data, list) else []

    def fetch_classify_list(self, micro_id: int = 250) -> Dict[str, Any]:
        return self._get("/mooc-api/v1/lms/get_classify_list/", {"micro_id": micro_id, "has_product_classify": 1}).get("data", {})

    def list_products(self, page: int = 1, page_size: int = 10, query: str = "", appid: int = 10000) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"term": "latest", "uv_id": self.university_id})
        payload = {"page": page, "page_size": page_size, "appid": appid, "query": query}
        status, _, raw = _http_request(
            "POST",
            f"{self.base_url}/mooc-api/v1/lms/get_product_list/?{qs}",
            headers=self._headers(json_body=True),
            body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            timeout=self.timeout,
        )
        if not (200 <= status < 300):
            raise CampusApiError(f"RainClassroomPro get_product_list failed (HTTP {status})")
        return json.loads(raw).get("data", {})

    def fetch_product_basic_info(self, sign: str) -> Dict[str, Any]:
        return self._get("/mooc-api/v1/lms/product/get_product_basic_info/", {"sign": sign}).get("data", {})

    def list_product_classrooms(self, sign: str) -> List[Dict[str, Any]]:
        data = self._get("/mooc-api/v1/lms/product/classroom_list/", {"sign": sign}).get("data", [])
        return data if isinstance(data, list) else []

    def fetch_course_detail(self, classroom_id: int) -> Dict[str, Any]:
        return self._get("/mooc-api/v1/lms/product/get_course_detail/", {"cid": classroom_id}).get("data", {})

    def fetch_sku_pay_detail(self, classroom_id: int, sign: str) -> Dict[str, Any]:
        return self._get("/mooc-api/v1/lms/product/sku_pay_detail/", {"cid": classroom_id, "sign": sign}).get("data", {})

    def fetch_open_video_playurl(self, video_id: str, provider: str = "cc") -> Dict[str, Any]:
        return self._get(
            "/api/open/audiovideo/playurl",
            {"video_id": video_id, "provider": provider, "file_type": 1, "is_single": 0},
        ).get("data", {})


def is_badminton_slot_available(day: Dict[str, Any], hour: int) -> bool:
    """Return True if whole-hour slot [hour:00, (hour+1):00) is open on a dxcdp badminton day record."""
    if not day.get("isAvail"):
        return False
    slot = f"{hour:02d}:00:00"
    occupied = {str(item.get("occupationTime") or "") for item in (day.get("data") or [])}
    if slot in occupied:
        return False
    slot_start = hour * 60
    slot_end = (hour + 1) * 60
    for block in day.get("timeBlocks") or []:
        try:
            sh, sm = (int(x) for x in str(block.get("startTime") or "").split(":", 1))
            eh, em = (int(x) for x in str(block.get("endTime") or "").split(":", 1))
        except ValueError:
            continue
        if sh * 60 + sm < slot_end and eh * 60 + em > slot_start:
            return False
    return True


def list_available_badminton_slots(day: Dict[str, Any], hours: Iterable[int] = range(8, 22)) -> List[str]:
    """Return available 'HH:00-HH:00' labels for a dxcdp badminton day record."""
    return [f"{h:02d}:00-{h + 1:02d}:00" for h in hours if is_badminton_slot_available(day, h)]


class BadmintonBookingClient:
    """Read-only reference client for HITSZ on-campus badminton courts (dxcdp.hitsz.edu.cn/api).

    Note: Booking submission requires an interactive human-solved slider CAPTCHA; this SDK intentionally
    exposes only read-only court and slot availability queries.
    """

    def __init__(self, base_url: str = "https://dxcdp.hitsz.edu.cn", token: str = "", timeout: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        raw = token.strip()
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict) and "value" in parsed:
                    raw = str(parsed["value"]).strip()
            except ValueError:
                pass
        self.token = raw
        self.timeout = timeout

    def _get(self, path: str, query: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        qs = f"?{urllib.parse.urlencode(query)}" if query else ""
        status, _, raw = _http_request(
            "GET",
            f"{self.base_url}{path}{qs}",
            headers={
                "Accept": "application/json",
                "Origin": self.base_url,
                "Referer": f"{self.base_url}/biz/",
                "token": self.token,
            },
            timeout=self.timeout,
        )
        if status in (401, 403):
            raise SessionExpiredError(f"dxcdp badminton token expired (HTTP {status})")
        if not (200 <= status < 300):
            raise CampusApiError(f"dxcdp badminton request failed (HTTP {status})")
        data = json.loads(raw)
        code = data.get("code")
        if code == 401 or (code == 500 and "参数缺失" in str(data.get("msg") or "")):
            raise SessionExpiredError(f"dxcdp badminton token rejected: {data.get('msg')}")
        if code != 0:
            raise CampusApiError(f"dxcdp badminton API error: {data}")
        return data

    def list_courts(self) -> List[Dict[str, Any]]:
        rows = self._get("/api/dspBdmResource/list").get("rows")
        return rows if isinstance(rows, list) else []

    def fetch_user_info(self) -> Dict[str, Any]:
        data = self._get("/api/system/getUserInfo").get("data")
        return data if isinstance(data, dict) else {}

    def fetch_optional_times(self, bdm_id: str) -> List[Dict[str, Any]]:
        data = self._get("/api/dspApproveApplyBdm/getOptionalTime", {"bdmId": bdm_id}).get("data")
        return data if isinstance(data, list) else []
