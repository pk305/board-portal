package ke.co.acentria.boardportal.core.security

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import javax.inject.Inject
import javax.inject.Singleton

/** Whether the user is signed in. The network layer flips it to SignedOut when the API ends the session. */
sealed interface Session {
    data object Unknown : Session
    data object SignedOut : Session
    data object SignedIn : Session
}

@Singleton
class SessionState @Inject constructor() {
    private val state = MutableStateFlow<Session>(Session.Unknown)
    val session: StateFlow<Session> = state.asStateFlow()

    fun signedIn() { state.value = Session.SignedIn }
    fun signedOut() { state.value = Session.SignedOut }
}
