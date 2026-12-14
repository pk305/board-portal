package ke.co.acentria.boardportal.core.security

import android.content.Context
import android.util.Base64
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import javax.inject.Inject
import javax.inject.Singleton

private val Context.sessionStore by preferencesDataStore(name = "session")

/**
 * Holds the session tokens issued by the API (document 04 "Session").
 *
 * - The 15-minute access token lives in memory only and is gone when the process dies.
 * - The single-use 12-hour refresh token is sealed with [KeystoreCipher] before it touches
 *   disk. The file sits in the app's private data, which is excluded from cloud backup and
 *   device transfer (res/xml/data_extraction_rules.xml), so it cannot be restored elsewhere.
 *
 * The web app keeps the refresh token in an HTTP-only cookie; a native app has no cookie
 * jar the OS protects, so this is the mobile equivalent. Recorded as decision D2.
 */
@Singleton
class TokenStore @Inject constructor(
    @ApplicationContext private val context: Context,
    private val cipher: KeystoreCipher,
) : SessionTokens {
    private val mutex = Mutex()

    @Volatile override var accessToken: String? = null
        private set

    override suspend fun save(access: String, refresh: String): Unit = mutex.withLock {
        accessToken = access
        val sealed = Base64.encodeToString(cipher.seal(refresh.toByteArray()), Base64.NO_WRAP)
        context.sessionStore.edit { it[REFRESH] = sealed }
    }

    override suspend fun refreshToken(): String? = mutex.withLock {
        val sealed = context.sessionStore.data.first()[REFRESH] ?: return@withLock null
        runCatching { String(cipher.open(Base64.decode(sealed, Base64.NO_WRAP))) }
            .getOrElse {
                // Key gone (device restore, key invalidated) or value tampered with: start over.
                clearLocked()
                null
            }
    }

    override suspend fun clear(): Unit = mutex.withLock { clearLocked() }

    private suspend fun clearLocked() {
        accessToken = null
        context.sessionStore.edit { it.remove(REFRESH) }
    }

    private companion object {
        val REFRESH = stringPreferencesKey("refresh_token_sealed")
    }
}
