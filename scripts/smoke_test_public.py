"""Opt-in, rate-limited, zero-dependency live smoke test for public HITSZ/UTSZ campus endpoints.

Usage:
    python -B scripts/smoke_test_public.py --no-proxy          # run all public modules
    python -B scripts/smoke_test_public.py --only zsb,www      # filter by module
    python -B scripts/smoke_test_public.py --json              # machine-readable JSON output

Notes:
    - Strictly read-only, zero credentials, built-in rate limiting (>= 0.5s between requests).
    - Intentionally excluded from offline CI; run manually by contributors to detect upstream drift.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

USER_AGENT = "hitsz-campus-api-smoke-test/1.0 (+https://github.com/oh-my-hita/hitsz-campus-api)"


@dataclass
class CheckResult:
    module: str
    name: str
    url: str
    status: str  # PASS | WARN | FAIL
    http_code: Optional[int]
    latency_ms: int
    detail: str


def _http_fetch(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    body: Optional[bytes] = None,
    timeout: float = 10.0,
    no_proxy: bool = False,
) -> Tuple[int, str, bytes]:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    ctx = ssl.create_default_context()
    handlers: List[Any] = [urllib.request.HTTPSHandler(context=ctx)]
    if no_proxy:
        handlers.insert(0, urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(req, timeout=timeout) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", "") if exc.headers else "", exc.read()


def _smart_wall_signed_url(path: str) -> str:
    base = "https://www.utszlib.edu.cn/smart-wall_api"
    nonce = hashlib.md5(f"smoke-{time.time()}".encode("utf-8")).hexdigest()
    sig = hashlib.md5(f"{path}|lang=zh_CN&nonce={nonce}".encode("utf-8")).hexdigest()
    return f"{base}/{path.lstrip('/')}?lang=zh_CN&nonce={nonce}&signature={sig}"


def _run_check(module: str, name: str, url: str, fn: Callable[[], Tuple[str, Optional[int], str]]) -> CheckResult:
    t0 = time.perf_counter()
    try:
        status, code, detail = fn()
    except Exception as exc:  # noqa: BLE001
        status, code, detail = "FAIL", None, f"{type(exc).__name__}: {exc}"
    elapsed = int((time.perf_counter() - t0) * 1000)
    return CheckResult(module=module, name=name, url=url, status=status, http_code=code, latency_ms=elapsed, detail=detail)


def build_checks(timeout: float = 10.0, no_proxy: bool = False) -> List[Tuple[str, str, str, Callable[[], Tuple[str, Optional[int], str]]]]:
    checks: List[Tuple[str, str, str, Callable[[], Tuple[str, Optional[int], str]]]] = []
    state: Dict[str, Any] = {}

    def fetch(method: str, url: str, headers: Optional[Dict[str, str]] = None, body: Optional[bytes] = None) -> Tuple[int, str, bytes]:
        return _http_fetch(method, url, headers=headers, body=body, timeout=timeout, no_proxy=no_proxy)

    def check_zsb_years() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "POST",
            "https://zsb.hitsz.edu.cn/zs_common/bkzn/ndDmx",
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest"},
            body=b"",
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(data, list) and data:
            state["zsb_nd_id"] = data[-1].get("id", "")
            return "PASS", code, f"list[{len(data)}] sample_nj={data[0].get('nj')}"
        return "WARN", code, f"Unexpected JSON shape: {type(data).__name__}"

    checks.append(("zsb", "Undergraduate admission years (ndDmx)", "https://zsb.hitsz.edu.cn/zs_common/bkzn/ndDmx", check_zsb_years))

    def check_zsb_provinces() -> Tuple[str, Optional[int], str]:
        nd_id = state.get("zsb_nd_id", "")
        payload = urllib.parse.urlencode({"info": json.dumps({"ndm": nd_id})}).encode("utf-8")
        code, _, raw = fetch(
            "POST",
            "https://zsb.hitsz.edu.cn/zs_common/bkzn/szsDmxBylnfs",
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest"},
            body=payload,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(data, list):
            return "PASS", code, f"provinces[{len(data)}]"
        return "WARN", code, f"type={type(data).__name__}"

    checks.append(("zsb", "Admissions province dict (szsDmxBylnfs)", "https://zsb.hitsz.edu.cn/zs_common/bkzn/szsDmxBylnfs", check_zsb_provinces))

    def check_zsb_scores() -> Tuple[str, Optional[int], str]:
        nd_id = state.get("zsb_nd_id", "")
        payload = urllib.parse.urlencode({"info": json.dumps({"nddm": nd_id, "sm": ""})}).encode("utf-8")
        code, _, raw = fetch(
            "POST",
            "https://zsb.hitsz.edu.cn/zs_common/bkzn/listLnfsTc",
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest"},
            body=payload,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        rows = (data.get("module") or {}).get("data") if isinstance(data, dict) else None
        if isinstance(rows, list):
            return "PASS", code, f"module.data[{len(rows)}]"
        return "WARN", code, f"Unexpected keys={list(data.keys()) if isinstance(data, dict) else type(data).__name__}"

    checks.append(("zsb", "Historical admission scores (listLnfsTc)", "https://zsb.hitsz.edu.cn/zs_common/bkzn/listLnfsTc", check_zsb_scores))

    def check_yzb_carousel() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "POST",
            "https://yzb.hitsz.edu.cn/zs/listLbtxx",
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest"},
            body=b"",
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        return "PASS", code, f"json keys={list(data.keys())[:5] if isinstance(data, dict) else f'list[{len(data)}]'}"

    checks.append(("yzb", "Graduate admissions banners (listLbtxx)", "https://yzb.hitsz.edu.cn/zs/listLbtxx", check_yzb_carousel))

    def check_yx_guide() -> Tuple[str, Optional[int], str]:
        payload = urllib.parse.urlencode(
            {"info": json.dumps({"xxfl": "1", "fbzt": "1", "page": 1, "pageSize": 10, "take": 10, "skip": 0})}
        ).encode("utf-8")
        code, _, raw = fetch(
            "POST",
            "https://yx.hitsz.edu.cn/common/mxxzgl/getMxxzList",
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "XMLHttpRequest"},
            body=payload,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        text = raw.decode("utf-8", errors="replace")
        try:
            data = json.loads(text)
            return "PASS", code, f"json keys={list(data.keys())[:5] if isinstance(data, dict) else f'list[{len(data)}]'}"
        except Exception:  # noqa: BLE001
            return ("PASS" if len(text) > 20 else "WARN"), code, f"len={len(text)}"

    checks.append(("yx", "Freshman orientation guide (getMxxzList)", "https://yx.hitsz.edu.cn/common/mxxzgl/getMxxzList", check_yx_guide))

    def check_www_lectures() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch("GET", "https://www.hitsz.edu.cn/news/jzlt/list.htm")
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        html = raw.decode("utf-8", errors="replace")
        links = re.findall(r'href="(/news/\d{4}/\d{4}/c\d+a\d+/page\.htm)"', html)
        if links:
            return "PASS", code, f"parsed {len(links)} lecture links (e.g. {links[0]})"
        return "WARN", code, f"HTML len={len(html)}, no /news/.../page.htm links matched"

    checks.append(("www", "Campus public academic lectures (jzlt)", "https://www.hitsz.edu.cn/news/jzlt/list.htm", check_www_lectures))

    def check_zb_soft() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch("GET", "https://zb.hit.edu.cn/soft")
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        html = raw.decode("utf-8", errors="replace")
        detail_ids = sorted(set(re.findall(r"/soft/detail/(\d+)", html)))
        if detail_ids:
            return "PASS", code, f"found {len(detail_ids)} software detail links (sample={detail_ids[:5]})"
        return "WARN", code, f"HTML len={len(html)}, no /soft/detail/<id> links found"

    checks.append(("zb", "Licensed software catalog (/soft)", "https://zb.hit.edu.cn/soft", check_zb_soft))

    def check_zb_detail() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch("GET", "https://zb.hit.edu.cn/soft/detail/1")
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        html = raw.decode("utf-8", errors="replace")
        md5s = re.findall(r'"md5"\s*:\s*"([0-9A-Fa-f]{32})"', html)
        if md5s:
            return "PASS", code, f"extracted {len(md5s)} embedded MD5 version entries"
        return "WARN", code, f"HTML len={len(html)}, no embedded md5 JSON found"

    checks.append(("zb", "Licensed software detail (/soft/detail/1)", "https://zb.hit.edu.cn/soft/detail/1", check_zb_detail))

    def check_youdu_download() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch("GET", "http://youdu.hitsz.edu.cn:7081/userportal/downloadshare_info")
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(data, dict) and data.get("code") == 0:
            return "PASS", code, f"keys={sorted(data.keys())[:6]}"
        return "WARN", code, f"code={data.get('code') if isinstance(data, dict) else type(data).__name__}"

    checks.append(("youdu", "Youdu IM portal metadata (downloadshare_info)", "http://youdu.hitsz.edu.cn:7081/userportal/downloadshare_info", check_youdu_download))

    def check_utszlib_peoples() -> Tuple[str, Optional[int], str]:
        url = _smart_wall_signed_url("smart-walls/peoples")
        code, _, raw = fetch("GET", url, headers={"Accept": "application/json"})
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(data, dict) and data.get("success") is True and isinstance(data.get("model"), dict):
            m = data["model"]
            return "PASS", code, f"curInNum={m.get('curInNum')} todayInNum={m.get('todayInNum')}"
        return "FAIL", code, f"errorCode={data.get('errorCode')} msg={data.get('errorMsg')}"

    checks.append(("utszlib", "Library SmartWall people count", "https://www.utszlib.edu.cn/smart-wall_api/smart-walls/peoples", check_utszlib_peoples))

    def check_utszlib_rooms() -> Tuple[str, Optional[int], str]:
        url = _smart_wall_signed_url("smart-walls/room-nums")
        code, _, raw = fetch("GET", url, headers={"Accept": "application/json"})
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(data, dict) and data.get("success") is True and isinstance(data.get("model"), dict):
            m = data["model"]
            return "PASS", code, f"haveUse={m.get('haveUse')} useAble={m.get('useAble')}"
        return "FAIL", code, f"errorCode={data.get('errorCode')} msg={data.get('errorMsg')}"

    checks.append(("utszlib", "Library SmartWall silent-pod room counts", "https://www.utszlib.edu.cn/smart-wall_api/smart-walls/room-nums", check_utszlib_rooms))

    def check_homepage_search() -> Tuple[str, Optional[int], str]:
        qs = urllib.parse.urlencode({"userName": "张"})
        code, _, raw = fetch(
            "GET",
            f"https://homepage.hit.edu.cn/hompage/findTeachersByName.do?{qs}",
            headers={"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"},
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        rows = data.get("rows") if isinstance(data, dict) else None
        if isinstance(rows, list) and rows:
            return "PASS", code, f"rows={len(rows)}"
        return "WARN", code, f"unexpected keys={list(data.keys()) if isinstance(data, dict) else type(data).__name__}"

    checks.append(("homepage", "HIT teacher search (findTeachersByName.do)", "https://homepage.hit.edu.cn/hompage/findTeachersByName.do", check_homepage_search))

    def check_job_notices() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "POST",
            "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listTzgg",
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"},
            body=b"",
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        mod = data.get("module") if isinstance(data, dict) else None
        if data.get("isSuccess") is True and isinstance(mod, list):
            return "PASS", code, f"notices[{len(mod)}]"
        return "WARN", code, f"isSuccess={data.get('isSuccess')} msg={data.get('msg')}"

    checks.append(("job", "Career portal public notices (listTzgg)", "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listTzgg", check_job_notices))

    def check_job_recruitments() -> Tuple[str, Optional[int], str]:
        payload = urllib.parse.urlencode({"info": json.dumps({"zplx": "0"})}).encode("utf-8")
        code, _, raw = fetch(
            "POST",
            "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listZpxx",
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"},
            body=payload,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        mod = data.get("module") if isinstance(data, dict) else None
        if data.get("isSuccess") is True and isinstance(mod, list):
            return "PASS", code, f"campus_jobs[{len(mod)}]"
        return "WARN", code, f"isSuccess={data.get('isSuccess')} msg={data.get('msg')}"

    checks.append(("job", "Career portal campus jobs (listZpxx)", "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listZpxx", check_job_recruitments))

    def check_job_campus_talks() -> Tuple[str, Optional[int], str]:
        month_str = time.strftime("%Y-%m")
        payload = urllib.parse.urlencode({"info": json.dumps({"zphrq": month_str})}).encode("utf-8")
        code, _, raw = fetch(
            "POST",
            "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listZczphxx",
            headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"},
            body=payload,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        mod = data.get("module") if isinstance(data, dict) else None
        if data.get("isSuccess") is True and isinstance(mod, dict) and "zczph" in mod:
            return "PASS", code, f"month={month_str} talks[{len(mod.get('zczph') or [])}]"
        return "WARN", code, f"isSuccess={data.get('isSuccess')} msg={data.get('msg')}"

    checks.append(("job", "Career portal monthly talks (listZczphxx)", "https://job.hitsz.edu.cn/zhxy-szxszyfzpt/listZczphxx", check_job_campus_talks))

    def _agent_csrf_opener() -> Tuple[Any, str]:
        import http.cookiejar

        cj = http.cookiejar.CookieJar()
        ctx = ssl.create_default_context()
        handlers: List[Any] = [urllib.request.HTTPSHandler(context=ctx), urllib.request.HTTPCookieProcessor(cj)]
        if no_proxy:
            handlers.insert(0, urllib.request.ProxyHandler({}))
        op = urllib.request.build_opener(*handlers)
        with op.open(urllib.request.Request("https://agent.hit.edu.cn/", headers={"User-Agent": USER_AGENT}), timeout=timeout) as r:
            _ = r.read(128)
        csrf = next((c.value for c in cj if c.name == "x-csrf-token"), "")
        return op, csrf

    def check_agent_config() -> Tuple[str, Optional[int], str]:
        op, csrf = _agent_csrf_opener()
        state["agent_opener"] = op
        state["agent_csrf"] = csrf
        req = urllib.request.Request(
            "https://agent.hit.edu.cn/api/platform/config?returnEnvs=true&returnSetting=true",
            headers={"User-Agent": USER_AGENT, "Accept": "application/json", "x-csrf-token": csrf, "x-top-region": "cn-north-1"},
        )
        with op.open(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", errors="replace"))
            env = (data.get("Result") or {}).get("Env") or {}
            if env.get("DEFAULT_TENANT") and env.get("USE_SSO") is not None:
                return "PASS", r.status, f"tenant={env.get('DEFAULT_TENANT')} force_sso={env.get('IS_FORCE_SSO')}"
            return "WARN", r.status, f"keys={list((data.get('Result') or {}).keys())}"

    checks.append(("agent", "HiAgent platform config (/api/platform/config)", "https://agent.hit.edu.cn/api/platform/config", check_agent_config))

    def check_agent_sso() -> Tuple[str, Optional[int], str]:
        op = state.get("agent_opener")
        csrf = state.get("agent_csrf")
        if not op or not csrf:
            op, csrf = _agent_csrf_opener()
        req = urllib.request.Request(
            "https://agent.hit.edu.cn/api/iam?Action=CheckForceSSO&Version=2024-12-25",
            data=json.dumps({"TenantName": "dev"}).encode("utf-8"),
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Content-Type": "application/json",
                "x-csrf-token": csrf,
                "x-top-region": "cn-north-1",
            },
            method="POST",
        )
        with op.open(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", errors="replace"))
            force = (data.get("Result") or {}).get("ForceSSO")
            if isinstance(force, bool):
                return "PASS", r.status, f"ForceSSO={force}"
            return "WARN", r.status, f"result={data.get('Result')}"

    checks.append(("agent", "HiAgent IAM ForceSSO check (CheckForceSSO)", "https://agent.hit.edu.cn/api/iam?Action=CheckForceSSO", check_agent_sso))

    ykt_headers = {
        "Accept": "application/json, text/plain, */*",
        "university-id": "2734",
        "platform-id": "3",
        "xtbz": "cloud",
        "terminal-type": "web",
        "x-client": "web",
    }

    def check_course_university_info() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "GET",
            "https://course.hitsz.edu.cn/edu_admin/get_custom_university_info/?host_name=course.hitsz.edu.cn&no_loading=true&term=latest&uv_id=2734",
            headers=ykt_headers,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        info = data.get("data") if isinstance(data, dict) else None
        if data.get("success") is True and isinstance(info, dict) and info.get("university_id") == 2734:
            return "PASS", code, f"uv_id={info.get('university_id')} term={info.get('current_year_term')} host={info.get('ykt_host')}"
        return "WARN", code, f"success={data.get('success')} msg={data.get('msg')}"

    checks.append(("course", "Rain Classroom Pro tenant info (uv_id=2734)", "https://course.hitsz.edu.cn/edu_admin/get_custom_university_info/", check_course_university_info))

    def check_course_classify_list() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "GET",
            "https://course.hitsz.edu.cn/mooc-api/v1/lms/get_classify_list/?micro_id=250&has_product_classify=1&term=latest&uv_id=2734",
            headers=ykt_headers,
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        body = data.get("data") if isinstance(data, dict) else None
        if data.get("success") is True and isinstance(body, dict) and isinstance(body.get("classify_list"), list):
            return "PASS", code, f"classifies={len(body['classify_list'])} terms={len(body.get('term_list') or [])}"
        return "WARN", code, f"success={data.get('success')} msg={data.get('msg')}"

    checks.append(("course", "Rain Classroom Pro catalog filters", "https://course.hitsz.edu.cn/mooc-api/v1/lms/get_classify_list/", check_course_classify_list))

    def check_course_product_list() -> Tuple[str, Optional[int], str]:
        code, _, raw = fetch(
            "POST",
            "https://course.hitsz.edu.cn/mooc-api/v1/lms/get_product_list/?term=latest&uv_id=2734",
            headers={**ykt_headers, "Content-Type": "application/json"},
            body=json.dumps({"page": 1, "page_size": 5, "appid": 10000, "query": ""}).encode("utf-8"),
        )
        if code != 200:
            return "FAIL", code, f"Unexpected HTTP {code}"
        data = json.loads(raw.decode("utf-8", errors="replace"))
        body = data.get("data") if isinstance(data, dict) else None
        if data.get("success") is True and isinstance(body, dict) and isinstance(body.get("product_list"), list):
            return "PASS", code, f"total_courses={body.get('count')} page_items={len(body['product_list'])}"
        return "WARN", code, f"success={data.get('success')} msg={data.get('msg')}"

    checks.append(("course", "Rain Classroom Pro public course catalog", "https://course.hitsz.edu.cn/mooc-api/v1/lms/get_product_list/", check_course_product_list))

    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="Rate-limited live smoke test for public HITSZ/UTSZ campus APIs.")
    parser.add_argument(
        "--only",
        default="",
        help="Comma-separated module filter (zsb,yzb,yx,www,zb,youdu,utszlib,homepage,job,agent,course).",
    )
    parser.add_argument("--delay", type=float, default=0.6, help="Delay in seconds between requests (min 0.5).")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout in seconds.")
    parser.add_argument("--no-proxy", action="store_true", help="Bypass OS/environment HTTP proxy settings.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print results as JSON.")
    args = parser.parse_args()

    delay = max(0.5, args.delay)
    selected = {m.strip().lower() for m in args.only.split(",") if m.strip()}
    checks = [c for c in build_checks(timeout=args.timeout, no_proxy=args.no_proxy) if not selected or c[0] in selected]
    if not checks:
        print(f"ERROR: no checks matched --only={args.only!r}", file=sys.stderr)
        return 2

    results: List[CheckResult] = []
    if not args.as_json:
        print(f"{'STATUS':<6} {'MOD':<9} {'HTTP':<5} {'MS':>5}  {'CHECK':<46} DETAIL", flush=True)
        print("-" * 110, flush=True)
    for idx, (mod, name, url, fn) in enumerate(checks):
        if idx > 0:
            time.sleep(delay)
        r = _run_check(mod, name, url, fn)
        results.append(r)
        if not args.as_json:
            http_s = str(r.http_code) if r.http_code is not None else "-"
            print(f"{r.status:<6} {r.module:<9} {http_s:<5} {r.latency_ms:>5}  {r.name:<46} {r.detail}", flush=True)

    if args.as_json:
        print(json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=2))
    else:
        passed = sum(1 for r in results if r.status == "PASS")
        warned = sum(1 for r in results if r.status == "WARN")
        failed = sum(1 for r in results if r.status == "FAIL")
        print("-" * 110)
        print(f"Summary: {passed} PASS, {warned} WARN, {failed} FAIL (total {len(results)})")

    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
