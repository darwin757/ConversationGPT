// App.js

import React, { useState } from 'react';
import axios from 'axios';
import CharacterInput from './CharacterInput';
import ConversationDisplay from './ConversationDisplay';

function App() {
  const [conversation, setConversation] = useState([]);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState('');

  const startConversation = async (slots) => {
    if (isRunning) return;

    const prompts = slots.filter(prompt => prompt.trim() !== '');
    if (prompts.length === 0) {
      setError('Enter at least one character prompt to start.');
      return;
    }

    setIsRunning(true);
    setError('');
    setConversation([]);
    try {
      for (const prompt of prompts) {
        const { data } = await axios.post('http://127.0.0.1:5000/chat', { prompt }, {
          timeout: 60000,
        });
        if (typeof data?.response !== 'string' || !data.response.trim()) {
          throw new Error('Missing reply');
        }
        setConversation(previous => [...previous, data.response]);
      }
    } catch {
      setError('Conversation stopped because a reply was unavailable. Start again to retry from the beginning.');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="container-fluid">
      <nav className="navbar navbar-expand-lg navbar-light bg-light">
        <span className="navbar-brand">ChatGPT Conversations</span>
      </nav>
      <div className="App">
        <CharacterInput onStart={startConversation} isRunning={isRunning} error={error} />
        <ConversationDisplay conversation={conversation} />
      </div>
      <div className="modal fade" id="infoModal" tabIndex="-1" aria-labelledby="infoModalLabel" aria-hidden="true">
        <div className="modal-dialog">
          <div className="modal-content">
            <div className="modal-header">
              <h5 className="modal-title" id="infoModalLabel">Information</h5>
              <button type="button" className="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <div className="modal-body">
              Here you can provide detailed information or FAQs.
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-secondary" data-bs-dismiss="modal">Close</button>
            </div>
          </div>
        </div>
      </div>
      <button type="button" className="btn btn-info mt-3" data-bs-toggle="modal" data-bs-target="#infoModal">More Info</button>
    </div>


  );
}

export default App;
