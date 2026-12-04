package vn.nhom9.baotri.catalog

import org.json.JSONArray
import org.json.JSONObject
import vn.nhom9.baotri.InspectionPoint
import vn.nhom9.baotri.MaintenanceDevice

class DeviceInput {
    @JvmField var id = ""
    @JvmField var name = ""
    @JvmField var location = "Chưa phân khu"

    fun toDevice(points: List<InspectionPoint>) = MaintenanceDevice(id, name, location, points)
}

class PointInput {
    @JvmField var id = ""
    @JvmField var label = ""

    fun toPoint() = InspectionPoint(id, label)
}

object CatalogReader {
    fun read(text: String): List<MaintenanceDevice> {
        val devices = JSONArray(text)
        val result = List(devices.length()) { index ->
            val row = devices.getJSONObject(index)
            val device = bind(DeviceInput::class.java, row, listOf("id", "name"), listOf("location"))
            val steps = row.getJSONArray("points")
            val points = List(steps.length()) { step ->
                bind(PointInput::class.java, steps.getJSONObject(step), listOf("id", "label")).toPoint()
            }
            require(points.isNotEmpty() && points.map { it.id }.distinct().size == points.size)
            require(points.none { ',' in it.id })
            device.toDevice(points)
        }
        require(result.isNotEmpty() && result.map { it.id }.distinct().size == result.size)
        return result
    }

    private fun <T> bind(
        type: Class<T>,
        row: JSONObject,
        required: List<String>,
        optional: List<String> = emptyList(),
    ): T {
        val input = type.getDeclaredConstructor().newInstance()
        (required + optional.filter { row.has(it) && !row.isNull(it) }).forEach { key ->
            val value = row.get(key)
            require(value is String && value.isNotBlank()) { "Trường danh mục không hợp lệ: $key" }
            type.getField(key).set(input, value)
        }
        return input
    }
}
