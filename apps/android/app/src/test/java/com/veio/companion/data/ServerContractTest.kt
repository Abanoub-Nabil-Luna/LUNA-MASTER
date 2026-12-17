package com.veio.companion.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

/**
 * اختبار العقد المزدوج: يقارن كتالوج مسارات العميل ([LocalEndpointCatalog])
 * بقائمة المسارات المنسوخة حرفيًا من كود الخادم (modules/core/loky_link.py).
 *
 * هذه القائمة الثانية **مقصودة مكررة نصيًا**: إن غيّر الخادم مسارًا دون
 * تحديث هذا الملف، فشل الاختبار يشد الانتباه — وهذا هدف الاختبار لا عيبه.
 * الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
 */
class ServerContractTest {

    /** المسارات كما معرفة فعليًا في loky_link.py. */
    private val serverPaths: Map<String, Set<String>> = mapOf(
        "/v1/ping" to setOf("GET"),
        "/v1/companion/ping" to setOf("GET"),
        "/v1/messages" to setOf("GET", "POST"),
        "/v1/voice" to setOf("POST"),
        "/v1/attachments" to setOf("POST"),
        "/v1/notifications" to setOf("GET"),
        "/v1/history" to setOf("GET"),
        "/v1/events" to setOf("POST"),
        "/v1/companion/battery" to setOf("POST")
    )

    /** النطاقات الافتراضية في الخادم (DEFAULT_DEVICE_SCOPES). */
    private val defaultScopes = setOf(
        "messages:read", "messages:send", "voice:send", "events:send", "history:read"
    )

    /** النطاقات غير الافتراضية التي تتطلب موافقة المالك صراحة. */
    private val ownerGrantedScopes = setOf("attachments:send", "notifications:read")

    @Test
    fun catalogCoversEveryServerPath() {
        val catalogPaths = LocalEndpointCatalog.all().map { it.path }.toSet()
        val missing = serverPaths.keys - catalogPaths
        val extra = catalogPaths - serverPaths.keys
        assertTrue("مسارات في الخادم غائبة عن الكتالوج: " + missing, missing.isEmpty())
        assertTrue("مسارات في الكتالوج لا يعرفها الخادم: " + extra, extra.isEmpty())
    }

    @Test
    fun catalogMethodsMatchServerMethods() {
        for (endpoint in LocalEndpointCatalog.all()) {
            val serverMethods = serverPaths[endpoint.path]
                ?: fail("مسار غريب في الكتالوج: " + endpoint.path)
            assertEquals(
                "طرق مسار " + endpoint.path + " تخالف الخادم",
                serverMethods, endpoint.methods
            )
        }
    }

    @Test
    fun everyCatalogEndpointDeclaresAScope() {
        for (endpoint in LocalEndpointCatalog.all()) {
            assertTrue(
                "مسار بلا نطاق: " + endpoint.path,
                endpoint.requiredScope.isNotBlank()
            )
        }
    }

    @Test
    fun defaultScopesNeverOverlapOwnerGranted() {
        val overlap = defaultScopes intersect ownerGrantedScopes
        assertTrue(
            "نطاق لا يمكن أن يكون افتراضيًا وممنوحًا من المالك معًا: " + overlap,
            overlap.isEmpty()
        )
    }

    @Test
    fun catalogMarksOwnerGrantedScopesAsNonDefault() {
        for (endpoint in LocalEndpointCatalog.all()) {
            if (endpoint.requiredScope in ownerGrantedScopes) {
                assertTrue(
                    "مسار " + endpoint.path + " يجب أن يكون معلّمًا غير افتراضي",
                    !endpoint.isDefaultScope
                )
            }
        }
    }

    @Test
    fun scopeNamesUseColonConvention() {
        for (endpoint in LocalEndpointCatalog.all()) {
            val parts = endpoint.requiredScope.split(":")
            assertEquals(
                "نطاق بغير نمط area:action: " + endpoint.requiredScope,
                2, parts.size
            )
            assertTrue(parts[0].isNotBlank())
            assertTrue(parts[1].isNotBlank())
        }
    }

    @Test
    fun voiceContractMatchesServerLimits() {
        assertEquals(600_000L, VoiceRecorderStateMachine.MAX_DURATION_MS)
        assertEquals(4L * 1024 * 1024, VoiceDraftManager.MAX_VOICE_B64_BYTES)
    }

    @Test
    fun textContractMatchesServerLimit() {
        assertEquals(4000, ChatSessionStore.MAX_TEXT_CHARS)
    }

    @Test
    fun attachmentContractMatchesServerLimits() {
        assertEquals(4, UploadPayloadBuilder.Config().maxImages)
        assertEquals(4L * 1024 * 1024, UploadPayloadBuilder.Config().maxImageB64Bytes)
        assertEquals(20L * 1024 * 1024, AttachmentUploadPipeline.MAX_BATCH_BODY_BYTES)
    }

    @Test
    fun batteryThresholdsMatchServerClassification() {
        assertEquals(25, SyncScheduler.LOW_BATTERY_THRESHOLD)
        assertEquals(10, SyncScheduler.CRITICAL_BATTERY_THRESHOLD)
    }

    @Test
    fun pairingAlphabetMatchesServerExclusion() {
        val serverExcluded = setOf('I', '1', 'O', '0')
        assertTrue(
            "أبجدية العميل تحوي أحرفا مسببة للالتباس",
            PairingCodeEntry.ALPHABET.none { it in serverExcluded }
        )
        assertEquals(6, PairingCodeEntry.CODE_LENGTH)
    }

    @Test
    fun noEndpointUsesInsecureScheme() {
        for (endpoint in LocalEndpointCatalog.all()) {
            assertTrue(
                "مسار يسمح بنص مكشوف على مضيف غير محلي: " + endpoint.path,
                endpoint.isLoopbackOnly || !endpoint.allowsCleartext
            )
        }
    }

    @Test
    fun contractDocumentedListIsComplete() {
        for (endpoint in LocalEndpointCatalog.all()) {
            assertTrue(
                "مسار بلا وصف: " + endpoint.path,
                endpoint.description.isNotBlank()
            )
        }
    }
}
