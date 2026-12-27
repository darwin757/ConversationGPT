# ConversationGPT browser demo

Enter up to five character prompts. Select **Start Conversation** to send each nonblank field in order. A repeated prompt gets a separate turn. The local demo echoes each prompt independently and keeps the replies in memory until a new run or page reload.

## Run locally

The [repository README](../README.md) explains how to start the full demo with Compose. The web container serves the compiled UI and forwards requests to FastAPI on the same origin. No provider account is required.

For React development, stop Compose, start Flask on port 5000 as described in the repository README and run the following in this directory with Node 24 and npm 11.

```sh
npm ci --no-audit --no-fund
npm start
```

Open [localhost on port 3000](http://localhost:3000). The development server proxies the chat route to Flask on the loopback interface.

## Request lifecycle

1. [CharacterInput](src/CharacterInput.js) collects the five fields. [App](src/App.js) skips blank fields, locks the form and waits for each reply before starting the next turn.
2. [sendPrompt](src/sendPrompt.js) sends one POST to `/chat` with a `prompt` string. It expects a nonblank `response` string and sets a 60-second timeout per request.
3. [ConversationDisplay](src/ConversationDisplay.js) shows completed replies. A timeout, HTTP error or invalid reply stops the sequence. Earlier replies remain visible. Starting again runs all filled fields from the beginning. There is no automatic retry. A browser timeout alone cannot guarantee server cancellation.

## Verify changes

Run the following from this directory after installation. The tests mock HTTP, including a stalled turn, timeout recovery and malformed replies. The startup test exercises the public HTML template and React entry point together in a simulated browser.

```sh
CI=true npm test -- --watchAll=false --runInBand --coverage \
  '--collectCoverageFrom=src/**/*.js' \
  '--collectCoverageFrom=!src/**/*.test.js' \
  '--collectCoverageFrom=!src/setupTests.js'
node_modules/.bin/eslint --max-warnings=0 src --ext .js
CI=true npm run build
```

For a browser check, use the Compose demo. Enter `A`, `A`, a blank field and `B`. Verify three local replies in that order. Check that the **More Info** dialog opens and closes without changing the prompts.
