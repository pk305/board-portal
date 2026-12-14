package ke.co.acentria.boardportal.core.network

import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.delay
import kotlinx.coroutines.test.runTest
import ke.co.acentria.boardportal.core.security.Session
import ke.co.acentria.boardportal.core.security.SessionState
import ke.co.acentria.boardportal.core.security.SessionTokens
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SessionRefresherTest {

    private class FakeTokens(var refresh: String?) : SessionTokens {
        override var accessToken: String? = "old-access"
        override suspend fun save(access: String, refresh: String) { accessToken = access; this.refresh = refresh }
        override suspend fun refreshToken() = refresh
        override suspend fun clear() { accessToken = null; refresh = null }
    }

    @Test fun `concurrent callers share one refresh and never resend a spent token`() = runTest {
        val sent = mutableListOf<String>()
        val api = RefreshApi { token -> sent += token; delay(10); "new-access" to "r2" }
        val tokens = FakeTokens("r1")
        val refresher = SessionRefresher(api, tokens, SessionState())

        val results = List(5) { async { refresher.refresh(staleToken = "old-access") } }.awaitAll()

        assertEquals(listOf("r1"), sent)
        assertEquals(List(5) { "new-access" }, results)
        assertEquals("r2", tokens.refresh)
    }

    @Test fun `refused refresh clears tokens and signs out`() = runTest {
        val tokens = FakeTokens("r1")
        val state = SessionState()
        val refresher = SessionRefresher(RefreshApi { null }, tokens, state)

        assertNull(refresher.refresh(staleToken = "old-access"))
        assertNull(tokens.refresh)
        assertEquals(Session.SignedOut, state.session.value)
    }
}
