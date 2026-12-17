package com.veio.companion.data

/**
 * نموذج الإعداد الأول (onboarding): سير خطوات مغلق — إذن الإشعارات،
 * زوجة الخادم، منح النطاقات غير الافتراضية، اختبار الاتصال.
 * كل خطوة لها شرط اكتمال وأسباب تعطل عربية.
 */
class CompanionOnboardingModel {

    enum class Step(val id: String, val title: String) {
        PERMISSIONS("permissions", "الأذونات"),
        PAIRING("pairing", "إقران الخادم"),
        SCOPES("scopes", "النطاقات"),
        VERIFY("verify", "اختبار الاتصال"),
        DONE("done", "جاهز")
    }

    data class StepState(
        val step: Step,
        val completed: Boolean,
        val blockedReason: String?
    )

    /** مدخلات الحالة الحالية كما يعرفها الرفيق. */
    data class Inputs(
        val notificationPermissionGranted: Boolean,
        val pairingCodeValid: Boolean,
        val serverReachable: Boolean,
        val attachmentsScopeGranted: Boolean,
        val notificationsScopeGranted: Boolean,
        val wantsAttachments: Boolean,
        val wantsNotifications: Boolean
    )

    fun steps(i: Inputs): List<StepState> {
        val out = mutableListOf<StepState>()

        val permsDone = i.notificationPermissionGranted
        out += StepState(
            Step.PERMISSIONS, permsDone,
            if (permsDone) null else "امنح إذن الإشعارات لإكمال الخطوة"
        )

        val pairDone = permsDone && i.pairingCodeValid && i.serverReachable
        out += StepState(
            Step.PAIRING, pairDone,
            when {
                !permsDone -> "أكمل الأذونات أولًا"
                !i.pairingCodeValid -> "أدخل كود الإقران من شاشة الخادم (6 خانات)"
                !i.serverReachable -> "الخادم غير مفتوح أو غير متاح على العنوان المحدد"
                else -> null
            }
        )

        val scopesNeeded = i.wantsAttachments || i.wantsNotifications
        val scopesDone = !scopesNeeded ||
            (i.wantsAttachments == i.attachmentsScopeGranted) &&
            (i.wantsNotifications == i.notificationsScopeGranted)
        out += StepState(
            Step.SCOPES, scopesDone,
            when {
                !pairDone -> "أكمل الإقران أولًا"
                i.wantsAttachments && !i.attachmentsScopeGranted ->
                    "نطاق إرسال المرفقات يحتاج موافقة المالك على شاشة الخادم"
                i.wantsNotifications && !i.notificationsScopeGranted ->
                    "نطاق قراءة الإشعارات يحتاج موافقة المالك على شاشة الخادم"
                else -> null
            }
        )

        val verifyDone = scopesDone && pairDone && i.serverReachable
        out += StepState(
            Step.VERIFY, verifyDone,
            if (verifyDone) null else "شغّل اختبار الاتصال بعد إكمال الخطوات السابقة"
        )

        out += StepState(Step.DONE, verifyDone, null)
        return out
    }

    /** الخطوة الحالية المطلوبة — أول غير مكتملة. */
    fun currentStep(i: Inputs): Step =
        steps(i).firstOrNull { !it.completed }?.step ?: Step.DONE

    /** هل يمكن تخطي النطاقات؟ (لا طلب مرفقات ولا إشعارات) */
    fun canSkipScopes(i: Inputs): Boolean = !i.wantsAttachments && !i.wantsNotifications

    /** ملخص نصي عربي للحالة — بلا حقن نص خام. */
    fun summary(i: Inputs): String {
        val s = steps(i)
        val done = s.count { it.completed }
        return "خطوات الإعداد: " + done + "/" + s.size +
            " — الخطوة الحالية: " + currentStep(i).title
    }
}
