import { readFileSync } from "node:fs";
import { join } from "node:path";

// Mirrors the rulebook's "Style picker" so only the matching style section is sent.
export function pickStyle(prompt: string): string {
  const p = prompt.toLowerCase();
  if (/long[- ]?form|long video|youtube video|podcast|course/.test(p)) return "F";
  if (/gen ?alpha|loop|pinterest/.test(p)) return "C";
  if (/gen ?beta|talking head|face on camera/.test(p)) return "D";
  if (/gen ?z|pastel|trendy|student|fun\b/.test(p)) return "B";
  if (/\bai\b|prompt box|ui reveal|launch/.test(p)) return "E";
  return "A";
}

// Intro (picker, asset rule, order of work) + design principles + one style + text library.
export function skillContext(style: string): string {
  const md = readFileSync(join(process.cwd(), ".claude/skills/saas-motion/SKILL.md"), "utf8");
  const parts = md.split(/^(?=# )/m);
  const find = (h: string) => parts.find((s) => s.startsWith(h)) ?? "";
  return [find("# SaaS Motion"), find("# DESIGN PRINCIPLES"), find(`# STYLE ${style} `), find("# TEXT ANIMATION")].join("\n");
}
