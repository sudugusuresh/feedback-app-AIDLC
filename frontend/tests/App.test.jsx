import { readFileSync } from 'node:fs';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter } from 'react-router';
import { describe, expect, it } from 'vitest';
import App from '../src/App.jsx';
import stubApi from './stubApi.js';

const header = () => within(screen.getByRole('navigation', { name: 'Main' }));
const main = () => screen.getByRole('main');
const pageHeading = () => screen.getByRole('heading', { level: 1 });

/** Opens the app at an address, as if it had been typed. */
function openApp(address) {
  window.history.pushState(null, '', address);
  const entries = window.history.length;
  const api = stubApi();
  const user = userEvent.setup();
  render(
    <BrowserRouter>
      <App />
    </BrowserRouter>,
  );
  return { api, user, entries };
}

describe('the page addresses', () => {
  it.each([
    ['/feedback', 'Give feedback', 'Give feedback - Product Feedback'],
    ['/analytics', 'Feedback analytics', 'Feedback analytics - Product Feedback'],
    ['/nowhere', 'Page not found', 'Page not found - Product Feedback'],
    ['/feedback/more', 'Page not found', 'Page not found - Product Feedback'],
  ])('%s opens directly, with its heading and tab title', (address, heading, title) => {
    openApp(address);

    expect(pageHeading()).toHaveTextContent(heading);
    expect(document.title).toBe(title);
    expect(document.body).toHaveFocus();
  });

  it('/ goes to /feedback and replaces the history entry', () => {
    const { entries } = openApp('/');

    expect(window.location.pathname).toBe('/feedback');
    expect(window.history.length).toBe(entries);
    expect(pageHeading()).toHaveTextContent('Give feedback');
    expect(document.body).toHaveFocus();
  });
});

describe('the header', () => {
  it('links both pages, marks the current one, and keeps focus on the link', async () => {
    const { user } = openApp('/feedback');
    const analytics = header().getByRole('link', { name: 'Analytics' });
    const feedback = header().getByRole('link', { name: 'Give feedback' });
    expect(feedback).toHaveAttribute('aria-current', 'page');
    expect(feedback).toHaveClass('is-current');
    expect(analytics).not.toHaveAttribute('aria-current');

    await user.click(analytics);

    expect(window.location.pathname).toBe('/analytics');
    expect(pageHeading()).toHaveTextContent('Feedback analytics');
    expect(document.title).toBe('Feedback analytics - Product Feedback');
    expect(analytics).toHaveAttribute('aria-current', 'page');
    expect(feedback).not.toHaveAttribute('aria-current');
    expect(analytics).toHaveFocus();

    await user.click(feedback);
    expect(pageHeading()).toHaveTextContent('Give feedback');
  });

  it('comes after a skip link that moves focus to the main area', async () => {
    const { user } = openApp('/feedback');

    await user.tab();
    expect(screen.getByRole('link', { name: 'Skip to main content' })).toHaveFocus();
    await user.keyboard('{Enter}');

    expect(main()).toHaveFocus();
    expect(window.location.hash).toBe('');
  });
});

describe('moving between pages', () => {
  it('moves focus to the main area when the followed link disappears', async () => {
    const { user } = openApp('/nowhere');
    expect(within(main()).getByText('There is no page at this address.')).toBeInTheDocument();
    expect(within(main()).getByRole('link', { name: 'Analytics' })).toBeInTheDocument();

    await user.click(within(main()).getByRole('link', { name: 'Give feedback' }));

    expect(pageHeading()).toHaveTextContent('Give feedback');
    expect(main()).toHaveFocus();
  });

  it('cancels the analytics requests, and the form is empty on return', async () => {
    const { api, user } = openApp('/feedback');
    await user.type(screen.getByRole('textbox', { name: 'Product' }), 'Phone X');
    await user.click(header().getByRole('link', { name: 'Analytics' }));
    expect(api.calls).toHaveLength(3);

    await user.click(header().getByRole('link', { name: 'Give feedback' }));

    expect(api.calls.every((call) => call.signal.aborted)).toBe(true);
    expect(screen.getByRole('textbox', { name: 'Product' })).toHaveValue('');
  });
});

describe('index.html', () => {
  it('names the language of the page', () => {
    // The tests run in the frontend folder, which holds index.html.
    const html = readFileSync('index.html', 'utf8');

    expect(new DOMParser().parseFromString(html, 'text/html').documentElement.lang).toBe('en');
  });
});
