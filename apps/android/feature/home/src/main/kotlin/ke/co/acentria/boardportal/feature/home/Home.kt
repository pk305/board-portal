package ke.co.acentria.boardportal.feature.home

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.common.LoadState
import ke.co.acentria.boardportal.core.common.toLoadState
import ke.co.acentria.boardportal.core.data.HomeRepository
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.LoadStateContent
import ke.co.acentria.boardportal.core.designsystem.SectionCard
import ke.co.acentria.boardportal.core.designsystem.StatusChip
import ke.co.acentria.boardportal.core.designsystem.Tone
import ke.co.acentria.boardportal.core.model.Home
import ke.co.acentria.boardportal.core.model.MeetingId
import ke.co.acentria.boardportal.core.model.ResolutionId
import ke.co.acentria.boardportal.core.model.Rsvp
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import javax.inject.Inject

@Serializable data object HomeRoute

fun NavGraphBuilder.homeScreen(onMeeting: (MeetingId) -> Unit, onVote: (ResolutionId) -> Unit) {
    composable<HomeRoute> { HomeScreen(onMeeting, onVote) }
}

@HiltViewModel
class HomeViewModel @Inject constructor(private val repo: HomeRepository) : ViewModel() {
    private val state = MutableStateFlow<LoadState<Home>>(LoadState.Loading)
    val ui: StateFlow<LoadState<Home>> = state.asStateFlow()

    init { load() }

    fun load() {
        viewModelScope.launch { state.value = repo.home().toLoadState() }
    }
}

/** Dates as "Thursday, 17 December 2026" in the device's zone (brand rule: day month year). */
internal val dayFormat: DateTimeFormatter = DateTimeFormatter.ofPattern("EEEE, d MMMM yyyy · HH:mm", Locale.UK)
    .withZone(ZoneId.systemDefault())

@Composable
fun HomeScreen(onMeeting: (MeetingId) -> Unit, onVote: (ResolutionId) -> Unit, vm: HomeViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    PullToRefreshBox(isRefreshing = ui is LoadState.Loading, onRefresh = vm::load) {
        LoadStateContent(ui, vm::load) { home -> HomeContent(home, onMeeting, onVote) }
    }
}

@Composable
private fun HomeContent(home: Home, onMeeting: (MeetingId) -> Unit, onVote: (ResolutionId) -> Unit) {
    LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        home.pendingVotes.firstOrNull()?.let { first ->
            item {
                Column(
                    Modifier.fillMaxWidth().background(Brand.Ink, MaterialTheme.shapes.medium)
                        .clickable(role = Role.Button) { onVote(first.id) }.padding(16.dp),
                ) {
                    Text("${home.pendingVotes.size} vote${if (home.pendingVotes.size == 1) "" else "s"} awaiting you",
                        style = MaterialTheme.typography.titleMedium, color = Color.White)
                    first.closesAt?.let { Text("First closes ${dayFormat.format(it)}", color = Color(0xFFCFCFCF)) }
                }
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Tile("Meetings", home.summary.upcomingMeetings, "upcoming", Modifier.weight(1f))
                Tile("Papers", home.summary.unreadPapers, "not yet read", Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Tile("Actions", home.summary.openActionItems,
                    if (home.summary.overdueActionItems > 0) "${home.summary.overdueActionItems} overdue" else "none overdue", Modifier.weight(1f))
                Tile("Attestations", home.summary.pendingAttestations, "to attest", Modifier.weight(1f))
            }
        }
        item { Text("Next meetings", style = MaterialTheme.typography.titleMedium) }
        items(home.nextMeetings, key = { it.id.value }) { m ->
            SectionCard(Modifier.clickable(role = Role.Button) { onMeeting(m.id) }) {
                Text(m.title, style = MaterialTheme.typography.titleSmall)
                Text("${m.boardName} · ${dayFormat.format(m.startsAt)}", style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                if (m.myRsvp == Rsvp.PENDING) StatusChip("RSVP needed", Tone.Warn, Modifier.padding(top = 6.dp))
            }
        }
    }
}

@Composable
private fun Tile(label: String, value: Int, note: String, modifier: Modifier) {
    SectionCard(modifier) {
        Text(label, style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
        Text("$value", style = MaterialTheme.typography.headlineMedium)
        Text(note, style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
    }
}
