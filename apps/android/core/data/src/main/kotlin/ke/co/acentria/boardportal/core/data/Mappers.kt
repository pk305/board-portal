package ke.co.acentria.boardportal.core.data

import ke.co.acentria.boardportal.core.model.ActionItem
import ke.co.acentria.boardportal.core.model.MeetingId
import ke.co.acentria.boardportal.core.model.MeetingSummary
import ke.co.acentria.boardportal.core.model.ResolutionId
import ke.co.acentria.boardportal.core.model.ResolutionSummary
import ke.co.acentria.boardportal.core.model.Role
import ke.co.acentria.boardportal.core.model.Rsvp
import ke.co.acentria.boardportal.core.model.User
import ke.co.acentria.boardportal.core.model.UserId
import ke.co.acentria.boardportal.core.model.VoteChoice
import ke.co.acentria.boardportal.core.network.graphql.HomeQuery
import ke.co.acentria.boardportal.core.network.graphql.fragment.MeetingRow
import ke.co.acentria.boardportal.core.network.graphql.fragment.ResolutionRow
import ke.co.acentria.boardportal.core.network.graphql.fragment.SessionUser
import java.time.Instant
import java.time.LocalDate
import java.time.OffsetDateTime

/* GraphQL -> domain. The single place that knows field names and scalar formats. */

internal fun parseInstant(value: String?): Instant? = value?.let { OffsetDateTime.parse(it).toInstant() }

internal fun parseDate(value: String?): LocalDate? = value?.let(LocalDate::parse)

internal fun SessionUser.toDomain() = User(
    id = UserId(id),
    email = email,
    fullName = fullName,
    firstName = firstName,
    initials = initials,
    role = runCatching { Role.valueOf(role.rawValue) }.getOrDefault(Role.UNKNOWN),
    title = title.ifBlank { null },
)

internal fun MeetingRow.toDomain() = MeetingSummary(
    id = MeetingId(id),
    title = title,
    boardName = board.name,
    startsAt = requireNotNull(parseInstant(startsAt)),
    location = location.ifBlank { null },
    status = status.rawValue,
    myRsvp = myRsvp?.let { runCatching { Rsvp.valueOf(it) }.getOrNull() } ?: Rsvp.PENDING,
    packPublished = packPublishedAt != null,
)

internal fun ResolutionRow.toDomain() = ResolutionSummary(
    id = ResolutionId(id),
    reference = reference,
    title = title,
    boardName = boardName,
    closesAt = parseInstant(closesAt),
)

internal fun HomeQuery.MyActionItem.toDomain() = ActionItem(
    id = id,
    title = title,
    dueDate = parseDate(dueDate),
    status = status.rawValue,
)

internal fun voteChoice(raw: String): VoteChoice = VoteChoice.valueOf(raw)
