package ke.co.acentria.boardportal.core.model

import java.time.Instant
import java.time.LocalDate

/*
 * Domain types. They mirror what a screen needs, not the GraphQL schema: repositories map
 * generated Apollo models into these, so a schema change touches one mapper, not every screen.
 * Classification follows the API (document 02): PUBLIC, INTERNAL, CONFIDENTIAL, RESTRICTED.
 */

@JvmInline value class UserId(val value: String)
@JvmInline value class MeetingId(val value: String)
@JvmInline value class DocumentId(val value: String)
@JvmInline value class ResolutionId(val value: String)

enum class Role { SUPER_ADMIN, COMPANY_SECRETARY, CHAIR, DIRECTOR, EXECUTIVE, AUDITOR, OBSERVER, UNKNOWN }

data class User(
    val id: UserId,
    val email: String,
    val fullName: String,
    val firstName: String,
    val initials: String,
    val role: Role,
    val title: String?,
)

data class DashboardSummary(
    val upcomingMeetings: Int,
    val pendingVotes: Int,
    val openActionItems: Int,
    val overdueActionItems: Int,
    val unreadPapers: Int,
    val pendingAttestations: Int,
    val unreadNotifications: Int,
)

enum class Rsvp { PENDING, ACCEPTED, TENTATIVE, DECLINED }

enum class AttendanceMode { IN_PERSON, VIRTUAL }

data class MeetingSummary(
    val id: MeetingId,
    val title: String,
    val boardName: String,
    val startsAt: Instant,
    val location: String?,
    val status: String,
    val myRsvp: Rsvp,
    val packPublished: Boolean,
)

data class Paper(
    val id: DocumentId,
    val title: String,
    val fileName: String?,
    val readByMe: Boolean,
    val canDownload: Boolean,
)

data class AgendaItem(
    val id: String,
    val number: String,
    val title: String,
    val itemType: String,
    val presenterName: String?,
    val isConfidential: Boolean,
    val papers: List<Paper>,
)

data class MeetingDetail(
    val summary: MeetingSummary,
    val endsAt: Instant?,
    val quorumPercent: Int,
    val quorumConfirmed: Boolean,
    val agenda: List<AgendaItem>,
)

/** A short-lived link to a watermarked paper (two minutes, document 04). Never cached. */
data class PaperLink(val url: String, val expiresInSeconds: Int, val watermarked: Boolean)

enum class VoteChoice { FOR, AGAINST, ABSTAIN }

data class ResolutionSummary(
    val id: ResolutionId,
    val reference: String,
    val title: String,
    val boardName: String,
    val closesAt: Instant?,
)

data class Tally(val eligible: Int, val votesCast: Int)

data class MyVote(val choice: VoteChoice, val castAt: Instant, val receipt: String)

data class ResolutionDetail(
    val summary: ResolutionSummary,
    val body: String,
    val method: String,
    val status: String,
    val secretBallot: Boolean,
    val canVote: Boolean,
    val myVote: MyVote?,
    val tally: Tally?,
    val supportingPaperIds: List<DocumentId>,
)

data class ActionItem(val id: String, val title: String, val dueDate: LocalDate?, val status: String)

data class Home(
    val summary: DashboardSummary,
    val nextMeetings: List<MeetingSummary>,
    val pendingVotes: List<ResolutionSummary>,
    val actionItems: List<ActionItem>,
)
