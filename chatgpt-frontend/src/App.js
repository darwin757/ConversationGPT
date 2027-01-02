import React, { useState } from 'react';
import CharacterInput from './CharacterInput';
import ConversationDisplay from './ConversationDisplay';
import DemoInformation from './DemoInformation';
import { sendPrompt } from './sendPrompt';

/**
 * Run the local demo one turn at a time. Keep completed replies on failure
 * and replace them only when a new run has at least one nonblank prompt.
 */
function App() {
  const [replies, setReplies] = useState([]);
  const [isRunning, setIsRunning] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  /** Preserve slot order, duplicates and the original text of each nonblank prompt. */
  async function startConversation(promptSlots) {
    if (isRunning) return;

    const prompts = promptSlots.filter((prompt) => prompt.trim() !== '');
    if (prompts.length === 0) {
      setErrorMessage('Enter at least one character prompt to start.');
      return;
    }

    setIsRunning(true);
    setErrorMessage('');
    setReplies([]);
    try {
      for (const prompt of prompts) {
        const reply = await sendPrompt(prompt);
        setReplies((previousReplies) => [...previousReplies, reply]);
      }
    } catch {
      // Transport errors can include request bodies. Show only recovery guidance.
      setErrorMessage(
        'Conversation stopped because a reply was unavailable. Start again to retry from the beginning.',
      );
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <div className="container-fluid">
      <header className="navbar navbar-light bg-light">
        <h1 className="navbar-brand mb-0">ConversationGPT</h1>
      </header>
      <main className="container pb-4">
        <CharacterInput
          onStart={startConversation}
          isRunning={isRunning}
          errorMessage={errorMessage}
        />
        <ConversationDisplay replies={replies} />
        <DemoInformation />
      </main>
    </div>
  );
}

export default App;
