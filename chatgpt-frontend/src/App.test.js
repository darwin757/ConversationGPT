import { render, screen } from '@testing-library/react';
import axios from 'axios';
import App from './App';

jest.mock('axios', () => ({ post: jest.fn() }));

test('opens the character form without sending a prompt', () => {
  render(<App />);

  expect(screen.getAllByRole('textbox')).toHaveLength(5);
  expect(screen.getByRole('button', { name: /start conversation/i })).toBeEnabled();
  expect(screen.getByRole('heading', { name: 'Conversation' })).toBeInTheDocument();
  expect(axios.post).not.toHaveBeenCalled();
});
