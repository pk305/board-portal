import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** user | director type */
export type AccountsUserDirectorTypeEnum =
  /** Executive */
  | 'ED'
  /** Independent non-executive */
  | 'INED'
  /** Not a director */
  | 'NA'
  /** Non-executive */
  | 'NED';

/** document | classification */
export type DocumentsDocumentClassificationEnum =
  /** Confidential */
  | 'CONFIDENTIAL'
  /** Internal */
  | 'INTERNAL'
  /** Public */
  | 'PUBLIC'
  /** Strictly confidential (board only) */
  | 'RESTRICTED';

/** document | doc type */
export type DocumentsDocumentDocTypeEnum =
  /** Actuarial report */
  | 'ACTUARIAL_REPORT'
  /** Internal / external audit report */
  | 'AUDIT_REPORT'
  /** Consolidated board pack */
  | 'BOARD_PACK'
  /** Board paper */
  | 'BOARD_PAPER'
  /** Board / committee charter */
  | 'CHARTER'
  /** Financial statements / management accounts */
  | 'FINANCIAL_STATEMENT'
  /** Director induction material */
  | 'INDUCTION'
  /** Signed minutes */
  | 'MINUTES'
  /** Other */
  | 'OTHER'
  /** Policy */
  | 'POLICY'
  /** Regulatory return */
  | 'REGULATORY_RETURN'
  /** Reinsurance placement slip / contract */
  | 'REINSURANCE_TREATY'
  /** Signed resolution */
  | 'RESOLUTION'
  /** Risk report */
  | 'RISK_REPORT';

/** board membership | position */
export type EntitiesBoardMembershipPositionEnum =
  /** Chair */
  | 'CHAIR'
  /** Standing invitee */
  | 'INVITEE'
  /** Member */
  | 'MEMBER'
  /** Secretary */
  | 'SECRETARY'
  /** Vice chair */
  | 'VICE_CHAIR';

/** action item | status */
export type MeetingsActionItemStatusEnum =
  /** Cancelled */
  | 'CANCELLED'
  /** Done */
  | 'DONE'
  /** In Progress */
  | 'IN_PROGRESS'
  /** Open */
  | 'OPEN'
  /** Overdue */
  | 'OVERDUE';

/** agenda item | item type */
export type MeetingsAgendaItemItemTypeEnum =
  /** For approval / decision */
  | 'DECISION'
  /** For discussion */
  | 'DISCUSSION'
  /** For information */
  | 'INFORMATION'
  /** For noting */
  | 'NOTING'
  /** Procedural */
  | 'PROCEDURAL';

/** attendance | mode */
export type MeetingsAttendanceModeEnum =
  /** In Person */
  | 'IN_PERSON'
  /** Virtual */
  | 'VIRTUAL';

/** attendance | rsvp */
export type MeetingsAttendanceRsvpEnum =
  /** Accepted */
  | 'ACCEPTED'
  /** Declined */
  | 'DECLINED'
  /** Pending */
  | 'PENDING'
  /** Tentative */
  | 'TENTATIVE';

/** meeting | classification */
export type MeetingsMeetingClassificationEnum =
  /** Confidential */
  | 'CONFIDENTIAL'
  /** Internal */
  | 'INTERNAL'
  /** Public */
  | 'PUBLIC'
  /** Strictly confidential (board only) */
  | 'RESTRICTED';

/** meeting | meeting type */
export type MeetingsMeetingMeetingTypeEnum =
  /** Annual general meeting */
  | 'AGM'
  /** Committee meeting */
  | 'COMMITTEE'
  /** Extraordinary general meeting */
  | 'EGM'
  /** In-camera session */
  | 'IN_CAMERA'
  /** Ordinary board meeting */
  | 'ORDINARY'
  /** Special board meeting */
  | 'SPECIAL'
  /** Strategy retreat */
  | 'STRATEGY';

/** meeting | status */
export type MeetingsMeetingStatusEnum =
  /** Cancelled */
  | 'CANCELLED'
  /** Concluded */
  | 'CONCLUDED'
  /** Draft */
  | 'DRAFT'
  /** In progress */
  | 'IN_PROGRESS'
  /** Minutes approved */
  | 'MINUTES_APPROVED'
  /** Board pack published */
  | 'PACK_PUBLISHED'
  /** Scheduled */
  | 'SCHEDULED';

/** minutes | status */
export type MeetingsMinutesStatusEnum =
  /** Approved & signed */
  | 'APPROVED'
  /** With chair for review */
  | 'CHAIR_REVIEW'
  /** Circulated to members */
  | 'CIRCULATED'
  /** Draft */
  | 'DRAFT';

export type MeetingsQueryVariables = Exact<{
  boardId?: string | number | null | undefined;
  upcoming?: boolean | null | undefined;
}>;


export type MeetingsQuery = { meetings: Array<{ id: string, reference: string, title: string, meetingType: Types.MeetingsMeetingMeetingTypeEnum, status: Types.MeetingsMeetingStatusEnum, startsAt: string, endsAt: string, location: string, virtualLink: string, myRsvp: string | null, board: { id: string, name: string, kind: string, entity: { id: string, shortName: string, name: string } } }> };

export type MeetingDetailQueryVariables = Exact<{
  id: string | number;
}>;


export type MeetingDetailQuery = { meeting: { id: string, reference: string, title: string, meetingType: Types.MeetingsMeetingMeetingTypeEnum, status: Types.MeetingsMeetingStatusEnum, startsAt: string, endsAt: string, location: string, virtualLink: string, classification: Types.MeetingsMeetingClassificationEnum, packPublishedAt: string | null, latePublicationReason: string, packPublicationLate: boolean, latePackPolicy: string, canManage: boolean, canPublishPack: boolean, canEditAgenda: boolean, canRecordAttendance: boolean, nextStatuses: Array<string>, quorumConfirmed: boolean, myRsvp: string | null, board: { id: string, name: string, quorumPercent: number, members: Array<{ id: string, position: Types.EntitiesBoardMembershipPositionEnum, isVoting: boolean, user: { id: string, fullName: string } }> }, agenda: Array<{ id: string, order: number, number: string, title: string, description: string, itemType: Types.MeetingsAgendaItemItemTypeEnum, durationMinutes: number, isConfidential: boolean, presenter: { id: string, fullName: string } | null, documents: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum, classification: Types.DocumentsDocumentClassificationEnum, readByMe: boolean, canDownload: boolean, currentVersion: { id: string, versionNumber: number, fileName: string, sizeBytes: number } | null }>, children: Array<{ id: string, order: number, number: string, title: string, description: string, itemType: Types.MeetingsAgendaItemItemTypeEnum, durationMinutes: number, isConfidential: boolean, presenter: { id: string, fullName: string } | null }> }>, attendance: Array<{ id: string, rsvp: Types.MeetingsAttendanceRsvpEnum, mode: Types.MeetingsAttendanceModeEnum, attended: boolean | null, apologyNote: string, isGuest: boolean, user: { id: string, fullName: string, initials: string, title: string } }>, minutes: { id: string, status: Types.MeetingsMinutesStatusEnum, version: number, content: string, approvedAt: string | null, updatedAt: string, nextStatuses: Array<string>, canEdit: boolean, needsEscalatedApproval: boolean, pendingApproval: { id: string, actionTitle: string, submittedAt: string, makerName: string } | null, draftedBy: { id: string, fullName: string } | null, approvedBy: { id: string, fullName: string } | null } | null, actionItems: Array<{ id: string, title: string, dueDate: string, status: Types.MeetingsActionItemStatusEnum, owner: { id: string, fullName: string } }> } };

export type MyBoardsQueryVariables = Exact<{ [key: string]: never; }>;


export type MyBoardsQuery = { myBoards: Array<{ id: string, name: string, kind: string, entity: { id: string, name: string, shortName: string }, members: Array<{ id: string, position: Types.EntitiesBoardMembershipPositionEnum, user: { id: string, fullName: string, initials: string, directorType: Types.AccountsUserDirectorTypeEnum } }> }> };


export const MeetingsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Meetings"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"upcoming"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"Boolean"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"meetings"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"boardId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}}},{"kind":"Argument","name":{"kind":"Name","value":"upcoming"},"value":{"kind":"Variable","name":{"kind":"Name","value":"upcoming"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"reference"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"meetingType"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"startsAt"}},{"kind":"Field","name":{"kind":"Name","value":"endsAt"}},{"kind":"Field","name":{"kind":"Name","value":"location"}},{"kind":"Field","name":{"kind":"Name","value":"virtualLink"}},{"kind":"Field","name":{"kind":"Name","value":"myRsvp"}},{"kind":"Field","name":{"kind":"Name","value":"board"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}}]}}]}}]}}]} as unknown as DocumentNode<MeetingsQuery, MeetingsQueryVariables>;
export const MeetingDetailDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"MeetingDetail"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"meeting"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"reference"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"meetingType"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"startsAt"}},{"kind":"Field","name":{"kind":"Name","value":"endsAt"}},{"kind":"Field","name":{"kind":"Name","value":"location"}},{"kind":"Field","name":{"kind":"Name","value":"virtualLink"}},{"kind":"Field","name":{"kind":"Name","value":"classification"}},{"kind":"Field","name":{"kind":"Name","value":"packPublishedAt"}},{"kind":"Field","name":{"kind":"Name","value":"latePublicationReason"}},{"kind":"Field","name":{"kind":"Name","value":"packPublicationLate"}},{"kind":"Field","name":{"kind":"Name","value":"latePackPolicy"}},{"kind":"Field","name":{"kind":"Name","value":"canManage"}},{"kind":"Field","name":{"kind":"Name","value":"canPublishPack"}},{"kind":"Field","name":{"kind":"Name","value":"canEditAgenda"}},{"kind":"Field","name":{"kind":"Name","value":"canRecordAttendance"}},{"kind":"Field","name":{"kind":"Name","value":"nextStatuses"}},{"kind":"Field","name":{"kind":"Name","value":"quorumConfirmed"}},{"kind":"Field","name":{"kind":"Name","value":"myRsvp"}},{"kind":"Field","name":{"kind":"Name","value":"board"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"quorumPercent"}},{"kind":"Field","name":{"kind":"Name","value":"members"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"position"}},{"kind":"Field","name":{"kind":"Name","value":"isVoting"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"agenda"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"order"}},{"kind":"Field","name":{"kind":"Name","value":"number"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"itemType"}},{"kind":"Field","name":{"kind":"Name","value":"durationMinutes"}},{"kind":"Field","name":{"kind":"Name","value":"isConfidential"}},{"kind":"Field","name":{"kind":"Name","value":"presenter"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"documents"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}},{"kind":"Field","name":{"kind":"Name","value":"classification"}},{"kind":"Field","name":{"kind":"Name","value":"readByMe"}},{"kind":"Field","name":{"kind":"Name","value":"canDownload"}},{"kind":"Field","name":{"kind":"Name","value":"currentVersion"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"versionNumber"}},{"kind":"Field","name":{"kind":"Name","value":"fileName"}},{"kind":"Field","name":{"kind":"Name","value":"sizeBytes"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"children"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"order"}},{"kind":"Field","name":{"kind":"Name","value":"number"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"itemType"}},{"kind":"Field","name":{"kind":"Name","value":"durationMinutes"}},{"kind":"Field","name":{"kind":"Name","value":"isConfidential"}},{"kind":"Field","name":{"kind":"Name","value":"presenter"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"attendance"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"rsvp"}},{"kind":"Field","name":{"kind":"Name","value":"mode"}},{"kind":"Field","name":{"kind":"Name","value":"attended"}},{"kind":"Field","name":{"kind":"Name","value":"apologyNote"}},{"kind":"Field","name":{"kind":"Name","value":"isGuest"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"initials"}},{"kind":"Field","name":{"kind":"Name","value":"title"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"minutes"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"version"}},{"kind":"Field","name":{"kind":"Name","value":"content"}},{"kind":"Field","name":{"kind":"Name","value":"approvedAt"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}},{"kind":"Field","name":{"kind":"Name","value":"nextStatuses"}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"needsEscalatedApproval"}},{"kind":"Field","name":{"kind":"Name","value":"pendingApproval"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"actionTitle"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"makerName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"draftedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"approvedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"actionItems"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"dueDate"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"owner"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}}]}}]} as unknown as DocumentNode<MeetingDetailQuery, MeetingDetailQueryVariables>;
export const MyBoardsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"MyBoards"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"myBoards"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"members"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"position"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"initials"}},{"kind":"Field","name":{"kind":"Name","value":"directorType"}}]}}]}}]}}]}}]} as unknown as DocumentNode<MyBoardsQuery, MyBoardsQueryVariables>;