package vn.nhom9.baotri

import android.app.Activity
import android.content.Context
import android.os.SystemClock
import android.util.Log
import androidx.activity.result.ActivityResultLauncher
import androidx.activity.result.IntentSenderRequest
import com.google.android.play.core.splitinstall.SplitInstallException
import com.google.android.play.core.splitinstall.SplitInstallManagerFactory
import com.google.android.play.core.splitinstall.SplitInstallRequest
import com.google.android.play.core.splitinstall.SplitInstallSessionState
import com.google.android.play.core.splitinstall.SplitInstallStateUpdatedListener
import com.google.android.play.core.splitinstall.model.SplitInstallSessionStatus
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

const val EXTRA_DEVICE_ID = "vn.nhom9.baotri.DEVICE_ID"
const val EXTRA_CASE_ID = "vn.nhom9.baotri.CASE_ID"

enum class MaintenanceFeature(val module: String, val activityClass: String, val title: String, val action: String) {
    MANUAL("manual", "vn.nhom9.baotri.manual.ManualActivity", "Tài liệu kỹ thuật", "Mở tài liệu"),
    DIAGNOSIS("diagnosis", "vn.nhom9.baotri.diagnosis.DiagnosisActivity", "Chẩn đoán thiết bị", "Mở chẩn đoán"),
    REPORT("report", "vn.nhom9.baotri.report.ReportActivity", "Biên bản bảo trì", "Xuất PDF"),
}

data class FeatureRequest(val feature: MaintenanceFeature, val deviceId: String, val caseId: String)

sealed interface DeliveryState {
    data object Idle : DeliveryState
    data class Installing(val request: FeatureRequest, val downloadedBytes: Long = 0, val totalBytes: Long = 0) : DeliveryState
    data class Confirmation(val request: FeatureRequest, val session: SplitInstallSessionState) : DeliveryState
    data class Ready(val request: FeatureRequest) : DeliveryState
    data class Failed(val request: FeatureRequest, val message: String) : DeliveryState
}

class FeatureDelivery(context: Context) : AutoCloseable {
    private val manager = SplitInstallManagerFactory.create(context.applicationContext)
    private val mutableState = MutableStateFlow<DeliveryState>(DeliveryState.Idle)
    val state = mutableState.asStateFlow()
    private var pending: FeatureRequest? = null
    private var sessionId: Int? = null
    private val listener = SplitInstallStateUpdatedListener(::onUpdate)

    init {
        manager.registerListener(listener)
    }

    fun open(request: FeatureRequest) {
        if (pending != null || mutableState.value is DeliveryState.Ready) return
        event(request, "tap")
        if (request.feature.module in manager.installedModules) {
            event(request, "already_installed")
            mutableState.value = DeliveryState.Ready(request)
            return
        }

        pending = request
        mutableState.value = DeliveryState.Installing(request)
        manager.sessionStates.addOnSuccessListener { sessions ->
            if (pending !== request || sessionId != null) return@addOnSuccessListener
            val existing = sessions.lastOrNull {
                request.feature.module in it.moduleNames() && it.status() in activeStatuses
            }
            if (existing == null) install(request) else onUpdate(existing)
        }.addOnFailureListener {
            if (pending === request && sessionId == null) install(request)
        }
    }

    private fun install(request: FeatureRequest) {
        event(request, "request")
        val install = SplitInstallRequest.newBuilder().addModule(request.feature.module).build()
        manager.startInstall(install).addOnSuccessListener { id ->
            if (pending !== request) return@addOnSuccessListener
            if (id == 0 || request.feature.module in manager.installedModules) complete(request)
            else if (sessionId == null) sessionId = id
        }.addOnFailureListener { error ->
            if (pending !== request) return@addOnFailureListener
            val code = (error as? SplitInstallException)?.errorCode
            fail(request, if (code == null) "Yêu cầu cài đặt thất bại." else "Cài đặt thất bại (mã $code).")
        }
    }

    private fun onUpdate(update: SplitInstallSessionState) {
        val request = pending ?: return
        if (request.feature.module !in update.moduleNames()) return
        if (sessionId != null && sessionId != update.sessionId()) return
        sessionId = update.sessionId()
        when (update.status()) {
            SplitInstallSessionStatus.INSTALLED -> complete(request)
            SplitInstallSessionStatus.FAILED -> fail(request, "Cài đặt thất bại (mã ${update.errorCode()}).")
            SplitInstallSessionStatus.CANCELED -> fail(request, "Yêu cầu cài đặt đã bị hủy.")
            SplitInstallSessionStatus.REQUIRES_USER_CONFIRMATION -> mutableState.value =
                DeliveryState.Confirmation(request, update)
            else -> mutableState.value = DeliveryState.Installing(
                request, update.bytesDownloaded(), update.totalBytesToDownload(),
            )
        }
    }

    fun confirm(launcher: ActivityResultLauncher<IntentSenderRequest>) {
        val state = mutableState.value as? DeliveryState.Confirmation ?: return
        if (manager.startConfirmationDialogForResult(state.session, launcher)) {
            mutableState.value = DeliveryState.Installing(state.request)
        } else {
            fail(state.request, "Không mở được xác nhận cài đặt.")
        }
    }

    fun confirmationResult(resultCode: Int) {
        if (resultCode == Activity.RESULT_OK) return
        val request = pending ?: return
        sessionId?.let { manager.cancelInstall(it) }
        fail(request, "Bạn đã hủy xác nhận cài mô-đun.")
    }

    private fun complete(request: FeatureRequest) {
        pending = null
        sessionId = null
        event(request, "installed")
        mutableState.value = DeliveryState.Ready(request)
    }

    private fun fail(request: FeatureRequest, message: String) {
        pending = null
        sessionId = null
        event(request, "failed")
        mutableState.value = DeliveryState.Failed(request, message)
    }

    fun consumeReady() {
        if (mutableState.value is DeliveryState.Ready) mutableState.value = DeliveryState.Idle
    }

    override fun close() {
        pending = null
        manager.unregisterListener(listener)
    }

    private fun event(request: FeatureRequest, status: String) =
        trace("${request.feature.module}_$status", request.deviceId)

    private companion object {
        val activeStatuses = setOf(
            SplitInstallSessionStatus.PENDING,
            SplitInstallSessionStatus.REQUIRES_USER_CONFIRMATION,
            SplitInstallSessionStatus.DOWNLOADING,
            SplitInstallSessionStatus.DOWNLOADED,
            SplitInstallSessionStatus.INSTALLING,
            SplitInstallSessionStatus.CANCELING,
        )
    }
}

fun trace(event: String, deviceId: String) {
    Log.i("Nhom9Delivery", "event=$event device=$deviceId time_ms=${SystemClock.elapsedRealtime()}")
}
