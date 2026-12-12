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

export type ComplianceQueryVariables = Exact<{ [key: string]: never; }>;


export type ComplianceQuery = { complianceSummary: { obligationsDue30Days: number, obligationsOverdue: number, policiesDueForReview: number, pendingAttestations: number, openConflicts: number, myTrainingHoursThisYear: string }, regulatoryObligations: Array<{ id: string, regulator: string, title: string, dueDate: string, daysToDue: number, status: Types.ComplianceRegulatoryObligationStatusEnum, frequency: Types.ComplianceRegulatoryObligationFrequencyEnum, evidenceNote: string, evidenceConfirmedAt: string | null, canSubmit: boolean, canConfirm: boolean, entity: { id: string, shortName: string, name: string }, owner: { id: string, fullName: string } | null }>, policies: Array<{ id: string, code: string, title: string, version: string, status: Types.CompliancePolicyStatusEnum, nextReviewOn: string | null, requiresAttestation: boolean, attestedByMe: boolean }>, conflictDeclarations: Array<{ id: string, kind: Types.ComplianceConflictDeclarationKindEnum, nature: Types.ComplianceConflictDeclarationNatureEnum, counterparty: string, description: string, status: Types.ComplianceConflictDeclarationStatusEnum, createdAt: string }>, conflictsToDecide: Array<{ id: string, kind: Types.ComplianceConflictDeclarationKindEnum, nature: Types.ComplianceConflictDeclarationNatureEnum, counterparty: string, description: string, status: Types.ComplianceConflictDeclarationStatusEnum, createdAt: string, canDecide: boolean, user: { id: string, fullName: string } }>, giftRegister: Array<{ id: string, direction: Types.ComplianceGiftRegisterEntryDirectionEnum, counterparty: string, description: string, value: string, currency: string, date: string, accepted: boolean | null, canDecide: boolean, user: { id: string, fullName: string } }> };


export const ComplianceDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Compliance"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"complianceSummary"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"obligationsDue30Days"}},{"kind":"Field","name":{"kind":"Name","value":"obligationsOverdue"}},{"kind":"Field","name":{"kind":"Name","value":"policiesDueForReview"}},{"kind":"Field","name":{"kind":"Name","value":"pendingAttestations"}},{"kind":"Field","name":{"kind":"Name","value":"openConflicts"}},{"kind":"Field","name":{"kind":"Name","value":"myTrainingHoursThisYear"}}]}},{"kind":"Field","name":{"kind":"Name","value":"regulatoryObligations"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"regulator"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"dueDate"}},{"kind":"Field","name":{"kind":"Name","value":"daysToDue"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"frequency"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"owner"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"evidenceNote"}},{"kind":"Field","name":{"kind":"Name","value":"evidenceConfirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"canSubmit"}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}}]}},{"kind":"Field","name":{"kind":"Name","value":"policies"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"code"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"version"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"nextReviewOn"}},{"kind":"Field","name":{"kind":"Name","value":"requiresAttestation"}},{"kind":"Field","name":{"kind":"Name","value":"attestedByMe"}}]}},{"kind":"Field","name":{"kind":"Name","value":"conflictDeclarations"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":true}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"nature"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"createdAt"}}]}},{"kind":"Field","alias":{"kind":"Name","value":"conflictsToDecide"},"name":{"kind":"Name","value":"conflictDeclarations"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":false}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"nature"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"createdAt"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"giftRegister"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"mineOnly"},"value":{"kind":"BooleanValue","value":false}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"direction"}},{"kind":"Field","name":{"kind":"Name","value":"counterparty"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"currency"}},{"kind":"Field","name":{"kind":"Name","value":"date"}},{"kind":"Field","name":{"kind":"Name","value":"accepted"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}}]} as unknown as DocumentNode<ComplianceQuery, ComplianceQueryVariables>;