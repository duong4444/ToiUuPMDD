package vn.nhom9.baotri

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import androidx.room.Upsert
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "maintenance_cases")
data class MaintenanceCase(
    @PrimaryKey val id: String,
    val deviceId: String,
    val checkedPoints: String,
    val notes: String,
    val completed: Boolean,
    val updatedAtMillis: Long,
) {
    val checkedPointIds: Set<String>
        get() = checkedPoints.split(',').filter(String::isNotEmpty).toSet()
}

@Entity(
    tableName = "case_diagnoses",
    foreignKeys = [ForeignKey(
        entity = MaintenanceCase::class,
        parentColumns = ["id"],
        childColumns = ["caseId"],
        onDelete = ForeignKey.CASCADE,
    )],
)
data class CaseDiagnosis(
    @PrimaryKey val caseId: String,
    val answers: String,
    val outcome: String,
)

@Dao
interface MaintenanceCaseDao {
    @Query("SELECT * FROM maintenance_cases ORDER BY updatedAtMillis DESC")
    fun observeCases(): Flow<List<MaintenanceCase>>

    @Query("SELECT * FROM maintenance_cases WHERE id = :caseId")
    suspend fun getCase(caseId: String): MaintenanceCase?

    @Upsert
    suspend fun save(maintenanceCase: MaintenanceCase)

    @Query("SELECT * FROM case_diagnoses WHERE caseId = :caseId")
    suspend fun getDiagnosis(caseId: String): CaseDiagnosis?

    @Upsert
    suspend fun saveDiagnosis(diagnosis: CaseDiagnosis)
}

@Database(entities = [MaintenanceCase::class, CaseDiagnosis::class], version = 2)
abstract class MaintenanceDatabase : RoomDatabase() {
    abstract fun maintenanceCases(): MaintenanceCaseDao
}

val MIGRATION_1_2 = object : Migration(1, 2) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS case_diagnoses (
                caseId TEXT NOT NULL PRIMARY KEY,
                answers TEXT NOT NULL,
                outcome TEXT NOT NULL,
                FOREIGN KEY(caseId) REFERENCES maintenance_cases(id) ON UPDATE NO ACTION ON DELETE CASCADE
            )
            """.trimIndent(),
        )
    }
}
