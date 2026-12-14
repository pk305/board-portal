export type Maybe<T> = T | null;
export type InputMaybe<T> = Maybe<T>;
/** All built-in and custom scalars, mapped to their actual values */
export type Scalars = {
  ID: { input: string; output: string; }
  String: { input: string; output: string; }
  Boolean: { input: boolean; output: boolean; }
  Int: { input: number; output: number; }
  Float: { input: number; output: number; }
  /** Date (isoformat) */
  Date: { input: string; output: string; }
  /** Date with time (isoformat) */
  DateTime: { input: string; output: string; }
  /** Decimal (fixed-point) */
  Decimal: { input: string; output: string; }
  /** The `JSON` scalar type represents JSON values as specified by [ECMA-404](https://ecma-international.org/wp-content/uploads/ECMA-404_2nd_edition_december_2017.pdf). */
  JSON: { input: Record<string, unknown>; output: Record<string, unknown>; }
  UUID: { input: string; output: string; }
};

/** login event | outcome */
export enum AccountsLoginEventOutcomeEnum {
  /** Bad Mfa */
  BadMfa = 'BAD_MFA',
  /** Bad Password */
  BadPassword = 'BAD_PASSWORD',
  /** Inactive */
  Inactive = 'INACTIVE',
  /** Locked */
  Locked = 'LOCKED',
  /** Success */
  Success = 'SUCCESS'
}

/** user | director type */
export enum AccountsUserDirectorTypeEnum {
  /** Executive */
  Ed = 'ED',
  /** Independent non-executive */
  Ined = 'INED',
  /** Not a director */
  Na = 'NA',
  /** Non-executive */
  Ned = 'NED'
}

/** user | role */
export enum AccountsUserRoleEnum {
  /** Auditor */
  Auditor = 'AUDITOR',
  /** Board chair */
  Chair = 'CHAIR',
  /** Company secretary */
  CompanySecretary = 'COMPANY_SECRETARY',
  /** Director */
  Director = 'DIRECTOR',
  /** Executive / management */
  Executive = 'EXECUTIVE',
  /** Observer */
  Observer = 'OBSERVER',
  /** System administrator */
  SuperAdmin = 'SUPER_ADMIN'
}

export type ActionItemInput = {
  agendaItemId?: InputMaybe<Scalars['ID']['input']>;
  description?: Scalars['String']['input'];
  dueDate: Scalars['Date']['input'];
  meetingId: Scalars['ID']['input'];
  ownerId: Scalars['ID']['input'];
  title: Scalars['String']['input'];
};

/** ActionItem(id, created_at, updated_at, created_by, meeting, agenda_item, title, description, owner, due_date, status, completed_at, update_note) */
export type ActionItemType = {
  __typename?: 'ActionItemType';
  completedAt?: Maybe<Scalars['DateTime']['output']>;
  description: Scalars['String']['output'];
  dueDate: Scalars['Date']['output'];
  id: Scalars['UUID']['output'];
  meetingId: Scalars['ID']['output'];
  owner: UserType;
  status: MeetingsActionItemStatusEnum;
  title: Scalars['String']['output'];
  updateNote: Scalars['String']['output'];
};

export type AgendaItemInput = {
  description?: Scalars['String']['input'];
  durationMinutes?: Scalars['Int']['input'];
  isConfidential?: Scalars['Boolean']['input'];
  itemType?: Scalars['String']['input'];
  meetingId: Scalars['ID']['input'];
  number?: Scalars['String']['input'];
  order?: Scalars['Int']['input'];
  parentId?: InputMaybe<Scalars['ID']['input']>;
  presenterId?: InputMaybe<Scalars['ID']['input']>;
  title: Scalars['String']['input'];
};

/** AgendaItem(id, created_at, updated_at, created_by, meeting, parent, order, number, title, description, item_type, presenter, duration_minutes, is_confidential) */
export type AgendaItemType = {
  __typename?: 'AgendaItemType';
  children: Array<AgendaItemType>;
  description: Scalars['String']['output'];
  documents: Array<DocumentType>;
  durationMinutes: Scalars['Int']['output'];
  id: Scalars['UUID']['output'];
  /** Restricted to voting members only */
  isConfidential: Scalars['Boolean']['output'];
  itemType: MeetingsAgendaItemItemTypeEnum;
  /** Display number, e.g. 4.2 */
  number: Scalars['String']['output'];
  order: Scalars['Int']['output'];
  presenter?: Maybe<UserType>;
  title: Scalars['String']['output'];
};

/** Director's notes on a paper. Private by default. */
export type AnnotationType = {
  __typename?: 'AnnotationType';
  /** Only the author may delete a note. */
  canDelete: Scalars['Boolean']['output'];
  createdAt: Scalars['DateTime']['output'];
  highlightedText: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  note: Scalars['String']['output'];
  page: Scalars['Int']['output'];
  sharedWithBoard: Scalars['Boolean']['output'];
  user: UserType;
  x?: Maybe<Scalars['Float']['output']>;
  y?: Maybe<Scalars['Float']['output']>;
};

export type AnswerInput = {
  questionId: Scalars['ID']['input'];
  rating?: InputMaybe<Scalars['Int']['input']>;
  text?: Scalars['String']['input'];
};

export type ApprovalChange = {
  __typename?: 'ApprovalChange';
  label: Scalars['String']['output'];
  new?: Maybe<Scalars['String']['output']>;
  old?: Maybe<Scalars['String']['output']>;
};

export type ApprovalDecisionResult = {
  __typename?: 'ApprovalDecisionResult';
  message?: Maybe<Scalars['String']['output']>;
  /** Shown once to the approving checker (MC1 create user, MC2 password reset); never stored. */
  oneTimePassword?: Maybe<Scalars['String']['output']>;
  request: ApprovalRequestType;
};

export type ApprovalInboxItem = {
  __typename?: 'ApprovalInboxItem';
  ageWorkingDays: Scalars['Int']['output'];
  boardName?: Maybe<Scalars['String']['output']>;
  escalated: Scalars['Boolean']['output'];
  key: Scalars['String']['output'];
  kind: Scalars['String']['output'];
  link: Scalars['String']['output'];
  makerName?: Maybe<Scalars['String']['output']>;
  requestId?: Maybe<Scalars['ID']['output']>;
  title: Scalars['String']['output'];
  waitingSince: Scalars['DateTime']['output'];
};

export type ApprovalRequestType = {
  __typename?: 'ApprovalRequestType';
  action: Scalars['String']['output'];
  actionTitle: Scalars['String']['output'];
  /** Working days since submission (MC-R8). */
  ageWorkingDays: Scalars['Int']['output'];
  boardName?: Maybe<Scalars['String']['output']>;
  canApprove: Scalars['Boolean']['output'];
  /** Maker may submit a new version (MC-R5). */
  canResubmit: Scalars['Boolean']['output'];
  canWithdraw: Scalars['Boolean']['output'];
  /** Why the viewer cannot approve, if they cannot. */
  cannotApproveReason?: Maybe<Scalars['String']['output']>;
  /** Old and new values side by side (MC-R3). */
  changes: Array<ApprovalChange>;
  checker?: Maybe<UserType>;
  /** People who may check this request now (never the maker). */
  checkers: Array<UserType>;
  decidedAt?: Maybe<Scalars['DateTime']['output']>;
  decisionReason: Scalars['String']['output'];
  /** What happens on approval, in plain language. */
  effectNote: Scalars['String']['output'];
  escalatedAt?: Maybe<Scalars['DateTime']['output']>;
  escalatedTo?: Maybe<UserType>;
  id: Scalars['ID']['output'];
  maker: UserType;
  previousId?: Maybe<Scalars['ID']['output']>;
  reason: Scalars['String']['output'];
  /** True when no one is named for this action and it went to the GCS / Group CEO (MC-R7). */
  routedToFallback: Scalars['Boolean']['output'];
  rule: Scalars['String']['output'];
  status: Scalars['String']['output'];
  statusLabel: Scalars['String']['output'];
  submittedAt: Scalars['DateTime']['output'];
  /** Supporting papers the viewer may open (need-to-know filter applies). */
  supportingDocuments: Array<DocumentType>;
  targetId?: Maybe<Scalars['String']['output']>;
  targetLabel: Scalars['String']['output'];
  targetType: Scalars['String']['output'];
  version: Scalars['Int']['output'];
};

/** Attendance(id, created_at, updated_at, created_by, meeting, user, rsvp, mode, attended, apology_note, is_guest) */
export type AttendanceType = {
  __typename?: 'AttendanceType';
  apologyNote: Scalars['String']['output'];
  /** Recorded by the secretary at the meeting */
  attended?: Maybe<Scalars['Boolean']['output']>;
  id: Scalars['UUID']['output'];
  isGuest: Scalars['Boolean']['output'];
  mode: MeetingsAttendanceModeEnum;
  rsvp: MeetingsAttendanceRsvpEnum;
  user: UserType;
};

export type AuditChainStatus = {
  __typename?: 'AuditChainStatus';
  checkedAt: Scalars['DateTime']['output'];
  firstBrokenId?: Maybe<Scalars['Int']['output']>;
  ok: Scalars['Boolean']['output'];
  recordsChecked: Scalars['Int']['output'];
  scheduled: Scalars['Boolean']['output'];
};

export type AuditLogPage = {
  __typename?: 'AuditLogPage';
  items: Array<AuditLogType>;
  pageInfo: PageInfo;
};

/**
 * Append-only, hash-chained audit trail.
 *
 * ISO/IEC 27001:2022 A.8.15 (logging) and A.5.28 (collection of evidence).
 * Each record stores the SHA-256 of the previous record, so any edit or
 * deletion breaks the chain and is detected by `verify_chain()`.
 */
export type AuditLogType = {
  __typename?: 'AuditLogType';
  action: Scalars['String']['output'];
  actorEmail: Scalars['String']['output'];
  at: Scalars['DateTime']['output'];
  hash: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  ipAddress?: Maybe<Scalars['String']['output']>;
  metadata: Scalars['JSON']['output'];
  objectId: Scalars['String']['output'];
  objectRepr: Scalars['String']['output'];
  objectType: Scalars['String']['output'];
};

export type AuthPayload = {
  __typename?: 'AuthPayload';
  accessToken?: Maybe<Scalars['String']['output']>;
  mfaEnrolmentRequired: Scalars['Boolean']['output'];
  mfaRequired: Scalars['Boolean']['output'];
  mfaToken?: Maybe<Scalars['String']['output']>;
  passwordChangeRequired: Scalars['Boolean']['output'];
  passwordChangeToken?: Maybe<Scalars['String']['output']>;
  refreshToken?: Maybe<Scalars['String']['output']>;
  user?: Maybe<UserType>;
};

export type BoardInput = {
  entityId: Scalars['ID']['input'];
  kind?: Scalars['String']['input'];
  mandate?: Scalars['String']['input'];
  name: Scalars['String']['input'];
  parentBoardId?: InputMaybe<Scalars['ID']['input']>;
  quorumPercent?: Scalars['Int']['input'];
};

/** BoardMembership(id, created_at, updated_at, created_by, board, user, position, is_voting, start_date, end_date, appointment_reference, regulator_approved_on) */
export type BoardMembershipType = {
  __typename?: 'BoardMembershipType';
  /** Resolution / regulator approval ref */
  appointmentReference: Scalars['String']['output'];
  boardId: Scalars['ID']['output'];
  endDate?: Maybe<Scalars['Date']['output']>;
  id: Scalars['UUID']['output'];
  isCurrent: Scalars['Boolean']['output'];
  isVoting: Scalars['Boolean']['output'];
  /** MC3 changes to this seat awaiting a checker (board secretariat only). */
  pendingApprovals: Array<PendingApproval>;
  position: EntitiesBoardMembershipPositionEnum;
  regulatorApprovedOn?: Maybe<Scalars['Date']['output']>;
  startDate: Scalars['Date']['output'];
  user: UserType;
};

/** A main board or a board committee. */
export type BoardType = {
  __typename?: 'BoardType';
  /** Whether the viewer holds the chair or secretary seat (manages the board) */
  canManage: Scalars['Boolean']['output'];
  /** Whether the viewer may propose appointments, seat changes and retirements (MC3) */
  canProposeMemberChanges: Scalars['Boolean']['output'];
  /** Committees of this board the viewer may see */
  committees: Array<BoardType>;
  entity: EntityType;
  id: Scalars['UUID']['output'];
  isActive: Scalars['Boolean']['output'];
  /** Code from the COMMITTEE_KIND list (core.ListOption) */
  kind: Scalars['String']['output'];
  kindLabel: Scalars['String']['output'];
  /** Summary of the terms of reference / charter */
  mandate: Scalars['String']['output'];
  /** Current seats; empty unless the viewer may see this board */
  members: Array<BoardMembershipType>;
  minMeetingsPerYear: Scalars['Int']['output'];
  name: Scalars['String']['output'];
  parentBoard?: Maybe<BoardType>;
  /** Appointments to this board awaiting a checker (MC3; board secretariat only) */
  pendingAppointments: Array<PendingApproval>;
  quorumPercent: Scalars['Int']['output'];
};

export type CapitalInput = {
  availableCapital: Scalars['Decimal']['input'];
  commentary?: Scalars['String']['input'];
  currency?: Scalars['String']['input'];
  entityId: Scalars['ID']['input'];
  measure?: Scalars['String']['input'];
  minimumRatioPercent?: Scalars['Decimal']['input'];
  periodEnd: Scalars['Date']['input'];
  requiredCapital: Scalars['Decimal']['input'];
};

/**
 * An entity's capital against its regulator's requirement for one period (M07-R4).
 *
 * The measure and minimum per entity are set under decision D1 (IRA for the brokers,
 * CMA for Acentria Investments).
 */
export type CapitalPositionType = {
  __typename?: 'CapitalPositionType';
  availableCapital: Scalars['Decimal']['output'];
  canConfirm: Scalars['Boolean']['output'];
  canReject: Scalars['Boolean']['output'];
  commentary: Scalars['String']['output'];
  compliant: Scalars['Boolean']['output'];
  /** DRAFT (awaiting confirmation), REJECTED (returned to the maker) or CONFIRMED */
  confirmationStatus: Scalars['String']['output'];
  confirmed: Scalars['Boolean']['output'];
  confirmedAt?: Maybe<Scalars['DateTime']['output']>;
  confirmedBy?: Maybe<UserType>;
  currency: Scalars['String']['output'];
  entity: EntityType;
  id: Scalars['UUID']['output'];
  /** e.g. IRA minimum capital, CMA liquid capital */
  measure: Scalars['String']['output'];
  minimumRatioPercent: Scalars['Decimal']['output'];
  periodEnd: Scalars['Date']['output'];
  ratioPercent: Scalars['Decimal']['output'];
  recordedAt: Scalars['DateTime']['output'];
  recordedBy?: Maybe<UserType>;
  rejectedAt?: Maybe<Scalars['DateTime']['output']>;
  rejectedBy?: Maybe<UserType>;
  rejectionReason: Scalars['String']['output'];
  /** Regulatory requirement */
  requiredCapital: Scalars['Decimal']['output'];
};

/** conflict declaration | kind */
export enum ComplianceConflictDeclarationKindEnum {
  /** Ad-hoc */
  AdHoc = 'AD_HOC',
  /** Specific agenda item */
  AgendaItem = 'AGENDA_ITEM',
  /** Annual general declaration */
  Annual = 'ANNUAL'
}

/** conflict declaration | nature */
export enum ComplianceConflictDeclarationNatureEnum {
  /** Client, broker, reinsurer or service provider */
  ClientOrIntermediary = 'CLIENT_OR_INTERMEDIARY',
  /** Other directorship */
  Directorship = 'DIRECTORSHIP',
  /** Financial interest */
  Financial = 'FINANCIAL',
  /** Other */
  Other = 'OTHER',
  /** Related party / family */
  RelatedParty = 'RELATED_PARTY'
}

/** conflict declaration | status */
export enum ComplianceConflictDeclarationStatusEnum {
  /** No longer applicable */
  Cleared = 'CLEARED',
  /** Declared */
  Declared = 'DECLARED',
  /** Noted - may participate */
  Noted = 'NOTED',
  /** Recused from item */
  Recused = 'RECUSED'
}

/** fit and proper assessment | status */
export enum ComplianceFitAndProperAssessmentStatusEnum {
  /** Approved */
  Approved = 'APPROVED',
  /** Expired */
  Expired = 'EXPIRED',
  /** Pending */
  Pending = 'PENDING',
  /** Rejected */
  Rejected = 'REJECTED',
  /** Submitted */
  Submitted = 'SUBMITTED'
}

/** gift register entry | direction */
export enum ComplianceGiftRegisterEntryDirectionEnum {
  /** Given */
  Given = 'GIVEN',
  /** Received */
  Received = 'RECEIVED'
}

/** policy | status */
export enum CompliancePolicyStatusEnum {
  /** Approved */
  Approved = 'APPROVED',
  /** Draft */
  Draft = 'DRAFT',
  /** Retired */
  Retired = 'RETIRED',
  /** Under Review */
  UnderReview = 'UNDER_REVIEW'
}

/** regulatory obligation | frequency */
export enum ComplianceRegulatoryObligationFrequencyEnum {
  /** Annual */
  Annual = 'ANNUAL',
  /** Monthly */
  Monthly = 'MONTHLY',
  /** One Off */
  OneOff = 'ONE_OFF',
  /** Quarterly */
  Quarterly = 'QUARTERLY',
  /** Semi Annual */
  SemiAnnual = 'SEMI_ANNUAL'
}

/** regulatory obligation | status */
export enum ComplianceRegulatoryObligationStatusEnum {
  /** In Progress */
  InProgress = 'IN_PROGRESS',
  /** Overdue */
  Overdue = 'OVERDUE',
  /** Submitted */
  Submitted = 'SUBMITTED',
  /** Upcoming */
  Upcoming = 'UPCOMING',
  /** Waived */
  Waived = 'WAIVED'
}

export type ComplianceSummary = {
  __typename?: 'ComplianceSummary';
  myTrainingHoursThisYear: Scalars['Decimal']['output'];
  obligationsDue30Days: Scalars['Int']['output'];
  obligationsOverdue: Scalars['Int']['output'];
  openConflicts: Scalars['Int']['output'];
  pendingAttestations: Scalars['Int']['output'];
  policiesDueForReview: Scalars['Int']['output'];
};

/** Declarations of interest - annual and per agenda item. */
export type ConflictDeclarationType = {
  __typename?: 'ConflictDeclarationType';
  agendaItemId?: Maybe<Scalars['ID']['output']>;
  canDecide: Scalars['Boolean']['output'];
  counterparty: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  description: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  kind: ComplianceConflictDeclarationKindEnum;
  nature: ComplianceConflictDeclarationNatureEnum;
  periodYear?: Maybe<Scalars['Int']['output']>;
  reviewedAt?: Maybe<Scalars['DateTime']['output']>;
  reviewedBy?: Maybe<UserType>;
  status: ComplianceConflictDeclarationStatusEnum;
  user: UserType;
};

export type ConflictInput = {
  agendaItemId?: InputMaybe<Scalars['ID']['input']>;
  boardId?: InputMaybe<Scalars['ID']['input']>;
  counterparty?: Scalars['String']['input'];
  description: Scalars['String']['input'];
  kind?: Scalars['String']['input'];
  nature?: Scalars['String']['input'];
};

export type CreateUserInput = {
  directorType?: Scalars['String']['input'];
  email: Scalars['String']['input'];
  firstName: Scalars['String']['input'];
  lastName: Scalars['String']['input'];
  phone?: Scalars['String']['input'];
  role: Scalars['String']['input'];
  title?: Scalars['String']['input'];
};

export type DashboardStats = {
  __typename?: 'DashboardStats';
  openActionItems: Scalars['Int']['output'];
  overdueActionItems: Scalars['Int']['output'];
  pendingAttestations: Scalars['Int']['output'];
  pendingVotes: Scalars['Int']['output'];
  unreadNotifications: Scalars['Int']['output'];
  unreadPapers: Scalars['Int']['output'];
  upcomingMeetings: Scalars['Int']['output'];
};

export type DesignationOption = {
  __typename?: 'DesignationOption';
  label: Scalars['String']['output'];
  value: Scalars['String']['output'];
};

/** Who opened/downloaded what - read receipts for the secretary (A.8.15). */
export type DocumentAccessLogType = {
  __typename?: 'DocumentAccessLogType';
  action: DocumentsDocumentAccessLogActionEnum;
  at: Scalars['DateTime']['output'];
  id: Scalars['ID']['output'];
  user: UserType;
};

export type DocumentInput = {
  agendaItemId?: InputMaybe<Scalars['ID']['input']>;
  allowDownload?: Scalars['Boolean']['input'];
  boardId?: InputMaybe<Scalars['ID']['input']>;
  classification?: Scalars['String']['input'];
  description?: Scalars['String']['input'];
  docType?: Scalars['String']['input'];
  file: FileInput;
  folderId?: InputMaybe<Scalars['ID']['input']>;
  meetingId?: InputMaybe<Scalars['ID']['input']>;
  retentionUntil?: InputMaybe<Scalars['Date']['input']>;
  title: Scalars['String']['input'];
  watermark?: Scalars['Boolean']['input'];
};

/** Document(id, created_at, updated_at, created_by, deleted_at, board, folder, meeting, agenda_item, title, description, doc_type, classification, author, current_version, allow_download, watermark, retention_until, legal_hold, disposal_approved_at, disposal_approved_by) */
export type DocumentType = {
  __typename?: 'DocumentType';
  agendaItemId?: Maybe<Scalars['ID']['output']>;
  /** If false, view-only in the secure viewer */
  allowDownload: Scalars['Boolean']['output'];
  author?: Maybe<UserType>;
  boardId?: Maybe<Scalars['ID']['output']>;
  boardName?: Maybe<Scalars['String']['output']>;
  /** May the viewer upload a new version of this document. */
  canAddVersion: Scalars['Boolean']['output'];
  /** M04-R7: may the viewer archive this record (manager, not under legal hold). */
  canArchive: Scalars['Boolean']['output'];
  canDownload: Scalars['Boolean']['output'];
  /** Records controls (archive, place a legal hold, request its removal). */
  canManageRecord: Scalars['Boolean']['output'];
  /** MC6 maker: may the viewer put this record forward for disposal. */
  canSubmitDisposal: Scalars['Boolean']['output'];
  /** M04: read receipts and access log (board chair/secretary; auditors). */
  canViewReadReceipts: Scalars['Boolean']['output'];
  classification: DocumentsDocumentClassificationEnum;
  createdAt: Scalars['DateTime']['output'];
  currentVersion?: Maybe<DocumentVersionType>;
  description: Scalars['String']['output'];
  /** MC6 request awaiting Group Legal, shown to the record's managers. */
  disposalApproval?: Maybe<PendingApproval>;
  disposalApprovedAt?: Maybe<Scalars['DateTime']['output']>;
  docType: DocumentsDocumentDocTypeEnum;
  folderId?: Maybe<Scalars['ID']['output']>;
  id: Scalars['UUID']['output'];
  legalHold: Scalars['Boolean']['output'];
  /** MC7 request awaiting Group Legal, shown to the record's managers. */
  legalHoldRemovalApproval?: Maybe<PendingApproval>;
  meetingId?: Maybe<Scalars['ID']['output']>;
  readByMe: Scalars['Boolean']['output'];
  /** Empty = retain permanently */
  retentionUntil?: Maybe<Scalars['Date']['output']>;
  title: Scalars['String']['output'];
  updatedAt: Scalars['DateTime']['output'];
  versions: Array<DocumentVersionType>;
  watermark: Scalars['Boolean']['output'];
};

/** DocumentVersion(id, created_at, updated_at, created_by, document, version_number, file_key, file_name, mime_type, size_bytes, sha256, change_note, page_count) */
export type DocumentVersionType = {
  __typename?: 'DocumentVersionType';
  changeNote: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  createdBy?: Maybe<UserType>;
  fileName: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  mimeType: Scalars['String']['output'];
  pageCount?: Maybe<Scalars['Int']['output']>;
  /** Integrity checksum (A.8.24) */
  sha256: Scalars['String']['output'];
  sizeBytes: Scalars['Int']['output'];
  versionNumber: Scalars['Int']['output'];
};

/** document access log | action */
export enum DocumentsDocumentAccessLogActionEnum {
  /** Download */
  Download = 'DOWNLOAD',
  /** Print */
  Print = 'PRINT',
  /** View */
  View = 'VIEW'
}

/** document | classification */
export enum DocumentsDocumentClassificationEnum {
  /** Confidential */
  Confidential = 'CONFIDENTIAL',
  /** Internal */
  Internal = 'INTERNAL',
  /** Public */
  Public = 'PUBLIC',
  /** Strictly confidential (board only) */
  Restricted = 'RESTRICTED'
}

/** document | doc type */
export enum DocumentsDocumentDocTypeEnum {
  /** Actuarial report */
  ActuarialReport = 'ACTUARIAL_REPORT',
  /** Internal / external audit report */
  AuditReport = 'AUDIT_REPORT',
  /** Consolidated board pack */
  BoardPack = 'BOARD_PACK',
  /** Board paper */
  BoardPaper = 'BOARD_PAPER',
  /** Board / committee charter */
  Charter = 'CHARTER',
  /** Financial statements / management accounts */
  FinancialStatement = 'FINANCIAL_STATEMENT',
  /** Director induction material */
  Induction = 'INDUCTION',
  /** Signed minutes */
  Minutes = 'MINUTES',
  /** Other */
  Other = 'OTHER',
  /** Policy */
  Policy = 'POLICY',
  /** Regulatory return */
  RegulatoryReturn = 'REGULATORY_RETURN',
  /** Reinsurance placement slip / contract */
  ReinsuranceTreaty = 'REINSURANCE_TREATY',
  /** Signed resolution */
  Resolution = 'RESOLUTION',
  /** Risk report */
  RiskReport = 'RISK_REPORT'
}

/** folder | classification */
export enum DocumentsFolderClassificationEnum {
  /** Confidential */
  Confidential = 'CONFIDENTIAL',
  /** Internal */
  Internal = 'INTERNAL',
  /** Public */
  Public = 'PUBLIC',
  /** Strictly confidential (board only) */
  Restricted = 'RESTRICTED'
}

export type DownloadLink = {
  __typename?: 'DownloadLink';
  expiresInSeconds: Scalars['Int']['output'];
  url: Scalars['String']['output'];
  watermarked: Scalars['Boolean']['output'];
};

/** board membership | position */
export enum EntitiesBoardMembershipPositionEnum {
  /** Chair */
  Chair = 'CHAIR',
  /** Standing invitee */
  Invitee = 'INVITEE',
  /** Member */
  Member = 'MEMBER',
  /** Secretary */
  Secretary = 'SECRETARY',
  /** Vice chair */
  ViceChair = 'VICE_CHAIR'
}

export type EntityInput = {
  country?: Scalars['String']['input'];
  entityType: Scalars['String']['input'];
  licenceExpiry?: InputMaybe<Scalars['Date']['input']>;
  licenceNumber?: Scalars['String']['input'];
  name: Scalars['String']['input'];
  parentId?: InputMaybe<Scalars['ID']['input']>;
  registrationNumber?: Scalars['String']['input'];
  regulator?: Scalars['String']['input'];
  reportingCurrency?: Scalars['String']['input'];
  shortName?: Scalars['String']['input'];
};

/** A legal entity in the group: holding company, brokers, actuarial, investments, technology. */
export type EntityType = {
  __typename?: 'EntityType';
  /** Boards of this entity the viewer may see (seats; auditors and the Group Company Secretary see all) */
  boards: Array<BoardType>;
  /** ISO 3166-1 alpha-2 */
  country: Scalars['String']['output'];
  /** Code from the ENTITY_TYPE list (core.ListOption) */
  entityType: Scalars['String']['output'];
  entityTypeLabel: Scalars['String']['output'];
  /** MM-DD */
  financialYearEnd: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  isActive: Scalars['Boolean']['output'];
  licenceExpiry?: Maybe<Scalars['Date']['output']>;
  licenceNumber: Scalars['String']['output'];
  name: Scalars['String']['output'];
  ownershipPercent?: Maybe<Scalars['Decimal']['output']>;
  parent?: Maybe<EntityType>;
  registrationNumber: Scalars['String']['output'];
  /** e.g. IRA Kenya, CMA, IRA Uganda */
  regulator: Scalars['String']['output'];
  /** ISO 4217 */
  reportingCurrency: Scalars['String']['output'];
  shortName: Scalars['String']['output'];
};

/** EvaluationCycle(id, created_at, updated_at, created_by, board, title, kind, year, anonymous, status, opens_at, closes_at) */
export type EvaluationCycleType = {
  __typename?: 'EvaluationCycleType';
  anonymous: Scalars['Boolean']['output'];
  boardId: Scalars['ID']['output'];
  boardName: Scalars['String']['output'];
  canManage: Scalars['Boolean']['output'];
  closesAt?: Maybe<Scalars['DateTime']['output']>;
  completionPercent: Scalars['Float']['output'];
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  kind: EvaluationsEvaluationCycleKindEnum;
  opensAt?: Maybe<Scalars['DateTime']['output']>;
  questions: Array<EvaluationQuestionType>;
  responseCount: Scalars['Int']['output'];
  status: EvaluationsEvaluationCycleStatusEnum;
  submittedByMe: Scalars['Boolean']['output'];
  title: Scalars['String']['output'];
  year: Scalars['Int']['output'];
};

/** EvaluationQuestion(id, cycle, section, text, kind, order) */
export type EvaluationQuestionType = {
  __typename?: 'EvaluationQuestionType';
  id: Scalars['ID']['output'];
  kind: EvaluationsEvaluationQuestionKindEnum;
  order: Scalars['Int']['output'];
  /** e.g. Composition, Strategy, Risk oversight, Dynamics */
  section: Scalars['String']['output'];
  text: Scalars['String']['output'];
};

/** evaluation cycle | kind */
export enum EvaluationsEvaluationCycleKindEnum {
  /** Board effectiveness */
  Board = 'BOARD',
  /** Chair evaluation */
  Chair = 'CHAIR',
  /** Committee effectiveness */
  Committee = 'COMMITTEE',
  /** Director peer review */
  Peer = 'PEER',
  /** Skills matrix self-assessment */
  Skills = 'SKILLS'
}

/** evaluation cycle | status */
export enum EvaluationsEvaluationCycleStatusEnum {
  /** Closed */
  Closed = 'CLOSED',
  /** Draft */
  Draft = 'DRAFT',
  /** Open */
  Open = 'OPEN'
}

/** evaluation question | kind */
export enum EvaluationsEvaluationQuestionKindEnum {
  /** Rating 1-5 */
  Rating = 'RATING',
  /** Free text */
  Text = 'TEXT'
}

export type FileInput = {
  fileKey: Scalars['String']['input'];
  fileName: Scalars['String']['input'];
  mimeType: Scalars['String']['input'];
  sha256: Scalars['String']['input'];
  sizeBytes: Scalars['Int']['input'];
};

export type FitAndProperInput = {
  approvedOn?: InputMaybe<Scalars['Date']['input']>;
  entityId: Scalars['ID']['input'];
  nextDueOn?: InputMaybe<Scalars['Date']['input']>;
  notes?: Scalars['String']['input'];
  regulator?: Scalars['String']['input'];
  status?: Scalars['String']['input'];
  submittedOn?: InputMaybe<Scalars['Date']['input']>;
  userId: Scalars['ID']['input'];
};

/** Regulator fit-and-proper status for directors and key persons. */
export type FitAndProperType = {
  __typename?: 'FitAndProperType';
  approvedOn?: Maybe<Scalars['Date']['output']>;
  entity: EntityType;
  id: Scalars['UUID']['output'];
  nextDueOn?: Maybe<Scalars['Date']['output']>;
  /** Administrators and the person assessed only */
  notes: Scalars['String']['output'];
  regulator: Scalars['String']['output'];
  status: ComplianceFitAndProperAssessmentStatusEnum;
  submittedOn?: Maybe<Scalars['Date']['output']>;
  user: UserType;
};

/** Resource library folders (charters, policies, induction pack, regulatory...). */
export type FolderType = {
  __typename?: 'FolderType';
  /** Empty = visible to every portal user */
  boardId?: Maybe<Scalars['ID']['output']>;
  boardName?: Maybe<Scalars['String']['output']>;
  children: Array<FolderType>;
  classification: DocumentsFolderClassificationEnum;
  id: Scalars['UUID']['output'];
  name: Scalars['String']['output'];
};

export type GiftInput = {
  counterparty: Scalars['String']['input'];
  currency?: Scalars['String']['input'];
  date: Scalars['Date']['input'];
  description: Scalars['String']['input'];
  direction?: Scalars['String']['input'];
  value: Scalars['Decimal']['input'];
};

/** GiftRegisterEntry(id, created_at, updated_at, created_by, user, direction, counterparty, description, value, currency, date, accepted, decided_at, approved_by) */
export type GiftRegisterEntryType = {
  __typename?: 'GiftRegisterEntryType';
  accepted?: Maybe<Scalars['Boolean']['output']>;
  approvedBy?: Maybe<UserType>;
  canDecide: Scalars['Boolean']['output'];
  counterparty: Scalars['String']['output'];
  currency: Scalars['String']['output'];
  date: Scalars['Date']['output'];
  decidedAt?: Maybe<Scalars['DateTime']['output']>;
  description: Scalars['String']['output'];
  direction: ComplianceGiftRegisterEntryDirectionEnum;
  id: Scalars['UUID']['output'];
  user: UserType;
  value: Scalars['Decimal']['output'];
};

export type HeatmapCell = {
  __typename?: 'HeatmapCell';
  count: Scalars['Int']['output'];
  impact: Scalars['Int']['output'];
  likelihood: Scalars['Int']['output'];
};

export type KriInput = {
  amberThreshold: Scalars['Decimal']['input'];
  direction?: Scalars['String']['input'];
  name: Scalars['String']['input'];
  redThreshold: Scalars['Decimal']['input'];
  unit?: Scalars['String']['input'];
};

/** KriReading(id, recorded_by, recorded_at, confirmed_by, confirmed_at, rejected_by, rejected_at, rejection_reason, kri, period_end, value, commentary, rag) */
export type KriReadingType = {
  __typename?: 'KriReadingType';
  canConfirm: Scalars['Boolean']['output'];
  canReject: Scalars['Boolean']['output'];
  commentary: Scalars['String']['output'];
  /** DRAFT (awaiting confirmation), REJECTED (returned to the maker) or CONFIRMED */
  confirmationStatus: Scalars['String']['output'];
  confirmed: Scalars['Boolean']['output'];
  confirmedAt?: Maybe<Scalars['DateTime']['output']>;
  confirmedBy?: Maybe<UserType>;
  id: Scalars['ID']['output'];
  periodEnd: Scalars['Date']['output'];
  rag: Scalars['String']['output'];
  recordedAt: Scalars['DateTime']['output'];
  recordedBy?: Maybe<UserType>;
  rejectedAt?: Maybe<Scalars['DateTime']['output']>;
  rejectedBy?: Maybe<UserType>;
  rejectionReason: Scalars['String']['output'];
  value: Scalars['Decimal']['output'];
};

/** KeyRiskIndicator(id, created_at, updated_at, created_by, risk, name, unit, amber_threshold, red_threshold, direction) */
export type KriType = {
  __typename?: 'KriType';
  amberThreshold: Scalars['Decimal']['output'];
  direction: RiskKeyRiskIndicatorDirectionEnum;
  id: Scalars['UUID']['output'];
  /** MC13: whether the latest reading is confirmed; null when there is none */
  latestConfirmed?: Maybe<Scalars['Boolean']['output']>;
  /** RAG of the latest reading, draft or confirmed (see latestConfirmed) */
  latestRag?: Maybe<Scalars['String']['output']>;
  /** e.g. Capital headroom, Client money reconciliation breaks */
  name: Scalars['String']['output'];
  readings: Array<KriReadingType>;
  redThreshold: Scalars['Decimal']['output'];
  unit: Scalars['String']['output'];
};


/** KeyRiskIndicator(id, created_at, updated_at, created_by, risk, name, unit, amber_threshold, red_threshold, direction) */
export type KriTypeReadingsArgs = {
  last?: Scalars['Int']['input'];
};

export type ListOptionInput = {
  code: Scalars['String']['input'];
  isActive?: Scalars['Boolean']['input'];
  label: Scalars['String']['input'];
  listName: Scalars['String']['input'];
  sortOrder?: Scalars['Int']['input'];
};

export type ListOptionType = {
  __typename?: 'ListOptionType';
  code: Scalars['String']['output'];
  isActive: Scalars['Boolean']['output'];
  label: Scalars['String']['output'];
  listName: Scalars['String']['output'];
  sortOrder: Scalars['Int']['output'];
};

/** LoginEvent(id, user, email_attempted, outcome, ip_address, user_agent, at) */
export type LoginEventType = {
  __typename?: 'LoginEventType';
  at: Scalars['DateTime']['output'];
  emailAttempted: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  ipAddress?: Maybe<Scalars['String']['output']>;
  outcome: AccountsLoginEventOutcomeEnum;
  userAgent: Scalars['String']['output'];
};

export type MeetingInput = {
  boardId: Scalars['ID']['input'];
  classification?: Scalars['String']['input'];
  endsAt: Scalars['DateTime']['input'];
  location?: Scalars['String']['input'];
  meetingType?: Scalars['String']['input'];
  reference?: Scalars['String']['input'];
  startsAt: Scalars['DateTime']['input'];
  title: Scalars['String']['input'];
  virtualLink?: Scalars['String']['input'];
};

/** Meeting(id, created_at, updated_at, created_by, board, reference, title, meeting_type, status, starts_at, ends_at, location, virtual_link, classification, pack_published_at, late_publication_reason, quorum_confirmed, notes) */
export type MeetingType = {
  __typename?: 'MeetingType';
  actionItems: Array<ActionItemType>;
  agenda: Array<AgendaItemType>;
  attendance: Array<AttendanceType>;
  board: BoardType;
  /** Whether the viewer may add, edit, reorder or remove agenda items now (before publication, MC8) */
  canEditAgenda: Scalars['Boolean']['output'];
  /** Whether the current user holds the chair or secretary seat on this board */
  canManage: Scalars['Boolean']['output'];
  /** Whether the viewer may submit the pack for the chair's approval (MC8): the meeting is scheduled and no publication request is pending */
  canPublishPack: Scalars['Boolean']['output'];
  /** Whether the viewer may record attendance now (in progress or concluded, W2) */
  canRecordAttendance: Scalars['Boolean']['output'];
  classification: MeetingsMeetingClassificationEnum;
  endsAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  /** Decision WD2: BLOCK or ALLOW_WITH_REASON */
  latePackPolicy: Scalars['String']['output'];
  /** Why the pack was published inside the notice period (objective O2, decision WD2) */
  latePublicationReason: Scalars['String']['output'];
  location: Scalars['String']['output'];
  meetingType: MeetingsMeetingMeetingTypeEnum;
  minutes?: Maybe<MinutesType>;
  myRsvp?: Maybe<Scalars['String']['output']>;
  /** Statuses the current user may set with updateMeeting (W2) */
  nextStatuses: Array<Scalars['String']['output']>;
  /** The pack's publication request awaiting the chair's approval (MC8) */
  packApproval?: Maybe<PendingApproval>;
  /** Publishing now would be inside the pack notice period (objective O2) */
  packPublicationLate: Scalars['Boolean']['output'];
  packPublishedAt?: Maybe<Scalars['DateTime']['output']>;
  quorumConfirmed: Scalars['Boolean']['output'];
  /** e.g. BRD/2026/Q4 */
  reference: Scalars['String']['output'];
  startsAt: Scalars['DateTime']['output'];
  status: MeetingsMeetingStatusEnum;
  title: Scalars['String']['output'];
  virtualLink: Scalars['String']['output'];
};

export type MeetingUpdateInput = {
  endsAt?: InputMaybe<Scalars['DateTime']['input']>;
  location?: InputMaybe<Scalars['String']['input']>;
  startsAt?: InputMaybe<Scalars['DateTime']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
  title?: InputMaybe<Scalars['String']['input']>;
  virtualLink?: InputMaybe<Scalars['String']['input']>;
};

/** action item | status */
export enum MeetingsActionItemStatusEnum {
  /** Cancelled */
  Cancelled = 'CANCELLED',
  /** Done */
  Done = 'DONE',
  /** In Progress */
  InProgress = 'IN_PROGRESS',
  /** Open */
  Open = 'OPEN',
  /** Overdue */
  Overdue = 'OVERDUE'
}

/** agenda item | item type */
export enum MeetingsAgendaItemItemTypeEnum {
  /** For approval / decision */
  Decision = 'DECISION',
  /** For discussion */
  Discussion = 'DISCUSSION',
  /** For information */
  Information = 'INFORMATION',
  /** For noting */
  Noting = 'NOTING',
  /** Procedural */
  Procedural = 'PROCEDURAL'
}

/** attendance | mode */
export enum MeetingsAttendanceModeEnum {
  /** In Person */
  InPerson = 'IN_PERSON',
  /** Virtual */
  Virtual = 'VIRTUAL'
}

/** attendance | rsvp */
export enum MeetingsAttendanceRsvpEnum {
  /** Accepted */
  Accepted = 'ACCEPTED',
  /** Declined */
  Declined = 'DECLINED',
  /** Pending */
  Pending = 'PENDING',
  /** Tentative */
  Tentative = 'TENTATIVE'
}

/** meeting | classification */
export enum MeetingsMeetingClassificationEnum {
  /** Confidential */
  Confidential = 'CONFIDENTIAL',
  /** Internal */
  Internal = 'INTERNAL',
  /** Public */
  Public = 'PUBLIC',
  /** Strictly confidential (board only) */
  Restricted = 'RESTRICTED'
}

/** meeting | meeting type */
export enum MeetingsMeetingMeetingTypeEnum {
  /** Annual general meeting */
  Agm = 'AGM',
  /** Committee meeting */
  Committee = 'COMMITTEE',
  /** Extraordinary general meeting */
  Egm = 'EGM',
  /** In-camera session */
  InCamera = 'IN_CAMERA',
  /** Ordinary board meeting */
  Ordinary = 'ORDINARY',
  /** Special board meeting */
  Special = 'SPECIAL',
  /** Strategy retreat */
  Strategy = 'STRATEGY'
}

/** meeting | status */
export enum MeetingsMeetingStatusEnum {
  /** Cancelled */
  Cancelled = 'CANCELLED',
  /** Concluded */
  Concluded = 'CONCLUDED',
  /** Draft */
  Draft = 'DRAFT',
  /** In progress */
  InProgress = 'IN_PROGRESS',
  /** Minutes approved */
  MinutesApproved = 'MINUTES_APPROVED',
  /** Board pack published */
  PackPublished = 'PACK_PUBLISHED',
  /** Scheduled */
  Scheduled = 'SCHEDULED'
}

/** minutes | status */
export enum MeetingsMinutesStatusEnum {
  /** Approved & signed */
  Approved = 'APPROVED',
  /** With chair for review */
  ChairReview = 'CHAIR_REVIEW',
  /** Circulated to members */
  Circulated = 'CIRCULATED',
  /** Draft */
  Draft = 'DRAFT'
}

export type MfaEnrolment = {
  __typename?: 'MfaEnrolment';
  otpauthUri: Scalars['String']['output'];
  secret: Scalars['String']['output'];
};

/** Minutes(id, created_at, updated_at, created_by, meeting, content, status, version, approved_at, approved_by, content_sha256, drafted_by) */
export type MinutesType = {
  __typename?: 'MinutesType';
  approvedAt?: Maybe<Scalars['DateTime']['output']>;
  approvedBy?: Maybe<UserType>;
  /** Whether the current user may edit the text (drafts only) */
  canEdit: Scalars['Boolean']['output'];
  /** Rich text (HTML/Markdown) */
  content: Scalars['String']['output'];
  /** Hash frozen at approval */
  contentSha256: Scalars['String']['output'];
  /** Who saved the current text (maker, rule MC5) */
  draftedBy?: Maybe<UserType>;
  id: Scalars['UUID']['output'];
  /** MC-R7: no current chair may approve these circulated minutes (the chair wrote them, or there is no chair), so the approval must be routed */
  needsEscalatedApproval: Scalars['Boolean']['output'];
  /** Statuses the current user may move the minutes to (W6) */
  nextStatuses: Array<Scalars['String']['output']>;
  /** MC5 approval routed to the Group Company Secretary, awaiting a checker */
  pendingApproval?: Maybe<PendingApproval>;
  status: MeetingsMinutesStatusEnum;
  updatedAt: Scalars['DateTime']['output'];
  version: Scalars['Int']['output'];
  versions: Array<MinutesVersionType>;
};

/** Every saved text of the minutes (W6 step 1: each save is a new version). */
export type MinutesVersionType = {
  __typename?: 'MinutesVersionType';
  content: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  savedAt: Scalars['DateTime']['output'];
  savedBy?: Maybe<UserType>;
  version: Scalars['Int']['output'];
};

export type Mutation = {
  __typename?: 'Mutation';
  acceptPrivacyNotice: UserType;
  addAnnotation: AnnotationType;
  addDocumentVersion: DocumentType;
  /** Submit an appointment for approval (MC3). Returns the pending request. */
  appointMember: ApprovalRequestType;
  approvePlacement: ReinsurancePlacementType;
  approvePolicy: PolicyType;
  approveRequest: ApprovalDecisionResult;
  archiveDocument: Scalars['Boolean']['output'];
  attestPolicy: PolicyType;
  beginMfaEnrolmentWithChallenge: MfaEnrolment;
  castVote: VoteType;
  /** Submit a change of position or voting right for approval (MC3). */
  changeMembership: ApprovalRequestType;
  changePassword: OperationResult;
  /** Submit a role change for approval (MC1). */
  changeUserRole: ApprovalRequestType;
  closeVoting: ResolutionType;
  /** Set a new password after signing in with a one-time password (M01-R7). */
  completePasswordChange: AuthPayload;
  confirmCapitalPosition: CapitalPositionType;
  confirmKriReading: KriReadingType;
  confirmObligationEvidence: RegulatoryObligationType;
  createActionItem: ActionItemType;
  createBoard: BoardType;
  createDocument: DocumentType;
  createEntity: EntityType;
  createEvaluation: EvaluationCycleType;
  createFolder: FolderType;
  createMeeting: MeetingType;
  createObligation: RegulatoryObligationType;
  createResolution: ResolutionType;
  /** Submit a new user for approval (MC1). */
  createUser: ApprovalRequestType;
  /** Deactivate an account immediately (removing access is not held for approval, A.5.18). Reactivation is MC2. */
  deactivateUser: UserType;
  decideGift: GiftRegisterEntryType;
  declareConflict: ConflictDeclarationType;
  deleteAgendaItem: Scalars['Boolean']['output'];
  deleteAnnotation: Scalars['Boolean']['output'];
  documentLink: DownloadLink;
  /** Submit ending a checker designation for approval. */
  endDesignation: ApprovalRequestType;
  /** Submit a retirement (end of term) for approval (MC3). */
  endMembership: ApprovalRequestType;
  /** Submit granting a checker designation for approval. */
  grantDesignation: ApprovalRequestType;
  login: AuthPayload;
  /** Sign out this device: revokes the session the refresh token belongs to. */
  logout: OperationResult;
  logoutEverywhere: OperationResult;
  markNotificationsRead: Scalars['Int']['output'];
  markObligationSubmitted: RegulatoryObligationType;
  /** Open voting. MC9: a chair or secretary who did not draft the resolution opens it now; the drafter's call submits the opening for approval (reason required) and returns the resolution still in draft, with pendingApproval set. */
  openVoting: ResolutionType;
  proposePlacementApproval: ReinsurancePlacementType;
  proposePolicyApproval: PolicyType;
  publishBoardPack: MeetingType;
  /** Submit reactivating an account for approval (MC2). */
  reactivateUser: ApprovalRequestType;
  /** Verify the whole audit chain now and store the result. */
  recheckAuditChain: AuditChainStatus;
  recordAttendance: MeetingType;
  recordCapitalPosition: CapitalPositionType;
  /** Record a director's or key person's fit-and-proper status (M08) */
  recordFitAndProper: FitAndProperType;
  recordGift: GiftRegisterEntryType;
  recordKri: KriType;
  recordTraining: TrainingRecordType;
  refreshToken: AuthPayload;
  rejectCapitalPosition: CapitalPositionType;
  rejectKriReading: KriReadingType;
  rejectPlacementApproval: ReinsurancePlacementType;
  rejectPolicyApproval: PolicyType;
  rejectRequest: ApprovalRequestType;
  rejectTraining: TrainingRecordType;
  reorderAgenda: Array<AgendaItemType>;
  requestLegalHoldRemoval: DocumentType;
  requestUploadUrl: UploadTicket;
  /** Submit an MFA reset for approval (MC2). */
  resetUserMfa: ApprovalRequestType;
  /** Submit a password reset for approval (MC2). The one-time password is shown to the checker on approval. */
  resetUserPassword: ApprovalRequestType;
  /** Maker submits a new version; approval starts again (MC-R5). */
  resubmitRequest: ApprovalRequestType;
  reviewConflict: ConflictDeclarationType;
  rsvp: AttendanceType;
  saveListOption: ListOptionType;
  saveMinutes: MinutesType;
  /** Turn notification emails on or off; in-app notifications continue (M11-R3). */
  setEmailNotifications: NotificationPreferences;
  setEvaluationStatus: EvaluationCycleType;
  setLegalHold: DocumentType;
  setMinutesStatus: MinutesType;
  submitDocumentDisposal: DocumentType;
  submitEvaluation: EvaluationCycleType;
  submitMinutesForApproval: MinutesType;
  /** Submit clearing a sign-in lockout for approval (MC2, M01-R2). */
  unlockUser: ApprovalRequestType;
  updateActionItem: ActionItemType;
  updateEvaluation: EvaluationCycleType;
  updateFitAndProper: FitAndProperType;
  updateMeeting: MeetingType;
  updateProfile: UserType;
  updateSystemSettings: SystemSettingsType;
  updateTraining: TrainingRecordType;
  upsertAgendaItem: AgendaItemType;
  upsertKri: KriType;
  upsertPlacement: ReinsurancePlacementType;
  upsertRisk: RiskType;
  verifyMfa: AuthPayload;
  verifyTraining: TrainingRecordType;
  withdrawRequest: ApprovalRequestType;
  /** Withdraw. MC9: the drafter's call submits the withdrawal for approval instead. */
  withdrawResolution: ResolutionType;
};


export type MutationAddAnnotationArgs = {
  highlightedText?: Scalars['String']['input'];
  note: Scalars['String']['input'];
  page?: Scalars['Int']['input'];
  sharedWithBoard?: Scalars['Boolean']['input'];
  versionId: Scalars['ID']['input'];
  x?: InputMaybe<Scalars['Float']['input']>;
  y?: InputMaybe<Scalars['Float']['input']>;
};


export type MutationAddDocumentVersionArgs = {
  changeNote: Scalars['String']['input'];
  documentId: Scalars['ID']['input'];
  file: FileInput;
};


export type MutationAppointMemberArgs = {
  appointmentReference?: Scalars['String']['input'];
  boardId: Scalars['ID']['input'];
  endDate?: InputMaybe<Scalars['Date']['input']>;
  isVoting?: Scalars['Boolean']['input'];
  position?: Scalars['String']['input'];
  reason: Scalars['String']['input'];
  startDate?: InputMaybe<Scalars['Date']['input']>;
  userId: Scalars['ID']['input'];
};


export type MutationApprovePlacementArgs = {
  id: Scalars['ID']['input'];
};


export type MutationApprovePolicyArgs = {
  id: Scalars['ID']['input'];
};


export type MutationApproveRequestArgs = {
  comment?: Scalars['String']['input'];
  id: Scalars['ID']['input'];
};


export type MutationArchiveDocumentArgs = {
  id: Scalars['ID']['input'];
};


export type MutationAttestPolicyArgs = {
  policyId: Scalars['ID']['input'];
};


export type MutationBeginMfaEnrolmentWithChallengeArgs = {
  mfaToken: Scalars['String']['input'];
};


export type MutationCastVoteArgs = {
  choice: Scalars['String']['input'];
  comment?: Scalars['String']['input'];
  resolutionId: Scalars['ID']['input'];
};


export type MutationChangeMembershipArgs = {
  effectiveDate?: InputMaybe<Scalars['Date']['input']>;
  isVoting?: InputMaybe<Scalars['Boolean']['input']>;
  membershipId: Scalars['ID']['input'];
  position?: InputMaybe<Scalars['String']['input']>;
  reason: Scalars['String']['input'];
};


export type MutationChangePasswordArgs = {
  currentPassword: Scalars['String']['input'];
  newPassword: Scalars['String']['input'];
};


export type MutationChangeUserRoleArgs = {
  reason: Scalars['String']['input'];
  role: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationCloseVotingArgs = {
  id: Scalars['ID']['input'];
  outcomeNote?: Scalars['String']['input'];
};


export type MutationCompletePasswordChangeArgs = {
  newPassword: Scalars['String']['input'];
  passwordChangeToken: Scalars['String']['input'];
};


export type MutationConfirmCapitalPositionArgs = {
  id: Scalars['ID']['input'];
};


export type MutationConfirmKriReadingArgs = {
  id: Scalars['ID']['input'];
};


export type MutationConfirmObligationEvidenceArgs = {
  id: Scalars['ID']['input'];
};


export type MutationCreateActionItemArgs = {
  data: ActionItemInput;
};


export type MutationCreateBoardArgs = {
  data: BoardInput;
};


export type MutationCreateDocumentArgs = {
  data: DocumentInput;
};


export type MutationCreateEntityArgs = {
  data: EntityInput;
};


export type MutationCreateEvaluationArgs = {
  anonymous?: Scalars['Boolean']['input'];
  boardId: Scalars['ID']['input'];
  closesAt?: InputMaybe<Scalars['DateTime']['input']>;
  kind?: Scalars['String']['input'];
  questions: Array<QuestionInput>;
  title: Scalars['String']['input'];
  year: Scalars['Int']['input'];
};


export type MutationCreateFolderArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
  classification?: Scalars['String']['input'];
  name: Scalars['String']['input'];
  parentId?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationCreateMeetingArgs = {
  data: MeetingInput;
};


export type MutationCreateObligationArgs = {
  data: ObligationInput;
};


export type MutationCreateResolutionArgs = {
  data: ResolutionInput;
};


export type MutationCreateUserArgs = {
  data: CreateUserInput;
  reason: Scalars['String']['input'];
};


export type MutationDeactivateUserArgs = {
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationDecideGiftArgs = {
  accepted: Scalars['Boolean']['input'];
  id: Scalars['ID']['input'];
};


export type MutationDeclareConflictArgs = {
  data: ConflictInput;
};


export type MutationDeleteAgendaItemArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDeleteAnnotationArgs = {
  id: Scalars['ID']['input'];
};


export type MutationDocumentLinkArgs = {
  documentId: Scalars['ID']['input'];
  download?: Scalars['Boolean']['input'];
  versionId?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationEndDesignationArgs = {
  code: Scalars['String']['input'];
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationEndMembershipArgs = {
  endDate?: InputMaybe<Scalars['Date']['input']>;
  membershipId: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationGrantDesignationArgs = {
  code: Scalars['String']['input'];
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationLoginArgs = {
  email: Scalars['String']['input'];
  password: Scalars['String']['input'];
};


export type MutationLogoutArgs = {
  refreshToken: Scalars['String']['input'];
};


export type MutationMarkNotificationsReadArgs = {
  ids?: InputMaybe<Array<Scalars['ID']['input']>>;
};


export type MutationMarkObligationSubmittedArgs = {
  evidenceDocumentId?: InputMaybe<Scalars['ID']['input']>;
  evidenceNote?: Scalars['String']['input'];
  id: Scalars['ID']['input'];
  submittedOn?: InputMaybe<Scalars['Date']['input']>;
};


export type MutationOpenVotingArgs = {
  closesAt?: InputMaybe<Scalars['DateTime']['input']>;
  id: Scalars['ID']['input'];
  reason?: Scalars['String']['input'];
};


export type MutationProposePlacementApprovalArgs = {
  id: Scalars['ID']['input'];
  resolutionReference: Scalars['String']['input'];
};


export type MutationProposePolicyApprovalArgs = {
  id: Scalars['ID']['input'];
  resolutionReference: Scalars['String']['input'];
};


export type MutationPublishBoardPackArgs = {
  lateReason?: InputMaybe<Scalars['String']['input']>;
  meetingId: Scalars['ID']['input'];
  reason?: InputMaybe<Scalars['String']['input']>;
};


export type MutationReactivateUserArgs = {
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationRecordAttendanceArgs = {
  meetingId: Scalars['ID']['input'];
  presentUserIds: Array<Scalars['ID']['input']>;
};


export type MutationRecordCapitalPositionArgs = {
  data: CapitalInput;
};


export type MutationRecordFitAndProperArgs = {
  data: FitAndProperInput;
};


export type MutationRecordGiftArgs = {
  data: GiftInput;
};


export type MutationRecordKriArgs = {
  commentary?: Scalars['String']['input'];
  kriId: Scalars['ID']['input'];
  periodEnd: Scalars['Date']['input'];
  value: Scalars['Decimal']['input'];
};


export type MutationRecordTrainingArgs = {
  data: TrainingInput;
};


export type MutationRefreshTokenArgs = {
  refreshToken: Scalars['String']['input'];
};


export type MutationRejectCapitalPositionArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRejectKriReadingArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRejectPlacementApprovalArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRejectPolicyApprovalArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRejectRequestArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRejectTrainingArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationReorderAgendaArgs = {
  meetingId: Scalars['ID']['input'];
  orderedIds: Array<Scalars['ID']['input']>;
};


export type MutationRequestLegalHoldRemovalArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationRequestUploadUrlArgs = {
  fileName: Scalars['String']['input'];
  mimeType: Scalars['String']['input'];
  sizeBytes: Scalars['Int']['input'];
};


export type MutationResetUserMfaArgs = {
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationResetUserPasswordArgs = {
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationResubmitRequestArgs = {
  id: Scalars['ID']['input'];
  reason?: InputMaybe<Scalars['String']['input']>;
};


export type MutationReviewConflictArgs = {
  id: Scalars['ID']['input'];
  status: Scalars['String']['input'];
};


export type MutationRsvpArgs = {
  apologyNote?: Scalars['String']['input'];
  meetingId: Scalars['ID']['input'];
  mode?: Scalars['String']['input'];
  response: Scalars['String']['input'];
};


export type MutationSaveListOptionArgs = {
  data: ListOptionInput;
};


export type MutationSaveMinutesArgs = {
  content: Scalars['String']['input'];
  meetingId: Scalars['ID']['input'];
};


export type MutationSetEmailNotificationsArgs = {
  enabled: Scalars['Boolean']['input'];
};


export type MutationSetEvaluationStatusArgs = {
  cycleId: Scalars['ID']['input'];
  status: Scalars['String']['input'];
};


export type MutationSetLegalHoldArgs = {
  id: Scalars['ID']['input'];
  on: Scalars['Boolean']['input'];
};


export type MutationSetMinutesStatusArgs = {
  meetingId: Scalars['ID']['input'];
  status: Scalars['String']['input'];
};


export type MutationSubmitDocumentDisposalArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationSubmitEvaluationArgs = {
  answers: Array<AnswerInput>;
  cycleId: Scalars['ID']['input'];
};


export type MutationSubmitMinutesForApprovalArgs = {
  meetingId: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};


export type MutationUnlockUserArgs = {
  reason: Scalars['String']['input'];
  userId: Scalars['ID']['input'];
};


export type MutationUpdateActionItemArgs = {
  id: Scalars['ID']['input'];
  status?: InputMaybe<Scalars['String']['input']>;
  updateNote?: InputMaybe<Scalars['String']['input']>;
};


export type MutationUpdateEvaluationArgs = {
  anonymous?: InputMaybe<Scalars['Boolean']['input']>;
  closesAt?: InputMaybe<Scalars['DateTime']['input']>;
  cycleId: Scalars['ID']['input'];
  kind?: InputMaybe<Scalars['String']['input']>;
  questions?: InputMaybe<Array<QuestionInput>>;
  title?: InputMaybe<Scalars['String']['input']>;
};


export type MutationUpdateFitAndProperArgs = {
  data: FitAndProperInput;
  id: Scalars['ID']['input'];
};


export type MutationUpdateMeetingArgs = {
  data: MeetingUpdateInput;
  id: Scalars['ID']['input'];
};


export type MutationUpdateProfileArgs = {
  data: UpdateProfileInput;
};


export type MutationUpdateSystemSettingsArgs = {
  data: UpdateSystemSettingsInput;
};


export type MutationUpdateTrainingArgs = {
  data: TrainingInput;
  id: Scalars['ID']['input'];
};


export type MutationUpsertAgendaItemArgs = {
  data: AgendaItemInput;
  id?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationUpsertKriArgs = {
  data: KriInput;
  id?: InputMaybe<Scalars['ID']['input']>;
  riskId?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationUpsertPlacementArgs = {
  data: PlacementInput;
  id?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationUpsertRiskArgs = {
  data: RiskInput;
  id?: InputMaybe<Scalars['ID']['input']>;
};


export type MutationVerifyMfaArgs = {
  code: Scalars['String']['input'];
  mfaToken: Scalars['String']['input'];
};


export type MutationVerifyTrainingArgs = {
  id: Scalars['ID']['input'];
};


export type MutationWithdrawRequestArgs = {
  id: Scalars['ID']['input'];
  reason?: Scalars['String']['input'];
};


export type MutationWithdrawResolutionArgs = {
  id: Scalars['ID']['input'];
  reason: Scalars['String']['input'];
};

export type NotificationPreferences = {
  __typename?: 'NotificationPreferences';
  emailEnabled: Scalars['Boolean']['output'];
};

/** Notification(id, user, kind, title, body, link, created_at, read_at, emailed) */
export type NotificationType = {
  __typename?: 'NotificationType';
  body: Scalars['String']['output'];
  createdAt: Scalars['DateTime']['output'];
  id: Scalars['UUID']['output'];
  kind: NotificationsNotificationKindEnum;
  link: Scalars['String']['output'];
  readAt?: Maybe<Scalars['DateTime']['output']>;
  title: Scalars['String']['output'];
};

/** notification | kind */
export enum NotificationsNotificationKindEnum {
  /** Action Item */
  ActionItem = 'ACTION_ITEM',
  /** Approval */
  Approval = 'APPROVAL',
  /** Board Pack */
  BoardPack = 'BOARD_PACK',
  /** Compliance */
  Compliance = 'COMPLIANCE',
  /** General */
  General = 'GENERAL',
  /** Meeting */
  Meeting = 'MEETING',
  /** Minutes */
  Minutes = 'MINUTES',
  /** Records */
  Records = 'RECORDS',
  /** Security */
  Security = 'SECURITY',
  /** Vote */
  Vote = 'VOTE'
}

export type ObligationInput = {
  dueDate: Scalars['Date']['input'];
  entityId: Scalars['ID']['input'];
  frequency?: Scalars['String']['input'];
  legalReference?: Scalars['String']['input'];
  oversightBoardId?: InputMaybe<Scalars['ID']['input']>;
  ownerId?: InputMaybe<Scalars['ID']['input']>;
  penaltyNote?: Scalars['String']['input'];
  regulator: Scalars['String']['input'];
  title: Scalars['String']['input'];
};

export type OperationResult = {
  __typename?: 'OperationResult';
  message?: Maybe<Scalars['String']['output']>;
  ok: Scalars['Boolean']['output'];
};

export type PageInfo = {
  __typename?: 'PageInfo';
  limit: Scalars['Int']['output'];
  offset: Scalars['Int']['output'];
  total: Scalars['Int']['output'];
};

/** A change to this record that is awaiting a checker (MC-R2). */
export type PendingApproval = {
  __typename?: 'PendingApproval';
  action: Scalars['String']['output'];
  actionTitle: Scalars['String']['output'];
  id: Scalars['ID']['output'];
  makerName: Scalars['String']['output'];
  rule: Scalars['String']['output'];
  submittedAt: Scalars['DateTime']['output'];
  summary: Scalars['String']['output'];
};

export type PlacementInput = {
  client: Scalars['String']['input'];
  currency?: Scalars['String']['input'];
  entityId: Scalars['ID']['input'];
  expiryDate: Scalars['Date']['input'];
  inceptionDate: Scalars['Date']['input'];
  leadReinsurer?: Scalars['String']['input'];
  leadSecurityRating?: Scalars['String']['input'];
  limit?: InputMaybe<Scalars['Decimal']['input']>;
  lineOfBusiness: Scalars['String']['input'];
  name: Scalars['String']['input'];
  placedPercent?: Scalars['Decimal']['input'];
  placementType: Scalars['String']['input'];
  premium?: InputMaybe<Scalars['Decimal']['input']>;
  retention?: InputMaybe<Scalars['Decimal']['input']>;
  /** PROPOSED, BOUND or EXPIRED; BOARD_APPROVED is set only through MC14. Omitted keeps the current status */
  status?: InputMaybe<Scalars['String']['input']>;
};

/**
 * Board-approved policy register with review cycle.
 *
 * MC14: the APPROVED status is set only by the company secretary against a passed resolution.
 */
export type PolicyType = {
  __typename?: 'PolicyType';
  approvalProposedAt?: Maybe<Scalars['DateTime']['output']>;
  approvalProposedBy?: Maybe<UserType>;
  approvalRejectedAt?: Maybe<Scalars['DateTime']['output']>;
  approvalRejectedBy?: Maybe<UserType>;
  approvalRejectionReason: Scalars['String']['output'];
  approvedOn?: Maybe<Scalars['Date']['output']>;
  approvingResolutionReference?: Maybe<Scalars['String']['output']>;
  attestedByMe: Scalars['Boolean']['output'];
  /** MC14: NONE, AWAITING_APPROVAL, RETURNED or APPROVED */
  boardApprovalStatus: Scalars['String']['output'];
  boardApprovedAt?: Maybe<Scalars['DateTime']['output']>;
  boardApprovedBy?: Maybe<UserType>;
  canApprove: Scalars['Boolean']['output'];
  canProposeApproval: Scalars['Boolean']['output'];
  canRejectApproval: Scalars['Boolean']['output'];
  /** e.g. POL-RSK-001 */
  code: Scalars['String']['output'];
  documentId?: Maybe<Scalars['ID']['output']>;
  entity: EntityType;
  id: Scalars['UUID']['output'];
  nextReviewOn?: Maybe<Scalars['Date']['output']>;
  owner?: Maybe<UserType>;
  requiresAttestation: Scalars['Boolean']['output'];
  status: CompliancePolicyStatusEnum;
  title: Scalars['String']['output'];
  version: Scalars['String']['output'];
};

export type Query = {
  __typename?: 'Query';
  actionItems: Array<ActionItemType>;
  annotations: Array<AnnotationType>;
  /** Items waiting for the viewer's decision: approval requests and native workflows. */
  approvalInbox: Array<ApprovalInboxItem>;
  /** Number of items in approvalInbox (nav badge). */
  approvalInboxCount: Scalars['Int']['output'];
  approvalRequest: ApprovalRequestType;
  /** Result of the last full verification (nightly at 02:00, M10-R3, or recheckAuditChain). */
  auditChainStatus: AuditChainStatus;
  auditLogs: AuditLogPage;
  board: BoardType;
  /** May the viewer create folders and upload to the group-wide library. */
  canManageGroupLibrary: Scalars['Boolean']['output'];
  capitalPositions: Array<CapitalPositionType>;
  complianceSummary: ComplianceSummary;
  conflictDeclarations: Array<ConflictDeclarationType>;
  dashboardStats: DashboardStats;
  /** Maker-checker designations (codes and labels). */
  designationOptions: Array<DesignationOption>;
  document: DocumentType;
  documentAccessLog: Array<DocumentAccessLogType>;
  documentReadStatus: Array<ReadStatus>;
  documents: Array<DocumentType>;
  documentsDueForDisposal: Array<DocumentType>;
  entities: Array<EntityType>;
  evaluationCycles: Array<EvaluationCycleType>;
  evaluationResults: Array<QuestionResult>;
  filingsToConfirm: Array<RegulatoryObligationType>;
  fitAndProper: Array<FitAndProperType>;
  folders: Array<FolderType>;
  giftRegister: Array<GiftRegisterEntryType>;
  giftsToDecide: Array<GiftRegisterEntryType>;
  listOptions: Array<ListOptionType>;
  loginEvents: Array<LoginEventType>;
  me: UserType;
  meeting: MeetingType;
  meetings: Array<MeetingType>;
  myActionItems: Array<ActionItemType>;
  /** Requests the viewer submitted (as maker). */
  myApprovalRequests: Array<ApprovalRequestType>;
  myBoards: Array<BoardType>;
  notificationPreferences: NotificationPreferences;
  notifications: Array<NotificationType>;
  pendingVotes: Array<ResolutionType>;
  policies: Array<PolicyType>;
  regulatoryObligations: Array<RegulatoryObligationType>;
  reinsurancePlacements: Array<ReinsurancePlacementType>;
  resolution: ResolutionType;
  resolutions: Array<ResolutionType>;
  riskHeatmap: Array<HeatmapCell>;
  /** People who may own a risk, for the risk maintainers' owner picker */
  riskOwnerOptions: Array<UserType>;
  risks: Array<RiskType>;
  systemSettings: SystemSettingsType;
  trainingRecords: Array<TrainingRecordType>;
  trainingToVerify: Array<TrainingRecordType>;
  unreadNotificationCount: Scalars['Int']['output'];
  /** Administrators: every user. Others: people who share a current board seat with them. */
  users: Array<UserType>;
};


export type QueryActionItemsArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
};


export type QueryAnnotationsArgs = {
  versionId: Scalars['ID']['input'];
};


export type QueryApprovalRequestArgs = {
  id: Scalars['ID']['input'];
};


export type QueryAuditLogsArgs = {
  action?: InputMaybe<Scalars['String']['input']>;
  actorEmail?: InputMaybe<Scalars['String']['input']>;
  dateFrom?: InputMaybe<Scalars['DateTime']['input']>;
  dateTo?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  objectId?: InputMaybe<Scalars['String']['input']>;
  objectType?: InputMaybe<Scalars['String']['input']>;
  offset?: Scalars['Int']['input'];
  since?: InputMaybe<Scalars['DateTime']['input']>;
};


export type QueryBoardArgs = {
  id: Scalars['ID']['input'];
};


export type QueryCapitalPositionsArgs = {
  entityId?: InputMaybe<Scalars['ID']['input']>;
  last?: Scalars['Int']['input'];
};


export type QueryConflictDeclarationsArgs = {
  mineOnly?: Scalars['Boolean']['input'];
};


export type QueryDocumentArgs = {
  id: Scalars['ID']['input'];
};


export type QueryDocumentAccessLogArgs = {
  documentId: Scalars['ID']['input'];
};


export type QueryDocumentReadStatusArgs = {
  documentId: Scalars['ID']['input'];
};


export type QueryDocumentsArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
  docType?: InputMaybe<Scalars['String']['input']>;
  folderId?: InputMaybe<Scalars['ID']['input']>;
  meetingId?: InputMaybe<Scalars['ID']['input']>;
  search?: InputMaybe<Scalars['String']['input']>;
};


export type QueryEvaluationCyclesArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryEvaluationResultsArgs = {
  cycleId: Scalars['ID']['input'];
};


export type QueryFoldersArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryGiftRegisterArgs = {
  mineOnly?: Scalars['Boolean']['input'];
};


export type QueryListOptionsArgs = {
  includeInactive?: Scalars['Boolean']['input'];
  listName: Scalars['String']['input'];
};


export type QueryLoginEventsArgs = {
  limit?: Scalars['Int']['input'];
};


export type QueryMeetingArgs = {
  id: Scalars['ID']['input'];
};


export type QueryMeetingsArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
  upcoming?: InputMaybe<Scalars['Boolean']['input']>;
};


export type QueryMyActionItemsArgs = {
  includeDone?: Scalars['Boolean']['input'];
};


export type QueryMyApprovalRequestsArgs = {
  limit?: Scalars['Int']['input'];
  status?: InputMaybe<Scalars['String']['input']>;
};


export type QueryNotificationsArgs = {
  limit?: Scalars['Int']['input'];
  unreadOnly?: Scalars['Boolean']['input'];
};


export type QueryPoliciesArgs = {
  entityId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryRegulatoryObligationsArgs = {
  entityId?: InputMaybe<Scalars['ID']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
};


export type QueryReinsurancePlacementsArgs = {
  activeOnly?: Scalars['Boolean']['input'];
  entityId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryResolutionArgs = {
  id: Scalars['ID']['input'];
};


export type QueryResolutionsArgs = {
  boardId?: InputMaybe<Scalars['ID']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
};


export type QueryRiskHeatmapArgs = {
  entityId?: InputMaybe<Scalars['ID']['input']>;
  residual?: Scalars['Boolean']['input'];
};


export type QueryRisksArgs = {
  category?: InputMaybe<Scalars['String']['input']>;
  entityId?: InputMaybe<Scalars['ID']['input']>;
  status?: InputMaybe<Scalars['String']['input']>;
};


export type QueryTrainingRecordsArgs = {
  userId?: InputMaybe<Scalars['ID']['input']>;
};


export type QueryUsersArgs = {
  activeOnly?: Scalars['Boolean']['input'];
  role?: InputMaybe<Scalars['String']['input']>;
  search?: InputMaybe<Scalars['String']['input']>;
};

export type QuestionInput = {
  kind?: Scalars['String']['input'];
  section: Scalars['String']['input'];
  text: Scalars['String']['input'];
};

export type QuestionResult = {
  __typename?: 'QuestionResult';
  average?: Maybe<Scalars['Float']['output']>;
  comments: Array<Scalars['String']['output']>;
  questionId: Scalars['ID']['output'];
  responses: Scalars['Int']['output'];
  section: Scalars['String']['output'];
  text: Scalars['String']['output'];
};

export type ReadStatus = {
  __typename?: 'ReadStatus';
  lastOpenedAt?: Maybe<Scalars['String']['output']>;
  opened: Scalars['Boolean']['output'];
  position: Scalars['String']['output'];
  timesOpened: Scalars['Int']['output'];
  user: UserType;
};

/** Regulatory filing / obligation calendar (e.g. IRA quarterly returns, CMA, ODPC, KRA). */
export type RegulatoryObligationType = {
  __typename?: 'RegulatoryObligationType';
  canConfirm: Scalars['Boolean']['output'];
  canSubmit: Scalars['Boolean']['output'];
  daysToDue: Scalars['Int']['output'];
  dueDate: Scalars['Date']['output'];
  entity: EntityType;
  evidenceConfirmedAt?: Maybe<Scalars['DateTime']['output']>;
  evidenceConfirmedBy?: Maybe<UserType>;
  evidenceDocumentId?: Maybe<Scalars['ID']['output']>;
  /** e.g. regulator portal acknowledgement number */
  evidenceNote: Scalars['String']['output'];
  frequency: ComplianceRegulatoryObligationFrequencyEnum;
  id: Scalars['UUID']['output'];
  /** Act / regulation / guideline section */
  legalReference: Scalars['String']['output'];
  oversightBoardId?: Maybe<Scalars['ID']['output']>;
  oversightBoardName?: Maybe<Scalars['String']['output']>;
  owner?: Maybe<UserType>;
  penaltyNote: Scalars['String']['output'];
  /** e.g. IRA, CMA, CBK, RBA, ODPC, KRA */
  regulator: Scalars['String']['output'];
  status: ComplianceRegulatoryObligationStatusEnum;
  submittedAt?: Maybe<Scalars['DateTime']['output']>;
  submittedBy?: Maybe<UserType>;
  submittedOn?: Maybe<Scalars['Date']['output']>;
  title: Scalars['String']['output'];
};

/** A reinsurance placement arranged for a client by the reinsurance broker (M07). */
export type ReinsurancePlacementType = {
  __typename?: 'ReinsurancePlacementType';
  approvalProposedAt?: Maybe<Scalars['DateTime']['output']>;
  approvalProposedBy?: Maybe<UserType>;
  approvalRejectedAt?: Maybe<Scalars['DateTime']['output']>;
  approvalRejectedBy?: Maybe<UserType>;
  approvalRejectionReason: Scalars['String']['output'];
  approvingResolutionReference?: Maybe<Scalars['String']['output']>;
  /** MC14: NONE, AWAITING_APPROVAL, RETURNED or APPROVED */
  boardApprovalStatus: Scalars['String']['output'];
  boardApprovedAt?: Maybe<Scalars['DateTime']['output']>;
  boardApprovedBy?: Maybe<UserType>;
  canApprove: Scalars['Boolean']['output'];
  canProposeApproval: Scalars['Boolean']['output'];
  canRejectApproval: Scalars['Boolean']['output'];
  /** The insurer or company the placement is arranged for */
  client: Scalars['String']['output'];
  currency: Scalars['String']['output'];
  daysToExpiry: Scalars['Int']['output'];
  entity: EntityType;
  expiryDate: Scalars['Date']['output'];
  id: Scalars['UUID']['output'];
  inceptionDate: Scalars['Date']['output'];
  leadReinsurer: Scalars['String']['output'];
  /** e.g. AM Best A-, S&P A */
  leadSecurityRating: Scalars['String']['output'];
  limit?: Maybe<Scalars['Decimal']['output']>;
  /** e.g. Fire & engineering, Motor, Marine, Life */
  lineOfBusiness: Scalars['String']['output'];
  name: Scalars['String']['output'];
  /** Share placed */
  placedPercent: Scalars['Decimal']['output'];
  placementType: RiskReinsurancePlacementPlacementTypeEnum;
  premium?: Maybe<Scalars['Decimal']['output']>;
  retention?: Maybe<Scalars['Decimal']['output']>;
  status: RiskReinsurancePlacementStatusEnum;
};

export type ResolutionInput = {
  agendaItemId?: InputMaybe<Scalars['ID']['input']>;
  boardId: Scalars['ID']['input'];
  body: Scalars['String']['input'];
  category?: Scalars['String']['input'];
  closesAt?: InputMaybe<Scalars['DateTime']['input']>;
  meetingId?: InputMaybe<Scalars['ID']['input']>;
  method?: Scalars['String']['input'];
  reference: Scalars['String']['input'];
  resolutionType?: Scalars['String']['input'];
  secretBallot?: Scalars['Boolean']['input'];
  supportingDocumentIds?: InputMaybe<Array<Scalars['ID']['input']>>;
  title: Scalars['String']['input'];
};

/** Resolution(id, created_at, updated_at, created_by, board, meeting, agenda_item, reference, title, body, category, resolution_type, method, status, secret_ballot, opens_at, closes_at, closed_at, outcome_note, voters_snapshot_at) */
export type ResolutionType = {
  __typename?: 'ResolutionType';
  boardId: Scalars['ID']['output'];
  boardName: Scalars['String']['output'];
  /** 'THAT the Board approves...' */
  body: Scalars['String']['output'];
  canManage: Scalars['Boolean']['output'];
  canVote: Scalars['Boolean']['output'];
  category: ResolutionsResolutionCategoryEnum;
  /** Why the current user cannot close voting; null when they can. */
  closeBlockedReason?: Maybe<Scalars['String']['output']>;
  closedAt?: Maybe<Scalars['DateTime']['output']>;
  closesAt?: Maybe<Scalars['DateTime']['output']>;
  createdAt: Scalars['DateTime']['output'];
  draftedByMe: Scalars['Boolean']['output'];
  id: Scalars['UUID']['output'];
  lapsesAt?: Maybe<Scalars['DateTime']['output']>;
  meetingId?: Maybe<Scalars['ID']['output']>;
  meetingQuorumConfirmed?: Maybe<Scalars['Boolean']['output']>;
  method: ResolutionsResolutionMethodEnum;
  myVote?: Maybe<VoteType>;
  /** MC9: opening or withdrawing by this user needs a checker (they drafted it). */
  needsApproval: Scalars['Boolean']['output'];
  /** Why the current user can neither open voting nor submit the opening for approval; null when they can (the drafter submits, MC9). */
  openBlockedReason?: Maybe<Scalars['String']['output']>;
  opensAt?: Maybe<Scalars['DateTime']['output']>;
  outcomeNote: Scalars['String']['output'];
  /** An MC9 request (open voting or withdraw) awaiting a checker; managers only. */
  pendingApproval?: Maybe<PendingApproval>;
  /** e.g. RES/BRD/2026/014 */
  reference: Scalars['String']['output'];
  resolutionType: ResolutionsResolutionResolutionTypeEnum;
  secretBallot: Scalars['Boolean']['output'];
  status: ResolutionsResolutionStatusEnum;
  supportingDocuments: Array<DocumentType>;
  tally?: Maybe<TallyType>;
  title: Scalars['String']['output'];
  votes: Array<VoteType>;
  /** Why the current user cannot withdraw; null when they can. */
  withdrawBlockedReason?: Maybe<Scalars['String']['output']>;
};

/** resolution | category */
export enum ResolutionsResolutionCategoryEnum {
  /** Appointments */
  Appointment = 'APPOINTMENT',
  /** Financial statements / dividends */
  Financial = 'FINANCIAL',
  /** General */
  General = 'GENERAL',
  /** Investment policy / mandate */
  Investment = 'INVESTMENT',
  /** Policy approval */
  Policy = 'POLICY',
  /** Regulatory submission */
  Regulatory = 'REGULATORY',
  /** Reinsurance placement approval */
  Reinsurance = 'REINSURANCE',
  /** Risk appetite / risk management */
  Risk = 'RISK'
}

/** resolution | method */
export enum ResolutionsResolutionMethodEnum {
  /** Circular / written resolution */
  Circular = 'CIRCULAR',
  /** Electronic vote */
  Electronic = 'ELECTRONIC',
  /** Voted in meeting */
  InMeeting = 'IN_MEETING'
}

/** resolution | resolution type */
export enum ResolutionsResolutionResolutionTypeEnum {
  /** Ordinary (simple majority) */
  Ordinary = 'ORDINARY',
  /** Special (75%) */
  Special = 'SPECIAL',
  /** Unanimous */
  Unanimous = 'UNANIMOUS'
}

/** resolution | status */
export enum ResolutionsResolutionStatusEnum {
  /** Draft */
  Draft = 'DRAFT',
  /** Failed */
  Failed = 'FAILED',
  /** Open */
  Open = 'OPEN',
  /** Passed */
  Passed = 'PASSED',
  /** Withdrawn */
  Withdrawn = 'WITHDRAWN'
}

/** vote | choice */
export enum ResolutionsVoteChoiceEnum {
  /** Abstain */
  Abstain = 'ABSTAIN',
  /** Against */
  Against = 'AGAINST',
  /** For */
  For = 'FOR'
}

export type RiskInput = {
  appetite?: Scalars['String']['input'];
  category: Scalars['String']['input'];
  code: Scalars['String']['input'];
  controls?: Scalars['String']['input'];
  description?: Scalars['String']['input'];
  entityId: Scalars['ID']['input'];
  inherentImpact?: Scalars['Int']['input'];
  inherentLikelihood?: Scalars['Int']['input'];
  nextReviewOn?: InputMaybe<Scalars['Date']['input']>;
  ownerId?: InputMaybe<Scalars['ID']['input']>;
  residualImpact?: Scalars['Int']['input'];
  residualLikelihood?: Scalars['Int']['input'];
  /** OPEN, MONITORING or CLOSED; omitted keeps the current status (OPEN when new) */
  status?: InputMaybe<Scalars['String']['input']>;
  title: Scalars['String']['input'];
  treatment?: Scalars['String']['input'];
};

/** key risk indicator | direction */
export enum RiskKeyRiskIndicatorDirectionEnum {
  /** Higher Is Worse */
  HigherIsWorse = 'HIGHER_IS_WORSE',
  /** Lower Is Worse */
  LowerIsWorse = 'LOWER_IS_WORSE'
}

/** reinsurance placement | placement type */
export enum RiskReinsurancePlacementPlacementTypeEnum {
  /** Catastrophe excess of loss */
  CatXol = 'CAT_XOL',
  /** Facultative */
  Facultative = 'FACULTATIVE',
  /** Quota share treaty */
  QuotaShare = 'QUOTA_SHARE',
  /** Stop loss / aggregate */
  StopLoss = 'STOP_LOSS',
  /** Surplus treaty */
  Surplus = 'SURPLUS',
  /** Excess of loss - per risk */
  XolPerRisk = 'XOL_PER_RISK'
}

/** reinsurance placement | status */
export enum RiskReinsurancePlacementStatusEnum {
  /** Board Approved */
  BoardApproved = 'BOARD_APPROVED',
  /** Bound */
  Bound = 'BOUND',
  /** Expired */
  Expired = 'EXPIRED',
  /** Proposed */
  Proposed = 'PROPOSED'
}

/** risk | appetite */
export enum RiskRiskAppetiteEnum {
  /** Averse */
  Averse = 'AVERSE',
  /** Cautious */
  Cautious = 'CAUTIOUS',
  /** Minimal */
  Minimal = 'MINIMAL',
  /** Open */
  Open = 'OPEN'
}

/** risk | category */
export enum RiskRiskCategoryEnum {
  /** AML / CFT / fraud */
  AmlCft = 'AML_CFT',
  /** Client money and premium handling */
  ClientMoney = 'CLIENT_MONEY',
  /** Climate & ESG */
  ClimateEsg = 'CLIMATE_ESG',
  /** Regulatory & compliance */
  Compliance = 'COMPLIANCE',
  /** Insurer / reinsurer counterparty security */
  Counterparty = 'COUNTERPARTY',
  /** Credit */
  Credit = 'CREDIT',
  /** Cyber & information security */
  Cyber = 'CYBER',
  /** Liquidity */
  Liquidity = 'LIQUIDITY',
  /** Market / investment */
  Market = 'MARKET',
  /** Operational */
  Operational = 'OPERATIONAL',
  /** Professional liability (errors & omissions) */
  ProfessionalLiability = 'PROFESSIONAL_LIABILITY',
  /** Reputational */
  Reputational = 'REPUTATIONAL',
  /** Strategic */
  Strategic = 'STRATEGIC'
}

/** risk | status */
export enum RiskRiskStatusEnum {
  /** Closed */
  Closed = 'CLOSED',
  /** Monitoring */
  Monitoring = 'MONITORING',
  /** Open */
  Open = 'OPEN'
}

/** risk | treatment */
export enum RiskRiskTreatmentEnum {
  /** Accept */
  Accept = 'ACCEPT',
  /** Avoid */
  Avoid = 'AVOID',
  /** Reduce */
  Reduce = 'REDUCE',
  /** Transfer (incl. insurance) */
  Transfer = 'TRANSFER'
}

/** Risk(id, created_at, updated_at, created_by, entity, code, title, description, category, owner, inherent_likelihood, inherent_impact, residual_likelihood, residual_impact, appetite, treatment, controls, status, last_reviewed_on, next_review_on) */
export type RiskType = {
  __typename?: 'RiskType';
  appetite: RiskRiskAppetiteEnum;
  category: RiskRiskCategoryEnum;
  code: Scalars['String']['output'];
  controls: Scalars['String']['output'];
  description: Scalars['String']['output'];
  entity: EntityType;
  id: Scalars['UUID']['output'];
  inherentImpact: Scalars['Int']['output'];
  inherentLikelihood: Scalars['Int']['output'];
  inherentScore: Scalars['Int']['output'];
  kris: Array<KriType>;
  lastReviewedOn?: Maybe<Scalars['Date']['output']>;
  nextReviewOn?: Maybe<Scalars['Date']['output']>;
  owner?: Maybe<UserType>;
  rating: Scalars['String']['output'];
  residualImpact: Scalars['Int']['output'];
  residualLikelihood: Scalars['Int']['output'];
  residualScore: Scalars['Int']['output'];
  status: RiskRiskStatusEnum;
  title: Scalars['String']['output'];
  treatment: RiskRiskTreatmentEnum;
};

export type SystemSettingsType = {
  __typename?: 'SystemSettingsType';
  checkerEscalationWorkingDays: Scalars['Int']['output'];
  circularResolutionMaxDays: Scalars['Int']['output'];
  circularResolutionsAllowed: Scalars['Boolean']['output'];
  effectiveMfaRequired: Scalars['Boolean']['output'];
  electronicVotesAllowed: Scalars['Boolean']['output'];
  inMeetingVoteRequiresQuorum: Scalars['Boolean']['output'];
  latePackPolicy: Scalars['String']['output'];
  loginLockoutMinutes: Scalars['Int']['output'];
  loginMaxFailedAttempts: Scalars['Int']['output'];
  mfaEnforcedByServer: Scalars['Boolean']['output'];
  mfaRequired: Scalars['Boolean']['output'];
  packNoticeDays: Scalars['Int']['output'];
  sessionIdleTimeoutMinutes: Scalars['Int']['output'];
  updatedAt: Scalars['DateTime']['output'];
  updatedByName?: Maybe<Scalars['String']['output']>;
};

export type TallyType = {
  __typename?: 'TallyType';
  abstain: Scalars['Int']['output'];
  against: Scalars['Int']['output'];
  eligible: Scalars['Int']['output'];
  notVoted: Scalars['Int']['output'];
  passed: Scalars['Boolean']['output'];
  percentFor: Scalars['Float']['output'];
  quorumBlocked: Scalars['Boolean']['output'];
  votesFor: Scalars['Int']['output'];
};

export type TrainingInput = {
  completedOn: Scalars['Date']['input'];
  hours: Scalars['Decimal']['input'];
  provider?: Scalars['String']['input'];
  title: Scalars['String']['input'];
  topic?: Scalars['String']['input'];
};

/** Director development / CPD hours (governance codes require ongoing training). */
export type TrainingRecordType = {
  __typename?: 'TrainingRecordType';
  canEdit: Scalars['Boolean']['output'];
  canReject: Scalars['Boolean']['output'];
  canVerify: Scalars['Boolean']['output'];
  completedOn: Scalars['Date']['output'];
  hours: Scalars['Decimal']['output'];
  id: Scalars['UUID']['output'];
  provider: Scalars['String']['output'];
  rejectedAt?: Maybe<Scalars['DateTime']['output']>;
  rejectedBy?: Maybe<UserType>;
  rejectionReason: Scalars['String']['output'];
  submittedAt: Scalars['DateTime']['output'];
  title: Scalars['String']['output'];
  /** e.g. IFRS 17, cyber, AML/CFT, ESG */
  topic: Scalars['String']['output'];
  user: UserType;
  /** MC12: PENDING, REJECTED (returned to the director) or VERIFIED */
  verificationStatus: Scalars['String']['output'];
  verified: Scalars['Boolean']['output'];
  verifiedAt?: Maybe<Scalars['DateTime']['output']>;
  verifiedBy?: Maybe<UserType>;
};

export type UpdateProfileInput = {
  firstName?: InputMaybe<Scalars['String']['input']>;
  lastName?: InputMaybe<Scalars['String']['input']>;
  phone?: InputMaybe<Scalars['String']['input']>;
  timezone?: InputMaybe<Scalars['String']['input']>;
  title?: InputMaybe<Scalars['String']['input']>;
};

export type UpdateSystemSettingsInput = {
  checkerEscalationWorkingDays?: InputMaybe<Scalars['Int']['input']>;
  circularResolutionMaxDays?: InputMaybe<Scalars['Int']['input']>;
  circularResolutionsAllowed?: InputMaybe<Scalars['Boolean']['input']>;
  electronicVotesAllowed?: InputMaybe<Scalars['Boolean']['input']>;
  inMeetingVoteRequiresQuorum?: InputMaybe<Scalars['Boolean']['input']>;
  latePackPolicy?: InputMaybe<Scalars['String']['input']>;
  loginLockoutMinutes?: InputMaybe<Scalars['Int']['input']>;
  loginMaxFailedAttempts?: InputMaybe<Scalars['Int']['input']>;
  mfaRequired?: InputMaybe<Scalars['Boolean']['input']>;
  packNoticeDays?: InputMaybe<Scalars['Int']['input']>;
  sessionIdleTimeoutMinutes?: InputMaybe<Scalars['Int']['input']>;
};

export type UploadTicket = {
  __typename?: 'UploadTicket';
  expiresInSeconds: Scalars['Int']['output'];
  fileKey: Scalars['String']['output'];
  headers: Scalars['JSON']['output'];
  uploadUrl: Scalars['String']['output'];
};

/** Portal user: directors, company secretariat, executives, auditors. */
export type UserType = {
  __typename?: 'UserType';
  dateJoined: Scalars['DateTime']['output'];
  /** Designation labels, e.g. 'Group CEO'. */
  designationLabels: Array<Scalars['String']['output']>;
  /** Current maker-checker designations (codes, see designationOptions). */
  designations: Array<Scalars['String']['output']>;
  directorType: AccountsUserDirectorTypeEnum;
  email: Scalars['String']['output'];
  firstName: Scalars['String']['output'];
  fullName: Scalars['String']['output'];
  id: Scalars['UUID']['output'];
  initials: Scalars['String']['output'];
  /** Designates whether this user should be treated as active. Unselect this instead of deleting accounts. */
  isActive: Scalars['Boolean']['output'];
  /** Visible to the user and administrators. */
  isLocked: Scalars['Boolean']['output'];
  lastLogin?: Maybe<Scalars['DateTime']['output']>;
  lastName: Scalars['String']['output'];
  mfaEnabled: Scalars['Boolean']['output'];
  /** Visible to the user and administrators. */
  mustChangePassword: Scalars['Boolean']['output'];
  /** ISO 3166-1 alpha-2 */
  nationality: Scalars['String']['output'];
  /** Changes to this account awaiting approval (MC-R2). Administrators only. */
  pendingApprovals: Array<PendingApproval>;
  /** Visible to the user and administrators; empty for others. */
  phone: Scalars['String']['output'];
  /** Visible to the user and administrators. */
  privacyNoticeAcceptedAt?: Maybe<Scalars['DateTime']['output']>;
  role: AccountsUserRoleEnum;
  /** IANA zone */
  timezone: Scalars['String']['output'];
  /** Job title or honorific, e.g. 'Group CEO' */
  title: Scalars['String']['output'];
};

/** Vote(id, resolution, voter, choice, comment, cast_at, receipt_hash) */
export type VoteType = {
  __typename?: 'VoteType';
  castAt?: Maybe<Scalars['DateTime']['output']>;
  choice: ResolutionsVoteChoiceEnum;
  comment?: Maybe<Scalars['String']['output']>;
  id: Scalars['ID']['output'];
  /** Voter's verifiable receipt */
  receiptHash: Scalars['String']['output'];
  voter?: Maybe<UserType>;
};
