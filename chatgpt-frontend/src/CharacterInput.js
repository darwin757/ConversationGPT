// CharacterInput.js

import React, { useState } from 'react';
import { Button } from 'react-bootstrap';


function CharacterInput({ onStart, isRunning, error }) {
    const [prompts, setPrompts] = useState(['', '', '', '', '']);

    const handleInputChange = (index, event) => {
        const newPrompts = [...prompts];
        newPrompts[index] = event.target.value;
        setPrompts(newPrompts);
    };

    return (
        <div className="card mt-5">
            <div className="card-header">
                Create ChatGPT Characters
    </div>
            <div className="card-body">
                <div className="container mt-5">
                    <h2>Create ChatGPT Characters</h2>
                    <p>Fill in one or more prompts. Each filled slot runs once, in order.</p>
                    {prompts.map((prompt, index) => (
                        <div key={index} className="mb-3">
                            <label className="form-label" htmlFor={`prompt-${index}`}>Character {index + 1} Prompt:</label>
                            <input
                                id={`prompt-${index}`}
                                disabled={isRunning}
                                type="text"
                                className="form-control"
                                value={prompt}
                                onChange={(e) => handleInputChange(index, e)}
                            />
                        </div>
                    ))}
                    <Button disabled={isRunning} onClick={() => onStart(prompts)}>
                        {isRunning ? 'Waiting for replies…' : 'Start Conversation'}
                    </Button>
                    {error && <div className="alert alert-danger mt-3" role="alert">{error}</div>}
                </div>
            </div>
        </div>

    );

}

export default CharacterInput;
