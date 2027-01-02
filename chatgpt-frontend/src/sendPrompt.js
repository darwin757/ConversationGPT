import axios from 'axios';

const requestTimeoutMilliseconds = 60_000;

/**
 * POST once to /chat with a 60,000 ms timeout per request. A timeout can
 * leave work running on the server, so retrying could duplicate a turn.
 * Reject transport errors and missing or blank replies. Callers must keep
 * raw errors private because they can include the submitted prompt.
 *
 * @param {string} prompt A nonblank prompt sent verbatim.
 * @returns {Promise<string>} The nonblank reply with its spacing preserved.
 */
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
