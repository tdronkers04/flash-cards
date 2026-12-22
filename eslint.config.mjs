import nx from "@nx/eslint-plugin";
import prettier from "eslint-config-prettier";

export default [
  { ignores: ["**/dist", "**/coverage", "**/.nx", "**/.venv", "**/node_modules"] },
  ...nx.configs["flat/base"],
  ...nx.configs["flat/typescript"],
  ...nx.configs["flat/javascript"],
  prettier,
];
