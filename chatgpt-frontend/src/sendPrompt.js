import axios from 'axios';

const requestTimeoutMilliseconds = 60_000;

/** Send exactly one prompt. Retrying could repeat a completed turn. */
export async function sendPrompt(prompt) {
  const { data: replyBody } = await axios.post(
    '/chat',
    { prompt },
    {
      timeout: requestTimeoutMilliseconds,
    },
  );
  const reply = replyBody?.response;
  if (typeof reply !== 'string' || !reply.trim()) {
    throw new Error('The server returned no usable reply.');
  }
  return reply;
}
