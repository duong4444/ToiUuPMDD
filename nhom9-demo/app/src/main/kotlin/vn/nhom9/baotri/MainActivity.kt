package vn.nhom9.baotri

import android.app.Application
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import java.text.DateFormat
import java.util.Date
import java.util.UUID
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    private val deliveryModel by viewModels<FeatureDeliveryModel>()
    private val confirmation = registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) {
        deliveryModel.delivery.confirmationResult(it.resultCode)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val maintenance = application as MaintenanceApplication
        setContent {
            val state by deliveryModel.delivery.state.collectAsStateWithLifecycle()
            LaunchedEffect(state) {
                val request = (state as? DeliveryState.Ready)?.request ?: return@LaunchedEffect
                val intent = Intent().setClassName(packageName, request.feature.activityClass)
                    .putExtra(EXTRA_DEVICE_ID, request.deviceId)
                    .putExtra(EXTRA_CASE_ID, request.caseId)
                deliveryModel.delivery.consumeReady()
                startActivity(intent)
            }
            MaintenanceTheme {
                MaintenanceApp(
                    devices = maintenance.devices,
                    dao = maintenance.database.maintenanceCases(),
                    deliveryState = state,
                    openFeature = deliveryModel.delivery::open,
                    confirmDelivery = { deliveryModel.delivery.confirm(confirmation) },
                )
            }
        }
    }
}

class FeatureDeliveryModel(application: Application) : AndroidViewModel(application) {
    val delivery = FeatureDelivery(application)

    override fun onCleared() {
        delivery.close()
        super.onCleared()
    }
}

@Composable
private fun MaintenanceApp(
    devices: List<MaintenanceDevice>,
    dao: MaintenanceCaseDao,
    deliveryState: DeliveryState,
    openFeature: (FeatureRequest) -> Unit,
    confirmDelivery: () -> Unit,
) {
    val cases by remember(dao) { dao.observeCases() }.collectAsStateWithLifecycle(initialValue = emptyList())
    var history by rememberSaveable { mutableStateOf(false) }
    var deviceId by rememberSaveable { mutableStateOf<String?>(null) }
    var caseId by rememberSaveable { mutableStateOf<String?>(null) }
    val device = devices.firstOrNull { it.id == deviceId }
    val activeCaseId = caseId

    fun openCase(selectedDevice: String, selectedCase: String) {
        deviceId = selectedDevice
        caseId = selectedCase
    }

    BackHandler(enabled = activeCaseId != null || history) {
        if (activeCaseId != null) {
            deviceId = null
            caseId = null
        } else {
            history = false
        }
    }

    Surface(color = MaterialTheme.colorScheme.background, modifier = Modifier.fillMaxSize()) {
        Column(
            Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()
                .imePadding().verticalScroll(rememberScrollState()).padding(horizontal = 22.dp),
        ) {
            if (device != null && activeCaseId != null) {
                val matchingCase = cases.firstOrNull { it.id == activeCaseId }
                key(activeCaseId) {
                    InspectionScreen(
                        device = device,
                        caseId = activeCaseId,
                        saved = matchingCase,
                        dao = dao,
                        deliveryState = deliveryState,
                        openFeature = openFeature,
                        confirmDelivery = confirmDelivery,
                        goBack = {
                            deviceId = null
                            caseId = null
                        },
                    )
                }
            } else {
                SectionLabel("NHÓM 9 · BẢO TRÌ THIẾT BỊ")
                Text("Sổ bảo trì", style = MaterialTheme.typography.headlineLarge)
                Spacer(Modifier.height(17.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(!history, { history = false }, { Text("Thiết bị") })
                    FilterChip(history, { history = true }, { Text("Lịch sử ca") })
                }
                Spacer(Modifier.height(18.dp))
                if (history) {
                    Text("Lịch sử ca", style = MaterialTheme.typography.headlineMedium)
                    if (cases.isEmpty()) {
                        Text("Các ca đã lưu sẽ xuất hiện ở đây.", modifier = Modifier.padding(top = 10.dp))
                    }
                    cases.forEach { record ->
                        val recordedDevice = devices.firstOrNull { it.id == record.deviceId }
                        WorkRow(
                            title = recordedDevice?.name ?: record.deviceId,
                            detail = DateFormat.getDateTimeInstance(DateFormat.SHORT, DateFormat.SHORT)
                                .format(Date(record.updatedAtMillis)),
                            trailing = if (record.completed) "Hoàn tất" else "Bản nháp",
                            onClick = { openCase(record.deviceId, record.id) },
                        )
                    }
                } else {
                    Text("Chọn thiết bị", style = MaterialTheme.typography.headlineMedium)
                    devices.forEach { entry ->
                        WorkRow(entry.name, entry.location, entry.id) {
                            val draft = cases.firstOrNull { it.deviceId == entry.id && !it.completed }
                            openCase(entry.id, draft?.id ?: UUID.randomUUID().toString())
                        }
                    }
                }
            }
            Spacer(Modifier.height(28.dp))
        }
    }
}

@Composable
private fun InspectionScreen(
    device: MaintenanceDevice,
    caseId: String,
    saved: MaintenanceCase?,
    dao: MaintenanceCaseDao,
    deliveryState: DeliveryState,
    openFeature: (FeatureRequest) -> Unit,
    confirmDelivery: () -> Unit,
    goBack: () -> Unit,
) {
    var checked by rememberSaveable { mutableStateOf(ArrayList(saved?.checkedPointIds.orEmpty())) }
    var notes by rememberSaveable { mutableStateOf(saved?.notes.orEmpty()) }
    var edited by rememberSaveable { mutableStateOf(false) }
    var completed by rememberSaveable { mutableStateOf(saved?.completed ?: false) }
    var saving by remember { mutableStateOf(false) }
    var status by rememberSaveable { mutableStateOf("") }
    val scope = rememberCoroutineScope()

    LaunchedEffect(saved) {
        if (!edited && saved != null) {
            checked = ArrayList(saved.checkedPointIds)
            notes = saved.notes
            completed = saved.completed
        }
    }

    fun save(finish: Boolean, afterSave: (() -> Unit)? = null) {
        if (saving) return
        saving = true
        scope.launch {
            try {
                dao.save(MaintenanceCase(
                    id = caseId,
                    deviceId = device.id,
                    checkedPoints = checked.joinToString(","),
                    notes = notes,
                    completed = finish,
                    updatedAtMillis = System.currentTimeMillis(),
                ))
                completed = finish
                edited = false
                status = if (finish) "Đã hoàn tất ca" else "Đã lưu bản nháp"
                afterSave?.invoke()
            } catch (error: android.database.sqlite.SQLiteException) {
                status = "Không lưu được ca. Hãy thử lại."
            } finally {
                saving = false
            }
        }
    }

    TextButton(onClick = goBack, contentPadding = PaddingValues(horizontal = 0.dp)) {
        Text("‹  Quay lại")
    }
    SectionLabel(device.id)
    Text(device.name, style = MaterialTheme.typography.headlineMedium)
    Text(device.location, color = MaterialTheme.colorScheme.onSurfaceVariant)
    Spacer(Modifier.height(18.dp))
    Surface(color = MaterialTheme.colorScheme.primaryContainer, modifier = Modifier.fillMaxWidth()) {
        Row(
            Modifier.padding(horizontal = 16.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Text("Checklist kiểm tra", fontWeight = FontWeight.SemiBold)
            Text("${checked.size}/${device.points.size} mục")
        }
    }

    device.points.forEach { point ->
        val selected = point.id in checked
        Row(
            modifier = Modifier.fillMaxWidth()
                .toggleable(
                    value = selected,
                    enabled = !completed && !saving,
                    role = Role.Checkbox,
                    onValueChange = { on ->
                        checked = ArrayList(if (on) checked + point.id else checked - point.id)
                        edited = true
                        status = ""
                    },
                ).heightIn(min = 51.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(11.dp),
        ) {
            Checkbox(checked = selected, onCheckedChange = null, enabled = !completed && !saving)
            Text(point.label, style = MaterialTheme.typography.bodyLarge)
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }

    OutlinedTextField(
        value = notes,
        onValueChange = {
            notes = it
            edited = true
            status = ""
        },
        label = { Text("Ghi chú") },
        enabled = !completed && !saving,
        modifier = Modifier.fillMaxWidth().padding(top = 16.dp),
    )
    Spacer(Modifier.height(13.dp))
    if (!completed) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { save(false) }, enabled = !saving) { Text("Lưu bản nháp") }
            Button(
                onClick = { save(true) },
                enabled = !saving && checked.size == device.points.size,
            ) { Text("Hoàn tất ca") }
        }
    }
    if (status.isNotEmpty() || completed) {
        Text(
            status.ifEmpty { "Đã hoàn tất ca" },
            color = MaterialTheme.colorScheme.primary,
            modifier = Modifier.padding(top = 6.dp),
        )
    }

    Spacer(Modifier.height(18.dp))
    MaintenanceFeature.entries.forEach { feature ->
        val request = FeatureRequest(feature, device.id, caseId)
        val failed = (deliveryState as? DeliveryState.Failed)?.takeIf { it.request == request }
        val installing = (deliveryState as? DeliveryState.Installing)?.takeIf { it.request == request }
        val confirmation = (deliveryState as? DeliveryState.Confirmation)?.takeIf { it.request == request }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
        Row(
            Modifier.fillMaxWidth().heightIn(min = 54.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Text(feature.title, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))
            if (confirmation != null) {
                TextButton(onClick = confirmDelivery) { Text("Xác nhận cài đặt") }
            } else {
                TextButton(
                    enabled = !saving && deliveryState !is DeliveryState.Installing &&
                        deliveryState !is DeliveryState.Confirmation && deliveryState !is DeliveryState.Ready,
                    onClick = {
                        if (feature != MaintenanceFeature.MANUAL && (saved == null || edited)) {
                            save(completed) { openFeature(request) }
                        } else {
                            openFeature(request)
                        }
                    },
                ) { Text(if (failed != null) "Thử lại" else feature.action) }
            }
        }
        if (installing != null) {
            if (installing.totalBytes > 0) {
                LinearProgressIndicator(
                    progress = { (installing.downloadedBytes.toDouble() / installing.totalBytes).toFloat().coerceIn(0f, 1f) },
                    modifier = Modifier.fillMaxWidth(),
                )
            } else {
                LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
            }
            Text("Đang cài mô-đun…", modifier = Modifier.padding(vertical = 7.dp))
        } else if (failed != null) {
            Text(failed.message, color = MaterialTheme.colorScheme.error)
        }
    }
}

@Composable
private fun SectionLabel(label: String) {
    Text(
        label,
        style = MaterialTheme.typography.labelMedium,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(top = 16.dp, bottom = 8.dp),
    )
}

@Composable
private fun WorkRow(title: String, detail: String, trailing: String, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(role = Role.Button, onClick = onClick)
            .padding(vertical = 17.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Text(detail, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text(
            trailing,
            color = MaterialTheme.colorScheme.onPrimaryContainer,
            style = MaterialTheme.typography.labelMedium,
            modifier = Modifier.background(MaterialTheme.colorScheme.primaryContainer)
                .padding(horizontal = 9.dp, vertical = 7.dp),
        )
        Text("›", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.titleMedium)
    }
    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
}
