import type { NextConfig } from "next";

const config: NextConfig = {
  serverExternalPackages: ["@remotion/bundler", "@remotion/renderer"],
  outputFileTracingIncludes: { "/api/plan": ["./.claude/skills/saas-motion/SKILL.md"] },
};
export default config;
