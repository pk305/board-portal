package ke.co.acentria.boardportal.feature.meetings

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
import androidx.compose.material3.SecondaryTabRow
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import androidx.navigation.toRoute
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.common.AppError
import ke.co.acentria.boardportal.core.common.LoadState
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.common.toLoadState
import ke.co.acentria.boardportal.core.data.MeetingRepository
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.ErrorBanner
import ke.co.acentria.boardportal.core.designsystem.Kicker
import ke.co.acentria.boardportal.core.designsystem.LoadStateContent
import ke.co.acentria.boardportal.core.designsystem.SectionCard
import ke.co.acentria.boardportal.core.designsystem.StatusChip
import ke.co.acentria.boardportal.core.designsystem.Tone
import ke.co.acentria.boardportal.core.designsystem.message
import ke.co.acentria.boardportal.core.model.AttendanceMode
import ke.co.acentria.boardportal.core.model.DocumentId
import ke.co.acentria.boardportal.core.model.MeetingDetail
import ke.co.acentria.boardportal.core.model.MeetingId
import ke.co.acentria.boardportal.core.model.MeetingSummary
import ke.co.acentria.boardportal.core.model.Rsvp
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import javax.inject.Inject

@Serializable data object MeetingsRoute
@Serializable data class MeetingRoute(val id: String)

fun NavGraphBuilder.meetingsScreens(onMeeting: (MeetingId) -> Unit, onPaper: (DocumentId) -> Unit) {
    composable<MeetingsRoute> { MeetingListScreen(onMeeting) }
    composable<MeetingRoute> { MeetingDetailScreen(onPaper) }
}

private val whenFormat = DateTimeFormatter.ofPattern("EEE d MMMM yyyy · HH:mm", Locale.UK).withZone(ZoneId.systemDefault())

// ---- List --------------------------------------------------------------------------------

@HiltViewModel
class MeetingListViewModel @Inject constructor(private val repo: MeetingRepository) : ViewModel() {
    private val state = MutableStateFlow<LoadState<List<MeetingSummary>>>(LoadState.Loading)
    val ui: StateFlow<LoadState<List<MeetingSummary>>> = state.asStateFlow()
    private val upcomingFlag = MutableStateFlow(true)
    val upcoming: StateFlow<Boolean> = upcomingFlag.asStateFlow()

    init { load() }

    fun show(upcoming: Boolean) { upcomingFlag.value = upcoming; load() }

    fun load() {
        state.value = LoadState.Loading
        viewModelScope.launch { state.value = repo.meetings(upcomingFlag.value).toLoadState() }
    }
}

@Composable
fun MeetingListScreen(onMeeting: (MeetingId) -> Unit, vm: MeetingListViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    val upcoming by vm.upcoming.collectAsStateWithLifecycle()
    Column {
        SecondaryTabRow(selectedTabIndex = if (upcoming) 0 else 1) {
            Tab(upcoming, onClick = { vm.show(true) }, text = { Text("Upcoming") })
            Tab(!upcoming, onClick = { vm.show(false) }, text = { Text("Past meetings") })
        }
        LoadStateContent(ui, vm::load) { meetings ->
            LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(meetings, key = { it.id.value }) { m ->
                    SectionCard(Modifier.clickable(role = Role.Button) { onMeeting(m.id) }) {
                        Text(m.title, style = MaterialTheme.typography.titleSmall)
                        Text(m.boardName, style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                        Text(listOfNotNull(whenFormat.format(m.startsAt), m.location).joinToString(" · "),
                            style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                        Row(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            if (m.packPublished) StatusChip("Pack published", Tone.Ok)
                            if (m.myRsvp == Rsvp.PENDING) StatusChip("RSVP needed", Tone.Warn)
                        }
                    }
                }
            }
        }
    }
}

// ---- Detail ------------------------------------------------------------------------------

/**
 * [choice] is the attendance option picked in this session (0 in person, 1 online, 2 apologies).
 * The API returns the RSVP but not the mode on the meeting, so before a pick only apologies
 * can be shown as selected.
 */
data class MeetingDetailUi(
    val meeting: LoadState<MeetingDetail> = LoadState.Loading,
    val choice: Int? = null,
    val rsvpError: AppError? = null,
)

@HiltViewModel
class MeetingDetailViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: MeetingRepository,
) : ViewModel() {
    private val id = MeetingId(savedState.toRoute<MeetingRoute>().id)
    private val state = MutableStateFlow(MeetingDetailUi())
    val ui: StateFlow<MeetingDetailUi> = state.asStateFlow()

    init { load() }

    fun load() {
        viewModelScope.launch { state.update { it.copy(meeting = repo.meeting(id).toLoadState()) } }
    }

    fun rsvp(choice: Int, response: Rsvp, mode: AttendanceMode) {
        viewModelScope.launch {
            when (val r = repo.rsvp(id, response, mode)) {
                is Outcome.Failure -> state.update { it.copy(rsvpError = r.error) }
                is Outcome.Success -> state.update { it.copy(choice = choice, rsvpError = null) }
            }
        }
    }
}

@Composable
fun MeetingDetailScreen(onPaper: (DocumentId) -> Unit, vm: MeetingDetailViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    LoadStateContent(ui.meeting, vm::load) { meeting ->
        LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Kicker(meeting.summary.boardName)
                    Text(meeting.summary.title, style = MaterialTheme.typography.headlineSmall)
                    Text(whenFormat.format(meeting.summary.startsAt), color = Brand.Grey)
                    Text("Quorum ${meeting.quorumPercent}% · ${if (meeting.quorumConfirmed) "confirmed" else "not yet confirmed"}",
                        style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                }
            }
            item {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Will you attend?", style = MaterialTheme.typography.titleSmall)
                    val options = listOf(
                        Triple("In person", Rsvp.ACCEPTED, AttendanceMode.IN_PERSON),
                        Triple("Online", Rsvp.ACCEPTED, AttendanceMode.VIRTUAL),
                        Triple("Apologies", Rsvp.DECLINED, AttendanceMode.IN_PERSON),
                    )
                    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                        options.forEachIndexed { i, (label, response, mode) ->
                            SegmentedButton(
                                selected = (ui.choice ?: if (meeting.summary.myRsvp == Rsvp.DECLINED) 2 else null) == i,
                                onClick = { vm.rsvp(i, response, mode) },
                                shape = SegmentedButtonDefaults.itemShape(i, options.size),
                            ) { Text(label) }
                        }
                    }
                    ui.rsvpError?.let { ErrorBanner(it.message()) }
                }
            }
            item { Text("Agenda", style = MaterialTheme.typography.titleMedium) }
            items(meeting.agenda, key = { it.id }) { item ->
                SectionCard {
                    Text("${item.number}  ${item.title}", style = MaterialTheme.typography.titleSmall)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(listOfNotNull(item.itemType.lowercase().replace('_', ' '), item.presenterName).joinToString(" · "),
                            style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                        if (item.isConfidential) StatusChip("Confidential", Tone.Crit)
                    }
                    item.papers.forEach { p ->
                        Row(
                            Modifier.fillMaxWidth().clickable(role = Role.Button, onClickLabel = "Open paper") { onPaper(p.id) }
                                .padding(vertical = 12.dp),
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Text(p.title, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
                            StatusChip(if (p.readByMe) "Read" else "Unread", if (p.readByMe) Tone.Ok else Tone.Crit)
                        }
                    }
                }
            }
        }
    }
}
