package ke.co.acentria.boardportal.core.common

/**
 * Result of any call that can fail. Screens switch on [AppError] to choose the message;
 * they never see exceptions, HTTP codes or GraphQL error text.
 */
sealed interface Outcome<out T> {
    data class Success<T>(val value: T) : Outcome<T>
    data class Failure(val error: AppError) : Outcome<Nothing>
}

inline fun <T, R> Outcome<T>.map(transform: (T) -> R): Outcome<R> = when (this) {
    is Outcome.Success -> Outcome.Success(transform(value))
    is Outcome.Failure -> this
}

/**
 * Errors the user can act on. Messages are written once, in the UI layer, in plain British
 * English, and never include server text, which may carry board content (S4).
 */
sealed interface AppError {
    /** No connection, DNS failure, timeout. */
    data object Offline : AppError

    /** TLS failure, including a certificate that does not match the pinned keys. */
    data object InsecureConnection : AppError

    /** Signed out by the server: idle timeout, 12-hour limit, revoked or reused token. */
    data object SessionExpired : AppError

    /** Generic sign-in failure. The server never says whether the email exists (R6). */
    data object SignInFailed : AppError

    data object NotAllowed : AppError

    /** A business rule refused the action; [message] is safe to show (server PortalError). */
    data class Rejected(val message: String) : AppError

    data object Unexpected : AppError
}

/** What a screen shows while it loads one thing. */
sealed interface LoadState<out T> {
    data object Loading : LoadState<Nothing>
    data class Loaded<T>(val value: T) : LoadState<T>
    data class Failed(val error: AppError) : LoadState<Nothing>
}

fun <T> Outcome<T>.toLoadState(): LoadState<T> = when (this) {
    is Outcome.Success -> LoadState.Loaded(value)
    is Outcome.Failure -> LoadState.Failed(error)
}
