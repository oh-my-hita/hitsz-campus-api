package org.ohmyhita.campusapi

import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.nio.charset.StandardCharsets
import java.security.MessageDigest
import java.time.Duration

/**
 * Lightweight JDK 17 reference client for HITSZ / HIT campus APIs.
 *
 * Mirrors OH-MY-HITA desktop conventions (`desktop-eas-hitsz` & `desktop-homework`):
 * - Uses only JDK 17 stdlib `java.net.http.HttpClient` (zero third-party runtime dependencies).
 * - Disables automatic redirects (`Redirect.NEVER`) so 302 redirects to CAS are detected explicitly.
 * - Sanitizes Cookie headers against CRLF / control-byte injection.
 */
class HitszCampusClient(
    private val httpClient: HttpClient = HttpClient.newBuilder()
        .connectTimeout(Duration.ofSeconds(12))
        .followRedirects(HttpClient.Redirect.NEVER)
        .build(),
    private val requestTimeout: Duration = Duration.ofSeconds(15),
) {
    data class RawHttpResponse(
        val statusCode: Int,
        val location: String?,
        val body: String,
    )

    class SessionExpiredException(message: String) : RuntimeException(message)

    fun fetchEasProfileWithFallback(
        primaryBaseUrl: String,
        cookieHeader: String,
        fallbackBaseUrl: String? = null,
    ): Pair<String, String> {
        // Respect cookie origin / selected channel first (direct jw.hitsz.edu.cn now also issues
        // Spring Session SESSION cookies). On 302/303 session redirect, retry once across DIRECT <-> PROXY.
        val primary = primaryBaseUrl.trimEnd('/')
        val resp = postForm(
            url = "$primary/UserManager/queryxsxx",
            form = emptyMap(),
            headers = easWebHeaders(primary, cookieHeader, "/authentication/main"),
        )
        if (resp.statusCode in 200..299 && !resp.body.trimStart().startsWith("<")) {
            return primary to resp.body
        }
        val alt = fallbackBaseUrl?.trimEnd('/')
        if (!alt.isNullOrBlank() && alt != primary && resp.statusCode in setOf(301, 302, 303, 307, 308)) {
            val altResp = postForm(
                url = "$alt/UserManager/queryxsxx",
                form = emptyMap(),
                headers = easWebHeaders(alt, cookieHeader, "/authentication/main"),
            )
            ensureAuthenticated(altResp, "EAS")
            return alt to altResp.body
        }
        ensureAuthenticated(resp, "EAS")
        return primary to resp.body
    }

    fun fetchEasTerms(baseUrl: String, cookieHeader: String): String {
        // Live jw.hitsz.edu.cn returns HTTP 404 on legacy /component/queryxnxqlist.
        // Use Web-native /component/queryxnxqdata and fall back only to Web /component/queryXnxq
        // (never to Mobile /app/commapp/queryxnxqlist, which rejects Web SESSION cookies with 401).
        val base = baseUrl.trimEnd('/')
        var resp = postForm(
            url = "$base/component/queryxnxqdata",
            form = emptyMap(),
            headers = easWebHeaders(baseUrl, cookieHeader, "/authentication/main"),
        )
        if (resp.statusCode == 404) {
            resp = postForm(
                url = "$base/component/queryXnxq",
                form = emptyMap(),
                headers = easWebHeaders(baseUrl, cookieHeader, "/Xsxk/query/1"),
            )
        }
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasTimetable(baseUrl: String, cookieHeader: String, yearCode: String, termCode: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/xszykb/queryxszykbzong",
            form = linkedMapOf("xn" to yearCode, "xq" to termCode, "xnxq" to "$yearCode-$termCode"),
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
                "RoleCode" to "01",
                "Origin" to baseUrl.trimEnd('/'),
                "Referer" to "${baseUrl.trimEnd('/')}/xszykb/queryxszykb",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchCampusCardBalance(portalBaseUrl: String, portalHeaderValue: String): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/index/getBillSummaryBySno",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "Referer" to "${portalBaseUrl.trimEnd('/')}/portal/",
                "token" to portalHeaderValue.trim(),
            ),
        )
        ensureAuthenticated(resp, "CampusCard")
        return resp.body
    }

    fun fetchGraderAssignments(graderBaseUrl: String, sessionIdValue: String, courseId: Long): String {
        require(courseId > 0) { "courseId must be a positive integer" }
        val resp = get(
            url = "${graderBaseUrl.trimEnd('/')}/api/assignments/?course=$courseId",
            headers = mapOf(
                "Accept" to "application/json",
                "Cookie" to sanitizeCookie("sessionid=${sessionIdValue.trim()}"),
            ),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun fetchGeniusTaAssignments(
        geniusTaBaseUrl: String,
        sessionId: String,
        sessionCookieValue: String,
        courseId: String,
    ): String {
        val resp = get(
            url = "${geniusTaBaseUrl.trimEnd('/')}/api/v1/courses/$courseId/assignments",
            headers = mapOf(
                "Accept" to "application/json",
                "X-GeniusTA-Session" to sessionId.trim(),
                "Cookie" to sanitizeCookie("gta_prod_session_${sessionId.trim()}=${sessionCookieValue.trim()}"),
            ),
        )
        ensureAuthenticated(resp, "GeniusTA")
        return resp.body
    }

    fun searchTeachers(teacherBaseUrl: String, name: String): String {
        val encoded = URLEncoder.encode(name, StandardCharsets.UTF_8)
        val resp = get(
            url = "${teacherBaseUrl.trimEnd('/')}/hompage/findTeachersByName.do?userName=$encoded",
            headers = mapOf(
                "Accept" to "application/json",
                "X-Requested-With" to "XMLHttpRequest",
            ),
        )
        ensureAuthenticated(resp, "TeacherDirectory")
        return resp.body
    }

    fun fetchEasGpa(baseUrl: String, cookieHeader: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/cjgl/grcjcx/getgpa",
            form = emptyMap(),
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
                "RoleCode" to "01",
                "Origin" to baseUrl.trimEnd('/'),
                "Referer" to "${baseUrl.trimEnd('/')}/cjgl/grcjcx/go/1",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchPortalWorkNotices(portalBaseUrl: String, portalHeaderValue: String, page: Int = 1, pageSize: Int = 10): String {
        return fetchPortalInfoFeed(portalBaseUrl, portalHeaderValue, "workNotice", page, pageSize)
    }

    fun fetchPortalInfoFeed(
        portalBaseUrl: String,
        portalHeaderValue: String,
        feedType: String = "workNotice",
        page: Int = 1,
        pageSize: Int = 10,
    ): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/info/$feedType?pageNum=$page&pageSize=$pageSize",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "Referer" to "${portalBaseUrl.trimEnd('/')}/portal/",
                "token" to portalHeaderValue.trim(),
            ),
        )
        ensureAuthenticated(resp, "PortalInfo")
        return resp.body
    }

    fun fetchPortalMyTasks(
        portalBaseUrl: String,
        portalHeaderValue: String,
        status: Int = 0,
        page: Int = 1,
        pageSize: Int = 50,
    ): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/personal/myTask?status=$status&pageNum=$page&pageSize=$pageSize",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "Referer" to "${portalBaseUrl.trimEnd('/')}/portal/",
                "token" to portalHeaderValue.trim(),
            ),
        )
        ensureAuthenticated(resp, "PortalInfo")
        return resp.body
    }

    fun fetchEasRetakeFlags(baseUrl: String, cookieHeader: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/cjgl/grcjcx/bkcxbjList",
            form = linkedMapOf(),
            headers = easWebHeaders(baseUrl, cookieHeader, "/cjgl/grcjcx/go/1"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun searchEasCourseCatalog(
        baseUrl: String,
        cookieHeader: String,
        kcmc: String = "",
        pageNum: Int = 1,
        pageSize: Int = 20,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/kck/kcxxwh/queryKcxxwhList",
            form = linkedMapOf(
                "pageNum" to pageNum.toString(),
                "pageSize" to pageSize.toString(),
                "kcmc" to kcmc,
                "sfckkc" to "1",
            ),
            headers = easWebHeaders(baseUrl, cookieHeader, "/kck/kcxxwh/getXsck"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchXuegongApplications(xuegongBaseUrl: String, cookieHeader: String): String {
        val builder = HttpRequest.newBuilder()
            .uri(URI.create("${xuegongBaseUrl.trimEnd('/')}/center/getwdsq"))
            .timeout(requestTimeout)
            .header("Accept", "application/json, text/plain, */*")
            .header("Content-Type", "application/json;charset=UTF-8")
            .header("Origin", xuegongBaseUrl.trimEnd('/'))
            .header("Referer", "${xuegongBaseUrl.trimEnd('/')}/xs/mh")
            .header("Cookie", sanitizeCookie(cookieHeader))
            .POST(HttpRequest.BodyPublishers.ofString("{}", StandardCharsets.UTF_8))
        val response = httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
        val raw = RawHttpResponse(
            statusCode = response.statusCode(),
            location = response.headers().firstValue("Location").orElse(null),
            body = response.body().orEmpty(),
        )
        ensureAuthenticated(raw, "Xuegong")
        return raw.body
    }

    fun fetchServiceHallPendingTasks(serviceHallBaseUrl: String, cookieHeader: String, pageNo: Int = 1): String {
        val resp = get(
            url = "${serviceHallBaseUrl.trimEnd('/')}/service/a/person/task/need?pageNo=$pageNo",
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "ServiceHall")
        return resp.body
    }

    fun fetchEasProfile(baseUrl: String, cookieHeader: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/UserManager/queryxsxx",
            form = emptyMap(),
            headers = easWebHeaders(baseUrl, cookieHeader, "/authentication/main"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasRequiredCreditProgress(
        baseUrl: String,
        cookieHeader: String,
        pylx: String = "1",
        pyfah: String = "",
        xh: String = "",
    ): String {
        val resp = postJson(
            url = "${baseUrl.trimEnd('/')}/cjgl/cjzhtjcx/cjcx/queryBxkqk?sf_request_type=ajax",
            jsonBody = """{"pylx":"$pylx","pyfah":"$pyfah","xh":"$xh"}""",
            headers = easWebHeaders(baseUrl, cookieHeader, "/cjgl/grcjcx/cjxqList"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCreditCategoryRequirements(
        baseUrl: String,
        cookieHeader: String,
        pylx: String = "1",
        pyfah: String = "",
        xh: String = "",
        kclb: String = "",
        kcxz: String = "",
    ): String {
        val resp = postJson(
            url = "${baseUrl.trimEnd('/')}/cjgl/cjzhtjcx/cjcx/queryXflbyq1?sf_request_type=ajax",
            jsonBody = """{"pylx":"$pylx","pyfah":"$pyfah","xh":"$xh","kclb":"$kclb","kcxz":"$kcxz"}""",
            headers = easWebHeaders(baseUrl, cookieHeader, "/cjgl/grcjcx/cjxqList"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCreditModuleRequirements(
        baseUrl: String,
        cookieHeader: String,
        pylx: String = "1",
        pyfah: String = "",
        xh: String = "",
    ): String {
        val resp = postJson(
            url = "${baseUrl.trimEnd('/')}/cjgl/cjzhtjcx/cjcx/queryMkyq?sf_request_type=ajax",
            jsonBody = """{"pylx":"$pylx","pyfah":"$pyfah","xh":"$xh"}""",
            headers = easWebHeaders(baseUrl, cookieHeader, "/cjgl/grcjcx/cjxqList"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCreditPlanCourses(
        baseUrl: String,
        cookieHeader: String,
        pylx: String = "1",
        pyfah: String = "",
        xh: String = "",
        kclb: String = "",
        kcxz: String = "",
    ): String {
        val resp = postJson(
            url = "${baseUrl.trimEnd('/')}/cjgl/cjzhtjcx/cjcx/queryFaKzkc?sf_request_type=ajax",
            jsonBody = """{"pylx":"$pylx","pyfah":"$pyfah","xh":"$xh","kclb":"$kclb","kcxz":"$kcxz"}""",
            headers = easWebHeaders(baseUrl, cookieHeader, "/cjgl/grcjcx/cjxqList"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCalendarMonths(baseUrl: String, cookieHeader: String, yearCode: String, termCode: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/Xiaoli/queryMonthList",
            form = linkedMapOf("xn" to yearCode, "xq" to termCode),
            headers = easWebHeaders(baseUrl, cookieHeader, "/Xiaoli/xlcx"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCurriculumPlans(
        baseUrl: String,
        cookieHeader: String,
        gradeYear: String = "",
        majorCode: String = "",
        pageNum: Int = 1,
        pageSize: Int = 20,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/faxq/query",
            form = linkedMapOf(
                "nj" to gradeYear,
                "zy" to majorCode,
                "pageNum" to pageNum.toString(),
                "pageSize" to pageSize.toString(),
            ),
            headers = easWebHeaders(baseUrl, cookieHeader, "/faxq/faxqList"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasCurriculumCourses(
        baseUrl: String,
        cookieHeader: String,
        planCode: String,
        pageNum: Int = 1,
        pageSize: Int = 50,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/Njpyfakc/queryList",
            form = linkedMapOf(
                "pyfah" to planCode,
                "pageNum" to pageNum.toString(),
                "pageSize" to pageSize.toString(),
            ),
            headers = easWebHeaders(baseUrl, cookieHeader, "/Njpyfakc/query"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchGraderAssignmentDetail(graderBaseUrl: String, cookieHeader: String, assignmentId: Long): String {
        require(assignmentId > 0) { "assignmentId must be a positive integer" }
        val resp = get(
            url = "${graderBaseUrl.trimEnd('/')}/api/assignments/$assignmentId/",
            headers = mapOf(
                "Accept" to "application/json",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun touchGraderFile(
        graderBaseUrl: String,
        cookieHeader: String,
        csrfToken: String,
        filename: String,
        fileSize: Long,
        contentType: String = "application/pdf",
    ): String {
        val resp = postJson(
            url = "${graderBaseUrl.trimEnd('/')}/api/files/touch/",
            jsonBody = """{"filename":"$filename","size":$fileSize,"content_type":"$contentType"}""",
            headers = mapOf(
                "Accept" to "application/json",
                "X-CSRFToken" to csrfToken.trim(),
                "Origin" to graderBaseUrl.trimEnd('/'),
                "Referer" to "${graderBaseUrl.trimEnd('/')}/",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun finishGraderFile(
        graderBaseUrl: String,
        cookieHeader: String,
        csrfToken: String,
        fileIdent: String,
    ): String {
        val resp = postJson(
            url = "${graderBaseUrl.trimEnd('/')}/api/files/finish/",
            jsonBody = """{"file_ident":"$fileIdent"}""",
            headers = mapOf(
                "Accept" to "application/json",
                "X-CSRFToken" to csrfToken.trim(),
                "Origin" to graderBaseUrl.trimEnd('/'),
                "Referer" to "${graderBaseUrl.trimEnd('/')}/",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun createGraderSubmission(
        graderBaseUrl: String,
        cookieHeader: String,
        csrfToken: String,
        assignmentId: Long,
        fileIdent: String,
    ): String {
        val resp = postJson(
            url = "${graderBaseUrl.trimEnd('/')}/api/submissions/",
            jsonBody = """{"assignment":$assignmentId,"file_ident":"$fileIdent"}""",
            headers = mapOf(
                "Accept" to "application/json",
                "X-CSRFToken" to csrfToken.trim(),
                "Origin" to graderBaseUrl.trimEnd('/'),
                "Referer" to "${graderBaseUrl.trimEnd('/')}/",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun fetchJobNotices(jobBaseUrl: String = "https://job.hitsz.edu.cn"): String {
        val resp = postForm(
            url = "${jobBaseUrl.trimEnd('/')}/zhxy-szxszyfzpt/listTzgg",
            form = emptyMap(),
            headers = mapOf("Accept" to "application/json", "X-Requested-With" to "XMLHttpRequest"),
        )
        ensureAuthenticated(resp, "JobHitsz")
        return resp.body
    }

    fun fetchJobRecruitments(jobBaseUrl: String = "https://job.hitsz.edu.cn", jobType: String = "0"): String {
        val resp = postForm(
            url = "${jobBaseUrl.trimEnd('/')}/zhxy-szxszyfzpt/listZpxx",
            form = mapOf("info" to """{"zplx":"$jobType"}"""),
            headers = mapOf("Accept" to "application/json", "X-Requested-With" to "XMLHttpRequest"),
        )
        ensureAuthenticated(resp, "JobHitsz")
        return resp.body
    }

    fun fetchJobCampusTalksByMonth(jobBaseUrl: String = "https://job.hitsz.edu.cn", yearMonth: String): String {
        val resp = postForm(
            url = "${jobBaseUrl.trimEnd('/')}/zhxy-szxszyfzpt/listZczphxx",
            form = mapOf("info" to """{"zphrq":"$yearMonth"}"""),
            headers = mapOf("Accept" to "application/json", "X-Requested-With" to "XMLHttpRequest"),
        )
        ensureAuthenticated(resp, "JobHitsz")
        return resp.body
    }

    fun fetchSrunOnlineStatus(srunBaseUrl: String = "https://net.hitsz.edu.cn", callback: String = "jQuery11240000000000000000_1700000000000"): String {
        val cb = URLEncoder.encode(callback, StandardCharsets.UTF_8)
        val resp = get(
            url = "${srunBaseUrl.trimEnd('/')}/cgi-bin/rad_user_info?callback=$cb",
            headers = mapOf("Accept" to "*/*"),
        )
        ensureAuthenticated(resp, "CampusNetSrun")
        return unwrapJsonp(resp.body)
    }

    fun fetchSrun8800Home(selfServiceBaseUrl: String = "https://net.hitsz.edu.cn:8800", cookieHeader: String): String {
        val resp = get(
            url = "${selfServiceBaseUrl.trimEnd('/')}/home",
            headers = mapOf(
                "Accept" to "text/html,application/xhtml+xml",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "CampusNetSrun8800")
        return resp.body
    }

    fun kickSrun8800Device(
        selfServiceBaseUrl: String = "https://net.hitsz.edu.cn:8800",
        cookieHeader: String,
        csrfToken: String,
        onlineId: String,
        userMac: String,
    ): RawHttpResponse {
        val idEnc = URLEncoder.encode(onlineId, StandardCharsets.UTF_8)
        val macEnc = URLEncoder.encode(userMac, StandardCharsets.UTF_8)
        val resp = postForm(
            url = "${selfServiceBaseUrl.trimEnd('/')}/home/delete?id=$idEnc&user_mac=$macEnc",
            form = mapOf("_csrf-8800" to csrfToken.trim()),
            headers = mapOf(
                "Accept" to "text/html,application/xhtml+xml",
                "Referer" to "${selfServiceBaseUrl.trimEnd('/')}/home",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        if (resp.statusCode !in setOf(200, 302)) {
            throw IllegalStateException("CampusNetSrun8800 kickDevice returned unexpected HTTP ${resp.statusCode}")
        }
        return resp
    }

    fun fetchHiAgentPlatformConfig(
        agentBaseUrl: String = "https://agent.hit.edu.cn",
        cookieHeader: String,
        csrfToken: String,
    ): String {
        val resp = get(
            url = "${agentBaseUrl.trimEnd('/')}/api/platform/config?returnEnvs=true&returnSetting=true",
            headers = mapOf(
                "Accept" to "application/json",
                "x-csrf-token" to csrfToken.trim(),
                "x-top-region" to "cn-north-1",
                "accept-language" to "zh",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "HitAgent")
        return resp.body
    }

    fun invokeHiAgentIamAction(
        agentBaseUrl: String = "https://agent.hit.edu.cn",
        action: String,
        jsonBody: String,
        cookieHeader: String,
        csrfToken: String,
        version: String = "2024-12-25",
    ): String {
        val actEnc = URLEncoder.encode(action, StandardCharsets.UTF_8)
        val verEnc = URLEncoder.encode(version, StandardCharsets.UTF_8)
        val resp = postJson(
            url = "${agentBaseUrl.trimEnd('/')}/api/iam?Action=$actEnc&Version=$verEnc",
            jsonBody = jsonBody,
            headers = mapOf(
                "Accept" to "application/json",
                "x-csrf-token" to csrfToken.trim(),
                "x-top-region" to "cn-north-1",
                "accept-language" to "zh",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "HitAgent")
        return resp.body
    }

    fun invokeHiAgentAppAction(
        agentBaseUrl: String = "https://agent.hit.edu.cn",
        action: String,
        jsonBody: String = "{}",
        cookieHeader: String,
        csrfToken: String,
        version: String = "2023-08-01",
    ): String {
        val actEnc = URLEncoder.encode(action, StandardCharsets.UTF_8)
        val verEnc = URLEncoder.encode(version, StandardCharsets.UTF_8)
        val resp = postJson(
            url = "${agentBaseUrl.trimEnd('/')}/api/app?Action=$actEnc&Version=$verEnc",
            jsonBody = jsonBody,
            headers = mapOf(
                "Accept" to "application/json",
                "x-csrf-token" to csrfToken.trim(),
                "x-top-region" to "cn-north-1",
                "accept-language" to "zh",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "HitAgent")
        return resp.body
    }

    fun fetchHiAgentAigwToken(
        agentBaseUrl: String = "https://agent.hit.edu.cn",
        cookieHeader: String,
        csrfToken: String,
        provider: String = "volc",
    ): String {
        val provEnc = URLEncoder.encode(provider, StandardCharsets.UTF_8)
        val resp = postJson(
            url = "${agentBaseUrl.trimEnd('/')}/api/bypass/app/aigw/v1/token?provider=$provEnc",
            jsonBody = """{"AppKey":""}""",
            headers = mapOf(
                "Accept" to "application/json",
                "x-csrf-token" to csrfToken.trim(),
                "x-top-region" to "cn-north-1",
                "accept-language" to "zh",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "HitAgent")
        return resp.body
    }

    private fun rainClassroomHeaders(cookieHeader: String = "", csrfToken: String = "", universityId: Int = 2734): Map<String, String> {
        val headers = linkedMapOf(
            "Accept" to "application/json, text/plain, */*",
            "university-id" to universityId.toString(),
            "platform-id" to "3",
            "xtbz" to "cloud",
            "terminal-type" to "web",
            "x-client" to "web",
        )
        if (csrfToken.isNotBlank()) headers["X-CSRFToken"] = csrfToken.trim()
        if (cookieHeader.isNotBlank()) headers["Cookie"] = sanitizeCookie(cookieHeader)
        return headers
    }

    fun fetchRainClassroomUniversityInfo(
        courseBaseUrl: String = "https://course.hitsz.edu.cn",
        universityId: Int = 2734,
    ): String {
        val resp = get(
            url = "${courseBaseUrl.trimEnd('/')}/edu_admin/get_custom_university_info/?host_name=course.hitsz.edu.cn&no_loading=true&term=latest&uv_id=$universityId",
            headers = rainClassroomHeaders(universityId = universityId),
        )
        ensureAuthenticated(resp, "RainClassroomPro")
        return resp.body
    }

    fun fetchRainClassroomCatalog(
        courseBaseUrl: String = "https://course.hitsz.edu.cn",
        page: Int = 1,
        pageSize: Int = 10,
        query: String = "",
        universityId: Int = 2734,
    ): String {
        val escaped = query.replace("\\", "\\\\").replace("\"", "\\\"")
        val resp = postJson(
            url = "${courseBaseUrl.trimEnd('/')}/mooc-api/v1/lms/get_product_list/?term=latest&uv_id=$universityId",
            jsonBody = """{"page":$page,"page_size":$pageSize,"appid":10000,"query":"$escaped"}""",
            headers = rainClassroomHeaders(universityId = universityId),
        )
        ensureAuthenticated(resp, "RainClassroomPro")
        return resp.body
    }

    fun fetchRainClassroomCourseDetail(
        courseBaseUrl: String = "https://course.hitsz.edu.cn",
        classroomId: Long,
        universityId: Int = 2734,
    ): String {
        val resp = get(
            url = "${courseBaseUrl.trimEnd('/')}/mooc-api/v1/lms/product/get_course_detail/?cid=$classroomId&term=latest&uv_id=$universityId",
            headers = rainClassroomHeaders(universityId = universityId),
        )
        ensureAuthenticated(resp, "RainClassroomPro")
        return resp.body
    }

    private fun dxcdpBizHeaders(baseUrl: String, token: String): Map<String, String> = mapOf(
        "Accept" to "application/json",
        "Origin" to baseUrl.trimEnd('/'),
        "Referer" to "${baseUrl.trimEnd('/')}/biz/",
        "token" to token.trim(),
    )

    fun listBadmintonCourts(
        dxcdpBaseUrl: String = "https://dxcdp.hitsz.edu.cn",
        token: String,
    ): String {
        val resp = get(
            url = "${dxcdpBaseUrl.trimEnd('/')}/api/dspBdmResource/list",
            headers = dxcdpBizHeaders(dxcdpBaseUrl, token),
        )
        ensureAuthenticated(resp, "CampusBadminton")
        return resp.body
    }

    fun fetchBadmintonOptionalTimes(
        dxcdpBaseUrl: String = "https://dxcdp.hitsz.edu.cn",
        token: String,
        bdmId: String,
    ): String {
        val idEnc = URLEncoder.encode(bdmId, StandardCharsets.UTF_8)
        val resp = get(
            url = "${dxcdpBaseUrl.trimEnd('/')}/api/dspApproveApplyBdm/getOptionalTime?bdmId=$idEnc",
            headers = dxcdpBizHeaders(dxcdpBaseUrl, token),
        )
        ensureAuthenticated(resp, "CampusBadminton")
        return resp.body
    }

    fun fetchEasExams(baseUrl: String, cookieHeader: String, yearCode: String = "", termCode: String = ""): String {
        val form = linkedMapOf<String, String>()
        if (yearCode.isNotBlank()) form["xn"] = yearCode
        if (termCode.isNotBlank()) form["xq"] = termCode
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/kscxtj/queryXsksByxhList",
            form = form,
            headers = easWebHeaders(baseUrl, cookieHeader, "/kscxtj/queryXskscxByXh"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasGraduationWindows(
        baseUrl: String,
        cookieHeader: String,
        sffx: String = "0",
        kgzt: String = "1",
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/bysjcomponent/queryBynfxs",
            form = linkedMapOf("sffx" to sffx, "kgzt" to kgzt, "xsid" to ""),
            headers = easWebHeaders(baseUrl, cookieHeader, "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun searchEasGraduationTopics(
        baseUrl: String,
        cookieHeader: String,
        bynf: String,
        pch: String = "01",
        sffx: String = "0",
        jsxm: String = "",
        yxdm: String = "",
        pageNum: Int = 1,
        pageSize: Int = 10,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/bysj/xsxdstm/querydsListByyhyx",
            form = linkedMapOf(
                "jsxm" to jsxm,
                "yxdm" to yxdm,
                "bynf" to bynf,
                "pch" to pch,
                "sffx" to sffx,
                "pageNum" to pageNum.toString(),
                "pageSize" to pageSize.toString(),
            ),
            headers = easWebHeaders(baseUrl, cookieHeader, "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasGraduationAdvisorProfile(
        baseUrl: String,
        cookieHeader: String,
        zgh: String,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/bysj/xsxdstm/queryDsOne",
            form = linkedMapOf("zgh" to zgh),
            headers = easWebHeaders(baseUrl, cookieHeader, "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchEasWorkflowApprovalTimeline(
        baseUrl: String,
        cookieHeader: String,
        ywlcdm: String,
        ywlcslid: String,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/gzlshywlc/queryShywlcShck",
            form = linkedMapOf("ywlcdm" to ywlcdm, "ywlcslid" to ywlcslid),
            headers = easWebHeaders(baseUrl, cookieHeader, "/bysj/xsxdstm/queryXsxdsxx/XSDSXTB"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun loginMobileEasLdap(
        mobileBaseUrl: String,
        username: String,
        password: String,
        preloginBasicAuth: String,
        cookieHeader: String = "",
    ): String {
        val headers = linkedMapOf(
            "Accept" to "*/*",
            "_lang" to "cn",
            "rolecode" to "06",
            "authorization" to preloginBasicAuth.trim(),
        )
        if (cookieHeader.isNotBlank()) headers["Cookie"] = sanitizeCookie(cookieHeader)
        val resp = postForm(
            url = "${mobileBaseUrl.trimEnd('/')}/authentication/ldap",
            form = linkedMapOf("username" to username, "password" to password),
            headers = headers,
        )
        ensureAuthenticated(resp, "MobileEAS")
        return resp.body
    }

    fun fetchMobileEasWeeks(
        mobileBaseUrl: String,
        bearerValue: String,
        yearCode: String,
        termCode: String,
        cookieHeader: String = "",
    ): String {
        val resp = postJson(
            url = "${mobileBaseUrl.trimEnd('/')}/app/commapp/queryzclistbyxnxq",
            jsonBody = """{"xn":"$yearCode","xq":"$termCode"}""",
            headers = mobileEasHeaders(bearerValue, cookieHeader),
        )
        ensureAuthenticated(resp, "MobileEAS")
        return resp.body
    }

    fun fetchMobileEasDaySchedule(
        mobileBaseUrl: String,
        bearerValue: String,
        dateStr: String,
        cookieHeader: String = "",
    ): String {
        val resp = postForm(
            url = "${mobileBaseUrl.trimEnd('/')}/app/kbrcbyapp/querykbrcbyday",
            form = mapOf("nyr" to dateStr),
            headers = mobileEasHeaders(bearerValue, cookieHeader),
        )
        ensureAuthenticated(resp, "MobileEAS")
        return resp.body
    }

    fun fetchMobileEasScores(
        mobileBaseUrl: String,
        bearerValue: String,
        yearCode: String,
        termCode: String,
        flag: String = "qm",
        cookieHeader: String = "",
    ): String {
        val resp = postJson(
            url = "${mobileBaseUrl.trimEnd('/')}/app/cjgl/xscjList?_lang=zh_CN",
            jsonBody = """{"xn":"$yearCode","xq":"$termCode","qzqmFlag":"$flag","type":"json"}""",
            headers = mobileEasHeaders(bearerValue, cookieHeader),
        )
        ensureAuthenticated(resp, "MobileEAS")
        return resp.body
    }

    fun fetchMobileEasClassrooms(
        mobileBaseUrl: String,
        bearerValue: String,
        dateStr: String,
        buildingCode: String,
        cookieHeader: String = "",
    ): String {
        val resp = postForm(
            url = "${mobileBaseUrl.trimEnd('/')}/app/kbrcbyapp/querycdzyxx",
            form = linkedMapOf("nyr" to dateStr, "jxl" to buildingCode),
            headers = mobileEasHeaders(bearerValue, cookieHeader),
        )
        ensureAuthenticated(resp, "MobileEAS")
        return resp.body
    }

    fun fetchCampusCardTransactions(portalBaseUrl: String, portalHeaderValue: String, page: Int = 1, pageSize: Int = 20): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/index/getBillDetailList?status=1&pageNum=$page&pageSize=$pageSize",
            headers = portalHeaders(portalBaseUrl, portalHeaderValue),
        )
        ensureAuthenticated(resp, "CampusCard")
        return resp.body
    }

    fun fetchPortalAppEntrances(portalBaseUrl: String, portalHeaderValue: String): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/index/getAppEntrances",
            headers = portalHeaders(portalBaseUrl, portalHeaderValue),
        )
        ensureAuthenticated(resp, "PortalInfo")
        return resp.body
    }

    fun fetchPortalBookBorrows(portalBaseUrl: String, portalHeaderValue: String, page: Int = 1, pageSize: Int = 10): String {
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/index/getBookDetailList?pageNum=$page&pageSize=$pageSize",
            headers = portalHeaders(portalBaseUrl, portalHeaderValue),
        )
        ensureAuthenticated(resp, "PortalInfo")
        return resp.body
    }

    fun fetchGraderCurrentUser(graderBaseUrl: String, sessionIdValue: String): String {
        val resp = get(
            url = "${graderBaseUrl.trimEnd('/')}/api/auth/current_user/",
            headers = mapOf("Accept" to "application/json", "Cookie" to sanitizeCookie("sessionid=${sessionIdValue.trim()}")),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun fetchGraderCourses(graderBaseUrl: String, sessionIdValue: String): String {
        val resp = get(
            url = "${graderBaseUrl.trimEnd('/')}/api/courses/?all=true",
            headers = mapOf("Accept" to "application/json", "Cookie" to sanitizeCookie("sessionid=${sessionIdValue.trim()}")),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun fetchGraderSubmissions(graderBaseUrl: String, sessionIdValue: String): String {
        val resp = get(
            url = "${graderBaseUrl.trimEnd('/')}/api/submissions/",
            headers = mapOf("Accept" to "application/json", "Cookie" to sanitizeCookie("sessionid=${sessionIdValue.trim()}")),
        )
        ensureAuthenticated(resp, "Grader")
        return resp.body
    }

    fun fetchGeniusTaCourses(geniusTaBaseUrl: String, sessionId: String, sessionCookieValue: String): String {
        val resp = get(
            url = "${geniusTaBaseUrl.trimEnd('/')}/api/v1/courses",
            headers = mapOf(
                "Accept" to "application/json",
                "X-GeniusTA-Session" to sessionId.trim(),
                "Cookie" to sanitizeCookie("gta_prod_session_${sessionId.trim()}=${sessionCookieValue.trim()}"),
            ),
        )
        ensureAuthenticated(resp, "GeniusTA")
        return resp.body
    }

    fun fetchXuegongProfile(xuegongBaseUrl: String, cookieHeader: String): String =
        postXuegong(xuegongBaseUrl, "/center/getjbxx", cookieHeader)

    fun fetchXuegongScholarships(xuegongBaseUrl: String, cookieHeader: String): String =
        postXuegong(xuegongBaseUrl, "/xs/jxjsqls/getjxjls", cookieHeader)

    fun fetchXuegongLeaveRecords(xuegongBaseUrl: String, cookieHeader: String): String =
        postXuegong(xuegongBaseUrl, "/zhxy-xgzs/xg_qjgl/qjglxs/getQjgljl", cookieHeader)

    fun listServiceHallServices(serviceHallBaseUrl: String, cookieHeader: String, pageNo: Int = 1, pageSize: Int = 10): String {
        val resp = postForm(
            url = "${serviceHallBaseUrl.trimEnd('/')}/service/a/service/center/list",
            form = linkedMapOf("pageNo" to pageNo.toString(), "pageSize" to pageSize.toString()),
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "ServiceHall")
        return resp.body
    }

    fun searchHoaCourses(hoaBaseUrl: String, jsonBody: String): String {
        val resp = postJson(
            url = "${hoaBaseUrl.trimEnd('/')}/v1/courses:search",
            jsonBody = jsonBody,
            headers = mapOf("Accept" to "application/json"),
        )
        ensureAuthenticated(resp, "HOA")
        return resp.body
    }

    fun previewHoaCourse(hoaBaseUrl: String, jsonBody: String): String {
        val resp = postJson(
            url = "${hoaBaseUrl.trimEnd('/')}/v1/course:preview",
            jsonBody = jsonBody,
            headers = mapOf("Accept" to "application/json"),
        )
        ensureAuthenticated(resp, "HOA")
        return resp.body
    }

    fun addEasFavorite(baseUrl: String, cookieHeader: String, permissionCode: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/component/shouCang",
            form = mapOf("qxdm" to permissionCode),
            headers = easWebHeaders(baseUrl, cookieHeader, "/student_index"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun removeEasFavorite(baseUrl: String, cookieHeader: String, permissionCode: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/component/qxshouCang",
            form = mapOf("qxdm" to permissionCode),
            headers = easWebHeaders(baseUrl, cookieHeader, "/student_index"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun addEasScheduleItem(
        baseUrl: String,
        cookieHeader: String,
        title: String,
        content: String,
        timeStr: String,
        categoryCode: String,
    ): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/component/rcxxAdd",
            form = linkedMapOf("bt" to title, "nr" to content, "sj" to timeStr, "lb" to categoryCode, "sfxs" to "1"),
            headers = easWebHeaders(baseUrl, cookieHeader, "/authentication/main"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun deleteEasScheduleItem(baseUrl: String, cookieHeader: String, scheduleId: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/component/rcxxdel",
            form = mapOf("id" to scheduleId),
            headers = easWebHeaders(baseUrl, cookieHeader, "/authentication/main"),
        )
        ensureAuthenticated(resp, "EAS")
        return resp.body
    }

    fun fetchFuwuHitSessions(fuwuBaseUrl: String, cookieHeader: String, signKey: String = "", page: Int = 1): String {
        val headers = linkedMapOf(
            "Accept" to "application/json, text/plain, */*",
            "Cookie" to sanitizeCookie(cookieHeader),
        )
        if (signKey.isNotBlank()) headers["sign-key"] = signKey.trim()
        val resp = get(
            url = "${fuwuBaseUrl.trimEnd('/')}/site/session/list?status=&p=$page",
            headers = headers,
        )
        ensureAuthenticated(resp, "FuwuHit")
        return resp.body
    }

    fun fetchCasLatestApps(idsBaseUrl: String, cookieHeader: String, refererHeader: String = ""): String {
        val headers = linkedMapOf(
            "Accept" to "application/json, text/plain, */*",
            "Cookie" to sanitizeCookie(cookieHeader),
        )
        if (refererHeader.isNotBlank()) headers["referertoken"] = refererHeader.trim()
        val resp = get(
            url = "${idsBaseUrl.trimEnd('/')}/personalInfo/UserData/identity/latestAccessApps",
            headers = headers,
        )
        ensureAuthenticated(resp, "CasPersonalCenter")
        return resp.body
    }

    fun fetchZsbHistoricalScores(zsbBaseUrl: String = "https://zsb.hitsz.edu.cn", form: Map<String, String> = emptyMap()): String {
        val resp = postForm(
            url = "${zsbBaseUrl.trimEnd('/')}/zs_common/bkzn/creatLnfsArea",
            form = form,
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
            ),
        )
        ensureAuthenticated(resp, "ZsbAdmissions")
        return resp.body
    }

    fun queryUtszCampusCard(
        yktBaseUrl: String = "https://yktdt.utsz.edu.cn",
        synjonesAuth: String,
        accessSource: String = "wechat-mina",
    ): String {
        val bearer = if (synjonesAuth.trim().lowercase().startsWith("bearer ")) synjonesAuth.trim() else "bearer ${synjonesAuth.trim()}"
        val resp = get(
            url = "${yktBaseUrl.trimEnd('/')}/berserker-app/ykt/tsm/queryCard?synAccessSource=${urlEncode(accessSource)}",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "synjones-auth" to bearer,
                "synAccessSource" to accessSource,
            ),
        )
        ensureAuthenticated(resp, "UtszMiniApp")
        return resp.body
    }

    fun queryUtszUtilityBalance(
        yktBaseUrl: String = "https://yktdt.utsz.edu.cn",
        synjonesAuth: String,
        feeitemid: Int,
        building: String,
        floor: String,
        room: String,
        accessSource: String = "wechat-mina",
    ): String {
        val bearer = if (synjonesAuth.trim().lowercase().startsWith("bearer ")) synjonesAuth.trim() else "bearer ${synjonesAuth.trim()}"
        val resp = postForm(
            url = "${yktBaseUrl.trimEnd('/')}/charge/feeitem/getThirdData",
            form = linkedMapOf(
                "feeitemid" to feeitemid.toString(),
                "type" to "IEC",
                "level" to "3",
                "building" to building,
                "floor" to floor,
                "room" to room,
            ),
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "synjones-auth" to bearer,
                "synAccessSource" to accessSource,
            ),
        )
        ensureAuthenticated(resp, "UtszUtilityBilling")
        return resp.body
    }

    fun fetchUtszSportsSlices(
        wttBaseUrl: String = "https://yktwtt.utsz.edu.cn",
        cookieHeader: String,
        projectId: String,
        sliceDate: String,
        consoleAppId: String = "d3d4at566n42vmcpjdl0",
    ): String {
        val resp = get(
            url = "${wttBaseUrl.trimEnd('/')}/m/api/sport/slice/list?projectid=${urlEncode(projectId)}&slicedate=${urlEncode(sliceDate)}&paytype=1&scene=1",
            headers = mapOf(
                "Accept" to "*/*",
                "Console-Apptype" to "WEB_H5",
                "Console-Appid" to consoleAppId,
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "UtszSportsCenter")
        return resp.body
    }

    fun fetchUtszTurnover(
        yktBaseUrl: String = "https://yktdt.utsz.edu.cn",
        synjonesAuth: String,
        current: Int = 1,
        size: Int = 10,
        accessSource: String = "wechat-mina",
    ): String {
        val bearer = if (synjonesAuth.trim().lowercase().startsWith("bearer ")) synjonesAuth.trim() else "bearer ${synjonesAuth.trim()}"
        val resp = get(
            url = "${yktBaseUrl.trimEnd('/')}/berserker-search/search/personal/turnover?current=$current&size=$size&synAccessSource=${urlEncode(accessSource)}",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "synjones-auth" to bearer,
                "synAccessSource" to accessSource,
            ),
        )
        ensureAuthenticated(resp, "UtszMiniApp")
        return resp.body
    }

    fun fetchUtszDailySpending(
        yktBaseUrl: String = "https://yktdt.utsz.edu.cn",
        synjonesAuth: String,
        dateStr: String,
        dateType: String = "month",
        statType: String = "2",
        accessSource: String = "wechat-mina",
    ): String {
        val bearer = if (synjonesAuth.trim().lowercase().startsWith("bearer ")) synjonesAuth.trim() else "bearer ${synjonesAuth.trim()}"
        val resp = get(
            url = "${yktBaseUrl.trimEnd('/')}/berserker-search/statistics/turnover/sum/user?dateStr=${urlEncode(dateStr)}&dateType=${urlEncode(dateType)}&statisticsDateStr=${urlEncode(dateStr)}&type=${urlEncode(statType)}&synAccessSource=${urlEncode(accessSource)}",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "synjones-auth" to bearer,
                "synAccessSource" to accessSource,
            ),
        )
        ensureAuthenticated(resp, "UtszMiniApp")
        return resp.body
    }

    fun listUtszSportsProjects(
        wttBaseUrl: String = "https://yktwtt.utsz.edu.cn",
        cookieHeader: String,
        projectType: Int = 1,
        page: Int = 1,
        pageSize: Int = 20,
        consoleAppId: String = "d3d4at566n42vmcpjdl0",
    ): String {
        val resp = get(
            url = "${wttBaseUrl.trimEnd('/')}/m/api/sport/project/list?projecttype=$projectType&page=$page&pagesize=$pageSize",
            headers = mapOf(
                "Accept" to "*/*",
                "Console-Apptype" to "WEB_H5",
                "Console-Appid" to consoleAppId,
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "UtszSportsCenter")
        return resp.body
    }

    fun fetchUtszSportsCalendar(
        wttBaseUrl: String = "https://yktwtt.utsz.edu.cn",
        cookieHeader: String,
        projectId: String,
        consoleAppId: String = "d3d4at566n42vmcpjdl0",
    ): String {
        val resp = get(
            url = "${wttBaseUrl.trimEnd('/')}/m/api/sport/calendar/list?projectid=${urlEncode(projectId)}",
            headers = mapOf(
                "Accept" to "*/*",
                "Console-Apptype" to "WEB_H5",
                "Console-Appid" to consoleAppId,
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "UtszSportsCenter")
        return resp.body
    }

    fun listUtszSportsVipMembers(
        wttBaseUrl: String = "https://yktwtt.utsz.edu.cn",
        cookieHeader: String,
        isPay: Int = 1,
        consoleAppId: String = "d3d4at566n42vmcpjdl0",
    ): String {
        val resp = postJson(
            url = "${wttBaseUrl.trimEnd('/')}/m/api/vip/member/list",
            jsonBody = "{\"ispay\":$isPay}",
            headers = mapOf(
                "Accept" to "*/*",
                "Console-Apptype" to "WEB_H5",
                "Console-Appid" to consoleAppId,
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "UtszSportsCenter")
        return resp.body
    }

    fun fetchCasBasicInfo(idsBaseUrl: String, cookieHeader: String, refererHeader: String = ""): String {
        val headers = linkedMapOf(
            "Accept" to "application/json, text/plain, */*",
            "Cookie" to sanitizeCookie(cookieHeader),
        )
        if (refererHeader.isNotBlank()) headers["referertoken"] = refererHeader.trim()
        val resp = postJson(
            url = "${idsBaseUrl.trimEnd('/')}/personalInfo/UserData/identity/basicInfo",
            jsonBody = "{}",
            headers = headers,
        )
        ensureAuthenticated(resp, "CasPersonalCenter")
        return resp.body
    }

    fun fetchLibraryPeopleStats(
        smartWallBaseUrl: String = "https://www.utszlib.edu.cn/smart-wall_api",
        nonceSeed: String? = null,
    ): String {
        val url = smartWallSignedUrl(
            smartWallBaseUrl,
            "smart-walls/peoples",
            nonceSeed ?: System.currentTimeMillis().toString(),
        )
        val resp = get(url = url, headers = mapOf("Accept" to "application/json"))
        ensureAuthenticated(resp, "LibrarySmartWall")
        return resp.body
    }

    fun fetchYouduDownloadInfo(youduBaseUrl: String = "http://youdu.hitsz.edu.cn:7081"): String {
        val resp = get(
            url = "${youduBaseUrl.trimEnd('/')}/userportal/downloadshare_info",
            headers = mapOf("Accept" to "application/json"),
        )
        ensureAuthenticated(resp, "PublicCampus")
        return resp.body
    }

    private fun easWebHeaders(baseUrl: String, cookieHeader: String, refererPath: String): Map<String, String> =
        mapOf(
            "Accept" to "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With" to "XMLHttpRequest",
            "RoleCode" to "01",
            "Origin" to baseUrl.trimEnd('/'),
            "Referer" to "${baseUrl.trimEnd('/')}$refererPath",
            "Cookie" to sanitizeCookie(cookieHeader),
        )

    private fun mobileEasHeaders(bearerValue: String, cookieHeader: String): Map<String, String> {
        val headers = linkedMapOf(
            "Accept" to "*/*",
            "_lang" to "cn",
            "rolecode" to "06",
            "authorization" to "bearer ${bearerValue.trim()}",
        )
        if (cookieHeader.isNotBlank()) headers["Cookie"] = sanitizeCookie(cookieHeader)
        return headers
    }

    private fun portalHeaders(portalBaseUrl: String, portalHeaderValue: String): Map<String, String> =
        mapOf(
            "Accept" to "application/json, text/plain, */*",
            "Referer" to "${portalBaseUrl.trimEnd('/')}/portal/",
            "token" to portalHeaderValue.trim(),
        )

    private fun postXuegong(xuegongBaseUrl: String, path: String, cookieHeader: String): String {
        val resp = postJson(
            url = "${xuegongBaseUrl.trimEnd('/')}$path",
            jsonBody = "{}",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "Origin" to xuegongBaseUrl.trimEnd('/'),
                "Referer" to "${xuegongBaseUrl.trimEnd('/')}/xs/mh",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
        ensureAuthenticated(resp, "Xuegong")
        return resp.body
    }

    private fun postJson(url: String, jsonBody: String, headers: Map<String, String>): RawHttpResponse {
        val builder = HttpRequest.newBuilder()
            .uri(URI.create(url))
            .timeout(requestTimeout)
            .header("Content-Type", "application/json; charset=UTF-8")
            .POST(HttpRequest.BodyPublishers.ofString(jsonBody, StandardCharsets.UTF_8))
        headers.forEach { (k, v) -> builder.header(k, v) }
        val response = httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
        return RawHttpResponse(
            statusCode = response.statusCode(),
            location = response.headers().firstValue("Location").orElse(null),
            body = response.body().orEmpty(),
        )
    }

    private fun get(url: String, headers: Map<String, String>): RawHttpResponse {
        val builder = HttpRequest.newBuilder()
            .uri(URI.create(url))
            .timeout(requestTimeout)
            .GET()
        headers.forEach { (k, v) -> builder.header(k, v) }
        val response = httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
        return RawHttpResponse(
            statusCode = response.statusCode(),
            location = response.headers().firstValue("Location").orElse(null),
            body = response.body().orEmpty(),
        )
    }

    private fun postForm(url: String, form: Map<String, String>, headers: Map<String, String>): RawHttpResponse {
        val encodedBody = form.entries.joinToString("&") { (k, v) ->
            "${URLEncoder.encode(k, StandardCharsets.UTF_8)}=${URLEncoder.encode(v, StandardCharsets.UTF_8)}"
        }
        val builder = HttpRequest.newBuilder()
            .uri(URI.create(url))
            .timeout(requestTimeout)
            .header("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
            .POST(HttpRequest.BodyPublishers.ofString(encodedBody, StandardCharsets.UTF_8))
        headers.forEach { (k, v) -> builder.header(k, v) }
        val response = httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
        return RawHttpResponse(
            statusCode = response.statusCode(),
            location = response.headers().firstValue("Location").orElse(null),
            body = response.body().orEmpty(),
        )
    }

    private fun ensureAuthenticated(resp: RawHttpResponse, serviceName: String) {
        if (resp.statusCode in setOf(301, 302, 303, 307, 308, 401, 403)) {
            throw SessionExpiredException("$serviceName session expired (HTTP ${resp.statusCode})")
        }
        if (resp.statusCode !in 200..299) {
            throw IllegalStateException("$serviceName returned unexpected HTTP ${resp.statusCode}")
        }
    }

    companion object {
        private const val SMART_WALL_SALT = "wm-receive-confirm"

        fun sanitizeCookie(rawHeader: String): String {
            require(rawHeader.isNotBlank()) { "Cookie header must not be blank" }
            require(rawHeader.none { it == '\r' || it == '\n' || it.code < 0x20 || it.code == 0x7F }) {
                "Cookie header contains illegal control characters"
            }
            return rawHeader.trim()
        }

        fun smartWallSignedUrl(baseUrl: String, path: String, seed: String): String {
            val nonce = md5Hex(seed)
            val signature = md5Hex("lang=zh_CNnonce=$nonce$SMART_WALL_SALT")
            return "${baseUrl.trimEnd('/')}/${path.trim('/')}?lang=zh_CN&nonce=$nonce&signature=$signature"
        }

        fun md5Hex(input: String): String {
            val digest = MessageDigest.getInstance("MD5").digest(input.toByteArray(StandardCharsets.UTF_8))
            return digest.joinToString("") { "%02x".format(it) }
        }

        fun unwrapJsonp(raw: String): String {
            val trimmed = raw.trim()
            val start = trimmed.indexOf('(')
            val end = trimmed.lastIndexOf(')')
            return if (start in 1 until end) trimmed.substring(start + 1, end).trim() else trimmed
        }
    }
}
