import { GoogleGenAI } from "@google/genai";
import { STYLES, parsePlan, planSchema, type Plan } from "@/lib/plan";
import { pickStyle, skillContext } from "@/lib/skill";

export async function POST(req: Request) {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) return Response.json({ error: "GEMINI_API_KEY is not set in .env.local" }, { status: 500 });

  const body = await req.json().catch(() => null);
  const prompt = typeof body?.prompt === "string" ? body.prompt.trim().slice(0, 2000) : "";
  if (!prompt) return Response.json({ error: "Empty prompt" }, { status: 400 });
  const media = Array.isArray(body.media)
    ? body.media.slice(0, 100).map((m: Record<string, unknown>) => ({ id: String(m.id), name: String(m.name).slice(0, 120), kind: String(m.kind) }))
    : [];
  const current: Plan | null = body.plan ?? null;
  const style = STYLES.includes(current?.style as Plan["style"]) ? current!.style : pickStyle(prompt);

  const ai = new GoogleGenAI({ apiKey });
  try {
    const res = await ai.models.generateContent({
      model: "gemini-3.8-flash",
      contents: JSON.stringify({ request: prompt, media, currentPlan: current }),
      config: {
        systemInstruction:
          `You are MotionCut's edit planner. Turn the request into a video edit plan using Style ${style} of this rulebook:\n\n${skillContext(style)}\n\n` +
          "Answer only with JSON matching the schema. Times are in seconds, scenes must not overlap. " +
          "Only use mediaId/audioId values from the media list; never invent product screens, logos or numbers. " +
          "If currentPlan is given, apply the request as an edit to it and return the full updated plan.",
        responseMimeType: "application/json",
        responseJsonSchema: planSchema,
      },
    });
    const plan = parsePlan(JSON.parse(res.text ?? ""), new Set(media.map((m: { id: string }) => m.id)));
    return Response.json({ plan });
  } catch (e) {
    return Response.json({ error: `Gemini failed: ${(e as Error).message}` }, { status: 502 });
  }
}
