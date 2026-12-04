package vn.nhom9.baotri.manual

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.android.play.core.splitcompat.SplitCompat
import org.json.JSONObject
import vn.nhom9.baotri.EXTRA_DEVICE_ID
import vn.nhom9.baotri.MaintenanceTheme
import vn.nhom9.baotri.trace

class ManualActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: Context) {
        super.attachBaseContext(newBase)
        SplitCompat.installActivity(this)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val deviceId = intent.getStringExtra(EXTRA_DEVICE_ID).orEmpty()
        val content = assets.open("manuals.json").bufferedReader().use { it.readText() }
        val manual = JSONObject(content).optJSONObject(deviceId)

        setContent {
            MaintenanceTheme {
                Surface(color = MaterialTheme.colorScheme.background, modifier = Modifier.fillMaxSize()) {
                    Column(
                        Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()
                            .verticalScroll(rememberScrollState()).padding(horizontal = 22.dp),
                    ) {
                        TextButton(onClick = ::finish, contentPadding = PaddingValues(0.dp)) {
                            Text("‹  Về checklist")
                        }
                        Spacer(Modifier.height(18.dp))
                        if (manual == null) {
                            Text("Chưa có tài liệu cho thiết bị này.", style = MaterialTheme.typography.headlineMedium)
                        } else {
                            Text(
                                manual.getString("reference"),
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.primary,
                            )
                            Spacer(Modifier.height(8.dp))
                            Text(manual.getString("title"), style = MaterialTheme.typography.headlineMedium)
                            Spacer(Modifier.height(23.dp))
                            Text("Điểm quan sát", style = MaterialTheme.typography.titleMedium)
                            val steps = manual.getJSONArray("steps")
                            repeat(steps.length()) { index ->
                                HorizontalDivider(Modifier.padding(top = 12.dp, bottom = 10.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
                                    Text(
                                        (index + 1).toString().padStart(2, '0'),
                                        color = MaterialTheme.colorScheme.primary,
                                        style = MaterialTheme.typography.labelMedium,
                                    )
                                    Text(steps.getString(index), style = MaterialTheme.typography.bodyLarge)
                                }
                            }
                            Spacer(Modifier.height(24.dp))
                            Surface(color = MaterialTheme.colorScheme.primaryContainer) {
                                Text(manual.getString("handoff"), modifier = Modifier.padding(14.dp))
                            }
                            Spacer(Modifier.height(24.dp))
                            LaunchedEffect(deviceId) {
                                withFrameNanos { }
                                trace("manual_ready", deviceId)
                            }
                        }
                    }
                }
            }
        }
    }
}
