package ke.co.acentria.boardportal.feature.auth

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import ke.co.acentria.boardportal.core.common.AppError
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.data.AuthRepository
import ke.co.acentria.boardportal.core.data.AuthState
import ke.co.acentria.boardportal.core.data.MfaEnrolment
import ke.co.acentria.boardportal.core.data.SignInStep
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class AuthViewModelTest {

    private class FakeAuth(var next: Outcome<SignInStep>) : AuthRepository {
        val codes = mutableListOf<String>()
        override val authState = MutableStateFlow(AuthState.SignedOut)
        override suspend fun restore() = Unit
        override suspend fun signIn(email: String, password: String) = next
        override suspend fun verifyMfa(challenge: String, code: String): Outcome<SignInStep> { codes += code; return next }
        override suspend fun beginMfaEnrolment(challenge: String): Outcome<MfaEnrolment> = Outcome.Success(MfaEnrolment("otpauth://x", "ABCD"))
        override suspend fun changePassword(token: String, newPassword: String) = next
        override suspend fun signOut() = Unit
    }

    @Before fun setUp() = Dispatchers.setMain(UnconfinedTestDispatcher())
    @After fun tearDown() = Dispatchers.resetMain()

    @Test fun `password then MFA challenge shows the code screen`() = runTest {
        val vm = AuthViewModel(FakeAuth(Outcome.Success(SignInStep.NeedsMfa("c1"))))
        vm.signIn("director@demo.local", "secret")
        assertEquals(AuthScreen.Mfa("c1"), vm.ui.value.screen)
    }

    @Test fun `failed sign-in keeps the form and shows the generic error`() = runTest {
        val vm = AuthViewModel(FakeAuth(Outcome.Failure(AppError.SignInFailed)))
        vm.signIn("director@demo.local", "wrong")
        assertEquals(AuthScreen.Credentials, vm.ui.value.screen)
        assertEquals(AppError.SignInFailed, vm.ui.value.error)
    }

    @Test fun `malformed codes are never sent`() = runTest {
        val auth = FakeAuth(Outcome.Success(SignInStep.NeedsMfa("c1")))
        val vm = AuthViewModel(auth)
        vm.signIn("director@demo.local", "secret")
        vm.verify("12a456")
        vm.verify("123")
        assertEquals(emptyList<String>(), auth.codes)
    }
}
