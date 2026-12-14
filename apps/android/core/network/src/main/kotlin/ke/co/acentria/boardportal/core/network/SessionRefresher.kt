package ke.co.acentria.boardportal.core.network

import com.apollographql.apollo.ApolloClient
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import ke.co.acentria.boardportal.core.common.Log
import ke.co.acentria.boardportal.core.network.graphql.RefreshSessionMutation
import ke.co.acentria.boardportal.core.security.SessionState
import ke.co.acentria.boardportal.core.security.SessionTokens
import javax.inject.Inject
import javax.inject.Singleton

/** The one network call the refresher makes; an interface so the logic is unit-testable. */
fun interface RefreshApi {
    /** Returns (access, refresh), or null when the API refuses. */
    suspend fun refresh(refreshToken: String): Pair<String, String>?
}

class ApolloRefreshApi @Inject constructor(@BareClient private val client: ApolloClient) : RefreshApi {
    override suspend fun refresh(refreshToken: String): Pair<String, String>? {
        val response = client.mutation(RefreshSessionMutation(refreshToken)).execute()
        val pair = response.data?.refreshToken
        val access = pair?.accessToken
        val refresh = pair?.refreshToken
        return if (access == null || refresh == null || response.hasErrors()) null else access to refresh
    }
}

/**
 * Exchanges the refresh token for a new pair. Refresh tokens are single use and the API
 * revokes the whole session if one is presented twice (reuse detection, document 04), so:
 *
 * - only one refresh runs at a time (Mutex), and
 * - a caller that waited behind another refresh reuses its result instead of sending the
 *   now-spent token again ([staleToken] check).
 *
 * The API also enforces the 30-minute idle limit and the 12-hour absolute limit; when it
 * refuses, the local session is cleared and the app returns to sign-in.
 */
@Singleton
class SessionRefresher @Inject constructor(
    private val api: RefreshApi,
    private val tokens: SessionTokens,
    private val session: SessionState,
) {
    private val mutex = Mutex()

    /** Returns the new access token, or null if the session is over. */
    suspend fun refresh(staleToken: String?): String? = mutex.withLock {
        val current = tokens.accessToken
        if (current != null && current != staleToken) return@withLock current

        val refreshToken = tokens.refreshToken() ?: return@withLock endSession()
        val pair = runCatching { api.refresh(refreshToken) }.getOrNull()
        if (pair == null) {
            Log.w(TAG, "session refresh refused")
            return@withLock endSession()
        }
        tokens.save(pair.first, pair.second)
        pair.first
    }

    private suspend fun endSession(): String? {
        tokens.clear()
        session.signedOut()
        return null
    }

    private companion object { const val TAG = "SessionRefresher" }
}
