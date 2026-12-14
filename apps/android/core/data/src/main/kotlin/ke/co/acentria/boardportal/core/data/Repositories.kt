package ke.co.acentria.boardportal.core.data

import kotlinx.coroutines.flow.StateFlow
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.model.AttendanceMode
import ke.co.acentria.boardportal.core.model.DocumentId
import ke.co.acentria.boardportal.core.model.Home
import ke.co.acentria.boardportal.core.model.MeetingDetail
import ke.co.acentria.boardportal.core.model.MeetingId
import ke.co.acentria.boardportal.core.model.MeetingSummary
import ke.co.acentria.boardportal.core.model.MyVote
import ke.co.acentria.boardportal.core.model.PaperLink
import ke.co.acentria.boardportal.core.model.ResolutionDetail
import ke.co.acentria.boardportal.core.model.ResolutionId
import ke.co.acentria.boardportal.core.model.Rsvp
import ke.co.acentria.boardportal.core.model.User
import ke.co.acentria.boardportal.core.model.VoteChoice

/* Contracts the features depend on. Implementations are in this module; fakes in tests. */

enum class AuthState { Unknown, SignedOut, SignedIn }

/** What happened after a sign-in step. */
sealed interface SignInStep {
    data class SignedIn(val user: User) : SignInStep
    data class NeedsMfa(val challenge: String) : SignInStep
    data class NeedsMfaEnrolment(val challenge: String) : SignInStep
    data class NeedsPasswordChange(val token: String) : SignInStep
}

data class MfaEnrolment(val otpauthUri: String, val secret: String)

interface AuthRepository {
    val authState: StateFlow<AuthState>
    /** On launch: signed in if a stored refresh token still works, else signed out. */
    suspend fun restore()
    suspend fun signIn(email: String, password: String): Outcome<SignInStep>
    suspend fun verifyMfa(challenge: String, code: String): Outcome<SignInStep>
    suspend fun beginMfaEnrolment(challenge: String): Outcome<MfaEnrolment>
    suspend fun changePassword(token: String, newPassword: String): Outcome<SignInStep>
    /** Revokes this device's session on the API, then wipes local tokens even if offline. */
    suspend fun signOut()
}

interface HomeRepository {
    suspend fun home(): Outcome<Home>
}

interface MeetingRepository {
    suspend fun meetings(upcoming: Boolean): Outcome<List<MeetingSummary>>
    suspend fun meeting(id: MeetingId): Outcome<MeetingDetail>
    suspend fun rsvp(id: MeetingId, response: Rsvp, mode: AttendanceMode, apologyNote: String = ""): Outcome<Unit>
}

interface PaperRepository {
    /** A fresh two-minute link each call. The API logs the access and marks the paper read. */
    suspend fun openLink(id: DocumentId): Outcome<PaperLink>

    /**
     * Downloads the watermarked file behind a fresh link, in memory. Callers render it and
     * discard it; nothing is cached (D4). Refuses files over [MAX_PAPER_BYTES].
     */
    suspend fun fetch(id: DocumentId): Outcome<PaperFile>

    companion object { const val MAX_PAPER_BYTES = 50L * 1024 * 1024 }
}

class PaperFile(val bytes: ByteArray, val mimeType: String) {
    val isPdf: Boolean get() = mimeType.startsWith("application/pdf")
}

interface ResolutionRepository {
    suspend fun resolution(id: ResolutionId): Outcome<ResolutionDetail>
    suspend fun castVote(id: ResolutionId, choice: VoteChoice, comment: String): Outcome<MyVote>
}
