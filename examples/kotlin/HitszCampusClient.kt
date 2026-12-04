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

    fun fetchEasTerms(baseUrl: String, cookieHeader: String): String {
        val resp = postForm(
            url = "${baseUrl.trimEnd('/')}/component/queryxnxqlist",
            form = emptyMap(),
            headers = mapOf(
                "Accept" to "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With" to "XMLHttpRequest",
                "RoleCode" to "01",
                "Origin" to baseUrl.trimEnd('/'),
                "Referer" to "${baseUrl.trimEnd('/')}/authentication/main",
                "Cookie" to sanitizeCookie(cookieHeader),
            ),
        )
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
        val resp = get(
            url = "${portalBaseUrl.trimEnd('/')}/portal-api/info/workNotice?pageNum=$page&pageSize=$pageSize",
            headers = mapOf(
                "Accept" to "application/json, text/plain, */*",
                "Referer" to "${portalBaseUrl.trimEnd('/')}/portal/",
                "token" to portalHeaderValue.trim(),
            ),
        )
        ensureAuthenticated(resp, "PortalInfo")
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
    }
}
