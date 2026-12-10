import { describe, expect, it } from "vitest";
import { parseEvent, readSse } from "../sse";

function streamOf(...chunks: string[]): Response {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(new TextEncoder().encode(chunk));
      controller.close();
    },
  });
  return new Response(body);
}

async function collect(response: Response) {
  const frames = [];
  for await (const frame of readSse(response)) frames.push(frame);
  return frames;
}

describe("readSse", () => {
  it("joins events split across network chunks", async () => {
    const frames = await collect(
      streamOf('data: {"type":"delta","te', 'xt":"Hel"}\n\ndata: {"type":"delta","text":"lo"}\n', '\ndata: {"type":"done","source":"claude"}\n\n'),
    );
    expect(frames).toEqual([
      { type: "delta", text: "Hel" },
      { type: "delta", text: "lo" },
      { type: "done", source: "claude" },
    ]);
  });

  it("reads a final event without a trailing blank line", async () => {
    const frames = await collect(streamOf('data: {"type":"error","message":"boom"}'));
    expect(frames).toEqual([{ type: "error", message: "boom" }]);
  });
});

describe("parseEvent", () => {
  it("ignores comments and malformed data", () => {
    expect(parseEvent(": keep-alive")).toBeNull();
    expect(parseEvent("data: {not json")).toBeNull();
  });
});
