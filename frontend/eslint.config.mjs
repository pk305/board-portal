import nextCoreWebVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";
import { defineConfig, globalIgnores } from "eslint/config";

// eslint-config-next registers eslint-plugin-jsx-a11y but turns on only a few
// of its rules. Turn on its whole recommended set (WCAG 2.2 AA, document 06);
// the plugin object comes from the Next config, so no extra dependency.
const jsxA11y = nextCoreWebVitals.find((c) => c.plugins?.["jsx-a11y"])?.plugins["jsx-a11y"];
if (!jsxA11y) throw new Error("eslint-config-next no longer registers jsx-a11y; update eslint.config.mjs");

export default defineConfig([
  ...nextCoreWebVitals,
  ...nextTypescript,
  {
    files: ["**/*.{js,jsx,mjs,ts,tsx}"],
    rules: {
      ...jsxA11y.configs.recommended.rules,
      // Our form controls are components (shadcn/Radix), which the rule cannot
      // see through by default. <label> wrapping one of these labels it.
      "jsx-a11y/label-has-associated-control": [
        "error",
        { assert: "either", depth: 3, controlComponents: ["Input", "Textarea", "Switch", "Checkbox", "SelectTrigger"] },
      ],
    },
  },
  globalIgnores([
    ".next/**",
    "node_modules/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    "**/__generated__/**",
    "src/gql/**",
    "test-results/**",
    "playwright-report/**",
  ]),
]);
