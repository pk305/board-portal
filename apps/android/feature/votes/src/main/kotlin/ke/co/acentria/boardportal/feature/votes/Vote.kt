package ke.co.acentria.boardportal.feature.votes

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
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
import ke.co.acentria.boardportal.core.data.ResolutionRepository
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.ErrorBanner
import ke.co.acentria.boardportal.core.designsystem.Kicker
import ke.co.acentria.boardportal.core.designsystem.LoadStateContent
import ke.co.acentria.boardportal.core.designsystem.PrimaryButton
import ke.co.acentria.boardportal.core.designsystem.SectionCard
import ke.co.acentria.boardportal.core.designsystem.message
import ke.co.acentria.boardportal.core.model.DocumentId
import ke.co.acentria.boardportal.core.model.ResolutionDetail
import ke.co.acentria.boardportal.core.model.ResolutionId
import ke.co.acentria.boardportal.core.model.VoteChoice
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import javax.inject.Inject

@Serializable data class VoteRoute(val id: String)

fun NavGraphBuilder.voteScreen(onPaper: (DocumentId) -> Unit) {
    composable<VoteRoute> { VoteScreen(onPaper) }
}

data class VoteUi(
    val resolution: LoadState<ResolutionDetail> = LoadState.Loading,
    val choice: VoteChoice? = null,
    val casting: Boolean = false,
    val error: AppError? = null,
)

/**
 * Casting a vote (M06). Eligibility, the one-vote rule, closing times and secret ballots are
 * decided by the API; the app never infers them. A vote is final, so the screen asks for
 * confirmation and then shows the receipt the API returns.
 */
@HiltViewModel
class VoteViewModel @Inject constructor(
    savedState: SavedStateHandle,
    private val repo: ResolutionRepository,
) : ViewModel() {
    private val id = ResolutionId(savedState.toRoute<VoteRoute>().id)
    private val state = MutableStateFlow(VoteUi())
    val ui: StateFlow<VoteUi> = state.asStateFlow()

    init { load() }

    fun load() {
        viewModelScope.launch { state.update { it.copy(resolution = repo.resolution(id).toLoadState()) } }
    }

    fun choose(choice: VoteChoice) = state.update { it.copy(choice = choice, error = null) }

    fun cast(comment: String) {
        val choice = state.value.choice ?: return
        if (state.value.casting) return
        state.update { it.copy(casting = true, error = null) }
        viewModelScope.launch {
            when (val r = repo.castVote(id, choice, comment)) {
                is Outcome.Failure -> state.update { it.copy(casting = false, error = r.error) }
                is Outcome.Success -> { state.update { it.copy(casting = false) }; load() }
            }
        }
    }
}

private val closeFormat = DateTimeFormatter.ofPattern("EEEE, d MMMM yyyy 'at' HH:mm", Locale.UK).withZone(ZoneId.systemDefault())

@Composable
fun VoteScreen(onPaper: (DocumentId) -> Unit, vm: VoteViewModel = hiltViewModel()) {
    val ui by vm.ui.collectAsStateWithLifecycle()
    LoadStateContent(ui.resolution, vm::load) { r ->
        var comment by remember { mutableStateOf("") }
        var confirming by remember { mutableStateOf(false) }

        Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Kicker("${r.summary.reference} · ${r.method.lowercase()}")
            Text(r.summary.title, style = MaterialTheme.typography.headlineSmall)
            Text(listOfNotNull(r.summary.boardName, r.summary.closesAt?.let { "Closes ${closeFormat.format(it)}" }).joinToString(" · "), color = Brand.Grey)
            SectionCard {
                Text(r.body, style = MaterialTheme.typography.bodyLarge)
                r.supportingPaperIds.firstOrNull()?.let { paper ->
                    TextButton({ onPaper(paper) }) { Text("Open supporting paper") }
                }
                r.tally?.let { Text("Votes cast: ${it.votesCast} of ${it.eligible} voting members", style = MaterialTheme.typography.bodySmall, color = Brand.Grey) }
                Text(if (r.secretBallot) "Secret ballot: your vote is not linked to your name." else "Open ballot: your vote is recorded with your name.",
                    style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
            }
            val mine = r.myVote
            when {
                mine != null -> SectionCard {
                    Text("You voted ${mine.choice.name.lowercase()}", style = MaterialTheme.typography.titleMedium)
                    Text("Receipt ${mine.receipt.take(RECEIPT_CHARS).uppercase()}", style = MaterialTheme.typography.bodyMedium)
                }
                !r.canVote -> Text("You can't vote on this resolution (voting closed, non-voting seat or recused).", color = Brand.Grey)
                else -> {
                    Text("Your vote", style = MaterialTheme.typography.titleMedium)
                    SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
                        VoteChoice.entries.forEachIndexed { i, c ->
                            SegmentedButton(selected = ui.choice == c, onClick = { vm.choose(c) },
                                shape = SegmentedButtonDefaults.itemShape(i, VoteChoice.entries.size)) {
                                Text(c.name.lowercase().replaceFirstChar(Char::uppercase))
                            }
                        }
                    }
                    OutlinedTextField(comment, { comment = it.take(COMMENT_MAX) }, label = { Text("Comment (optional)") },
                        modifier = Modifier.fillMaxWidth(), minLines = 2)
                    ui.error?.let { ErrorBanner(it.message()) }
                    PrimaryButton("Cast vote", onClick = { confirming = true }, enabled = ui.choice != null, loading = ui.casting)
                    Text("You can't change your vote after you cast it.", style = MaterialTheme.typography.bodySmall, color = Brand.Grey)
                }
            }
        }

        if (confirming) {
            AlertDialog(
                onDismissRequest = { confirming = false },
                title = { Text("Cast your vote?") },
                text = { Text("You are voting ${ui.choice?.name?.lowercase()} on ${r.summary.reference}. This can't be changed.") },
                confirmButton = { TextButton({ confirming = false; vm.cast(comment) }) { Text("Cast vote") } },
                dismissButton = { TextButton({ confirming = false }) { Text("Cancel") } },
            )
        }
    }
}

private const val RECEIPT_CHARS = 8
private const val COMMENT_MAX = 1000
