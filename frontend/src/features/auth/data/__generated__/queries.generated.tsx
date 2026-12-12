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

/** user | role */
export type AccountsUserRoleEnum =
  /** Auditor */
  | 'AUDITOR'
  /** Board chair */
  | 'CHAIR'
  /** Company secretary */
  | 'COMPANY_SECRETARY'
  /** Director */
  | 'DIRECTOR'
  /** Executive / management */
  | 'EXECUTIVE'
  /** Observer */
  | 'OBSERVER'
  /** System administrator */
  | 'SUPER_ADMIN';

export type MeQueryVariables = Exact<{ [key: string]: never; }>;


export type MeQuery = { me: { mfaEnabled: boolean, phone: string, timezone: string, lastLogin: string | null, privacyNoticeAcceptedAt: string | null, id: string, email: string, fullName: string, initials: string, firstName: string, lastName: string, role: Types.AccountsUserRoleEnum, directorType: Types.AccountsUserDirectorTypeEnum, title: string } };


export const MeDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Me"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"me"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"UserFields"}},{"kind":"Field","name":{"kind":"Name","value":"mfaEnabled"}},{"kind":"Field","name":{"kind":"Name","value":"phone"}},{"kind":"Field","name":{"kind":"Name","value":"timezone"}},{"kind":"Field","name":{"kind":"Name","value":"lastLogin"}},{"kind":"Field","name":{"kind":"Name","value":"privacyNoticeAcceptedAt"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"UserFields"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"UserType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"email"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"initials"}},{"kind":"Field","name":{"kind":"Name","value":"firstName"}},{"kind":"Field","name":{"kind":"Name","value":"lastName"}},{"kind":"Field","name":{"kind":"Name","value":"role"}},{"kind":"Field","name":{"kind":"Name","value":"directorType"}},{"kind":"Field","name":{"kind":"Name","value":"title"}}]}}]} as unknown as DocumentNode<MeQuery, MeQueryVariables>;