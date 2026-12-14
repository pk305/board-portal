import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
export type CapitalInput = {
  availableCapital: string;
  commentary?: string;
  currency?: string;
  entityId: string | number;
  measure?: string;
  minimumRatioPercent?: string;
  periodEnd: string;
  requiredCapital: string;
};

export type KriInput = {
  amberThreshold: string;
  direction?: string;
  name: string;
  redThreshold: string;
  unit?: string;
};

export type PlacementInput = {
  client: string;
  currency?: string;
  entityId: string | number;
  expiryDate: string;
  inceptionDate: string;
  leadReinsurer?: string;
  leadSecurityRating?: string;
  limit?: string | null | undefined;
  lineOfBusiness: string;
  name: string;
  placedPercent?: string;
  placementType: string;
  premium?: string | null | undefined;
  retention?: string | null | undefined;
  /** PROPOSED, BOUND or EXPIRED; BOARD_APPROVED is set only through MC14. Omitted keeps the current status */
  status?: string | null | undefined;
};

export type RiskInput = {
  appetite?: string;
  category: string;
  code: string;
  controls?: string;
  description?: string;
  entityId: string | number;
  inherentImpact?: number;
  inherentLikelihood?: number;
  nextReviewOn?: string | null | undefined;
  ownerId?: string | number | null | undefined;
  residualImpact?: number;
  residualLikelihood?: number;
  /** OPEN, MONITORING or CLOSED; omitted keeps the current status (OPEN when new) */
  status?: string | null | undefined;
  title: string;
  treatment?: string;
};

/** reinsurance placement | status */
export type RiskReinsurancePlacementStatusEnum =
  /** Board Approved */
  | 'BOARD_APPROVED'
  /** Bound */
  | 'BOUND'
  /** Expired */
  | 'EXPIRED'
  /** Proposed */
  | 'PROPOSED';

export type ConfirmCapitalPositionMutationVariables = Exact<{
  id: string | number;
}>;


export type ConfirmCapitalPositionMutation = { confirmCapitalPosition: { id: string, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type RejectCapitalPositionMutationVariables = Exact<{
  id: string | number;
  reason: string;
}>;


export type RejectCapitalPositionMutation = { rejectCapitalPosition: { id: string, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type ConfirmKriReadingMutationVariables = Exact<{
  id: string | number;
}>;


export type ConfirmKriReadingMutation = { confirmKriReading: { id: string, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type RejectKriReadingMutationVariables = Exact<{
  id: string | number;
  reason: string;
}>;


export type RejectKriReadingMutation = { rejectKriReading: { id: string, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null } };

export type ProposePlacementApprovalMutationVariables = Exact<{
  id: string | number;
  resolutionReference: string;
}>;


export type ProposePlacementApprovalMutation = { proposePlacementApproval: { id: string, status: Types.RiskReinsurancePlacementStatusEnum, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type ApprovePlacementMutationVariables = Exact<{
  id: string | number;
}>;


export type ApprovePlacementMutation = { approvePlacement: { id: string, status: Types.RiskReinsurancePlacementStatusEnum, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type RejectPlacementApprovalMutationVariables = Exact<{
  id: string | number;
  reason: string;
}>;


export type RejectPlacementApprovalMutation = { rejectPlacementApproval: { id: string, status: Types.RiskReinsurancePlacementStatusEnum, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null } };

export type RecordKriMutationVariables = Exact<{
  kriId: string | number;
  periodEnd: string;
  value: string;
  commentary: string;
}>;


export type RecordKriMutation = { recordKri: { id: string } };

export type RecordCapitalPositionMutationVariables = Exact<{
  data: Types.CapitalInput;
}>;


export type RecordCapitalPositionMutation = { recordCapitalPosition: { id: string } };

export type UpsertRiskMutationVariables = Exact<{
  id?: string | number | null | undefined;
  data: Types.RiskInput;
}>;


export type UpsertRiskMutation = { upsertRisk: { id: string } };

export type UpsertKriMutationVariables = Exact<{
  id?: string | number | null | undefined;
  riskId?: string | number | null | undefined;
  data: Types.KriInput;
}>;


export type UpsertKriMutation = { upsertKri: { id: string } };

export type UpsertPlacementMutationVariables = Exact<{
  id?: string | number | null | undefined;
  data: Types.PlacementInput;
}>;


export type UpsertPlacementMutation = { upsertPlacement: { id: string } };


export const ConfirmCapitalPositionDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ConfirmCapitalPosition"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmCapitalPosition"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"CapitalCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"CapitalCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"CapitalPositionType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<ConfirmCapitalPositionMutation, ConfirmCapitalPositionMutationVariables>;
export const RejectCapitalPositionDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RejectCapitalPosition"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"reason"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"rejectCapitalPosition"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"reason"},"value":{"kind":"Variable","name":{"kind":"Name","value":"reason"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"CapitalCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"CapitalCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"CapitalPositionType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<RejectCapitalPositionMutation, RejectCapitalPositionMutationVariables>;
export const ConfirmKriReadingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ConfirmKriReading"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmKriReading"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"FigureCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"FigureCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"KriReadingType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<ConfirmKriReadingMutation, ConfirmKriReadingMutationVariables>;
export const RejectKriReadingDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RejectKriReading"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"reason"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"rejectKriReading"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"reason"},"value":{"kind":"Variable","name":{"kind":"Name","value":"reason"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"FigureCheck"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"FigureCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"KriReadingType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}}]} as unknown as DocumentNode<RejectKriReadingMutation, RejectKriReadingMutationVariables>;
export const ProposePlacementApprovalDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ProposePlacementApproval"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"resolutionReference"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"proposePlacementApproval"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"resolutionReference"},"value":{"kind":"Variable","name":{"kind":"Name","value":"resolutionReference"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PlacementApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PlacementApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"ReinsurancePlacementType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<ProposePlacementApprovalMutation, ProposePlacementApprovalMutationVariables>;
export const ApprovePlacementDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"ApprovePlacement"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvePlacement"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PlacementApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PlacementApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"ReinsurancePlacementType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<ApprovePlacementMutation, ApprovePlacementMutationVariables>;
export const RejectPlacementApprovalDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RejectPlacementApproval"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"reason"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"rejectPlacementApproval"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"reason"},"value":{"kind":"Variable","name":{"kind":"Name","value":"reason"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PlacementApproval"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PlacementApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"ReinsurancePlacementType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<RejectPlacementApprovalMutation, RejectPlacementApprovalMutationVariables>;
export const RecordKriDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RecordKri"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"kriId"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"periodEnd"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Date"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"value"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Decimal"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"commentary"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"recordKri"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"kriId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"kriId"}}},{"kind":"Argument","name":{"kind":"Name","value":"periodEnd"},"value":{"kind":"Variable","name":{"kind":"Name","value":"periodEnd"}}},{"kind":"Argument","name":{"kind":"Name","value":"value"},"value":{"kind":"Variable","name":{"kind":"Name","value":"value"}}},{"kind":"Argument","name":{"kind":"Name","value":"commentary"},"value":{"kind":"Variable","name":{"kind":"Name","value":"commentary"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<RecordKriMutation, RecordKriMutationVariables>;
export const RecordCapitalPositionDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"RecordCapitalPosition"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"CapitalInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"recordCapitalPosition"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<RecordCapitalPositionMutation, RecordCapitalPositionMutationVariables>;
export const UpsertRiskDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpsertRisk"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"RiskInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"upsertRisk"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<UpsertRiskMutation, UpsertRiskMutationVariables>;
export const UpsertKriDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpsertKri"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"riskId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"KriInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"upsertKri"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"riskId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"riskId"}}},{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<UpsertKriMutation, UpsertKriMutationVariables>;
export const UpsertPlacementDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpsertPlacement"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"PlacementInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"upsertPlacement"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}},{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}}]} as unknown as DocumentNode<UpsertPlacementMutation, UpsertPlacementMutationVariables>;