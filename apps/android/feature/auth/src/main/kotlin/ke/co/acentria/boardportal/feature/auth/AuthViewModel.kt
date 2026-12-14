package ke.co.acentria.boardportal.feature.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import ke.co.acentria.boardportal.core.common.AppError
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.data.AuthRepository
import ke.co.acentria.boardportal.core.data.MfaEnrolment
import ke.co.acentria.boardportal.core.data.SignInStep
import javax.inject.Inject

/** Which screen of the sign-in flow is showing. Challenge tokens stay in this ViewModel. */
sealed interface AuthScreen {
    data object Credentials : AuthScreen
    data class Mfa(val challenge: String) : AuthScreen
    data class Enrol(val challenge: String, val enrolment: MfaEnrolment?) : AuthScreen
    data class ChangePassword(val token: String) : AuthScreen
    data object Done : AuthScreen
}

data class AuthUiState(
    val screen: AuthScreen = AuthScreen.Credentials,
    val busy: Boolean = false,
    val error: AppError? = null,
)

/**
 * One ViewModel for the whole sign-in flow (M01): password, then TOTP, or enrolment, or a
 * forced password change. The password is never held in state: it goes straight from the
 * field to the repository. ISO/IEC 27001 A.5.17, A.8.5.
 */
@HiltViewModel
class AuthViewModel @Inject constructor(private val auth: AuthRepository) : ViewModel() {

    private val state = MutableStateFlow(AuthUiState())
    val ui: StateFlow<AuthUiState> = state.asStateFlow()

    fun signIn(email: String, password: String) {
        if (email.isBlank() || password.isEmpty()) return
        submit { auth.signIn(email, password) }
    }

    fun verify(code: String) {
        val screen = state.value.screen
        val challenge = when (screen) {
            is AuthScreen.Mfa -> screen.challenge
            is AuthScreen.Enrol -> screen.challenge
            else -> return
        }
        if (code.length != CODE_LENGTH || !code.all(Char::isDigit)) return
        submit { auth.verifyMfa(challenge, code) }
    }

    fun changePassword(newPassword: String) {
        val screen = state.value.screen as? AuthScreen.ChangePassword ?: return
        submit { auth.changePassword(screen.token, newPassword) }
    }

    fun backToCredentials() = state.update { AuthUiState() }

    private fun submit(call: suspend () -> Outcome<SignInStep>) {
        if (state.value.busy) return
        state.update { it.copy(busy = true, error = null) }
        viewModelScope.launch {
            when (val result = call()) {
                is Outcome.Failure -> state.update { it.copy(busy = false, error = result.error) }
                is Outcome.Success -> moveTo(result.value)
            }
        }
    }

    private suspend fun moveTo(step: SignInStep) {
        val next = when (step) {
            is SignInStep.SignedIn -> AuthScreen.Done
            is SignInStep.NeedsMfa -> AuthScreen.Mfa(step.challenge)
            is SignInStep.NeedsPasswordChange -> AuthScreen.ChangePassword(step.token)
            is SignInStep.NeedsMfaEnrolment -> {
                val enrolment = when (val r = auth.beginMfaEnrolment(step.challenge)) {
                    is Outcome.Success -> r.value
                    is Outcome.Failure -> null
                }
                AuthScreen.Enrol(step.challenge, enrolment)
            }
        }
        state.update { AuthUiState(screen = next) }
    }

    private companion object { const val CODE_LENGTH = 6 }
}
