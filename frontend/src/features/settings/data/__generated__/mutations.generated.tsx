import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
export type UpdateSystemSettingsInput = {
  checkerEscalationWorkingDays?: number | null | undefined;
  circularResolutionMaxDays?: number | null | undefined;
  circularResolutionsAllowed?: boolean | null | undefined;
  electronicVotesAllowed?: boolean | null | undefined;
  inMeetingVoteRequiresQuorum?: boolean | null | undefined;
  latePackPolicy?: string | null | undefined;
  loginLockoutMinutes?: number | null | undefined;
  loginMaxFailedAttempts?: number | null | undefined;
  mfaRequired?: boolean | null | undefined;
  packNoticeDays?: number | null | undefined;
  sessionIdleTimeoutMinutes?: number | null | undefined;
};

export type UpdateSystemSettingsMutationVariables = Exact<{
  data: Types.UpdateSystemSettingsInput;
}>;


export type UpdateSystemSettingsMutation = { updateSystemSettings: { sessionIdleTimeoutMinutes: number, loginMaxFailedAttempts: number, loginLockoutMinutes: number, mfaRequired: boolean, mfaEnforcedByServer: boolean, effectiveMfaRequired: boolean, packNoticeDays: number, latePackPolicy: string, inMeetingVoteRequiresQuorum: boolean, circularResolutionMaxDays: number, electronicVotesAllowed: boolean, circularResolutionsAllowed: boolean, checkerEscalationWorkingDays: number, updatedAt: string, updatedByName: string | null } };


export const UpdateSystemSettingsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"mutation","name":{"kind":"Name","value":"UpdateSystemSettings"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"data"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"UpdateSystemSettingsInput"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"updateSystemSettings"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"data"},"value":{"kind":"Variable","name":{"kind":"Name","value":"data"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"FragmentSpread","name":{"kind":"Name","value":"SystemSettingsFields"}}]}}]}},{"kind":"FragmentDefinition","name":{"kind":"Name","value":"SystemSettingsFields"},"typeCondition":{"kind":"NamedType","name":{"kind":"Name","value":"SystemSettingsType"}},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"sessionIdleTimeoutMinutes"}},{"kind":"Field","name":{"kind":"Name","value":"loginMaxFailedAttempts"}},{"kind":"Field","name":{"kind":"Name","value":"loginLockoutMinutes"}},{"kind":"Field","name":{"kind":"Name","value":"mfaRequired"}},{"kind":"Field","name":{"kind":"Name","value":"mfaEnforcedByServer"}},{"kind":"Field","name":{"kind":"Name","value":"effectiveMfaRequired"}},{"kind":"Field","name":{"kind":"Name","value":"packNoticeDays"}},{"kind":"Field","name":{"kind":"Name","value":"latePackPolicy"}},{"kind":"Field","name":{"kind":"Name","value":"inMeetingVoteRequiresQuorum"}},{"kind":"Field","name":{"kind":"Name","value":"circularResolutionMaxDays"}},{"kind":"Field","name":{"kind":"Name","value":"electronicVotesAllowed"}},{"kind":"Field","name":{"kind":"Name","value":"circularResolutionsAllowed"}},{"kind":"Field","name":{"kind":"Name","value":"checkerEscalationWorkingDays"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}},{"kind":"Field","name":{"kind":"Name","value":"updatedByName"}}]}}]} as unknown as DocumentNode<UpdateSystemSettingsMutation, UpdateSystemSettingsMutationVariables>;