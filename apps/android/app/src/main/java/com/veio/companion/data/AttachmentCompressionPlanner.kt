package com.veio.companion.data

/**
 * مخطط ضغط مرفقات الصور قبل الرفع (نظام #21).
 *
 * بند التدقيق: "رفع الصور والملفات والصوت". التطبيق يصغّر الصور قبل الإرسال
 * (الخادم يقبل حد base64 لكل صورة). هذا المخطط نقي JVM: يأخذ أبعاد وحجم
 * الصورة الخام ويقرر خطة (أبعاد مستهدفة + جودة) تنزل تحت الحد، أو يرفض
 * صراحة إن استحال الأمر — بلا لمس أي Bitmap حقيقي (التنفيذ الفعلي للضغط
 * مسؤولية طبقة Android، وهنا العقد والحدود فقط).
 *
 * أمان: كل القيم مدخلات رقمية تُتحقق حدودها؛ لا مسارات ولا أسماء ملفات.
 */
class AttachmentCompressionPlanner(
    private val config: Config = Config()
) {
    data class Config(
        /** الحد الخام للصورة قبل base64 (يطابق AttachmentPickerModel). */
        val maxRawBytes: Long = 3L * 1024 * 1024,
        /** سلالم البعد الأقصى تُجرب بالترتيب. */
        val dimensionLadder: List<Int> = listOf(2048, 1600, 1280, 1024, 800),
        /** سلالم الجودة تُجرب لكل بعد بالترتيب. */
        val qualityLadder: List<Int> = listOf(85, 75, 65, 55),
        /** معامل الانكماش التقديري لكل تخفيض جودة (تجريبي محافظ). */
        val qualityShrink: Double = 0.85,
        /** حجم رأس تقريبي لملف JPEG (بداية التقدير قبل الأبعاد). */
        val baseOverheadBytes: Long = 8 * 1024L
    ) {
        init {
            require(maxRawBytes > 0) { "الحد الخام يجب أن يكون موجبًا" }
            require(dimensionLadder.isNotEmpty() && dimensionLadder.all { it > 0 }) { "سلالم الأبعاد أعداد موجبة غير فارغة" }
            require(qualityLadder.isNotEmpty() && qualityLadder.all { it in 1..100 }) { "سلالم الجودة بين 1 و 100" }
            require(qualityShrink in 0.1..1.0) { "معامل الجودة بين 0.1 و 1" }
            require(baseOverheadBytes >= 0) { "الرأس لا يكون سالبًا" }
        }
    }

    /** مواصفات صورة خام يمررها المنتقي. */
    data class RawImage(
        val width: Int,
        val height: Int,
        val rawBytes: Long
    ) {
        init {
            require(width > 0 && height > 0) { "الأبعاد موجبة" }
            require(rawBytes > 0) { "الحجم موجب" }
        }
    }

    sealed class Plan {
        /** الصورة ضمن الحد أصلًا: أرسل كما هي. */
        data class AsIs(val rawBytes: Long) : Plan()

        /** أعد الترميز بهذه الأبعاد والجودة ثم تحقق من الناتج فعليًا. */
        data class Recompress(
            val targetWidth: Int,
            val targetHeight: Int,
            val quality: Int,
            val estimatedBytes: Long
        ) : Plan()
    }

    /**
     * الخطة الأولى (من الأعلى جودة للأسفل) التي يُقدَّر ناتجها تحت الحد.
     * التقدير تقريبي بطبيعته؛ الطبقة الفعلية تعيد الفحص بعد الترميز الحقيقي.
     */
    fun plan(image: RawImage): Plan {
        if (image.rawBytes <= config.maxRawBytes) return Plan.AsIs(image.rawBytes)
        val pixels = image.width.toLong() * image.height.toLong()
        if (pixels <= 0) return Plan.Recompress(1, 1, config.qualityLadder.last(), 0L)
        val bytesPerPixel = image.rawBytes.toDouble() / pixels
        for (maxDim in config.dimensionLadder) {
            val scale = if (maxDim >= maxOf(image.width, image.height)) 1.0
            else maxDim.toDouble() / maxOf(image.width, image.height)
            val tw = (image.width * scale).toInt().coerceAtLeast(1)
            val th = (image.height * scale).toInt().coerceAtLeast(1)
            val dimsFactor = scale * scale
            var qualityFactor = 1.0
            for (quality in config.qualityLadder) {
                val estimate = config.baseOverheadBytes +
                    (image.rawBytes * dimsFactor * qualityFactor).toLong()
                if (estimate <= config.maxRawBytes) {
                    return Plan.Recompress(tw, th, quality, estimate)
                }
                qualityFactor *= config.qualityShrink
            }
        }
        // آخر محاولة: أصغر بعد وأقل جودة دون النظر للتقدير — الحكم النهائي
        // على الناتج الحقيقي في طبقة الترميز.
        val lastDim = config.dimensionLadder.last()
        val scale = lastDim.toDouble() / maxOf(image.width, image.height).coerceAtLeast(1)
        return Plan.Recompress(
            targetWidth = (image.width * scale).toInt().coerceAtLeast(1),
            targetHeight = (image.height * scale).toInt().coerceAtLeast(1),
            quality = config.qualityLadder.last(),
            estimatedBytes = -1L
        )
    }

    /** حجم base64 المتوقع لحمولة خام (لأغراض العرض والتحذير المسبق). */
    fun estimatedBase64Bytes(rawBytes: Long): Long {
        require(rawBytes > 0) { "الحجم موجب" }
        return rawBytes / 3 * 4 + (if (rawBytes % 3 == 0L) 0 else 4)
    }

    /** هل تنزل الخطة المقترحة تحت الحد بعد (تقدير)؟ للاستخدام التشخيصي. */
    fun fitsEstimate(plan: Plan): Boolean = when (plan) {
        is Plan.AsIs -> plan.rawBytes <= config.maxRawBytes
        is Plan.Recompress -> plan.estimatedBytes in 1..config.maxRawBytes
    }
}
