import {
  fireEvent,
  render,
  screen,
  waitForElementToBeRemoved,
  within,
} from '@testing-library/react';
import axios from 'axios';
import App from './App';

jest.mock('axios', () => ({ post: jest.fn() }));

function enterPrompts(...values) {
  const inputs = screen.getAllByRole('textbox');
  values.forEach((value, index) => {
    fireEvent.change(inputs[index], { target: { value } });
  });
}

function startButton() {
  return screen.getByRole('button', { name: /start conversation/i });
}

function reply(response) {
  return { data: { response } };
}

function sentPrompts() {
  return axios.post.mock.calls.map(([, body]) => body.prompt);
}

beforeEach(() => {
  // Bound every stub so a regression cannot produce an endless chain of replies.
  axios.post.mockRejectedValue(new Error('Unexpected request'));
});

test('opens the character form without sending a prompt', () => {
  render(<App />);

  expect(screen.getAllByRole('textbox')).toHaveLength(5);
  expect(screen.getAllByText('Character prompts')).toHaveLength(1);
  expect(
    screen.getByRole('textbox', { name: /character 1 prompt/i }),
  ).toBeEnabled();
  expect(startButton()).toBeEnabled();
  expect(
    screen.getByRole('heading', { name: 'Conversation' }),
  ).toBeInTheDocument();
  expect(axios.post).not.toHaveBeenCalled();
});

test('explains the local demo without interrupting an edit', async () => {
  render(<App />);
  enterPrompts('Keep this prompt');
  fireEvent.click(screen.getByRole('button', { name: /more info/i }));
  const dialog = await screen.findByRole('dialog', {
    name: /how this demo works/i,
  });
  expect(dialog).toHaveTextContent(/echoes each prompt/i);
  expect(dialog).toHaveTextContent(/60 seconds/i);
  const closed = waitForElementToBeRemoved(dialog);
  fireEvent.click(within(dialog).getByRole('button', { name: 'Close' }));
  await closed;
  expect(
    screen.getByRole('textbox', { name: /character 1 prompt/i }),
  ).toHaveValue('Keep this prompt');
  expect(axios.post).not.toHaveBeenCalled();
});

test('sends repeated slots once each and renders replies in order', async () => {
  axios.post
    .mockResolvedValueOnce(reply('First reply'))
    .mockResolvedValueOnce(reply('  Second reply  '))
    .mockResolvedValueOnce(reply('Third reply'));
  render(<App />);
  enterPrompts('A', 'A', 'B');
  fireEvent.click(startButton());

  await screen.findByText('Third reply');
  expect(axios.post.mock.calls).toEqual(
    ['A', 'A', 'B'].map((prompt) => [
      '/chat',
      { prompt },
      expect.objectContaining({ timeout: 60_000 }),
    ]),
  );
  expect(screen.getAllByText(/reply$/).map((node) => node.textContent)).toEqual(
    ['First reply', '  Second reply  ', 'Third reply'],
  );
  expect(startButton()).toBeEnabled();
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
});

test('an empty or whitespace-only form gives guidance and sends nothing', () => {
  render(<App />);
  fireEvent.click(startButton());
  expect(screen.getByRole('alert')).toHaveTextContent(/enter at least one/i);
  enterPrompts('  ', '', '   ');
  fireEvent.click(startButton());
  expect(axios.post).not.toHaveBeenCalled();
  expect(startButton()).toBeEnabled();
});

test('a late error does not steal focus from another control', async () => {
  let rejectTurn;
  axios.post.mockReturnValueOnce(
    new Promise((resolve, reject) => {
      rejectTurn = reject;
    }),
  );
  render(<App />);
  enterPrompts('A');
  fireEvent.click(startButton());
  const information = screen.getByRole('button', { name: 'More Info' });
  information.focus();
  rejectTurn(new Error('Synthetic failure'));
  await screen.findByRole('alert');
  expect(information).toHaveFocus();
});

test('waits for each reply, skips blank slots and ignores a second start', async () => {
  let finishFirst;
  axios.post
    .mockReturnValueOnce(
      new Promise((resolve) => {
        finishFirst = resolve;
      }),
    )
    .mockResolvedValueOnce(reply('Last reply'));
  render(<App />);
  enterPrompts('', '  First  ', '   ', '', 'Last');
  const start = startButton();
  fireEvent.click(start);
  fireEvent.click(start);

  expect(sentPrompts()).toEqual(['  First  ']);
  expect(start).toBeDisabled();
  screen
    .getAllByRole('textbox')
    .forEach((input) => expect(input).toBeDisabled());
  finishFirst(reply('First reply'));

  await screen.findByText('Last reply');
  expect(sentPrompts()).toEqual(['  First  ', 'Last']);
  expect(startButton()).toBeEnabled();
});

test.each([
  {
    description: 'provider error',
    failure: new Error('Private provider error'),
  },
  {
    description: 'timeout',
    failure: Object.assign(new Error('Private connection details'), {
      code: 'ECONNABORTED',
    }),
  },
])(
  'a $description stops the sequence and allows a fresh run',
  async ({ failure }) => {
    axios.post
      .mockResolvedValueOnce(reply('Partial reply'))
      .mockRejectedValueOnce(failure)
      .mockResolvedValueOnce(reply('Recovered'));
    render(<App />);
    enterPrompts('A', 'B', 'C');
    fireEvent.click(startButton());

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/stopped/i);
    expect(startButton()).toHaveFocus();
    expect(alert).not.toHaveTextContent(failure.message);
    expect(screen.getByText('Partial reply')).toBeInTheDocument();
    expect(sentPrompts()).toEqual(['A', 'B']);
    expect(startButton()).toBeEnabled();

    enterPrompts('Retry', '', '');
    fireEvent.click(startButton());
    await screen.findByText('Recovered');
    expect(sentPrompts()).toEqual(['A', 'B', 'Retry']);
    expect(screen.queryByText('Partial reply')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  },
);

test.each([
  { description: 'missing', payload: {} },
  { description: 'null', payload: null },
  { description: 'non-string', payload: { response: 42 } },
  { description: 'empty', payload: { response: '' } },
  { description: 'whitespace-only', payload: { response: ' \t\n ' } },
])(
  'a $description reply stops the run and retains earlier replies',
  async ({ payload }) => {
    axios.post
      .mockResolvedValueOnce(reply('First reply'))
      .mockResolvedValueOnce({ data: payload });
    render(<App />);
    enterPrompts('A', 'B', 'C');
    fireEvent.click(startButton());

    expect(await screen.findByRole('alert')).toHaveTextContent(/stopped/i);
    expect(sentPrompts()).toEqual(['A', 'B']);
    expect(screen.getByText('First reply')).toBeInTheDocument();
    expect(startButton()).toBeEnabled();
  },
);
