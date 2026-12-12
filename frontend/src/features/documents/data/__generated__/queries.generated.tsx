import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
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

export type DocumentsQueryVariables = Exact<{
  boardId?: string | number | null | undefined;
  meetingId?: string | number | null | undefined;
  docType?: string | null | undefined;
  search?: string | null | undefined;
}>;


export type DocumentsQuery = { documents: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum, classification: Types.DocumentsDocumentClassificationEnum, allowDownload: boolean, canDownload: boolean, readByMe: boolean, updatedAt: string, retentionUntil: string | null, legalHold: boolean, canManageRecord: boolean, legalHoldRemovalApproval: { id: string, actionTitle: string, makerName: string, submittedAt: string } | null, author: { id: string, fullName: string } | null, currentVersion: { id: string, versionNumber: number, fileName: string, mimeType: string, sizeBytes: number } | null }> };

export type AnnotationsQueryVariables = Exact<{
  versionId: string | number;
}>;


export type AnnotationsQuery = { annotations: Array<{ id: string, page: number, note: string, sharedWithBoard: boolean, createdAt: string, user: { id: string, fullName: string } }> };

export type DocumentsDueForDisposalQueryVariables = Exact<{ [key: string]: never; }>;


export type DocumentsDueForDisposalQuery = { documentsDueForDisposal: Array<{ id: string, title: string, docType: Types.DocumentsDocumentDocTypeEnum, classification: Types.DocumentsDocumentClassificationEnum, retentionUntil: string | null, boardName: string | null, canSubmitDisposal: boolean, disposalApproval: { id: string, actionTitle: string, makerName: string, submittedAt: string } | null }> };


export const DocumentsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Documents"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"meetingId"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"docType"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"search"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"documents"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"boardId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"boardId"}}},{"kind":"Argument","name":{"kind":"Name","value":"meetingId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"meetingId"}}},{"kind":"Argument","name":{"kind":"Name","value":"docType"},"value":{"kind":"Variable","name":{"kind":"Name","value":"docType"}}},{"kind":"Argument","name":{"kind":"Name","value":"search"},"value":{"kind":"Variable","name":{"kind":"Name","value":"search"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}},{"kind":"Field","name":{"kind":"Name","value":"classification"}},{"kind":"Field","name":{"kind":"Name","value":"allowDownload"}},{"kind":"Field","name":{"kind":"Name","value":"canDownload"}},{"kind":"Field","name":{"kind":"Name","value":"readByMe"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}},{"kind":"Field","name":{"kind":"Name","value":"retentionUntil"}},{"kind":"Field","name":{"kind":"Name","value":"legalHold"}},{"kind":"Field","name":{"kind":"Name","value":"canManageRecord"}},{"kind":"Field","name":{"kind":"Name","value":"legalHoldRemovalApproval"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"PendingRecordApproval"}}]}},{"kind":"Field","name":{"kind":"Name","value":"author"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"currentVersion"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"versionNumber"}},{"kind":"Field","name":{"kind":"Name","value":"fileName"}},{"kind":"Field","name":{"kind":"Name","value":"mimeType"}},{"kind":"Field","name":{"kind":"Name","value":"sizeBytes"}}]}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PendingRecordApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PendingApproval"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"actionTitle"}},{"kind":"Field","name":{"kind":"Name","value":"makerName"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}}]}}]} as unknown as DocumentNode<DocumentsQuery, DocumentsQueryVariables>;
export const AnnotationsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Annotations"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"versionId"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"ID"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"annotations"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"versionId"},"value":{"kind":"Variable","name":{"kind":"Name","value":"versionId"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"page"}},{"kind":"Field","name":{"kind":"Name","value":"note"}},{"kind":"Field","name":{"kind":"Name","value":"sharedWithBoard"}},{"kind":"Field","name":{"kind":"Name","value":"createdAt"}},{"kind":"Field","name":{"kind":"Name","value":"user"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}}]}}]}}]}}]} as unknown as DocumentNode<AnnotationsQuery, AnnotationsQueryVariables>;
export const DocumentsDueForDisposalDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"DocumentsDueForDisposal"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"documentsDueForDisposal"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"docType"}},{"kind":"Field","name":{"kind":"Name","value":"classification"}},{"kind":"Field","name":{"kind":"Name","value":"retentionUntil"}},{"kind":"Field","name":{"kind":"Name","value":"boardName"}},{"kind":"Field","name":{"kind":"Name","value":"canSubmitDisposal"}},{"kind":"Field","name":{"kind":"Name","value":"disposalApproval"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"PendingRecordApproval"}}]}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PendingRecordApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PendingApproval"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"actionTitle"}},{"kind":"Field","name":{"kind":"Name","value":"makerName"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}}]}}]} as unknown as DocumentNode<DocumentsDueForDisposalQuery, DocumentsDueForDisposalQueryVariables>;