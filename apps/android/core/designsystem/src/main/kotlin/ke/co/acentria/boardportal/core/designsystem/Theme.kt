package ke.co.acentria.boardportal.core.designsystem

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Brand palette (brand guidelines; frontend/src/app/globals.css). Red is an accent, one per view. */
object Brand {
    val CoreRed = Color(0xFFD11F3E)
    val DeepRed = Color(0xFFB8162F)       // red text on white: 6.1:1
    val RedSoft = Color(0xFFFEEAED)
    val Ink = Color(0xFF1A1A1A)
    val InkPanel = Color(0xFF141414)
    val Grey = Color(0xFF646464)          // secondary text on white: 5.9:1
    val Line = Color(0xFFE8E8E8)
    val Page = Color(0xFFF4F5F7)
    val Ok = Color(0xFF218358); val OkBg = Color(0xFFE6F6EB)
    val Warn = Color(0xFFAB6400); val WarnBg = Color(0xFFFFF7C2)
    val Crit = Color(0xFFCA244D); val CritBg = Color(0xFFFEEAED)
}

/** Aptos, bundled from the same files as the web app (licence check pending: docs/DECISIONS.md, D5). */
val Aptos = FontFamily(
    Font(R.font.aptos_regular, FontWeight.Normal),
    Font(R.font.aptos_semibold, FontWeight.SemiBold),
    Font(R.font.aptos_bold, FontWeight.Bold),
)

private val typography = Typography(
    headlineMedium = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.Bold, fontSize = 28.sp, lineHeight = 34.sp),
    headlineSmall = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.Bold, fontSize = 22.sp, lineHeight = 28.sp),
    titleMedium = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.Bold, fontSize = 17.sp, lineHeight = 22.sp),
    titleSmall = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.SemiBold, fontSize = 15.sp, lineHeight = 20.sp),
    bodyLarge = TextStyle(fontFamily = Aptos, fontSize = 16.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontFamily = Aptos, fontSize = 14.sp, lineHeight = 20.sp),
    bodySmall = TextStyle(fontFamily = Aptos, fontSize = 13.sp, lineHeight = 18.sp),
    labelLarge = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.SemiBold, fontSize = 16.sp),
    labelMedium = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.Bold, fontSize = 12.sp, letterSpacing = 1.9.sp),
    labelSmall = TextStyle(fontFamily = Aptos, fontWeight = FontWeight.SemiBold, fontSize = 12.sp),
)

private val colours = lightColorScheme(
    primary = Brand.Ink,
    onPrimary = Color.White,
    secondary = Brand.CoreRed,
    onSecondary = Color.White,
    secondaryContainer = Brand.RedSoft,
    onSecondaryContainer = Brand.DeepRed,
    background = Brand.Page,
    surface = Color.White,
    onSurface = Brand.Ink,
    onSurfaceVariant = Brand.Grey,
    outline = Color(0xFFBBBBBB),
    outlineVariant = Brand.Line,
    error = Brand.Crit,
)

private val shapes = Shapes(
    small = RoundedCornerShape(10.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(24.dp),
)

/** Light theme only, as the web portal. Dynamic colour is off: the brand palette always wins. */
@Composable
fun BoardPortalTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = colours, typography = typography, shapes = shapes, content = content)
}
