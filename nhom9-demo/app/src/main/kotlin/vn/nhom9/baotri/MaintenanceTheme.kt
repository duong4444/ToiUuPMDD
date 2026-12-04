package vn.nhom9.baotri

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

private val FieldColors = lightColorScheme(
    primary = Color(0xFF235B48),
    onPrimary = Color(0xFFFFFBF2),
    primaryContainer = Color(0xFFD9E8D9),
    onPrimaryContainer = Color(0xFF173F31),
    secondary = Color(0xFF496759),
    background = Color(0xFFF6F1E7),
    onBackground = Color(0xFF202D25),
    surface = Color(0xFFFFFBF2),
    onSurface = Color(0xFF202D25),
    surfaceVariant = Color(0xFFE8E5D9),
    onSurfaceVariant = Color(0xFF4D5D52),
    outline = Color(0xFF788378),
    outlineVariant = Color(0xFFCDCDC0),
    error = Color(0xFF933C27),
)

private val FieldTypography = Typography(
    headlineLarge = TextStyle(
        fontFamily = FontFamily.Serif,
        fontWeight = FontWeight.Bold,
        fontSize = 38.sp,
        lineHeight = 45.sp,
    ),
    headlineMedium = TextStyle(
        fontFamily = FontFamily.Serif,
        fontWeight = FontWeight.Bold,
        fontSize = 29.sp,
        lineHeight = 36.sp,
    ),
    titleMedium = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 17.sp, lineHeight = 23.sp),
    bodyLarge = TextStyle(fontSize = 16.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontSize = 14.sp, lineHeight = 21.sp),
    labelMedium = TextStyle(fontWeight = FontWeight.SemiBold, fontSize = 12.sp, lineHeight = 16.sp),
)

@Composable
fun MaintenanceTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = FieldColors, typography = FieldTypography, content = content)
}
