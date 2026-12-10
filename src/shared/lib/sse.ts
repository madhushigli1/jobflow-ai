export type StreamFrame =
  | { type: "delta"; text: string }
  | { type: "done"; source: "claude" | "fallback" }
  | { type: "error"; message: string };

/**
 * Parses a `text/event-stream` body into frames. Network chunks do not line
 * up with events, so bytes are buffered until a blank line ends each event.
 */
export async function* readSse(response: Response): AsyncGenerator<StreamFrame> {
  if (!response.body) return;
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      let boundary = buffer.indexOf("\n\n");
      while (boundary !== -1) {
        const frame = parseEvent(buffer.slice(0, boundary));
        buffer = buffer.slice(boundary + 2);
        if (frame) yield frame;
        boundary = buffer.indexOf("\n\n");
      }
    }
    const tail = parseEvent(buffer);
    if (tail) yield tail;
  } finally {
    reader.releaseLock();
  }
}

export function parseEvent(block: string): StreamFrame | null {
  const data = block
    .split("\n")
    .filter((line) => line.startsWith("data:"))
    .map((line) => line.slice(5).trimStart())
    .join("\n");
  if (!data) return null;
  try {
    return JSON.parse(data) as StreamFrame;
  } catch {
    return null;
  }
}
