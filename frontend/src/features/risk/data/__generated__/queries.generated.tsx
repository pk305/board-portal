import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** key risk indicator | direction */
export type RiskKeyRiskIndicatorDirectionEnum =
  /** Higher Is Worse */
  | 'HIGHER_IS_WORSE'
  /** Lower Is Worse */
  | 'LOWER_IS_WORSE';

/** reinsurance placement | placement type */
export type RiskReinsurancePlacementPlacementTypeEnum =
  /** Catastrophe excess of loss */
  | 'CAT_XOL'
  /** Facultative */
  | 'FACULTATIVE'
  /** Quota share treaty */
  | 'QUOTA_SHARE'
  /** Stop loss / aggregate */
  | 'STOP_LOSS'
  /** Surplus treaty */
  | 'SURPLUS'
  /** Excess of loss - per risk */
  | 'XOL_PER_RISK';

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

/** risk | appetite */
export type RiskRiskAppetiteEnum =
  /** Averse */
  | 'AVERSE'
  /** Cautious */
  | 'CAUTIOUS'
  /** Minimal */
  | 'MINIMAL'
  /** Open */
  | 'OPEN';

/** risk | category */
export type RiskRiskCategoryEnum =
  /** AML / CFT / fraud */
  | 'AML_CFT'
  /** Client money and premium handling */
  | 'CLIENT_MONEY'
  /** Climate & ESG */
  | 'CLIMATE_ESG'
  /** Regulatory & compliance */
  | 'COMPLIANCE'
  /** Insurer / reinsurer counterparty security */
  | 'COUNTERPARTY'
  /** Credit */
  | 'CREDIT'
  /** Cyber & information security */
  | 'CYBER'
  /** Liquidity */
  | 'LIQUIDITY'
  /** Market / investment */
  | 'MARKET'
  /** Operational */
  | 'OPERATIONAL'
  /** Professional liability (errors & omissions) */
  | 'PROFESSIONAL_LIABILITY'
  /** Reputational */
  | 'REPUTATIONAL'
  /** Strategic */
  | 'STRATEGIC';

/** risk | status */
export type RiskRiskStatusEnum =
  /** Closed */
  | 'CLOSED'
  /** Monitoring */
  | 'MONITORING'
  /** Open */
  | 'OPEN';

/** risk | treatment */
export type RiskRiskTreatmentEnum =
  /** Accept */
  | 'ACCEPT'
  /** Avoid */
  | 'AVOID'
  /** Reduce */
  | 'REDUCE'
  /** Transfer (incl. insurance) */
  | 'TRANSFER';

export type RiskOverviewQueryVariables = Exact<{
  entityId?: string | number | null | undefined;
}>;


export type RiskOverviewQuery = { entities: Array<{ id: string, name: string, shortName: string, entityType: string, licenceExpiry: string | null }>, riskHeatmap: Array<{ likelihood: number, impact: number, count: number }>, risks: Array<{ id: string, code: string, title: string, description: string, category: Types.RiskRiskCategoryEnum, status: Types.RiskRiskStatusEnum, controls: string, inherentLikelihood: number, inherentImpact: number, residualLikelihood: number, residualImpact: number, residualScore: number, inherentScore: number, rating: string, appetite: Types.RiskRiskAppetiteEnum, treatment: Types.RiskRiskTreatmentEnum, nextReviewOn: string | null, lastReviewedOn: string | null, entity: { id: string, shortName: string, name: string }, owner: { id: string, fullName: string } | null, kris: Array<{ id: string, name: string, unit: string, amberThreshold: string, redThreshold: string, direction: Types.RiskKeyRiskIndicatorDirectionEnum, latestRag: string | null, latestConfirmed: boolean | null, readings: Array<{ id: string, periodEnd: string, value: string, rag: string, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null }> }> }>, capitalPositions: Array<{ id: string, periodEnd: string, measure: string, currency: string, availableCapital: string, requiredCapital: string, ratioPercent: string, minimumRatioPercent: string, compliant: boolean, confirmed: boolean, confirmationStatus: string, recordedAt: string, confirmedAt: string | null, rejectionReason: string, canConfirm: boolean, canReject: boolean, entity: { id: string, shortName: string, name: string }, recordedBy: { id: string, fullName: string } | null, confirmedBy: { id: string, fullName: string } | null, rejectedBy: { id: string, fullName: string } | null }>, reinsurancePlacements: Array<{ id: string, client: string, name: string, placementType: Types.RiskReinsurancePlacementPlacementTypeEnum, lineOfBusiness: string, inceptionDate: string, currency: string, retention: string | null, limit: string | null, premium: string | null, leadReinsurer: string, leadSecurityRating: string, placedPercent: string, expiryDate: string, daysToExpiry: number, status: Types.RiskReinsurancePlacementStatusEnum, approvingResolutionReference: string | null, boardApprovalStatus: string, approvalProposedAt: string | null, boardApprovedAt: string | null, approvalRejectionReason: string, canProposeApproval: boolean, canApprove: boolean, canRejectApproval: boolean, entity: { id: string, shortName: string, name: string }, approvalProposedBy: { id: string, fullName: string } | null, boardApprovedBy: { id: string, fullName: string } | null }> };

export type RiskOwnerOptionsQueryVariables = Exact<{ [key: string]: never; }>;


export type RiskOwnerOptionsQuery = { riskOwnerOptions: Array<{ id: string, fullName: string, email: string }> };


export const RiskOverviewDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"RiskOverview"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"entityId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"entities"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"entityType"}},{"kind":"Field","name":{"kind":"Name","value":"licenceExpiry"}}]}},{"kind":"Field","name":{"kind":"Name","value":"riskHeatmap"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"entityId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"entityId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"likelihood"}},{"kind":"Field","name":{"kind":"Name","value":"impact"}},{"kind":"Field","name":{"kind":"Name","value":"count"}}]}},{"kind":"Field","name":{"kind":"Name","value":"risks"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"entityId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"entityId"}}},{"kind":"Argument","name":{"kind":"Name","value":"status"},"value":{"kind":"NullValue"}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"code"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"description"}},{"kind":"Field","name":{"kind":"Name","value":"category"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"controls"}},{"kind":"Field","name":{"kind":"Name","value":"inherentLikelihood"}},{"kind":"Field","name":{"kind":"Name","value":"inherentImpact"}},{"kind":"Field","name":{"kind":"Name","value":"residualLikelihood"}},{"kind":"Field","name":{"kind":"Name","value":"residualImpact"}},{"kind":"Field","name":{"kind":"Name","value":"residualScore"}},{"kind":"Field","name":{"kind":"Name","value":"inherentScore"}},{"kind":"Field","name":{"kind":"Name","value":"rating"}},{"kind":"Field","name":{"kind":"Name","value":"appetite"}},{"kind":"Field","name":{"kind":"Name","value":"treatment"}},{"kind":"Field","name":{"kind":"Name","value":"nextReviewOn"}},{"kind":"Field","name":{"kind":"Name","value":"lastReviewedOn"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"owner"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"kris"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"unit"}},{"kind":"Field","name":{"kind":"Name","value":"amberThreshold"}},{"kind":"Field","name":{"kind":"Name","value":"redThreshold"}},{"kind":"Field","name":{"kind":"Name","value":"direction"}},{"kind":"Field","name":{"kind":"Name","value":"latestRag"}},{"kind":"Field","name":{"kind":"Name","value":"latestConfirmed"}},{"kind":"Field","name":{"kind":"Name","value":"readings"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"last"},"value":{"kind":"IntValue","value":"4"}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"periodEnd"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"rag"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"FigureCheck"}}]}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"capitalPositions"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"entityId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"entityId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"periodEnd"}},{"kind":"Field","name":{"kind":"Name","value":"measure"}},{"kind":"Field","name":{"kind":"Name","value":"currency"}},{"kind":"Field","name":{"kind":"Name","value":"availableCapital"}},{"kind":"Field","name":{"kind":"Name","value":"requiredCapital"}},{"kind":"Field","name":{"kind":"Name","value":"ratioPercent"}},{"kind":"Field","name":{"kind":"Name","value":"minimumRatioPercent"}},{"kind":"Field","name":{"kind":"Name","value":"compliant"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"CapitalCheck"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"reinsurancePlacements"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"entityId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"entityId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"client"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"placementType"}},{"kind":"Field","name":{"kind":"Name","value":"lineOfBusiness"}},{"kind":"Field","name":{"kind":"Name","value":"inceptionDate"}},{"kind":"Field","name":{"kind":"Name","value":"currency"}},{"kind":"Field","name":{"kind":"Name","value":"retention"}},{"kind":"Field","name":{"kind":"Name","value":"limit"}},{"kind":"Field","name":{"kind":"Name","value":"premium"}},{"kind":"Field","name":{"kind":"Name","value":"leadReinsurer"}},{"kind":"Field","name":{"kind":"Name","value":"leadSecurityRating"}},{"kind":"Field","name":{"kind":"Name","value":"placedPercent"}},{"kind":"Field","name":{"kind":"Name","value":"expiryDate"}},{"kind":"Field","name":{"kind":"Name","value":"daysToExpiry"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"FragmentSpread","name":{"kind":"Name","value":"PlacementApproval"}},{"kind":"Field","name":{"kind":"Name","value":"entity"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"shortName"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"FigureCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"KriReadingType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"CapitalCheck"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"CapitalPositionType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"confirmed"}},{"kind":"Field","name":{"kind":"Name","value":"confirmationStatus"}},{"kind":"Field","name":{"kind":"Name","value":"recordedAt"}},{"kind":"Field","name":{"kind":"Name","value":"confirmedAt"}},{"kind":"Field","name":{"kind":"Name","value":"rejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"recordedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"confirmedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"rejectedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canConfirm"}},{"kind":"Field","name":{"kind":"Name","value":"canReject"}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PlacementApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"ReinsurancePlacementType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"approvingResolutionReference"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovalStatus"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedAt"}},{"kind":"Field","name":{"kind":"Name","value":"approvalRejectionReason"}},{"kind":"Field","name":{"kind":"Name","value":"approvalProposedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"boardApprovedBy"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"canProposeApproval"}},{"kind":"Field","name":{"kind":"Name","value":"canApprove"}},{"kind":"Field","name":{"kind":"Name","value":"canRejectApproval"}}]}}]} as unknown as DocumentNode<RiskOverviewQuery, RiskOverviewQueryVariables>;
export const RiskOwnerOptionsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"RiskOwnerOptions"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"riskOwnerOptions"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"email"}}]}}]}}]} as unknown as DocumentNode<RiskOwnerOptionsQuery, RiskOwnerOptionsQueryVariables>;