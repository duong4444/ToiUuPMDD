package vn.nhom9.baotri.diagnosis

import android.database.sqlite.SQLiteException
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import org.json.JSONObject
import vn.nhom9.baotri.CaseDiagnosis
import vn.nhom9.baotri.CaseFeatureActivity
import vn.nhom9.baotri.CaseFeatureData
import vn.nhom9.baotri.trace

class DiagnosisActivity : CaseFeatureActivity() {
    private val tree by lazy {
        DecisionTree(JSONObject(assets.open("decision_tree.json").bufferedReader().use { it.readText() }))
    }

    @Composable
    override fun CaseContent(data: CaseFeatureData) {
        var answers by remember(data.record.id) {
            mutableStateOf(data.diagnosis?.answers.orEmpty().split(',').filter(String::isNotEmpty))
        }
        var saving by remember { mutableStateOf(false) }
        var error by remember { mutableStateOf(false) }
        val scope = rememberCoroutineScope()
        val node = tree.at(answers)
        LaunchedEffect(data.record.id) {
            withFrameNanos { }
            trace("diagnosis_ready", data.device.id)
        }

        fun change(next: List<String>) {
            if (saving) return
            saving = true
            error = false
            scope.launch {
                try {
                    data.dao.saveDiagnosis(
                        CaseDiagnosis(data.record.id, next.joinToString(","), tree.at(next).optString("outcome")),
                    )
                    answers = next
                } catch (failure: SQLiteException) {
                    error = true
                } finally {
                    saving = false
                }
            }
        }

        Text(data.device.id + " · " + data.device.name, color = MaterialTheme.colorScheme.primary)
        Spacer(Modifier.height(8.dp))
        Text("Chẩn đoán thiết bị", style = MaterialTheme.typography.headlineMedium)
        Text("Kết quả được lưu cùng ca bảo trì.", style = MaterialTheme.typography.bodyMedium)
        Spacer(Modifier.height(22.dp))
        if (node.has("question")) {
            Text("Câu hỏi ${answers.size + 1}", style = MaterialTheme.typography.labelMedium)
            Spacer(Modifier.height(8.dp))
            Text(node.getString("question"), style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { change(answers + "yes") }, enabled = !saving) { Text("Có") }
                OutlinedButton(onClick = { change(answers + "no") }, enabled = !saving) { Text("Không") }
            }
        } else {
            Surface(color = MaterialTheme.colorScheme.primaryContainer, modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(16.dp)) {
                    Text("Kết quả chẩn đoán", style = MaterialTheme.typography.labelMedium)
                    Spacer(Modifier.height(6.dp))
                    Text(node.getString("outcome"), style = MaterialTheme.typography.titleMedium)
                    Text(node.getString("detail"))
                }
            }
        }
        if (answers.isNotEmpty()) {
            TextButton(onClick = { change(answers.dropLast(1)) }, enabled = !saving) {
                Text("Đổi câu trả lời trước")
            }
        }
        if (error) Text("Không lưu được câu trả lời. Hãy thử lại.", color = MaterialTheme.colorScheme.error)
    }
}

private class DecisionTree(data: JSONObject) {
    private val root = data.getString("root")
    private val nodes = data.getJSONObject("nodes")

    fun at(answers: List<String>): JSONObject {
        var node = nodes.getJSONObject(root)
        answers.forEach { answer ->
            val destination = node.optString(answer)
            if (destination.isEmpty()) return node
            node = nodes.getJSONObject(destination)
        }
        return node
    }
}
