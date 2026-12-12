import type { CodegenConfig } from "@graphql-codegen/cli";

const scalars = {
  Date: "string",
  DateTime: "string",
  Decimal: "string",
  JSON: "Record<string, unknown>",
  UUID: "string",
} as const;

const config: CodegenConfig = {
  overwrite: true,
  schema: "../backend/schema.graphql",
  documents: "src/features/**/*.graphql",
  generates: {
    "src/features/": {
      preset: "near-operation-file",
      presetConfig: {
        extension: ".generated.tsx",
        baseTypesPath: "../gql/graphql-types.ts",
        folder: "__generated__",
      },
      plugins: ["typescript-operations", "typed-document-node"],
      config: { scalars },
    },

    "src/gql/graphql-types.ts": {
      plugins: ["typescript"],
      config: { scalars },
    },
  },
};

export default config;
