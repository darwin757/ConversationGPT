import React from 'react';

/** Announce replies as text in turn order, including repeated replies. */
function ConversationDisplay({ replies }) {
  return (
    <section className="mt-4">
      <h2>Conversation</h2>
      <div className="border p-3 text-break" aria-live="polite">
        {replies.map((reply, turnIndex) => (
          <p key={turnIndex}>{reply}</p>
        ))}
      </div>
    </section>
  );
}

export default ConversationDisplay;
