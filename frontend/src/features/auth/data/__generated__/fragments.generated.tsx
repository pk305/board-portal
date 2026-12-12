import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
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

export type UserFieldsFragment = { id: string, email: string, fullName: string, initials: string, firstName: string, lastName: string, role: Types.AccountsUserRoleEnum, directorType: Types.AccountsUserDirectorTypeEnum, title: string };

export const UserFieldsFragmentDoc = {"kind":"Document","definitions":[{"kind":"FragmentDefinition","name":{"kind":"Name","value":"UserFields"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"UserType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"email"}},{"kind":"Field","name":{"kind":"Name","value":"fullName"}},{"kind":"Field","name":{"kind":"Name","value":"initials"}},{"kind":"Field","name":{"kind":"Name","value":"firstName"}},{"kind":"Field","name":{"kind":"Name","value":"lastName"}},{"kind":"Field","name":{"kind":"Name","value":"role"}},{"kind":"Field","name":{"kind":"Name","value":"directorType"}},{"kind":"Field","name":{"kind":"Name","value":"title"}}]}}]} as unknown as DocumentNode<UserFieldsFragment, unknown>;