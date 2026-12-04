package vn.nhom9.baotri.report

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import vn.nhom9.baotri.CaseFeatureActivity
import vn.nhom9.baotri.CaseFeatureData
import vn.nhom9.baotri.trace
import java.io.IOException

class ReportActivity : CaseFeatureActivity() {
    @Composable
    override fun CaseContent(data: CaseFeatureData) {
        var photo by rememberSaveable { mutableStateOf<String?>(null) }
        var saving by remember { mutableStateOf(false) }
        var message by rememberSaveable { mutableStateOf("") }
        var failed by rememberSaveable { mutableStateOf(false) }
        val scope = rememberCoroutineScope()
        val pickPhoto = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
            if (uri != null) {
                photo = uri.toString()
                message = ""
            }
        }
        val createPdf = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { destination ->
            if (destination != null && !saving) {
                val attachment = photo?.let(Uri::parse)
                saving = true
                message = ""
                failed = false
                scope.launch {
                    try {
                        withContext(Dispatchers.IO) {
                            ReportWriter.write(this@ReportActivity, data, attachment, destination)
                        }
                        message = "Đã lưu PDF"
                        trace("report_saved", data.device.id)
                    } catch (error: IOException) {
                        failed = true
                        message = "Không xuất được PDF. Hãy kiểm tra ảnh hoặc vị trí lưu."
                    } catch (error: SecurityException) {
                        failed = true
                        message = "Quyền truy cập đã hết. Hãy chọn lại ảnh hoặc vị trí lưu."
                    } finally {
                        saving = false
                    }
                }
            }
        }
        LaunchedEffect(data.record.id) {
            withFrameNanos { }
            trace("report_ready", data.device.id)
        }

        Text(data.device.id + " · " + data.device.name, color = MaterialTheme.colorScheme.primary)
        Spacer(Modifier.height(8.dp))
        Text("Biên bản bảo trì", style = MaterialTheme.typography.headlineMedium)
        Spacer(Modifier.height(16.dp))
        Surface(color = MaterialTheme.colorScheme.primaryContainer, modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp)) {
                Text("Ca ${data.record.id.take(8).uppercase()}", style = MaterialTheme.typography.labelMedium)
                Text("${data.record.checkedPointIds.size}/${data.device.points.size} mục kiểm tra")
                Text(data.diagnosis?.outcome?.takeIf(String::isNotEmpty) ?: "Chưa có kết quả chẩn đoán")
            }
        }
        Spacer(Modifier.height(15.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { pickPhoto.launch(arrayOf("image/*")) }, enabled = !saving) {
                Text(if (photo == null) "Chọn ảnh" else "Đổi ảnh")
            }
            if (photo != null) {
                TextButton(onClick = { photo = null }, enabled = !saving) { Text("Bỏ ảnh") }
            }
        }
        if (photo != null) Text("Đã chọn một ảnh đính kèm")
        Spacer(Modifier.height(9.dp))
        Button(
            onClick = { createPdf.launch("Bien-ban-${data.device.id}-${data.record.id.take(8)}.pdf") },
            enabled = !saving,
        ) { Text(if (saving) "Đang tạo PDF…" else "Lưu tệp PDF") }
        if (message.isNotEmpty()) {
            Text(message, color = if (failed) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary)
        }
    }
}
