import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** action item | status */
export type MeetingsActionItemStatusEnum =
  /** Cancelled */
  | 'CANCELLED'
  /** Done */
  | 'DONE'
  /** In Progress */
  | 'IN_PROGRESS'
  /** Open */
  | 'OPEN'
  /** Overdue */
  | 'OVERDUE';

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

export type DashboardQueryVariables = Exact<{ [key: string]: never; }>;


export type DashboardQuery = { dashboardStats: { upcomingMeetings: number, pendingVotes: number, openActionItems: number, overdueActionItems: number, unreadPapers: number, pendingAttestations: number, unreadNotifications: number }, meetings: Array<{ id: string, title: string, startsAt: string, location: string, status: Types.MeetingsMeetingStatusEnum, myRsvp: string | null, board: { id: string, name: string } }>, pendingVotes: Array<{ id: string, reference: string, title: string, closesAt: string | null, boardName: string }>, myActionItems: Array<{ id: string, title: string, dueDate: string, status: Types.MeetingsActionItemStatusEnum }> };


export const DashboardDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Dashboard"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"dashboardStats"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"upcomingMeetings"}},{"kind":"Field","name":{"kind":"Name","value":"pendingVotes"}},{"kind":"Field","name":{"kind":"Name","value":"openActionItems"}},{"kind":"Field","name":{"kind":"Name","value":"overdueActionItems"}},{"kind":"Field","name":{"kind":"Name","value":"unreadPapers"}},{"kind":"Field","name":{"kind":"Name","value":"pendingAttestations"}},{"kind":"Field","name":{"kind":"Name","value":"unreadNotifications"}}]}},{"kind":"Field","name":{"kind":"Name","value":"meetings"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"upcoming"},"value":{"kind":"BooleanValue","value":true}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"startsAt"}},{"kind":"Field","name":{"kind":"Name","value":"location"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"board"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"name"}}]}},{"kind":"Field","name":{"kind":"Name","value":"myRsvp"}}]}},{"kind":"Field","name":{"kind":"Name","value":"pendingVotes"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"reference"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"closesAt"}},{"kind":"Field","name":{"kind":"Name","value":"boardName"}}]}},{"kind":"Field","name":{"kind":"Name","value":"myActionItems"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"dueDate"}},{"kind":"Field","name":{"kind":"Name","value":"status"}}]}}]}}]} as unknown as DocumentNode<DashboardQuery, DashboardQueryVariables>;