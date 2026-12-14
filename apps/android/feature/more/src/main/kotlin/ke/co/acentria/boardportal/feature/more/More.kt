package ke.co.acentria.boardportal.feature.more

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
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
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.navigation.NavGraphBuilder
import androidx.navigation.compose.composable
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import ke.co.acentria.boardportal.core.data.AuthRepository
import ke.co.acentria.boardportal.core.designsystem.Brand
import ke.co.acentria.boardportal.core.designsystem.SecondaryButton
import javax.inject.Inject

@Serializable data object MoreRoute

fun NavGraphBuilder.moreScreen() {
    composable<MoreRoute> { MoreScreen() }
}

@HiltViewModel
class MoreViewModel @Inject constructor(private val auth: AuthRepository) : ViewModel() {
    /** The app shell watches AuthRepository.authState and returns to sign-in. */
    fun signOut() { viewModelScope.launch { auth.signOut() } }
}

/**
 * Entry points to the less frequent modules. Risk, compliance and evaluations are listed
 * here and open in the next release; the role-based visibility rules match the web sidebar
 * (frontend/src/components/layout/nav-data.ts), and the API enforces access regardless.
 */
@Composable
fun MoreScreen(vm: MoreViewModel = hiltViewModel()) {
    var confirm by remember { mutableStateOf(false) }
    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("Board work", style = MaterialTheme.typography.labelMedium, color = Brand.Grey)
        ListItem(headlineContent = { Text("Action items") })
        ListItem(headlineContent = { Text("Minutes, policies and charters") })
        Text("Oversight", style = MaterialTheme.typography.labelMedium, color = Brand.Grey)
        ListItem(headlineContent = { Text("Risk and capital") })
        ListItem(headlineContent = { Text("Compliance and declarations") })
        ListItem(headlineContent = { Text("Board evaluation") })
        Text("Account", style = MaterialTheme.typography.labelMedium, color = Brand.Grey)
        ListItem(headlineContent = { Text("Notifications") })
        ListItem(headlineContent = { Text("Privacy notice") })
        SecondaryButton("Sign out", onClick = { confirm = true })
    }
    if (confirm) {
        AlertDialog(
            onDismissRequest = { confirm = false },
            title = { Text("Sign out?") },
            text = { Text("You'll need your password and a verification code to sign in again.") },
            confirmButton = { TextButton({ confirm = false; vm.signOut() }) { Text("Sign out") } },
            dismissButton = { TextButton({ confirm = false }) { Text("Cancel") } },
        )
    }
}
