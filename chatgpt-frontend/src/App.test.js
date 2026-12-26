import { fireEvent, render, screen } from '@testing-library/react';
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
  expect(startButton()).toBeEnabled();
  expect(screen.getByRole('heading', { name: 'Conversation' })).toBeInTheDocument();
  expect(axios.post).not.toHaveBeenCalled();
});

test('sends repeated slots once each and renders replies in order', async () => {
  axios.post
    .mockResolvedValueOnce(reply('First reply'))
    .mockResolvedValueOnce(reply('Second reply'))
    .mockResolvedValueOnce(reply('Third reply'));
  render(<App />);
  enterPrompts('A', 'A', 'B');
  fireEvent.click(startButton());

  await screen.findByText('Third reply');
  expect(axios.post.mock.calls.map(([url]) => url)).toEqual(['/chat', '/chat', '/chat']);
  expect(sentPrompts()).toEqual(['A', 'A', 'B']);
  expect(screen.getAllByText(/reply$/).map(node => node.textContent)).toEqual([
    'First reply', 'Second reply', 'Third reply',
  ]);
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

test('waits for each reply, skips blank slots and ignores a second start', async () => {
  let finishFirst;
  axios.post
    .mockReturnValueOnce(new Promise(resolve => { finishFirst = resolve; }))
    .mockResolvedValueOnce(reply('Last reply'));
  render(<App />);
  enterPrompts('', 'First', '   ', '', 'Last');
  const start = startButton();
  fireEvent.click(start);
  fireEvent.click(start);

  expect(sentPrompts()).toEqual(['First']);
  expect(start).toBeDisabled();
  screen.getAllByRole('textbox').forEach(input => expect(input).toBeDisabled());
  finishFirst(reply('First reply'));

  await screen.findByText('Last reply');
  expect(sentPrompts()).toEqual(['First', 'Last']);
  expect(startButton()).toBeEnabled();
});

test('a failed request stops the sequence and allows a fresh run', async () => {
  axios.post
    .mockResolvedValueOnce(reply('Partial reply'))
    .mockRejectedValueOnce(new Error('Private provider error'))
    .mockResolvedValueOnce(reply('Recovered'));
  render(<App />);
  enterPrompts('A', 'B', 'C');
  fireEvent.click(startButton());

  const alert = await screen.findByRole('alert');
  expect(alert).toHaveTextContent(/stopped/i);
  expect(alert).not.toHaveTextContent(/private provider error/i);
  expect(screen.getByText('Partial reply')).toBeInTheDocument();
  expect(sentPrompts()).toEqual(['A', 'B']);
  expect(startButton()).toBeEnabled();

  enterPrompts('Retry', '', '');
  fireEvent.click(startButton());
  await screen.findByText('Recovered');
  expect(sentPrompts()).toEqual(['A', 'B', 'Retry']);
  expect(screen.queryByText('Partial reply')).not.toBeInTheDocument();
  expect(screen.queryByRole('alert')).not.toBeInTheDocument();
});

test('a successful HTTP response without a reply stops the run', async () => {
  axios.post.mockResolvedValueOnce({ data: {} });
  render(<App />);
  enterPrompts('A', 'B');
  fireEvent.click(startButton());

  expect(await screen.findByRole('alert')).toHaveTextContent(/stopped/i);
  expect(sentPrompts()).toEqual(['A']);
  expect(startButton()).toBeEnabled();
});
