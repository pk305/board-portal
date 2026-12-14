package ke.co.acentria.boardportal.core.security

import dagger.Binds
import dagger.Module
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent

/** Session tokens as the rest of the app sees them. [TokenStore] is the device implementation. */
interface SessionTokens {
    /** In memory only; null after a process restart until the next refresh. */
    val accessToken: String?
    suspend fun save(access: String, refresh: String)
    suspend fun refreshToken(): String?
    suspend fun clear()
}

@Module
@InstallIn(SingletonComponent::class)
internal abstract class SecurityBindings {
    @Binds abstract fun sessionTokens(impl: TokenStore): SessionTokens
}
