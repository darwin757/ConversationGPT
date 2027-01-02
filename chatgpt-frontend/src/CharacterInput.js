import React, { useLayoutEffect, useRef, useState } from 'react';
import { Button } from 'react-bootstrap';

/**
 * Pass all five strings, including blanks, to onStart without changing them.
 * Lock editing and submission while isRunning and announce any errorMessage.
 */
function CharacterInput({ onStart, isRunning, errorMessage }) {
  const [prompts, setPrompts] = useState(['', '', '', '', '']);

  const startButton = useRef(null);

  useLayoutEffect(() => {
    // The disabled button loses focus during a run. Keep focus if the user moved on.
    if (errorMessage && document.activeElement === document.body) {
      startButton.current.focus();
    }
  }, [errorMessage]);

  /** Copy the slots so editing one field never mutates an earlier submission. */
  function updatePrompt(slotIndex, promptText) {
    const updatedPrompts = [...prompts];
    updatedPrompts[slotIndex] = promptText;
    setPrompts(updatedPrompts);
  }

  return (
    <section className="card mt-4">
      <div className="card-body">
        <h2>Character prompts</h2>
        <p>
          Fill in one or more prompts. Each filled slot runs once, in order.
        </p>
        {prompts.map((prompt, slotIndex) => (
          <div key={slotIndex} className="mb-3">
            <label className="form-label" htmlFor={`prompt-${slotIndex}`}>
              Character {slotIndex + 1} Prompt:
            </label>
            <input
              id={`prompt-${slotIndex}`}
              disabled={isRunning}
              type="text"
              className="form-control"
              value={prompt}
              onChange={(event) => updatePrompt(slotIndex, event.target.value)}
            />
          </div>
        ))}
        <Button
          ref={startButton}
          disabled={isRunning}
          onClick={() => onStart(prompts)}
        >
          {isRunning ? 'Waiting for replies…' : 'Start Conversation'}
        </Button>
        {errorMessage && (
          <div className="alert alert-danger mt-3" role="alert">
            {errorMessage}
          </div>
        )}
      </div>
    </section>
  );
}

export default CharacterInput;
