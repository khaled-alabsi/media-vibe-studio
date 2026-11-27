import markdown from "@eslint/markdown";
import staticviewEslint from "@staticview/eslint-plugin";
import { defineConfig, globalIgnores } from "eslint/config";

export default defineConfig(globalIgnores(["dist/**"]), {
  files: ["pages/**/*.md"],
  plugins: { markdown, sv: staticviewEslint },
  language: "markdown/commonmark",
  rules: {
    "sv/no-restricted-phrases": [
      "error",
      {
        patterns: [
          {
            pattern: String.raw`,\s+so\b`,
            message:
              'Rewrite without ", so": keep the result as the main clause and drop the cause, or lead with "Since" and a short cause.',
          },
        ],
      },
    ],
  },
});
