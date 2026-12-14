package ke.co.acentria.boardportal.navigation

import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.material3.Icon
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.Modifier
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavDestination.Companion.hasRoute
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import ke.co.acentria.boardportal.core.data.AuthRepository
import ke.co.acentria.boardportal.core.data.AuthState
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.LoadingScreen
import ke.co.acentria.boardportal.core.designsystem.R as DsR
import ke.co.acentria.boardportal.feature.auth.SignInRoute
import ke.co.acentria.boardportal.feature.auth.signInScreen
import ke.co.acentria.boardportal.feature.home.HomeRoute
import ke.co.acentria.boardportal.feature.home.homeScreen
import ke.co.acentria.boardportal.feature.meetings.MeetingRoute
import ke.co.acentria.boardportal.feature.meetings.MeetingsRoute
import ke.co.acentria.boardportal.feature.meetings.meetingsScreens
import ke.co.acentria.boardportal.feature.more.MoreRoute
import ke.co.acentria.boardportal.feature.more.moreScreen
import ke.co.acentria.boardportal.feature.onboarding.OnboardingPrefs
import ke.co.acentria.boardportal.feature.onboarding.OnboardingRoute
import ke.co.acentria.boardportal.feature.onboarding.onboardingScreen
import ke.co.acentria.boardportal.feature.papers.PaperRoute
import ke.co.acentria.boardportal.feature.papers.paperScreen
import ke.co.acentria.boardportal.feature.votes.VoteRoute
import ke.co.acentria.boardportal.feature.votes.voteScreen
import javax.inject.Inject

@HiltViewModel
class ShellViewModel @Inject constructor(
    private val auth: AuthRepository,
    private val onboarding: OnboardingPrefs,
) : ViewModel() {
    val authState: StateFlow<AuthState> = auth.authState
    val onboardingSeen: StateFlow<Boolean?> = onboarding.hasSeen.stateIn(viewModelScope, SharingStarted.Eagerly, null)

    init { viewModelScope.launch { auth.restore() } }

    fun finishOnboarding() { viewModelScope.launch { onboarding.markSeen() } }
}

/** Bottom bar destinations (Android designs: Home, Meetings, Votes, Library, More). */
private enum class Tab(val label: String, val route: Any, val icon: Int) {
    Home("Home", HomeRoute, DsR.drawable.ic_nav_home),
    Meetings("Meetings", MeetingsRoute, DsR.drawable.ic_nav_meetings),
    More("More", MoreRoute, DsR.drawable.ic_nav_more),
    // Votes and Library tabs arrive with their list screens (next iteration).
}

@Composable
fun BoardPortalRoot(requestNotifications: (() -> Unit) -> Unit, shell: ShellViewModel = hiltViewModel()) {
    val auth by shell.authState.collectAsStateWithLifecycle()
    val seen by shell.onboardingSeen.collectAsStateWithLifecycle()
    val nav = rememberNavController()

    // The API can end the session at any moment (idle 30 min, 12-hour limit, revoked):
    // whenever that happens, everything is dropped and the user returns to sign-in.
    // The first known state only picks the start destination (below); later changes navigate.
    var previous by remember { mutableStateOf<AuthState?>(null) }
    LaunchedEffect(auth) {
        val before = previous
        previous = auth
        if (before == AuthState.SignedIn && auth == AuthState.SignedOut) {
            nav.navigate(SignInRoute) { popUpTo(0) { inclusive = true } }
        }
    }

    if (auth == AuthState.Unknown || seen == null) {
        LoadingScreen(Modifier.fillMaxSize())
        return
    }

    val start: Any = when {
        seen == false -> OnboardingRoute
        auth == AuthState.SignedIn -> HomeRoute
        else -> SignInRoute
    }
    val entry by nav.currentBackStackEntryAsState()
    val showBar = auth == AuthState.SignedIn && Tab.entries.any { tab -> entry?.destination?.hasRoute(tab.route::class) == true }

    Scaffold(bottomBar = { if (showBar) BottomBar(nav) }) { padding ->
        NavHost(nav, startDestination = start, modifier = Modifier.padding(padding)) {
            onboardingScreen(
                onFinished = { shell.finishOnboarding(); nav.navigate(SignInRoute) { popUpTo(0) { inclusive = true } } },
                requestNotifications = requestNotifications,
            )
            signInScreen(onSignedIn = { nav.navigate(HomeRoute) { popUpTo(0) { inclusive = true } } })
            homeScreen(onMeeting = { nav.navigate(MeetingRoute(it.value)) }, onVote = { nav.navigate(VoteRoute(it.value)) })
            meetingsScreens(onMeeting = { nav.navigate(MeetingRoute(it.value)) }, onPaper = { nav.navigate(PaperRoute(it.value)) })
            paperScreen(onClose = { nav.popBackStack() })
            voteScreen(onPaper = { nav.navigate(PaperRoute(it.value)) })
            moreScreen()
        }
    }
}

@Composable
private fun BottomBar(nav: NavHostController) {
    val entry by nav.currentBackStackEntryAsState()
    NavigationBar {
        Tab.entries.forEach { tab ->
            val selected = entry?.destination?.hasRoute(tab.route::class) == true
            NavigationBarItem(
                selected = selected,
                onClick = {
                    nav.navigate(tab.route) {
                        popUpTo(nav.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                },
                icon = { Icon(painterResource(tab.icon), contentDescription = null) },
                label = { Text(tab.label) },
                colors = NavigationBarItemDefaults.colors(indicatorColor = Brand.RedSoft, selectedTextColor = Brand.Ink),
            )
        }
    }
}
