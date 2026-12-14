package ke.co.acentria.boardportal.core.data

import com.apollographql.apollo.ApolloClient
import com.apollographql.apollo.api.ApolloResponse
import com.apollographql.apollo.api.Operation
import dagger.Binds
import dagger.Module
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import ke.co.acentria.boardportal.core.common.AppError
import ke.co.acentria.boardportal.core.common.Outcome
import ke.co.acentria.boardportal.core.model.AgendaItem
import ke.co.acentria.boardportal.core.model.AttendanceMode
import ke.co.acentria.boardportal.core.model.DashboardSummary
import ke.co.acentria.boardportal.core.model.DocumentId
import ke.co.acentria.boardportal.core.model.Home
import ke.co.acentria.boardportal.core.model.MeetingDetail
import ke.co.acentria.boardportal.core.model.MeetingId
import ke.co.acentria.boardportal.core.model.MeetingSummary
import ke.co.acentria.boardportal.core.model.MyVote
import ke.co.acentria.boardportal.core.model.Paper
import ke.co.acentria.boardportal.core.model.PaperLink
import ke.co.acentria.boardportal.core.model.ResolutionDetail
import ke.co.acentria.boardportal.core.model.ResolutionId
import ke.co.acentria.boardportal.core.model.Rsvp
import ke.co.acentria.boardportal.core.model.Tally
import ke.co.acentria.boardportal.core.model.VoteChoice
import ke.co.acentria.boardportal.core.network.ErrorMapper
import ke.co.acentria.boardportal.core.network.SessionRefresher
import ke.co.acentria.boardportal.core.network.graphql.BeginMfaEnrolmentMutation
import ke.co.acentria.boardportal.core.network.graphql.CastVoteMutation
import ke.co.acentria.boardportal.core.network.graphql.CompletePasswordChangeMutation
import ke.co.acentria.boardportal.core.network.graphql.HomeQuery
import ke.co.acentria.boardportal.core.network.graphql.LoginMutation
import ke.co.acentria.boardportal.core.network.graphql.LogoutMutation
import ke.co.acentria.boardportal.core.network.graphql.MeetingDetailQuery
import ke.co.acentria.boardportal.core.network.graphql.MeetingListQuery
import ke.co.acentria.boardportal.core.network.graphql.PaperLinkMutation
import ke.co.acentria.boardportal.core.network.graphql.ResolutionDetailQuery
import ke.co.acentria.boardportal.core.network.graphql.RsvpMutation
import ke.co.acentria.boardportal.core.network.graphql.VerifyMfaMutation
import ke.co.acentria.boardportal.core.network.graphql.fragment.SessionUser
import ke.co.acentria.boardportal.core.security.Session
import ke.co.acentria.boardportal.core.security.SessionState
import ke.co.acentria.boardportal.core.security.SessionTokens
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import javax.inject.Inject
import javax.inject.Singleton

/** Runs an operation and maps it to Outcome. Data plus errors counts as failure: no partial screens. */
private fun <D : Operation.Data, T> ApolloResponse<D>.toOutcome(map: (D) -> T): Outcome<T> {
    ErrorMapper.toAppError(this)?.let { return Outcome.Failure(it) }
    val d = data ?: return Outcome.Failure(AppError.Unexpected)
    return runCatching { Outcome.Success(map(d)) }.getOrElse { Outcome.Failure(AppError.Unexpected) }
}

@Singleton
internal class GraphqlAuthRepository @Inject constructor(
    private val apollo: ApolloClient,
    private val tokens: SessionTokens,
    private val sessionState: SessionState,
    private val refresher: SessionRefresher,
) : AuthRepository {

    override val authState: StateFlow<AuthState> = sessionState.session
        .map {
            when (it) {
                Session.Unknown -> AuthState.Unknown
                Session.SignedOut -> AuthState.SignedOut
                Session.SignedIn -> AuthState.SignedIn
            }
        }
        .stateIn(CoroutineScope(SupervisorJob()), SharingStarted.Eagerly, AuthState.Unknown)

    override suspend fun restore() {
        if (tokens.refreshToken() == null) sessionState.signedOut()
        else if (refresher.refresh(staleToken = null) != null) sessionState.signedIn()
    }

    override suspend fun signIn(email: String, password: String): Outcome<SignInStep> =
        apollo.mutation(LoginMutation(email.trim(), password)).execute().toOutcome { d ->
            val p = d.login
            step(p.accessToken, p.refreshToken, p.user?.sessionUser, p.passwordChangeToken, p.mfaToken,
                p.mfaRequired, p.mfaEnrolmentRequired, p.passwordChangeRequired)
        }.persist()

    override suspend fun verifyMfa(challenge: String, code: String): Outcome<SignInStep> =
        apollo.mutation(VerifyMfaMutation(challenge, code)).execute().toOutcome { d ->
            val p = d.verifyMfa
            step(p.accessToken, p.refreshToken, p.user?.sessionUser, p.passwordChangeToken, null,
                mfaRequired = false, enrol = false, passwordChange = p.passwordChangeRequired)
        }.persist()

    override suspend fun beginMfaEnrolment(challenge: String): Outcome<MfaEnrolment> =
        apollo.mutation(BeginMfaEnrolmentMutation(challenge)).execute().toOutcome { d ->
            MfaEnrolment(d.beginMfaEnrolmentWithChallenge.otpauthUri, d.beginMfaEnrolmentWithChallenge.secret)
        }

    override suspend fun changePassword(token: String, newPassword: String): Outcome<SignInStep> =
        apollo.mutation(CompletePasswordChangeMutation(token, newPassword)).execute().toOutcome { d ->
            val p = d.completePasswordChange
            step(p.accessToken, p.refreshToken, p.user?.sessionUser, null, null,
                mfaRequired = false, enrol = false, passwordChange = false)
        }.persist()

    override suspend fun signOut() {
        tokens.refreshToken()?.let { runCatching { apollo.mutation(LogoutMutation(it)).execute() } }
        tokens.clear()
        sessionState.signedOut()
    }

    /** A sign-in step plus the tokens it issued, if any. Tokens stop at [persist]; screens never see them. */
    private data class Issued(val step: SignInStep, val access: String? = null, val refresh: String? = null)

    @Suppress("LongParameterList")
    private fun step(
        access: String?, refresh: String?, user: SessionUser?, passwordToken: String?, mfaToken: String?,
        mfaRequired: Boolean, enrol: Boolean, passwordChange: Boolean,
    ): Issued = when {
        passwordChange && passwordToken != null -> Issued(SignInStep.NeedsPasswordChange(passwordToken))
        enrol && mfaToken != null -> Issued(SignInStep.NeedsMfaEnrolment(mfaToken))
        mfaRequired && mfaToken != null -> Issued(SignInStep.NeedsMfa(mfaToken))
        access != null && refresh != null && user != null -> Issued(SignInStep.SignedIn(user.toDomain()), access, refresh)
        else -> error("incomplete sign-in response")
    }

    private suspend fun Outcome<Issued>.persist(): Outcome<SignInStep> = when (this) {
        is Outcome.Failure -> this
        is Outcome.Success -> {
            val access = value.access
            val refresh = value.refresh
            if (access != null && refresh != null) {
                tokens.save(access, refresh)
                sessionState.signedIn()
            }
            Outcome.Success(value.step)
        }
    }
}

@Singleton
internal class GraphqlHomeRepository @Inject constructor(private val apollo: ApolloClient) : HomeRepository {
    override suspend fun home(): Outcome<Home> = apollo.query(HomeQuery()).execute().toOutcome { d ->
        val s = d.dashboardStats
        Home(
            summary = DashboardSummary(s.upcomingMeetings, s.pendingVotes, s.openActionItems, s.overdueActionItems,
                s.unreadPapers, s.pendingAttestations, s.unreadNotifications),
            nextMeetings = d.meetings.map { it.meetingRow.toDomain() }.take(5),
            pendingVotes = d.pendingVotes.map { it.resolutionRow.toDomain() },
            actionItems = d.myActionItems.map { it.toDomain() },
        )
    }
}

@Singleton
internal class GraphqlMeetingRepository @Inject constructor(private val apollo: ApolloClient) : MeetingRepository {
    override suspend fun meetings(upcoming: Boolean): Outcome<List<MeetingSummary>> =
        apollo.query(MeetingListQuery(upcoming)).execute().toOutcome { d -> d.meetings.map { it.meetingRow.toDomain() } }

    override suspend fun meeting(id: MeetingId): Outcome<MeetingDetail> =
        apollo.query(MeetingDetailQuery(id.value)).execute().toOutcome { d ->
            val m = d.meeting
            MeetingDetail(
                summary = m.meetingRow.toDomain(),
                endsAt = parseInstant(m.endsAt),
                quorumPercent = m.board.quorumPercent,
                quorumConfirmed = m.quorumConfirmed,
                agenda = m.agenda.map { item ->
                    AgendaItem(
                        id = item.id,
                        number = item.number,
                        title = item.title,
                        itemType = item.itemType.rawValue,
                        presenterName = item.presenter?.fullName,
                        isConfidential = item.isConfidential,
                        papers = item.documents.map { doc ->
                            Paper(DocumentId(doc.id), doc.title, doc.currentVersion?.fileName, doc.readByMe, doc.canDownload)
                        },
                    )
                },
            )
        }

    override suspend fun rsvp(id: MeetingId, response: Rsvp, mode: AttendanceMode, apologyNote: String): Outcome<Unit> =
        apollo.mutation(RsvpMutation(id.value, response.name, mode.name, apologyNote)).execute().toOutcome { }
}

@Singleton
internal class GraphqlPaperRepository @Inject constructor(
    private val apollo: ApolloClient,
    private val http: OkHttpClient,
) : PaperRepository {
    override suspend fun openLink(id: DocumentId): Outcome<PaperLink> =
        apollo.mutation(PaperLinkMutation(id.value)).execute().toOutcome { d ->
            PaperLink(d.documentLink.url, d.documentLink.expiresInSeconds, d.documentLink.watermarked)
        }

    override suspend fun fetch(id: DocumentId): Outcome<PaperFile> {
        val link = when (val o = openLink(id)) {
            is Outcome.Failure -> return o
            is Outcome.Success -> o.value
        }
        if (!link.url.startsWith("https://")) return Outcome.Failure(AppError.InsecureConnection)
        return withContext(Dispatchers.IO) {
            runCatching {
                // Pre-signed storage URL: no Authorization header, so the bearer token never reaches storage.
                http.newCall(Request.Builder().url(link.url).get().build()).execute().use { res ->
                    val body = res.body
                    when {
                        !res.isSuccessful -> Outcome.Failure(AppError.Unexpected)
                        body.contentLength() > PaperRepository.MAX_PAPER_BYTES -> Outcome.Failure(AppError.Unexpected)
                        else -> Outcome.Success(
                            PaperFile(body.bytes(), body.contentType()?.toString() ?: "application/octet-stream"),
                        )
                    }
                }
            }.getOrElse { Outcome.Failure(ErrorMapper.fromException(it)) }
        }
    }
}

@Singleton
internal class GraphqlResolutionRepository @Inject constructor(private val apollo: ApolloClient) : ResolutionRepository {
    override suspend fun resolution(id: ResolutionId): Outcome<ResolutionDetail> =
        apollo.query(ResolutionDetailQuery(id.value)).execute().toOutcome { d ->
            val r = d.resolution
            ResolutionDetail(
                summary = r.resolutionRow.toDomain(),
                body = r.body,
                method = r.method.rawValue,
                status = r.status.rawValue,
                secretBallot = r.secretBallot,
                canVote = r.canVote,
                myVote = r.myVote?.let { v ->
                    parseInstant(v.castAt)?.let { MyVote(voteChoice(v.choice.rawValue), it, v.receiptHash) }
                },
                tally = r.tally?.let { Tally(it.eligible, it.votesFor + it.against + it.abstain) },
                supportingPaperIds = r.supportingDocuments.map { DocumentId(it.id) },
            )
        }

    override suspend fun castVote(id: ResolutionId, choice: VoteChoice, comment: String): Outcome<MyVote> =
        apollo.mutation(CastVoteMutation(id.value, choice.name, comment.trim())).execute().toOutcome { d ->
            val v = d.castVote
            MyVote(voteChoice(v.choice.rawValue), parseInstant(v.castAt) ?: java.time.Instant.now(), v.receiptHash)
        }
}

@Module
@InstallIn(SingletonComponent::class)
internal abstract class DataBindings {
    @Binds abstract fun auth(impl: GraphqlAuthRepository): AuthRepository
    @Binds abstract fun home(impl: GraphqlHomeRepository): HomeRepository
    @Binds abstract fun meetings(impl: GraphqlMeetingRepository): MeetingRepository
    @Binds abstract fun papers(impl: GraphqlPaperRepository): PaperRepository
    @Binds abstract fun resolutions(impl: GraphqlResolutionRepository): ResolutionRepository
}
