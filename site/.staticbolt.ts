import { defineConfig } from "@staticbolt/core";
import * as plugins from "@staticbolt/core/plugins";
import { rehypeExpressiveCodeOptions } from "@staticbolt/docs/ec-config";
import * as theme from "@staticbolt/docs/plugins";
import postcssPresetEnv from "postcss-preset-env";
import rehypeAutolinkHeadings, { type Options as RehypeAutolinkHeadingsOptions } from "rehype-autolink-headings";
import rehypeCallouts from "rehype-callouts";

const siteUrl = "https://khaled-alabsi.github.io/media-vibe-studio";

export default defineConfig({
  plugins: [
    plugins.loadSourcesPlugin({ include: ["./pages/**/*.{html,md}"] }),
    plugins.transformJsPlugin(),
    plugins.transformCssPlugin({ plugins: [postcssPresetEnv()] }),
    plugins.bundlePackagesPlugin(),

    theme.contentPlugin({
      include: ["pages/**/*.{html,md}"],
      baseDirectory: "pages",
      layouts: { default: "@layouts/document.layout.html" },
      customizations: {
        "~/index.md": {},
        "~/installation.md": {},
        "~/container.md": {},
        "~/making-a-video.md": {},
        "~/studio.md": {},
        "~/request-folders.md": {},
        "~/step-by-step.md": {},
        "~/fixing-a-video.md": {},
        "~/what-a-video-can-show.md": {},
        "~/templates.md": {},
        "~/agent-skill.md": {},
        "~/skill-mode-setup.md": {},
        "~/settings.md": {},
        "~/how-it-works.md": {},
        "~/phase-by-phase.md": {},
        "~/technology.md": {},
        "~/limitations.md": {},
      },
    }),

    // Html plugins
    plugins.htmlEnvOnlyPlugin(),
    plugins.htmlLayoutPlugin({ tags: ["layout", "part", "icon"] }),
    plugins.htmlPagesPlugin(),
    plugins.htmlInsertPlugin(),
    plugins.htmlBundleStylePlugin(),
    plugins.htmlBundleScriptPlugin(),
    plugins.htmlInlineTextPlugin(),
    plugins.htmlMarkdownPlugin(),
    plugins.htmlMergeStylesPlugin(),
    plugins.htmlBuildTimeScript(),
    theme.htmlCodeBlockPlugin({ rehypeExpressiveCodeOptions }),

    // Post build
    plugins.writeFilesPlugin({ clean: true, minify: { enabled: true } }),
    plugins.copyAssetsPlugin(),
    theme.themeAssetsPlugin(),
    plugins.sitemapPlugin({ sitemapUrl: `${siteUrl}/` }),
    theme.pagefindPlugin(),
    theme.llmsPlugin({
      siteUrl,
      title: "Media Vibe Studio",
      summary: "Narrated videos with animated diagrams, made from a topic or a Markdown document, by command line, a web studio, or a container.",
    }),
    plugins.analyzeOutputPlugin({
      skipUnusedFiles: true,
      exclude: ["pagefind/**", "*.txt", "sitemap.xml", "**/*.md"],
    }),

    // Core plugins
    plugins.developmentServerPlugin(),
    plugins.coreMarkdownPlugin({
      allowDangerousHtml: true,
      rehypePlugins: [
        theme.wrapTables,
        [
          rehypeAutolinkHeadings,
          { behavior: "append", properties: { ariaHidden: "true", tabIndex: -1 } } satisfies RehypeAutolinkHeadingsOptions,
        ],
        rehypeCallouts,
        [theme.cachedRehypeExpressiveCode, rehypeExpressiveCodeOptions],
      ],
    }),
    theme.ecCachePlugin(),
    plugins.coreHtmlPlugin(),
    plugins.coreScriptPlugin(),
    plugins.coreStylePlugin(),

    // Cli plugins
    plugins.buildCliPlugin(),
    plugins.serveCliPlugin(),
  ],
});
