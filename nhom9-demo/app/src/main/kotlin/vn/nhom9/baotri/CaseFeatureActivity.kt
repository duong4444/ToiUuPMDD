package vn.nhom9.baotri

import android.content.Context
import android.database.sqlite.SQLiteException
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.android.play.core.splitcompat.SplitCompat

data class CaseFeatureData(
    val device: MaintenanceDevice,
    val record: MaintenanceCase,
    val diagnosis: CaseDiagnosis?,
    val dao: MaintenanceCaseDao,
)

abstract class CaseFeatureActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: Context) {
        super.attachBaseContext(newBase)
        SplitCompat.installActivity(this)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val app = application as MaintenanceApplication
        val caseId = intent.getStringExtra(EXTRA_CASE_ID).orEmpty()
        val deviceId = intent.getStringExtra(EXTRA_DEVICE_ID).orEmpty()
        setContent {
            val load by produceState<CaseLoad>(CaseLoad.Loading, caseId, deviceId) {
                value = try {
                    val dao = app.database.maintenanceCases()
                    val record = dao.getCase(caseId)
                    val device = app.devices.firstOrNull { it.id == deviceId }
                    if (record != null && record.deviceId == deviceId && device != null) {
                        CaseLoad.Loaded(CaseFeatureData(device, record, dao.getDiagnosis(caseId), dao))
                    } else {
                        CaseLoad.Failed("Không tìm thấy ca bảo trì của thiết bị.")
                    }
                } catch (error: SQLiteException) {
                    CaseLoad.Failed("Không đọc được ca bảo trì.")
                }
            }
            MaintenanceTheme {
                Surface(color = MaterialTheme.colorScheme.background, modifier = Modifier.fillMaxSize()) {
                    Column(
                        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()
                            .verticalScroll(rememberScrollState()).padding(horizontal = 22.dp),
                    ) {
                        TextButton(onClick = ::finish, contentPadding = PaddingValues(0.dp)) {
                            Text("‹  Về checklist")
                        }
                        Spacer(Modifier.height(14.dp))
                        when (val current = load) {
                            CaseLoad.Loading -> LinearProgressIndicator(Modifier.fillMaxWidth())
                            is CaseLoad.Failed -> Text(current.message, color = MaterialTheme.colorScheme.error)
                            is CaseLoad.Loaded -> CaseContent(current.data)
                        }
                        Spacer(Modifier.height(28.dp))
                    }
                }
            }
        }
    }

    @Composable
    protected abstract fun CaseContent(data: CaseFeatureData)

    private sealed interface CaseLoad {
        data object Loading : CaseLoad
        data class Loaded(val data: CaseFeatureData) : CaseLoad
        data class Failed(val message: String) : CaseLoad
    }
}
