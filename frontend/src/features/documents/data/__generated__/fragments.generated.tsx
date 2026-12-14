import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** folder | classification */
export type DocumentsFolderClassificationEnum =
  /** Confidential */
  | 'CONFIDENTIAL'
  /** Internal */
  | 'INTERNAL'
  /** Public */
  | 'PUBLIC'
  /** Strictly confidential (board only) */
  | 'RESTRICTED';

export type PendingRecordApprovalFragment = { id: string, actionTitle: string, makerName: string, submittedAt: string };

export type LibraryFolderFragment = { id: string, name: string, classification: Types.DocumentsFolderClassificationEnum, boardId: string | null, boardName: string | null };

export const PendingRecordApprovalFragmentDoc = {"kind":"Document","definitions":[{"kind":"FragmentDefinition","name":{"kind":"Name","value":"PendingRecordApproval"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"PendingApproval"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"actionTitle"}},{"kind":"Field","name":{"kind":"Name","value":"makerName"}},{"kind":"Field","name":{"kind":"Name","value":"submittedAt"}}]}}]} as unknown as DocumentNode<PendingRecordApprovalFragment, unknown>;
export const LibraryFolderFragmentDoc = {"kind":"Document","definitions":[{"kind":"FragmentDefinition","name":{"kind":"Name","value":"LibraryFolder"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"FolderType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}},{"kind":"Field","name":{"kind":"Name","value":"classification"}},{"kind":"Field","name":{"kind":"Name","value":"boardId"}},{"kind":"Field","name":{"kind":"Name","value":"boardName"}}]}}]} as unknown as DocumentNode<LibraryFolderFragment, unknown>;