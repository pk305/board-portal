package ke.co.acentria.boardportal.core.network

import com.apollographql.apollo.api.ApolloRequest
import com.apollographql.apollo.api.ApolloResponse
import com.apollographql.apollo.api.Operation
import com.apollographql.apollo.interceptor.ApolloInterceptor
import com.apollographql.apollo.interceptor.ApolloInterceptorChain
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.single
import ke.co.acentria.boardportal.core.security.SessionTokens
import javax.inject.Inject
import javax.inject.Singleton

/**
 * Adds `Authorization: Bearer <access token>` to every operation. When the API answers
 * that the session has expired, refreshes once (single-flight, see [SessionRefresher]) and
 * retries the operation once. A second failure is returned to the caller unchanged, and
 * [SessionRefresher] has already signed the user out.
 *
 * Mutations are retried too: the first attempt was rejected before any change was made
 * (the API authenticates before resolving), so a retry cannot apply a change twice.
 */
@Singleton
class AuthInterceptor @Inject constructor(
    private val tokens: SessionTokens,
    private val refresher: SessionRefresher,
) : ApolloInterceptor {

    override fun <D : Operation.Data> intercept(
        request: ApolloRequest<D>,
        chain: ApolloInterceptorChain,
    ): Flow<ApolloResponse<D>> = flow {
        val first = chain.proceed(request.withToken(tokens.accessToken)).single()
        if (!ErrorMapper.isSessionError(first)) {
            emit(first)
            return@flow
        }
        val fresh = refresher.refresh(staleToken = tokens.accessToken)
        if (fresh == null) {
            emit(first)
        } else {
            emit(chain.proceed(request.withToken(fresh)).single())
        }
    }

    private fun <D : Operation.Data> ApolloRequest<D>.withToken(token: String?): ApolloRequest<D> =
        if (token == null) this else newBuilder().addHttpHeader("Authorization", "Bearer $token").build()
}
