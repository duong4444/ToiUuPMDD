package vn.nhom9.baotri

import androidx.room.Room
import com.google.android.play.core.splitcompat.SplitCompatApplication
import vn.nhom9.baotri.catalog.CatalogReader

class MaintenanceApplication : SplitCompatApplication() {
    val database by lazy {
        Room.databaseBuilder(this, MaintenanceDatabase::class.java, "maintenance.db")
            .addMigrations(MIGRATION_1_2)
            .build()
    }

    val devices by lazy {
        CatalogReader.read(assets.open("devices.json").bufferedReader().use { it.readText() })
    }
}

data class MaintenanceDevice(
    val id: String,
    val name: String,
    val location: String,
    val points: List<InspectionPoint>,
)

data class InspectionPoint(val id: String, val label: String)
