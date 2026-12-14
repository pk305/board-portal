import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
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

export type ConflictInput = {
  agendaItemId?: string | number | null | undefined;
  boardId?: string | number | null | undefined;
  counterparty?: string;
  description: string;
  kind?: string;
  nature?: string;
};

export type FitAndProperInput = {
  approvedOn?: string | null | undefined;
  entityId: string | number;
  nextDueOn?: string | null | undefined;
  notes?: string;
  regulator?: string;
  status?: string;
  submittedOn?: string | null | undefined;
  userId: string | number;
};

export type GiftInput = {
  counterparty: string;
  currency?: string;
  date: string;
  description: string;
  direction?: string;
  value: string;
};

export type ObligationInput = {
  dueDate: string;
  entityId: string | number;
  frequency?: string;
  legalReference?: string;
  oversightBoardId?: string | number | null | undefined;
  ownerId?: string | number | null | undefined;
  penaltyNote?: string;
  regulator: string;
  title: string;
};

export type TrainingInput = {
  completedOn: string;
  hours: string;
  provider?: string;
  title: string;
  topic?: string;
};

export type AttestPolicyMutationVariables = Exact<{
  policyId: string | number;
}>;


export type AttestPolicyMutation = { attestPolicy: { id: string, attestedByMe: boolean } };

export type DeclareConflictMutationVariables = Exact<{
  data: Types.ConflictInput;
}>;


export type DeclareConflictMutation = { declareConflict: { id: string, status: Types.ComplianceConflictDeclarationStatusEnum } };

export type ReviewConflictMutationVariables = Exact<{
  id: string | number;
  status: string;
}>;


export type ReviewConflictMutation = { reviewConflict: { id: string, status: Types.ComplianceConflictDeclarationStatusEnum, canDecide: boolean } };

export type DecideGiftMutationVariables = Exact<{
  id: string | number;
  accepted: boolean;
}>;


export type DecideGiftMutation = { decideGift: { id: string, accepted: boolean | null, canDecide: boolean } };

export type MarkObligationSubmittedMutationVariables = Exact<{
  id: string | number;
  evidenceNote: string;
  evidenceDocumentId?: string | number | null | undefined;
}>;


export type MarkObligationSubmittedMutation = { markObligationSubmitted: { id: string, status: Types.ComplianceRegulatoryObligationStatusEnum, canSubmit: boolean, canConfirm: boolean } };

export type ConfirmObligationEvidenceMutationVariables = Exact<{
  id: string | number;
}>;


export type ConfirmObligationEvidenceMutation = { confirmObligationEvidence: { id: string, evidenceConfirmedAt: string | null, canConfirm: boolean, canSubmit: boolean } };

export type RecordTrainingMutationVariables = Exact<{
  data: Types.TrainingInput;
}>;


export type RecordTrainingMutation = { recordTraining: { id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type UpdateTrainingMutationVariables = Exact<{
  id: string | number;
  data: Types.TrainingInput;
}>;


export type UpdateTrainingMutation = { updateTraining: { id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type VerifyTrainingMutationVariables = Exact<{
  id: string | number;
}>;


export type VerifyTrainingMutation = { verifyTraining: { id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type RejectTrainingMutationVariables = Exact<{
  id: string | number;
  reason: string;
}>;


export type RejectTrainingMutation = { rejectTraining: { id: string, title: string, provider: string, topic: string, hours: string, completedOn: string, verified: boolean, verificationStatus: string, submittedAt: string, verifiedAt: string | null, rejectionReason: string, canEdit: boolean, canVerify: boolean, canReject: boolean, verifiedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type ProposePolicyApprovalMutationVariables = Exact<{
  id: string | number;
  resolutionReference: string;
}>;


export type ProposePolicyApprovalMutation = { proposePolicyApproval: { id: string, status: Types.CompliancePolicyStatusEnum, approvedOn: string | null, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type ApprovePolicyMutationVariables = Exact<{
  id: string | number;
}>;


export type ApprovePolicyMutation = { approvePolicy: { id: string, status: Types.CompliancePolicyStatusEnum, approvedOn: string | null, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type RejectPolicyApprovalMutationVariables = Exact<{
  id: string | number;
  reason: string;
}>;


export type RejectPolicyApprovalMutation = { rejectPolicyApproval: { id: string, status: Types.CompliancePolicyStatusEnum, approvedOn: string | null, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type RecordGiftMutationVariables = Exact<{
  data: Types.GiftInput;
}>;


export type RecordGiftMutation = { recordGift: { id: string } };

export type CreateObligationMutationVariables = Exact<{
  data: Types.ObligationInput;
}>;


export type CreateObligationMutation = { createObligation: { id: string } };

export type RecordFitAndProperMutationVariables = Exact<{
  data: Types.FitAndProperInput;
}>;


export type RecordFitAndProperMutation = { recordFitAndProper: { id: string } };

export type UpdateFitAndProperMutationVariables = Exact<{
  id: string | number;
  data: Types.FitAndProperInput;
}>;


export type UpdateFitAndProperMutation = { updateFitAndProper: { id: string } };


export const AttestPolicyDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"AttestPolicy"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"policyId"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"attestPolicy"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"policyId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"policyId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"attestedByMe"}}]}}]}}]} as unknown as DocumentNode<AttestPolicyMutation, AttestPolicyMutationVariables>;
export const DeclareConflictDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"DeclareConflict"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ConflictInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"declareConflict"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}}]}}]}}]} as unknown as DocumentNode<DeclareConflictMutation, DeclareConflictMutationVariables>;
export const ReviewConflictDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ReviewConflict"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"status"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"reviewConflict"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"status"},"value":{"kind":"Variable","name":{"kind":"Name","value":"status"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}}]}}]}}]} as unknown as DocumentNode<ReviewConflictMutation, ReviewConflictMutationVariables>;
export const DecideGiftDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"DecideGift"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"accepted"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Boolean"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"decideGift"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"accepted"},"value":{"kind":"Variable","name":{"kind":"Name","value":"accepted"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"accepted"}},{"kind":"Field","name":{"kind":"Name","value":"canDecide"}}]}}]}}]} as unknown as DocumentNode<DecideGiftMutation, DecideGiftMutationVariables>;
export const MarkObligationSubmittedDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"MarkObligationSubmitted"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"evidenceNote"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"evidenceDocumentId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"markObligationSubmitted"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"evidenceNote"},"value":{"kind":"Variable","name":{"kind":"Name","value":"evidenceNote"}}},{"kind":"Argument","name":{"kind":"Name","value":"evidenceDocumentId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"evidenceDocumentId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"canSubmit"}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}}]}}]}}]} as unknown as DocumentNode<MarkObligationSubmittedMutation, MarkObligationSubmittedMutationVariables>;
export const ConfirmObligationEvidenceDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ConfirmObligationEvidence"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmObligationEvidence"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"evidenceConfirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canSubmit"}}]}}]}}]} as unknown as DocumentNode<ConfirmObligationEvidenceMutation, ConfirmObligationEvidenceMutationVariables>;
export const RecordTrainingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RecordTraining"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"recordTraining"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"TrainingCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingRecordType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"provider"}},{"kind":"Field","name":{"kind":"Name","value":"topic"}},{"kind":"Field","name":{"kind":"Name","value":"hours"}},{"kind":"Field","name":{"kind":"Name","value":"completedOn"}},{"kind":"Field","name":{"kind":"Name","value":"verified"}},{"kind":"Field","name":{"kind":"Name","value":"verificationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"canVerify"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<RecordTrainingMutation, RecordTrainingMutationVariables>;
export const UpdateTrainingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpdateTraining"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"updateTraining"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"TrainingCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingRecordType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"provider"}},{"kind":"Field","name":{"kind":"Name","value":"topic"}},{"kind":"Field","name":{"kind":"Name","value":"hours"}},{"kind":"Field","name":{"kind":"Name","value":"completedOn"}},{"kind":"Field","name":{"kind":"Name","value":"verified"}},{"kind":"Field","name":{"kind":"Name","value":"verificationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"canVerify"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<UpdateTrainingMutation, UpdateTrainingMutationVariables>;
export const VerifyTrainingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"VerifyTraining"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"verifyTraining"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"TrainingCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingRecordType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"provider"}},{"kind":"Field","name":{"kind":"Name","value":"topic"}},{"kind":"Field","name":{"kind":"Name","value":"hours"}},{"kind":"Field","name":{"kind":"Name","value":"completedOn"}},{"kind":"Field","name":{"kind":"Name","value":"verified"}},{"kind":"Field","name":{"kind":"Name","value":"verificationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"canVerify"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<VerifyTrainingMutation, VerifyTrainingMutationVariables>;
export const RejectTrainingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RejectTraining"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"reason"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"rejectTraining"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"reason"},"value":{"kind":"Variable","name":{"kind":"Name","value":"reason"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"TrainingCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"TrainingCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"TrainingRecordType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"provider"}},{"kind":"Field","name":{"kind":"Name","value":"topic"}},{"kind":"Field","name":{"kind":"Name","value":"hours"}},{"kind":"Field","name":{"kind":"Name","value":"completedOn"}},{"kind":"Field","name":{"kind":"Name","value":"verified"}},{"kind":"Field","name":{"kind":"Name","value":"verificationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"verifiedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canEdit"}},{"kind":"Field","name":{"kind":"Name","value":"canVerify"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<RejectTrainingMutation, RejectTrainingMutationVariables>;
export const ProposePolicyApprovalDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ProposePolicyApproval"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"resolutionReference"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"proposePolicyApproval"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"resolutionReference"},"value":{"kind":"Variable","name":{"kind":"Name","value":"resolutionReference"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PolicyApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PolicyApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PolicyType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"approvedOn"}},{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<ProposePolicyApprovalMutation, ProposePolicyApprovalMutationVariables>;
export const ApprovePolicyDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ApprovePolicy"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvePolicy"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PolicyApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PolicyApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PolicyType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"approvedOn"}},{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<ApprovePolicyMutation, ApprovePolicyMutationVariables>;
export const RejectPolicyApprovalDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RejectPolicyApproval"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"reason"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"rejectPolicyApproval"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"reason"},"value":{"kind":"Variable","name":{"kind":"Name","value":"reason"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PolicyApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PolicyApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PolicyType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"approvedOn"}},{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<RejectPolicyApprovalMutation, RejectPolicyApprovalMutationVariables>;
export const RecordGiftDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RecordGift"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"GiftInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"recordGift"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<RecordGiftMutation, RecordGiftMutationVariables>;
export const CreateObligationDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"CreateObligation"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ObligationInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"createObligation"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<CreateObligationMutation, CreateObligationMutationVariables>;
export const RecordFitAndProperDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RecordFitAndProper"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"FitAndProperInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"recordFitAndProper"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<RecordFitAndProperMutation, RecordFitAndProperMutationVariables>;
export const UpdateFitAndProperDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpdateFitAndProper"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"FitAndProperInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"updateFitAndProper"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<UpdateFitAndProperMutation, UpdateFitAndProperMutationVariables>;