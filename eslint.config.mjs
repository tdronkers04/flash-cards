import nx from "@nx/eslint-plugin";
import prettier from "eslint-config-prettier";

export default [
  { ignores: ["**/dist", "**/coverage", "**/.nx", "**/.venv", "**/node_modules"] },
  ...nx.configs["flat/base"],
  ...nx.configs["flat/typescript"],
  ...nx.configs["flat/javascript"],
  {
    files: ["**/*.{js,jsx,ts,tsx,mjs,mts}"],
    rules: {
      "@nx/enforce-module-boundaries": [
        "error",
        {
          allow: ["^.*/eslint\\.config\\.mjs$"],
          depConstraints: [
            { sourceTag: "lang:ts", onlyDependOnLibsWithTags: ["lang:ts"] },
            { sourceTag: "scope:web", onlyDependOnLibsWithTags: ["scope:api-client"] },
            { sourceTag: "type:app", onlyDependOnLibsWithTags: ["type:lib"] },
            { sourceTag: "type:lib", onlyDependOnLibsWithTags: ["type:lib"] },
            { sourceTag: "type:e2e", onlyDependOnLibsWithTags: ["type:lib"] },
          ],
        },
      ],
    },
  },
  prettier,
];
