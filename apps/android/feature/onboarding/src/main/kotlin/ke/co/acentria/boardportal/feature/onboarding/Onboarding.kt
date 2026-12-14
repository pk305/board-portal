package ke.co.acentria.boardportal.feature.onboarding

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.preferencesDataStore
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.Kicker
import ke.co.acentria.boardportal.core.designsystem.PrimaryButton
import ke.co.acentria.boardportal.core.designsystem.SecondaryButton
import javax.inject.Inject
import javax.inject.Singleton

@Serializable data object OnboardingRoute

private val Context.onboardingStore by preferencesDataStore("onboarding")

/** Shown once per install. Holds a single flag, no personal data. */
@Singleton
class OnboardingPrefs @Inject constructor(@ApplicationContext private val context: Context) {
    private val seen = booleanPreferencesKey("seen_v1")
    val hasSeen: Flow<Boolean> = context.onboardingStore.data.map { it[seen] == true }
    suspend fun markSeen() { context.onboardingStore.edit { it[seen] = true } }
}

private data class Step(val title: String, val body: String)

private val steps = listOf(
    Step("All your board work in one place",
        "Meetings, board packs, minutes and resolutions for every board and committee you sit on, and nothing you don't."),
    Step("Read papers anywhere, safely",
        "Every page carries your name as a watermark. Papers stay in the app, and each opening is recorded in the audit trail."),
    Step("Vote and act on time",
        "Cast votes on resolutions, confirm attendance and clear action items. We'll remind you before packs, meetings and votes close."),
)

/**
 * @param onFinished called after Skip, Not now, or once the notification prompt is answered.
 * @param requestNotifications asks for POST_NOTIFICATIONS (Android 13+); the app shell owns the launcher.
 */
fun NavGraphBuilder.onboardingScreen(onFinished: () -> Unit, requestNotifications: (() -> Unit) -> Unit) {
    composable<OnboardingRoute> { OnboardingScreen(onFinished, requestNotifications) }
}

@Composable
fun OnboardingScreen(onFinished: () -> Unit, requestNotifications: (() -> Unit) -> Unit) {
    val pager = rememberPagerState { steps.size }
    val scope = rememberCoroutineScope()
    val last = pager.currentPage == steps.lastIndex

    Column(Modifier.fillMaxSize().background(Color.White)) {
        Box(Modifier.fillMaxWidth().height(500.dp).background(Brand.InkPanel)) {
            if (!last) {
                TextButton(onClick = onFinished, modifier = Modifier.align(Alignment.TopEnd).padding(8.dp)) {
                    Text("Skip", color = Color.White)
                }
            }
            // Illustrations: port the canvas artwork (Onboarding 1-3) to vector drawables in res/drawable.
        }
        HorizontalPager(pager, modifier = Modifier.weight(1f)) { page ->
            Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Kicker("Step ${page + 1} of ${steps.size}")
                Text(steps[page].title, style = MaterialTheme.typography.headlineMedium)
                Text(steps[page].body, style = MaterialTheme.typography.bodyLarge, color = Brand.Grey)
            }
        }
        Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            PageDots(pager.currentPage, steps.size)
            if (last) {
                PrimaryButton("Turn on notifications", onClick = { requestNotifications(onFinished) })
                SecondaryButton("Not now", onClick = onFinished)
            } else {
                PrimaryButton("Next", onClick = { scope.launch { pager.animateScrollToPage(pager.currentPage + 1) } })
            }
        }
    }
}

@Composable
private fun PageDots(current: Int, count: Int) {
    Row(
        Modifier.fillMaxWidth().semantics { contentDescription = "Step ${current + 1} of $count" },
        horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally),
    ) {
        repeat(count) { i ->
            Box(
                Modifier
                    .height(6.dp)
                    .width(if (i == current) 22.dp else 6.dp)
                    .background(if (i == current) Brand.CoreRed else Color(0xFFCECECE), RoundedCornerShape(3.dp)),
            )
        }
    }
    Box(Modifier.size(8.dp))
}
