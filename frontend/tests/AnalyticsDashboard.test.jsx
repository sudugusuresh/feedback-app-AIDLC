import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router';
import { describe, expect, it, vi } from 'vitest';
import AnalyticsDashboard from '../src/pages/AnalyticsDashboard.jsx';
import stubApi from './stubApi.js';

const overallBody = { average_rating: '4.0', total_count: 4 };
const productsBody = {
  products: [
    { product_key: 'phone x', display_name: 'Phone X', feedback_count: 4, average_rating: '4.0' },
  ],
};
/** One feedback whose comment names the list it belongs to. */
const listBody = (filter, comment = `The ${filter} comment`) => ({
  filter,
  items: [{ id: 7, product: 'Phone X', rating: 4, comment, created_at: '2026-12-24T08:35:56Z' }],
});

const section = (name) => within(screen.getByRole('region', { name }));
const overall = () => section('Overall rating');
const products = () => section('Ratings by product');
const list = () => section('Feedback');
const filter = (name) => screen.getByRole('radio', { name });
const listCalls = (api) => api.paths().filter((path) => path.startsWith('analytics/feedback'));

function openPage() {
  const api = stubApi();
  const user = userEvent.setup();
  const { unmount } = render(
    <MemoryRouter>
      <AnalyticsDashboard />
    </MemoryRouter>,
  );
  return { api, user, unmount };
}

async function openLoadedPage() {
  const page = openPage();
  await page.api.latest('analytics/overall').answer(200, overallBody);
  await page.api.latest('analytics/products').answer(200, productsBody);
  await page.api.latest('analytics/feedback').answer(200, listBody('recent'));
  return page;
}

describe('opening the page', () => {
  it('starts the three requests together and shows three loading sections', () => {
    const { api } = openPage();

    expect(api.paths().sort()).toEqual([
      'analytics/feedback?filter=recent',
      'analytics/overall',
      'analytics/products',
    ]);
    for (const area of [overall, products, list]) {
      expect(area().getByText('Loading…')).toBeInTheDocument();
    }
    expect(filter('Recent')).toBeChecked();
    expect(screen.getByRole('heading', { level: 1, name: 'Feedback analytics' })).toBeVisible();
  });

  it('shows each section as soon as its own answer arrives', async () => {
    const { api } = openPage();

    await api.latest('analytics/products').answer(200, productsBody);
    expect(products().getByRole('cell', { name: 'Phone X' })).toBeInTheDocument();
    expect(overall().getByText('Loading…')).toBeInTheDocument();
    expect(list().getByText('Loading…')).toBeInTheDocument();

    await api.latest('analytics/overall').answer(200, overallBody);
    await api.latest('analytics/feedback').answer(200, listBody('recent'));
    expect(overall().getByText('4.0 / 5')).toBeInTheDocument();
    expect(overall().getByText('from 4 feedbacks')).toBeInTheDocument();
    expect(list().getByText('The recent comment')).toBeInTheDocument();
    expect(screen.queryByText('Loading…')).not.toBeInTheDocument();
  });

  it('shows the empty state of every section', async () => {
    const { api } = openPage();
    await api.latest('analytics/overall').answer(200, { average_rating: null, total_count: 0 });
    await api.latest('analytics/products').answer(200, { products: [] });
    await api.latest('analytics/feedback').answer(200, { filter: 'recent', items: [] });

    expect(overall().getByText('– / 5')).toBeInTheDocument();
    expect(overall().getByText('No feedback yet')).toBeInTheDocument();
    expect(products().getByText('No feedback yet.')).toBeInTheDocument();
    expect(list().getByText('No feedback yet.')).toBeInTheDocument();
  });

  it('never shows an email that an answer carries', async () => {
    const { api } = openPage();
    const email = 'hidden@example.com';
    const body = listBody('recent');
    body.items[0].email = email;
    await api.latest('analytics/feedback').answer(200, body);

    expect(list().getByText('The recent comment')).toBeInTheDocument();
    expect(document.body.innerHTML).not.toContain(email);
  });

  it('loads every section in development mode, which starts each page twice', async () => {
    const api = stubApi();
    render(
      <StrictMode>
        <MemoryRouter>
          <AnalyticsDashboard />
        </MemoryRouter>
      </StrictMode>,
    );
    expect(api.calls.map((call) => call.signal.aborted)).toEqual([
      true,
      true,
      true,
      false,
      false,
      false,
    ]);

    await api.latest('analytics/overall').answer(200, overallBody);
    expect(overall().getByText('4.0 / 5')).toBeInTheDocument();
  });
});

describe('a failed section', () => {
  it.each([
    ['analytics/overall', 'Overall rating', 'Could not load the overall rating.'],
    ['analytics/products', 'Ratings by product', 'Could not load the product ratings.'],
    ['analytics/feedback', 'Feedback', 'Could not load the feedback list.'],
  ])('%s fails alone, and "Try again" repeats only it', async (path, name, error) => {
    const { api, user } = openPage();
    const bodies = {
      'analytics/overall': overallBody,
      'analytics/products': productsBody,
      'analytics/feedback': listBody('recent'),
    };
    for (const other of Object.keys(bodies)) {
      const call = api.latest(other);
      await (other === path ? call.answer(503, null) : call.answer(200, bodies[other]));
    }
    expect(screen.getAllByRole('alert')).toHaveLength(1);
    expect(section(name).getByText(error)).toBeInTheDocument();

    await user.click(section(name).getByRole('button', { name: 'Try again' }));
    expect(api.calls).toHaveLength(4);
    expect(api.calls[3].path).toMatch(path);
    expect(section(name).getByText('Loading…')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name })).toHaveFocus();

    await api.calls[3].answer(200, bodies[path]);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.queryByText('Loading…')).not.toBeInTheDocument();
  });

  it('shows the same message after 10 seconds without an answer', async () => {
    vi.useFakeTimers();
    const { api } = openPage();

    await act(() => vi.advanceTimersByTimeAsync(9_999));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(1));

    expect(screen.getAllByRole('alert')).toHaveLength(3);
    expect(list().getByText('Could not load the feedback list.')).toBeInTheDocument();
    expect(api.calls).toHaveLength(3);
  });
});

describe('changing the filter', () => {
  it('reloads only the list, with one request, and keeps focus on the filter', async () => {
    const { api, user } = await openLoadedPage();

    await user.click(filter('Low'));

    expect(api.calls).toHaveLength(4);
    expect(api.calls[3].path).toBe('analytics/feedback?filter=low');
    expect(list().getByText('Loading…')).toBeInTheDocument();
    expect(overall().getByText('4.0 / 5')).toBeInTheDocument();
    expect(products().getByRole('cell', { name: 'Phone X' })).toBeInTheDocument();
    expect(filter('Low')).toHaveFocus();

    await api.calls[3].answer(200, listBody('low'));
    expect(list().getByText('The low comment')).toBeInTheDocument();
    expect(list().getByText('Showing 1 feedback, Low')).toBeInTheDocument();
  });

  it('keeps the height of the list while it reloads, and at least 120 pixels', async () => {
    const height = vi.spyOn(HTMLElement.prototype, 'offsetHeight', 'get').mockReturnValue(640);
    const { api, user } = await openLoadedPage();
    const area = () => list().getByText('Loading…').parentElement;

    await user.click(filter('High'));
    expect(area()).toHaveStyle({ minHeight: '640px' });

    height.mockReturnValue(20);
    await api.latest('analytics/feedback').answer(200, listBody('high'));
    await user.click(filter('Low'));
    expect(area()).toHaveStyle({ minHeight: '120px' });
  });

  it('shortens every comment again', async () => {
    const { api, user } = openPage();
    const longComment = 'word '.repeat(60);
    await api.latest('analytics/feedback').answer(200, listBody('recent', longComment));
    await user.click(list().getByRole('button', { name: 'Show more' }));
    await user.click(filter('High'));
    await api.latest('analytics/feedback').answer(200, listBody('high', longComment));

    expect(list().getByRole('button', { name: 'Show more' })).toBeInTheDocument();
  });

  it('shows only the latest choice when the answers arrive out of order', async () => {
    const { api, user } = openPage();
    await user.click(filter('High'));
    await user.click(filter('Low'));
    expect(listCalls(api)).toEqual([
      'analytics/feedback?filter=recent',
      'analytics/feedback?filter=high',
      'analytics/feedback?filter=low',
    ]);
    const [recent, high, low] = api.calls.filter((call) => call.path.includes('filter='));
    expect([recent, high, low].map((call) => call.signal.aborted)).toEqual([true, true, false]);

    // A late failure before the answer, and a late success after it.
    await recent.answer(500, null);
    expect(list().getByText('Loading…')).toBeInTheDocument();
    await low.answer(200, listBody('low'));
    await high.answer(200, listBody('high'));

    expect(list().getByText('The low comment')).toBeInTheDocument();
    expect(screen.queryByText('The high comment')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('wins over a request that "Try again" started', async () => {
    const { api, user } = openPage();
    await user.click(filter('High'));
    await api.latest('analytics/feedback').fail();
    await user.click(list().getByRole('button', { name: 'Try again' }));
    const retried = api.latest('analytics/feedback');
    expect(retried.path).toBe('analytics/feedback?filter=high');

    await user.click(filter('Low'));
    await api.latest('analytics/feedback').answer(200, listBody('low'));
    await retried.fail();

    expect(list().getByText('The low comment')).toBeInTheDocument();
    expect(list().queryByRole('alert')).not.toBeInTheDocument();
  });
});

describe('leaving the page', () => {
  it('cancels the running requests', async () => {
    const { api, unmount } = openPage();
    await api.latest('analytics/overall').answer(200, overallBody);

    unmount();

    expect(api.latest('analytics/products').signal.aborted).toBe(true);
    expect(api.latest('analytics/feedback').signal.aborted).toBe(true);
  });
});
