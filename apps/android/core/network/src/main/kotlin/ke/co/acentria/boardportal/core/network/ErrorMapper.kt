package ke.co.acentria.boardportal.core.network

import com.apollographql.apollo.api.ApolloResponse
import com.apollographql.apollo.api.Operation
import com.apollographql.apollo.exception.ApolloNetworkException
import ke.co.acentria.boardportal.core.common.AppError
import javax.net.ssl.SSLException

/**
 * Turns an Apollo response into an [AppError]. Today the API reports errors by message only
 * (apps/core/errors.py), so session and permission errors are recognised by their fixed
 * wording, exactly as the web client does. Decision D6 asks the API to add
 * `extensions.code` (UNAUTHENTICATED, FORBIDDEN, BAD_USER_INPUT); [codeOf] already prefers it.
 */
object ErrorMapper {

    private val sessionMessages = Regex("Authentication required|Session expired|Session revoked|Invalid token", RegexOption.IGNORE_CASE)
    private val signInMessages = Regex("Invalid email or password", RegexOption.IGNORE_CASE)
    private val permissionMessages = Regex("permission|not a member|access restricted|Only the", RegexOption.IGNORE_CASE)

    fun <D : Operation.Data> isSessionError(response: ApolloResponse<D>): Boolean =
        response.errors.orEmpty().any { codeOf(it) == "UNAUTHENTICATED" || sessionMessages.containsMatchIn(it.message) }

    fun <D : Operation.Data> toAppError(response: ApolloResponse<D>): AppError? {
        response.exception?.let { return fromException(it) }
        val error = response.errors?.firstOrNull() ?: return if (response.data == null) AppError.Unexpected else null
        val code = codeOf(error)
        return when {
            code == "UNAUTHENTICATED" || sessionMessages.containsMatchIn(error.message) -> AppError.SessionExpired
            signInMessages.containsMatchIn(error.message) -> AppError.SignInFailed
            code == "FORBIDDEN" || permissionMessages.containsMatchIn(error.message) -> AppError.NotAllowed
            // Production masks unexpected errors (MaskErrors); anything left is a PortalError, safe to show.
            error.message.isNotBlank() && error.message != MASKED -> AppError.Rejected(error.message)
            else -> AppError.Unexpected
        }
    }

    fun fromException(e: Throwable): AppError {
        var cause: Throwable? = e
        while (cause != null) {
            if (cause is SSLException || cause.javaClass.simpleName == "SSLPeerUnverifiedException") return AppError.InsecureConnection
            cause = cause.cause
        }
        return if (e is ApolloNetworkException) AppError.Offline else AppError.Unexpected
    }

    private fun codeOf(error: com.apollographql.apollo.api.Error): String? =
        (error.extensions?.get("code") as? String)?.uppercase()

    private const val MASKED = "Unexpected error."
}
