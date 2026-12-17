package com.veio.companion.data

import com.veio.companion.model.ChatMessage
import com.veio.companion.model.DevicePermissions
import com.veio.companion.model.PcStatus
import org.json.JSONArray
import org.json.JSONObject
import java.net.URL
import javax.net.ssl.HttpsURLConnection

class VeioApiException(message: String, val statusCode: Int? = null) : Exception(message)
data class PairResult(val token: String, val deviceId: String)

class VeioApiClient(
    private val connectTimeoutMs: Int = 8_000,
    private val readTimeoutMs: Int = 25_000,
    /**
     * موقِّع الطلبات الاختياري (نظام #6 security_governance): الأجهزة المربوطة
     * حديثًا تستلم مفتاح HMAC-SHA256 عند الاقتران ويصبح التوقيع إلزاميًا
     * fail-closed على الخادم، والأجهزة الأقدم بلا مفتاح تعمل بدونه كما هي.
     * عند التمرير تُضاف ترويسات X-VEIO-* الخمس لكل طلب آليًا (المسار الموقَّع
     * بدون query) على نفس بايتات الجسم المكتوبة فعليًا.
     */
    private val requestSigner: RequestSigner? = null
) {
    fun pair(baseUrl: String, code: String, deviceName: String): PairResult {
        val response = request(
            baseUrl, "/v1/pair", "POST",
            JSONObject().put("code", code.trim())
                .put("device_name", deviceName.trim().ifBlank { "VEIO Android" })
        )
        val token = response.optString("token")
        val deviceId = response.optString("device_id")
        if (token.isBlank() || deviceId.isBlank()) throw VeioApiException("استجابة الاقتران غير مكتملة.")
        return PairResult(token, deviceId)
    }

    fun permissions(baseUrl: String, token: String): DevicePermissions {
        val json = request(baseUrl, "/v1/device/permissions", "GET", token = token)
        val array = json.optJSONArray("scopes") ?: JSONArray()
        val scopes = buildSet {
            for (index in 0 until array.length()) {
                array.optString(index).takeIf { it.isNotBlank() }?.let(::add)
            }
        }
        return DevicePermissions(json.optString("device_id"), scopes)
    }

    fun history(baseUrl: String, token: String, limit: Int = 80): List<ChatMessage> {
        val boundedLimit = limit.coerceIn(1, 100)
        val json = request(baseUrl, "/v1/history?limit=" + boundedLimit, "GET", token = token)
        val rows = json.optJSONArray("messages") ?: JSONArray()
        return buildList {
            for (index in 0 until rows.length()) {
                val row = rows.optJSONObject(index) ?: continue
                val role = row.optString("role")
                val content = row.optString("content")
                if (role in setOf("user", "assistant") && content.isNotBlank()) {
                    add(ChatMessage(role, content))
                }
            }
        }
    }

    fun sendChat(baseUrl: String, token: String, text: String): String {
        val json = request(
            baseUrl, "/v1/chat", "POST",
            JSONObject().put("text", text).put("mode", "chat"),
            token
        )
        return json.optString("reply").ifBlank { "وصل الرد بدون نص." }
    }

    fun pcStatus(baseUrl: String, token: String): PcStatus {
        val json = request(baseUrl, "/v1/pc/status", "GET", token = token)
        return PcStatus(
            enabled = json.optBoolean("enabled"),
            globalEnabled = json.optBoolean("global_enabled"),
            deviceAllowed = json.optBoolean("device_allowed")
        )
    }

    fun pcAction(baseUrl: String, token: String, action: String): String {
        val allowed = setOf("lock", "volume_up", "volume_down", "mute", "play_pause", "next", "prev")
        require(action in allowed) { "الإجراء غير موجود في قائمة التحكم السريع." }
        val json = request(
            baseUrl, "/v1/pc", "POST", JSONObject().put("action", action), token
        )
        return json.optString("message").ifBlank {
            if (json.optBoolean("ok")) "تم إرسال الأمر إلى الكمبيوتر." else "أرسل VEIO استجابة بدون وصف."
        }
    }

    fun unpair(baseUrl: String, token: String) {
        request(baseUrl, "/v1/unpair", "POST", JSONObject(), token)
    }

    /**
     * شات مع مرفقات (صور أو PDF) عبر نقطة /v1/chat المحلية الموجودة أصلًا في الخادم
     * (modules/core/integrations/loky_link.py). التحقق من النوع والعدد والحجم يحدث هنا
     * أولًا عبر AttachmentUploadPolicy بنفس حدود الخادم، ثم يعيد الخادم التحقق في
     * _clean_images قبل أي معالجة. الجهاز يحتاج نطاق "chat" الممنوح من المالك.
     * ملاحظة خصوصية: اسم الملف يُتحقق منه محليًا ولا يُرسَل إلى الخادم إطلاقًا.
     */
    fun sendChatWithAttachments(
        baseUrl: String,
        token: String,
        text: String,
        attachments: List<ChatAttachment>
    ): String {
        val prepared = AttachmentUploadChecks.prepareAll(attachments)
        val images = JSONArray()
        for (item in prepared) {
            images.put(JSONObject().put("mime", item.mime).put("data", item.base64Data))
        }
        val json = request(
            baseUrl, AttachmentUploadPolicy.CHAT_PATH, "POST",
            JSONObject()
                .put("text", text)
                .put("mode", "chat")
                .put("images", images),
            token
        )
        return json.optString("reply").ifBlank { "وصل الرد بدون نص." }
    }

    /**
     * إرسال رسالة صوتية عبر نقطة /v1/voice المحلية. المسار مقفول افتراضيًا على
     * الخادم: يحتاج نطاق "voice:send" الممنوح من المالك ومعالجًا مسجلًا على
     * الكمبيوتر، وإلا فشل fail-closed (403 أو 503).
     */
    fun sendVoiceNote(
        baseUrl: String,
        token: String,
        mime: String,
        bytes: ByteArray,
        durationMs: Int
    ): String {
        val prepared = AttachmentUploadChecks.prepareVoice(mime, bytes, durationMs)
        val voice = JSONObject()
            .put("mime", prepared.mime)
            .put("data", prepared.base64Data)
            .put("duration_ms", prepared.durationMs)
        val json = request(
            baseUrl, AttachmentUploadPolicy.VOICE_PATH, "POST",
            JSONObject().put("voice", voice),
            token
        )
        return if (json.optBoolean("ok")) {
            "وصلت الرسالة الصوتية إلى الكمبيوتر."
        } else {
            "أرسل VEIO استجابة بدون وصف."
        }
    }

    /**
     * سحب الإشعارات المحلية من /v1/notifications (نظام #21). المسار مقفول
     * افتراضيًا: يحتاج نطاق "notifications:read" الممنوح من المالك ومعالج
     * مركز إشعارات مسجلًا على الكمبيوتر، وإلا فشل fail-closed (403 أو 503).
     * التحليل عبر المحلل النقي NotificationFeedParser (بلا org.json) حتى
     * يبقى مسار التحليل كله قابلًا للاختبار على JVM.
     */
    fun notifications(baseUrl: String, token: String, limit: Int = 50): List<NotificationItem> {
        val bounded = limit.coerceIn(1, 100)
        val json = request(baseUrl, "/v1/notifications?limit=" + bounded, "GET", token = token)
        return NotificationFeedParser.parse(json.toString()).items
    }

    private fun request(
        baseUrl: String,
        path: String,
        method: String,
        body: JSONObject? = null,
        token: String? = null
    ): JSONObject {
        val safeBase = EndpointValidator.normalize(baseUrl)
        val connection = URL(safeBase + path).openConnection() as? HttpsURLConnection
            ?: throw VeioApiException("اتصال HTTPS غير متاح.")
        try {
            connection.requestMethod = method
            connection.connectTimeout = connectTimeoutMs
            connection.readTimeout = readTimeoutMs
            connection.instanceFollowRedirects = false
            connection.useCaches = false
            connection.setRequestProperty("Accept", "application/json")
            if (!token.isNullOrBlank()) {
                connection.setRequestProperty("Authorization", "Bearer " + token)
            }
            // بايتات الجسم تُحسب مرة واحدة: التوقيع يجب أن يغطي نفس البايتات المكتوبة.
            val bodyBytes = body?.toString()?.toByteArray(Charsets.UTF_8) ?: ByteArray(0)
            requestSigner?.let { signer ->
                val signedHeaders = signer.signingHeaders(method, path, bodyBytes)
                for ((headerName, headerValue) in signedHeaders) {
                    connection.setRequestProperty(headerName, headerValue)
                }
            }
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                connection.outputStream.use { it.write(bodyBytes) }
            }

            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val raw = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
            val json = try {
                if (raw.isBlank()) JSONObject() else JSONObject(raw)
            } catch (_: Exception) {
                JSONObject()
            }
            if (status !in 200..299) {
                val message = json.optString("error").ifBlank {
                    when (status) {
                        401 -> "الجهاز غير مربوط. أعد الاقتران."
                        403 -> "الصلاحية المطلوبة غير ممنوحة لهذا الجهاز."
                        429 -> "محاولات الاقتران كثيرة. انتظر قليلاً."
                        else -> "فشل الاتصال بخادم VEIO (HTTP " + status + ")."
                    }
                }
                throw VeioApiException(message, status)
            }
            return json
        } catch (error: VeioApiException) {
            throw error
        } catch (error: Exception) {
            throw VeioApiException(
                error.message?.take(180)?.ifBlank { null } ?: "تعذر الوصول إلى خادم VEIO. تحقق من الشبكة والشهادة."
            )
        } finally {
            connection.disconnect()
        }
    }
}
