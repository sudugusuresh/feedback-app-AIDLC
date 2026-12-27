import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { createRef } from 'react';
import { describe, expect, it, vi } from 'vitest';
import StatusBanner from '../src/components/StatusBanner.jsx';

describe('StatusBanner', () => {
  it('announces a success as a status, with no "Try again"', () => {
    render(<StatusBanner kind="success" message="Feedback submitted" />);
    const banner = screen.getByRole('status');

    expect(banner).toHaveTextContent(/^Feedback submitted$/);
    expect(within(banner).queryByRole('button')).not.toBeInTheDocument();
    expect(banner.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });

  it('announces an error as an alert, and "Try again" calls onRetry', async () => {
    const onRetry = vi.fn();
    render(<StatusBanner kind="error" message="It <b>failed</b>." onRetry={onRetry} />);
    const banner = screen.getByRole('alert');

    expect(within(banner).getByText('It <b>failed</b>.')).toBeInTheDocument();
    expect(banner.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    await userEvent.click(within(banner).getByRole('button', { name: 'Try again' }));

    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('can take focus, and "Try again" is then the next Tab stop', async () => {
    const ref = createRef();
    render(<StatusBanner ref={ref} kind="error" message="It failed." onRetry={() => {}} />);

    ref.current.focus();
    expect(screen.getByRole('alert')).toHaveFocus();
    await userEvent.tab();

    expect(screen.getByRole('button', { name: 'Try again' })).toHaveFocus();
  });
});
