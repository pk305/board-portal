import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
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

/** resolution | category */
export type ResolutionsResolutionCategoryEnum =
  /** Appointments */
  | 'APPOINTMENT'
  /** Financial statements / dividends */
  | 'FINANCIAL'
  /** General */
  | 'GENERAL'
  /** Investment policy / mandate */
  | 'INVESTMENT'
  /** Policy approval */
  | 'POLICY'
  /** Regulatory submission */
  | 'REGULATORY'
  /** Reinsurance placement approval */
  | 'REINSURANCE'
  /** Risk appetite / risk management */
  | 'RISK';

/** resolution | method */
export type ResolutionsResolutionMethodEnum =
  /** Circular / written resolution */
  | 'CIRCULAR'
  /** Electronic vote */
  | 'ELECTRONIC'
  /** Voted in meeting */
  | 'IN_MEETING';

/** resolution | resolution type */
export type ResolutionsResolutionResolutionTypeEnum =
  /** Ordinary (simple majority) */
  | 'ORDINARY'
  /** Special (75%) */
  | 'SPECIAL'
  /** Unanimous */
  | 'UNANIMOUS';

/** resolution | status */
export type ResolutionsResolutionStatusEnum =
  /** Draft */
  | 'DRAFT'
  /** Failed */
  | 'FAILED'
  /** Open */
  | 'OPEN'
  /** Passed */
  | 'PASSED'
  /** Withdrawn */
  | 'WITHDRAWN';

/** vote | choice */
export type ResolutionsVoteChoiceEnum =
  /** Abstain */
  | 'ABSTAIN'
  /** Against */
  | 'AGAINST'
  /** For */
  | 'FOR';

export type ResolutionsQueryVariables = Exact<{
  status?: string | null | undefined;
}>;


export type ResolutionsQuery = { resolutions: Array<{ id: string, reference: string, title: string, category: Types.ResolutionsResolutionCategoryEnum, resolutionType: Types.ResolutionsResolutionResolutionTypeEnum, method: Types.ResolutionsResolutionMethodEnum, status: Types.ResolutionsResolutionStatusEnum, closesAt: string | null, closedAt: string | null, boardName: string, canVote: boolean }> };

export type ResolutionDetailQueryVariables = Exact<{
  id: string | number;
}>;


export type ResolutionDetailQuery = { resolution: { id: string, reference: string, title: string, body: string, category: Types.ResolutionsResolutionCategoryEnum, resolutionType: Types.ResolutionsResolutionResolutionTypeEnum, method: Types.ResolutionsResolutionMethodEnum, status: Types.ResolutionsResolutionStatusEnum, secretBallot: boolean, opensAt: string | null, closesAt: string | null, closedAt: string | null, outcomeNote: string, boardName: string, canVote: boolean, lapsesAt: string | null, meetingQuorumConfirmed: boolean | null, canManage: boolean, draftedByMe: boolean, needsApproval: boolean, openBlockedReason: string | null, closeBlockedReason: string | null, withdrawBlockedReason: string | null, pendingApproval: { id: string, actionTitle: string, makerName: string, submittedAt: string } | null, supportingDocuments: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum, allowDownload: boolean, canDownload: boolean, currentVersion: { id: string } | null }>, myVote: { choice: Types.ResolutionsVoteChoiceEnum, castAt: string | null, receiptHash: string } | null, tally: { eligible: number, votesFor: number, against: number, abstain: number, notVoted: number, percentFor: number, passed: boolean, quorumBlocked: boolean } | null, votes: Array<{ id: string, choice: Types.ResolutionsVoteChoiceEnum, comment: string | null, castAt: string | null, voter: { id: string, fullName: string } | null }> } };

export type ResolutionFormBoardsQueryVariables = Exact<{ [key: string]: never; }>;


export type ResolutionFormBoardsQuery = { myBoards: Array<{ id: string, name: string, canManage: boolean }> };

export type ResolutionFormLinksQueryVariables = Exact<{
  boardId: string | number;
}>;


export type ResolutionFormLinksQuery = { meetings: Array<{ id: string, title: string, startsAt: string, status: Types.MeetingsMeetingStatusEnum, agenda: Array<{ id: string, number: string, title: string }> }>, documents: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum }> };


export const ResolutionsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Resolutions"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"status"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"resolutions"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"status"},"value":{"kind":"Variable","name":{"kind":"Name","value":"status"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"reference"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"category"}},{"kind":"Field","name":{"kind":"Name","value":"resolutionType"}},{"kind":"Field","name":{"kind":"Name","value":"method"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"closesAt"}},{"kind":"Field","name":{"kind":"Name","value":"closedAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardName"}},{"kind":"Field","name":{"kind":"Name","value":"canVote"}}]}}]}}]} as unknown as DocumentNode<ResolutionsQuery, ResolutionsQueryVariables>;
export const ResolutionDetailDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"ResolutionDetail"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"id"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"resolution"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"id"},"value":{"kind":"Variable","name":{"kind":"Name","value":"id"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"reference"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"body"}},{"kind":"Field","name":{"kind":"Name","value":"category"}},{"kind":"Field","name":{"kind":"Name","value":"resolutionType"}},{"kind":"Field","name":{"kind":"Name","value":"method"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"secretBallot"}},{"kind":"Field","name":{"kind":"Name","value":"opensAt"}},{"kind":"Field","name":{"kind":"Name","value":"closesAt"}},{"kind":"Field","name":{"kind":"Name","value":"closedAt"}},{"kind":"Field","name":{"kind":"Name","value":"outcomeNote"}},{"kind":"Field","name":{"kind":"Name","value":"boardName"}},{"kind":"Field","name":{"kind":"Name","value":"canVote"}},{"kind":"Field","name":{"kind":"Name","value":"lapsesAt"}},{"kind":"Field","name":{"kind":"Name","value":"meetingQuorumConfirmed"}},{"kind":"Field","name":{"kind":"Name","value":"canManage"}},{"kind":"Field","name":{"kind":"Name","value":"draftedByMe"}},{"kind":"Field","name":{"kind":"Name","value":"needsApproval"}},{"kind":"Field","name":{"kind":"Name","value":"pendingApproval"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"actionTitle"}},{"kind":"Field","name":{"kind":"Name","value":"makerName"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}}]}},{"kind":"Field","name":{"kind":"Name","value":"openBlockedReason"}},{"kind":"Field","name":{"kind":"Name","value":"closeBlockedReason"}},{"kind":"Field","name":{"kind":"Name","value":"withdrawBlockedReason"}},{"kind":"Field","name":{"kind":"Name","value":"supportingDocuments"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}},{"kind":"Field","name":{"kind":"Name","value":"allowDownload"}},{"kind":"Field","name":{"kind":"Name","value":"canDownload"}},{"kind":"Field","name":{"kind":"Name","value":"currentVersion"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"myVote"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"choice"}},{"kind":"Field","name":{"kind":"Name","value":"castAt"}},{"kind":"Field","name":{"kind":"Name","value":"receiptHash"}}]}},{"kind":"Field","name":{"kind":"Name","value":"tally"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"eligible"}},{"kind":"Field","name":{"kind":"Name","value":"votesFor"}},{"kind":"Field","name":{"kind":"Name","value":"against"}},{"kind":"Field","name":{"kind":"Name","value":"abstain"}},{"kind":"Field","name":{"kind":"Name","value":"notVoted"}},{"kind":"Field","name":{"kind":"Name","value":"percentFor"}},{"kind":"Field","name":{"kind":"Name","value":"passed"}},{"kind":"Field","name":{"kind":"Name","value":"quorumBlocked"}}]}},{"kind":"Field","name":{"kind":"Name","value":"votes"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"choice"}},{"kind":"Field","name":{"kind":"Name","value":"comment"}},{"kind":"Field","name":{"kind":"Name","value":"castAt"}},{"kind":"Field","name":{"kind":"Name","value":"voter"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}}]}}]} as unknown as DocumentNode<ResolutionDetailQuery, ResolutionDetailQueryVariables>;
export const ResolutionFormBoardsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"ResolutionFormBoards"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"myBoards"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"canManage"}}]}}]}}]} as unknown as DocumentNode<ResolutionFormBoardsQuery, ResolutionFormBoardsQueryVariables>;
export const ResolutionFormLinksDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"ResolutionFormLinks"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"meetings"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"boardId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"startsAt"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"agenda"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"number"}},{"kind":"Field","name":{"kind":"Name","value":"title"}}]}}]}},{"kind":"Field","name":{"kind":"Name","value":"documents"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"boardId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}}]}}]}}]} as unknown as DocumentNode<ResolutionFormLinksQuery, ResolutionFormLinksQueryVariables>;