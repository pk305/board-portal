package ke.co.acentria.boardportal.core.designsystem

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import ke.co.acentria.boardportal.core.common.LoadState

/** Loading spinner, error with retry, or the content: the same three states on every screen. */
@Composable
fun <T> LoadStateContent(state: LoadState<T>, onRetry: () -> Unit, content: @Composable (T) -> Unit) {
    when (state) {
        LoadState.Loading -> LoadingScreen()
        is LoadState.Failed -> Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            ErrorBanner(state.error.message())
            SecondaryButton(stringResource(R.string.retry), onRetry)
        }
        is LoadState.Loaded -> content(state.value)
    }
}
