import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** conflict declaration | kind */
export type ComplianceConflictDeclarationKindEnum =
  /** Ad-hoc */
  | 'AD_HOC'
  /** Specific agenda item */
  | 'AGENDA_ITEM'
  /** Annual general declaration */
  | 'ANNUAL';

/** conflict declaration | nature */
export type ComplianceConflictDeclarationNatureEnum =
  /** Client, broker, reinsurer or service provider */
  | 'CLIENT_OR_INTERMEDIARY'
  /** Other directorship */
  | 'DIRECTORSHIP'
  /** Financial interest */
  | 'FINANCIAL'
  /** Other */
  | 'OTHER'
  /** Related party / family */
  | 'RELATED_PARTY';

/** conflict declaration | status */
export type ComplianceConflictDeclarationStatusEnum =
  /** No longer applicable */
  | 'CLEARED'
  /** Declared */
  | 'DECLARED'
  /** Noted - may participate */
  | 'NOTED'
  /** Recused from item */
  | 'RECUSED';

/** fit and proper assessment | status */
export type ComplianceFitAndProperAssessmentStatusEnum =
  /** Approved */
  | 'APPROVED'
  /** Expired */
  | 'EXPIRED'
  /** Pending */
  | 'PENDING'
  /** Rejected */
  | 'REJECTED'
  /** Submitted */
  | 'SUBMITTED';

/** gift register entry | direction */
export type ComplianceGiftRegisterEntryDirectionEnum =
  /** Given */
  | 'GIVEN'
  /** Received */
  | 'RECEIVED';

/** policy | status */
export type CompliancePolicyStatusEnum =
  /** Approved */
  | 'APPROVED'
  /** Draft */
  | 'DRAFT'
  /** Retired */
  | 'RETIRED'
  /** Under Review */
  | 'UNDER_REVIEW';

/** regulatory obligation | frequency */
export type ComplianceRegulatoryObligationFrequencyEnum =
  /** Annual */
  | 'ANNUAL'
  /** Monthly */
  | 'MONTHLY'
  /** One Off */
  | 'ONE_OFF'
  /** Quarterly */
  | 'QUARTERLY'
  /** Semi Annual */
  | 'SEMI_ANNUAL';

/** regulatory obligation | status */
export type ComplianceRegulatoryObligationStatusEnum =
  /** In Progress */
  | 'IN_PROGRESS'
  /** Overdue */
  | 'OVERDUE'
  /** Submitted */
  | 'SUBMITTED'
  /** Upcoming */
  | 'UPCOMING'
  /** Waived */
  | 'WAIVED';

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

export type ComplianceQueryVariables = Exact<{ [key: string]: never; }>;


export type ComplianceQuery = { complianceSummary: { obligationsDue30Days: number, obligationsOverdue: number, policiesDueForReview: number, pendingAttestations: number, openConflicts: number, myTrainingHoursThisYear: string }, regulatoryObligations: Array<{ id: string, regulator: string, title: string, dueDate: string, daysToDue: number, status: Types.ComplianceRegulatoryObligationStatusEnum, frequency: Types.ComplianceRegulatoryObligationFrequencyEnum, evidenceNote: string, evidenceConfirmedAt: string | null, canSubmit: boolean, canConfirm: boolean, entity: { id: string, shortName: string, name: string }, owner: { id: string, fullName: string } | null }>, policies: Array<{ id: string, code: string, title: string, version: string, status: Types.CompliancePolicyStatusEnum, nextReviewOn: string | null, requiresAttestation: boolean, attestedByMe: boolean, approvedOn: string | null, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, owner: { id: string, fullName: string } | null, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null }>, trainingRecords: Array<{ id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null }>, trainingToVerify: Array<{ id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, user: { id: string, fullName: string }, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null }>, conflictDeclarations: Array<{ id: string, kind: Types.ComplianceConflictDeclarationKindEnum, nature: Types.ComplianceConflictDeclarationNatureEnum, counterparty: string, description: string, status: Types.ComplianceConflictDeclarationStatusEnum, createdAt: string }>, conflictsToDecide: Array<{ id: string, kind: Types.ComplianceConflictDeclarationKindEnum, nature: Types.ComplianceConflictDeclarationNatureEnum, counterparty: string, description: string, status: Types.ComplianceConflictDeclarationStatusEnum, createdAt: string, canDecide: boolean, user: { id: string, fullName: string } }>, myGifts: Array<{ id: string, direction: Types.ComplianceGiftRegisterEntryDirectionEnum, counterparty: string, description: string, value: string, currency: string, date: string, accepted: boolean | null, decidedAt: string | null, approvedBy: { id: string, fullName: string } | null }>, giftsToDecide: Array<{ id: string, direction: Types.ComplianceGiftRegisterEntryDirectionEnum, counterparty: string, description: string, value: string, currency: string, date: string, accepted: boolean | null, canDecide: boolean, user: { id: string, fullName: string } }>, filingsToConfirm: Array<{ id: string, regulator: string, title: string, dueDate: string, submittedOn: string | null, submittedAt: string | null, evidenceNote: string, evidenceDocumentId: string | null, canConfirm: boolean, entity: { id: string, shortName: string, name: string }, submittedBy: { id: string, fullName: string } | null }> };

export type FitAndProperQueryVariables = Exact<{ [key: string]: never; }>;


export type FitAndProperQuery = { fitAndProper: Array<{ id: string, regulator: string, status: Types.ComplianceFitAndProperAssessmentStatusEnum, submittedOn: string | null, approvedOn: string | null, nextDueOn: string | null, notes: string, user: { id: string, fullName: string }, entity: { id: string, name: string, shortName: string } }> };

export type ComplianceAdminOptionsQueryVariables = Exact<{ [key: string]: never; }>;


export type ComplianceAdminOptionsQuery = { entities: Array<{ id: string, name: string }>, users: Array<{ id: string, fullName: string, email: string }>, myBoards: Array<{ id: string, name: string }> };

export type EvidenceDocumentsQueryVariables = Exact<{ [key: string]: never; }>;


export type EvidenceDocumentsQuery = { documents: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum }> };


export const ComplianceDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Compliance"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"complianceSummary"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"obligationsDue30Days"}},{"kind":"Field","name":{"kind":"Name","value":"obligationsOverdue"}},{"kind":"Field","name":{"kind":"Name","value":"policiesDueForReview"}},{"kind":"Field","name":{"kind":"Name","value":"pendingAttestations"}},{"kind":"Field","name":{"kind":"Name","value":"openConflicts"}},{"kind":"Field","name":{"kind":"Name","value":"myTrainingHoursThisYear"}}]}},{"kind":"Field","name":{"kind":"Name","value":"regulatoryObligations"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"regulator"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"dueDate"}},{"kind":"Field","name":{"kind":"Name","value":"daysToDue"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"frequency"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"owner"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"evidenceNote"}},{"kind":"Field","name":{"kind":"Name","value":"evidenceConfirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"canSubmit"}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}}]}},{"kind":"Field","name":{"kind":"Name","value":"policies"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"code"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"version"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"nextReviewOn"}},{"kind":"Field","name":{"kind":"Name","value":"requiresAttestation"}},{"kind":"Field","name":{"kind":"Name","value":"attestedByMe"}},{"kind":"Field","name":{"kind":"Name","value":"owner"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PolicyApproval"}}]}},{"kind":"Field","name":{"kind":"Name","value":"trainingRecords"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}}]}},{"kind":"Field","name":{"kind":"Name","value":"trainingToVerify"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"conflictDeclarations"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":true}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"nature"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"createdAt"}}]}},{"kind":"Field","alias":{"kind":"Name","value":"conflictsToDecide"},"name":{"kind":"Name","value":"conflictDeclarations"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":false}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"nature"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"createdAt"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","alias":{"kind":"Name","value":"myGifts"},"name":{"kind":"Name","value":"giftRegister"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":true}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"direction"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"currency"}},{"kind":"Field","name":{"kind":"Name","value":"date"}},{"kind":"Field","name":{"kind":"Name","value":"accepted"}},{"kind":"Field","name":{"kind":"Name","value":"decidedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"giftsToDecide"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"direction"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"currency"}},{"kind":"Field","name":{"kind":"Name","value":"date"}},{"kind":"Field","name":{"kind":"Name","value":"accepted"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"filingsToConfirm"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"regulator"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"dueDate"}},{"kind":"Field","name":{"kind":"Name","value":"submittedOn"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"evidenceNote"}},{"kind":"Field","name":{"kind":"Name","value":"evidenceDocumentId"}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"submittedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PolicyApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PolicyType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"approvedOn"}},{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"TrainingCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingRecordType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"provider"}},{"kind":"Field","name":{"kind":"Name","value":"topic"}},{"kind":"Field","name":{"kind":"Name","value":"hours"}},{"kind":"Field","name":{"kind":"Name","value":"completedOn"}},{"kind":"Field","name":{"kind":"Name","value":"verified"}},{"kind":"Field","name":{"kind":"Name","value":"verificationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"canVerify"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<ComplianceQuery, ComplianceQueryVariables>;
export const FitAndProperDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"FitAndProper"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"fitAndProper"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"regulator"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"submittedOn"}},{"kind":"Field","name":{"kind":"Name","value":"approvedOn"}},{"kind":"Field","name":{"kind":"Name","value":"nextDueOn"}},{"kind":"Field","name":{"kind":"Name","value":"notes"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}}]}}]}}]}}]} as unknown as DocumentNode<FitAndProperQuery, FitAndProperQueryVariables>;
export const ComplianceAdminOptionsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"ComplianceAdminOptions"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"entities"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"users"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"activeOnly"},"value":{"kind":"BooleanValue","value":true}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"email"}}]}},{"kind":"Field","name":{"kind":"Name","value":"myBoards"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}}]}}]} as unknown as DocumentNode<ComplianceAdminOptionsQuery, ComplianceAdminOptionsQueryVariables>;
export const EvidenceDocumentsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"EvidenceDocuments"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"documents"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}}]}}]}}]} as unknown as DocumentNode<EvidenceDocumentsQuery, EvidenceDocumentsQueryVariables>;