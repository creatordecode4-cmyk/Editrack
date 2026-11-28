import { test } from "node:test";
import assert from "node:assert/strict";
import { isBlobUrl, parsePlan, planFrames } from "./plan.ts";
import { pickStyle, skillContext } from "./skill.ts";

test("parsePlan clamps bad values and drops unknown media", () => {
  const p = parsePlan(
    {
      title: "X",
      style: "Z",
      audioId: "nope",
      scenes: [{ start: -5, duration: 999, headline: "Hi", animation: "spin", bg: ["red"], accent: "#abcdef", mediaId: "m1" }, { mediaId: "bad" }],
    },
    new Set(["m1"]),
  );
  assert.equal(p.style, "A");
  assert.equal(p.audioId, undefined);
  assert.deepEqual(p.scenes[0], { start: 0, duration: 30, headline: "Hi", sub: undefined, animation: "maskedRise", mediaId: "m1", bg: ["#06080E", "#121214"], accent: "#abcdef" });
  assert.equal(p.scenes[1].mediaId, undefined);
  assert.equal(planFrames(p), 900);
});

test("parsePlan rejects empty plans", () => {
  assert.throws(() => parsePlan({ scenes: [] }, new Set()));
  assert.throws(() => parsePlan(null, new Set()));
});

test("style picker and rulebook sections", () => {
  assert.equal(pickStyle("make a 30s SaaS promo"), "A");
  assert.equal(pickStyle("Edit my long-form YouTube video"), "F");
  assert.equal(pickStyle("gen z ad for my app"), "B");
  const ctx = skillContext("A");
  assert.match(ctx, /# STYLE A - Dark glass-UI promo/);
  assert.doesNotMatch(ctx, /# STYLE B/);
  assert.match(ctx, /# DESIGN PRINCIPLES/);
});

test("isBlobUrl only accepts our blob store", () => {
  assert.ok(isBlobUrl("https://abc123.public.blob.vercel-storage.com/image/shot-x1.png"));
  assert.ok(!isBlobUrl("https://evil.com/x.png"));
  assert.ok(!isBlobUrl("https://abc.public.blob.vercel-storage.com.evil.com/x.png"));
  assert.ok(!isBlobUrl("http://169.254.169.254/latest"));
});
