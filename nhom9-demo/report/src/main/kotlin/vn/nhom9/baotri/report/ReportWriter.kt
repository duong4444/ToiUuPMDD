package vn.nhom9.baotri.report

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.pdf.PdfDocument
import android.net.Uri
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import vn.nhom9.baotri.CaseFeatureData
import java.io.IOException
import java.text.DateFormat
import java.util.Date
import java.util.Locale

internal object ReportWriter {
    fun write(context: Context, data: CaseFeatureData, photo: Uri?, destination: Uri) {
        val bitmap = photo?.let { loadPhoto(context, it) }
        val document = PdfDocument()
        try {
            run {
                val report = ReportPages(document)
                try {
                    report.title("Biên bản bảo trì")
                    report.text("Mã ca: ${data.record.id}")
                    report.text("${data.device.id} · ${data.device.name} · ${data.device.location}")
                    report.text(
                        "Cập nhật: " + DateFormat.getDateTimeInstance(
                            DateFormat.MEDIUM, DateFormat.SHORT, Locale.forLanguageTag("vi-VN"),
                        ).format(Date(data.record.updatedAtMillis)),
                    )
                    report.text(if (data.record.completed) "Trạng thái: Hoàn tất" else "Trạng thái: Bản nháp")

                    report.heading("Checklist kiểm tra")
                    val checked = data.record.checkedPointIds
                    data.device.points.forEach { point ->
                        report.text((if (point.id in checked) "Đã kiểm tra: " else "Chưa kiểm tra: ") + point.label)
                    }
                    report.heading("Chẩn đoán")
                    report.text(data.diagnosis?.outcome?.takeIf(String::isNotEmpty) ?: "Chưa có kết quả chẩn đoán.")
                    report.heading("Ghi chú")
                    report.text(data.record.notes.ifBlank { "Chưa ghi chú." })
                    if (bitmap != null) report.photo(bitmap)
                } finally {
                    report.finish()
                }
                val resolver = context.contentResolver
                val output = resolver.openOutputStream(destination, "wt") ?: throw IOException("Cannot open PDF output")
                output.use(document::writeTo)
            }
        } finally {
            document.close()
            bitmap?.recycle()
        }
    }

    private fun loadPhoto(context: Context, photo: Uri): Bitmap {
        val resolver = context.contentResolver
        val dimensions = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        resolver.openInputStream(photo)?.use { BitmapFactory.decodeStream(it, null, dimensions) }
        if (dimensions.outWidth <= 0 || dimensions.outHeight <= 0) throw IOException("Unsupported image")
        val longestEdge = maxOf(dimensions.outWidth, dimensions.outHeight)
        var sample = 1
        while (longestEdge / sample > 1400) sample *= 2
        val options = BitmapFactory.Options().apply { inSampleSize = sample }
        return resolver.openInputStream(photo)?.use { BitmapFactory.decodeStream(it, null, options) }
            ?: throw IOException("Cannot decode image")
    }
}

private class ReportPages(private val document: PdfDocument) {
    private val green = Color.rgb(35, 91, 72)
    private val body = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
        textSize = 12f
        typeface = Typeface.create("sans-serif", Typeface.NORMAL)
        color = Color.rgb(32, 45, 37)
    }
    private val section = TextPaint(body).apply {
        textSize = 15f
        typeface = Typeface.create("sans-serif", Typeface.BOLD)
        color = green
    }
    private val title = TextPaint(section).apply { textSize = 26f }
    private var pageNumber = 0
    private var page: PdfDocument.Page? = null
    private var top = 0f

    fun title(value: String) = paragraph(value, title, 12f)
    fun text(value: String) = paragraph(value, body, 5f)

    fun heading(value: String) {
        if (page != null && BOTTOM - top < 42) finish()
        top += 11f
        paragraph(value, section, 7f)
    }

    fun photo(bitmap: Bitmap) {
        val scale = minOf(CONTENT_WIDTH.toFloat() / bitmap.width, 245f / bitmap.height)
        val height = bitmap.height * scale
        if (page != null && top + height + 57 > BOTTOM) finish()
        heading("Ảnh đính kèm")
        val current = currentPage()
        current.canvas.drawBitmap(
            bitmap, null, RectF(MARGIN, top, MARGIN + bitmap.width * scale, top + height),
            Paint(Paint.FILTER_BITMAP_FLAG),
        )
        top += height
    }

    private fun paragraph(value: String, paint: TextPaint, spacing: Float) {
        val layout = StaticLayout.Builder.obtain(value, 0, value.length, paint, CONTENT_WIDTH)
            .setAlignment(Layout.Alignment.ALIGN_NORMAL)
            .setLineSpacing(2f, 1f)
            .build()
        var first = 0
        while (first < layout.lineCount) {
            val current = currentPage()
            val lineTop = layout.getLineTop(first)
            var end = first
            while (end < layout.lineCount && top + layout.getLineTop(end + 1) - lineTop <= BOTTOM) end++
            if (end == first) {
                finish()
                continue
            }
            val height = layout.getLineTop(end) - lineTop
            current.canvas.apply {
                save()
                clipRect(MARGIN, top, MARGIN + CONTENT_WIDTH, top + height)
                translate(MARGIN, top - lineTop)
                layout.draw(this)
                restore()
            }
            top += height
            first = end
        }
        top += spacing
    }

    private fun currentPage(): PdfDocument.Page {
        page?.let { return it }
        val next = document.startPage(PdfDocument.PageInfo.Builder(595, 842, ++pageNumber).create())
        next.canvas.drawRect(MARGIN, 35f, MARGIN + CONTENT_WIDTH, 38f, Paint().apply { color = green })
        page = next
        top = 56f
        return next
    }

    fun finish() {
        val current = page ?: return
        current.canvas.drawText("Sổ bảo trì  /  Trang $pageNumber", MARGIN, 809f, body)
        document.finishPage(current)
        page = null
    }

    private companion object {
        const val MARGIN = 46f
        const val CONTENT_WIDTH = 503
        const val BOTTOM = 779f
    }
}
