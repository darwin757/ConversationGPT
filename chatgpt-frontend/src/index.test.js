import { readFileSync } from 'fs';
import { act, fireEvent, screen } from '@testing-library/react';
import axios from 'axios';

jest.mock('axios', () => ({ post: jest.fn() }));

test('the public page mounts an interactive form and waits for an explicit start', async () => {
  // Exercise the same mount element and React entry point used by the build.
  document.body.innerHTML = readFileSync('public/index.html', 'utf8');
  await act(async () => {
    await import('./index');
  });

  expect(screen.getAllByRole('textbox')).toHaveLength(5);
  fireEvent.change(
    screen.getByRole('textbox', { name: /character 1 prompt/i }),
    { target: { value: 'Hello' } },
  );
  expect(axios.post).not.toHaveBeenCalled();
  axios.post.mockResolvedValueOnce({ data: { response: 'Local demo: Hello' } });
  fireEvent.click(screen.getByRole('button', { name: /start conversation/i }));
  expect(await screen.findByText('Local demo: Hello')).toBeInTheDocument();
  expect(axios.post).toHaveBeenCalledTimes(1);
});
