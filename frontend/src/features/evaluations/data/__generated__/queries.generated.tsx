import * as Types from '../../../../gql/graphql-types';

import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
/** Internal type. DO NOT USE DIRECTLY. */
type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
/** Internal type. DO NOT USE DIRECTLY. */
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** evaluation cycle | kind */
export type EvaluationsEvaluationCycleKindEnum =
  /** Board effectiveness */
  | 'BOARD'
  /** Chair evaluation */
  | 'CHAIR'
  /** Committee effectiveness */
  | 'COMMITTEE'
  /** Director peer review */
  | 'PEER'
  /** Skills matrix self-assessment */
  | 'SKILLS';

/** evaluation cycle | status */
export type EvaluationsEvaluationCycleStatusEnum =
  /** Closed */
  | 'CLOSED'
  /** Draft */
  | 'DRAFT'
  /** Open */
  | 'OPEN';

/** evaluation question | kind */
export type EvaluationsEvaluationQuestionKindEnum =
  /** Rating 1-5 */
  | 'RATING'
  /** Free text */
  | 'TEXT';

export type EvaluationsQueryVariables = Exact<{ [key: string]: never; }>;


export type EvaluationsQuery = { evaluationCycles: Array<{ id: string, title: string, kind: Types.EvaluationsEvaluationCycleKindEnum, year: number, status: Types.EvaluationsEvaluationCycleStatusEnum, anonymous: boolean, closesAt: string | null, submittedByMe: boolean, completionPercent: number, questions: Array<{ id: string, section: string, text: string, kind: Types.EvaluationsEvaluationQuestionKindEnum, order: number }> }> };


export const EvaluationsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"Evaluations"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"evaluationCycles"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"title"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"year"}},{"kind":"Field","name":{"kind":"Name","value":"status"}},{"kind":"Field","name":{"kind":"Name","value":"anonymous"}},{"kind":"Field","name":{"kind":"Name","value":"closesAt"}},{"kind":"Field","name":{"kind":"Name","value":"submittedByMe"}},{"kind":"Field","name":{"kind":"Name","value":"completionPercent"}},{"kind":"Field","name":{"kind":"Name","value":"questions"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"id"}},{"kind":"Field","name":{"kind":"Name","value":"section"}},{"kind":"Field","name":{"kind":"Name","value":"text"}},{"kind":"Field","name":{"kind":"Name","value":"kind"}},{"kind":"Field","name":{"kind":"Name","value":"order"}}]}}]}}]}}]} as unknown as DocumentNode<EvaluationsQuery, EvaluationsQueryVariables>;