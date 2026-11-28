import { handleUpload, type HandleUploadBody } from "@vercel/blob/client";
import { ACCEPT, UPLOAD_LIMIT, type MediaKind } from "@/lib/plan";

// Issues a short-lived token so the browser uploads straight to Vercel Blob (no file passes through this function).
export async function POST(req: Request) {
  try {
    const body = (await req.json()) as HandleUploadBody;
    const json = await handleUpload({
      body,
      request: req,
      onBeforeGenerateToken: async (_pathname, kind) => {
        if (!kind || !(kind in ACCEPT)) throw new Error("Unknown media kind");
        return { allowedContentTypes: [ACCEPT[kind as MediaKind]], maximumSizeInBytes: UPLOAD_LIMIT, addRandomSuffix: true };
      },
    });
    return Response.json(json);
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 400 });
  }
}
