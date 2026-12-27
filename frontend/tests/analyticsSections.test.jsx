import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { describe, expect, it, vi } from 'vitest';
import FeedbackList from '../src/components/FeedbackList.jsx';
import OverallRatingCard from '../src/components/OverallRatingCard.jsx';
import ProductRatingsTable from '../src/components/ProductRatingsTable.jsx';

const nothing = () => {};
const loading = { status: 'loading' };
const failedWith = (error) => ({ status: 'failed', error });

const feedback = {
  id: 7,
  product: 'Phone X',
  rating: 4,
  comment: 'Great battery',
  created_at: '2026-12-24T08:35:56.123456Z',
};

const renderCard = (state, onRetry = nothing) =>
  render(<OverallRatingCard state={state} onRetry={onRetry} />);
const renderTable = (state, onRetry = nothing) =>
  render(<ProductRatingsTable state={state} onRetry={onRetry} />);
const renderList = (state, props) =>
  render(
    <MemoryRouter>
      <FeedbackList
        filter="recent"
        onFilterChange={nothing}
        state={state}
        onRetry={nothing}
        {...props}
      />
    </MemoryRouter>,
  );

describe('every section', () => {
  it.each([
    ['Overall rating', renderCard, 'Could not load the overall rating.'],
    ['Ratings by product', renderTable, 'Could not load the product ratings.'],
    ['Feedback', renderList, 'Could not load the feedback list.'],
  ])('%s shows its loading and its failed state', (name, renderSection, error) => {
    const { unmount } = renderSection(loading);
    const section = screen.getByRole('region', { name });
    expect(section).toHaveAttribute('aria-busy', 'true');
    expect(within(section).getByText('Loading…')).toBeInTheDocument();
    expect(within(section).getByRole('heading', { level: 2, name })).toBeInTheDocument();
    unmount();

    renderSection(failedWith(error));
    const alert = screen.getByRole('alert');
    expect(screen.getByRole('region', { name })).toHaveAttribute('aria-busy', 'false');
    expect(within(alert).getByText(error)).toBeInTheDocument();
    expect(within(alert).getByRole('button', { name: 'Try again' })).toBeInTheDocument();
    expect(alert.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });

  it('moves focus to its heading on "Try again"', async () => {
    const onRetry = vi.fn();
    renderCard(failedWith('Could not load the overall rating.'), onRetry);

    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));

    expect(onRetry).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('heading', { name: 'Overall rating' })).toHaveFocus();
  });
});

describe('OverallRatingCard', () => {
  it('shows the average exactly as sent, and the count', () => {
    renderCard({ status: 'loaded', average: '4.0', count: 37 });

    expect(screen.getByText('4.0 / 5')).toBeInTheDocument();
    expect(screen.getByText('4.0 out of 5')).toBeInTheDocument();
    expect(screen.getByText('from 37 feedbacks')).toBeInTheDocument();
  });

  it('says "from 1 feedback" for one', () => {
    renderCard({ status: 'loaded', average: '5.0', count: 1 });

    expect(screen.getByText('from 1 feedback')).toBeInTheDocument();
  });

  it('shows a dash, never 0, when there is no feedback', () => {
    renderCard({ status: 'loaded', average: null, count: 0 });

    expect(screen.getByText('– / 5')).toBeInTheDocument();
    expect(screen.getByText('No feedback yet')).toBeInTheDocument();
    expect(screen.queryByText(/0/)).not.toBeInTheDocument();
  });
});

describe('ProductRatingsTable', () => {
  const row = (key, name, count, average) => ({
    product_key: key,
    display_name: name,
    feedback_count: count,
    average_rating: average,
  });
  const cellTexts = () =>
    screen
      .getAllByRole('row')
      .slice(1)
      .map((line) =>
        within(line)
          .getAllByRole('cell')
          .map((cell) => cell.textContent),
      );

  it('shows the rows in the order given, with the averages as sent', () => {
    renderTable({
      status: 'loaded',
      rows: [
        row('phone x', 'Phone X', 12, '4.0'),
        row('laptop', 'Laptop', 3, '3.75'),
        row('earbuds', 'Earbuds', 3, '2.9'),
      ],
    });

    expect(screen.getByRole('table', { name: 'Ratings by product' })).toBeInTheDocument();
    expect(screen.getAllByRole('columnheader').map((header) => header.textContent)).toEqual([
      'Product',
      'Feedbacks',
      'Average',
    ]);
    expect(cellTexts()).toEqual([
      ['Phone X', '12', '4.0'],
      ['Laptop', '3', '3.75'],
      ['Earbuds', '3', '2.9'],
    ]);
  });

  it('shows markup in a product name as typed', () => {
    const name = '<b>Phone</b><script>alert(1)</script>';
    const { container } = renderTable({ status: 'loaded', rows: [row('x', name, 1, '4.0')] });

    expect(screen.getByRole('cell', { name })).toBeInTheDocument();
    expect(container.querySelector('script, b')).toBeNull();
  });

  it('keeps its headings when it is empty', () => {
    renderTable({ status: 'loaded', rows: [] });

    expect(screen.getAllByRole('columnheader')).toHaveLength(3);
    expect(cellTexts()).toEqual([['No feedback yet.']]);
  });
});

describe('FeedbackList', () => {
  const longComment = `${'a'.repeat(150)} ${'b'.repeat(100)}`;

  it('shows each feedback with its product, rating, local date and comment', () => {
    const { container } = renderList({
      status: 'loaded',
      items: [feedback, { ...feedback, id: 8, comment: 'line 1\nline 2' }],
    });
    const cards = within(screen.getByRole('list')).getAllByRole('listitem');

    expect(cards).toHaveLength(2);
    const card = within(within(cards[0]).getByRole('article'));
    expect(card.getByText('Phone X')).toBeInTheDocument();
    expect(card.getByText('4 / 5')).toBeInTheDocument();
    expect(card.getByText('4 out of 5')).toBeInTheDocument();
    expect(card.getByText('Great battery')).toBeInTheDocument();
    expect(card.getByText('24 Dec 2026, 14:05')).toHaveAttribute(
      'datetime',
      '2026-12-24T08:35:56.123Z',
    );
    expect(card.queryByRole('button')).not.toBeInTheDocument();
    expect(container.querySelector('#feedback-comment-8').textContent).toBe('line 1\nline 2');
  });

  it('shows markup in a product or a comment as typed', () => {
    const script = '<script>alert(1)</script>';
    const { container } = renderList({
      status: 'loaded',
      items: [{ ...feedback, product: script, comment: script }],
    });

    expect(screen.getAllByText(script)).toHaveLength(2);
    expect(container.querySelector('script')).toBeNull();
  });

  it('expands and shortens only the card whose button is pressed', async () => {
    renderList({
      status: 'loaded',
      items: [
        { ...feedback, comment: longComment },
        { ...feedback, id: 8, comment: longComment },
      ],
    });
    const [first, second] = screen.getAllByRole('button', { name: 'Show more' });
    const firstComment = document.getElementById(first.getAttribute('aria-controls'));
    const secondComment = document.getElementById(second.getAttribute('aria-controls'));
    expect(firstComment).toHaveTextContent(`${'a'.repeat(150)}…`);
    expect(first).toHaveAttribute('aria-expanded', 'false');

    await userEvent.click(first);
    expect(firstComment).toHaveTextContent(longComment);
    expect(first).toHaveAccessibleName('Show less');
    expect(first).toHaveAttribute('aria-expanded', 'true');
    expect(first).toHaveFocus();
    expect(secondComment).toHaveTextContent(`${'a'.repeat(150)}…`);

    await userEvent.click(first);
    expect(firstComment).toHaveTextContent(`${'a'.repeat(150)}…`);
  });

  it('links to the form when it is empty', () => {
    renderList({ status: 'loaded', items: [] });

    expect(screen.getByText('No feedback yet.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Give feedback' })).toHaveAttribute(
      'href',
      '/feedback',
    );
  });

  it.each([
    [4, 'high', 'Showing 4 feedbacks, High'],
    [1, 'recent', 'Showing 1 feedback, Recent'],
    [0, 'low', 'No feedback yet'],
  ])('announces a list of %s with the %s filter', (count, filter, text) => {
    const items = Array.from({ length: count }, (_, index) => ({ ...feedback, id: index }));
    renderList({ status: 'loaded', items }, { filter });
    const announcement = screen.getByText(text);

    expect(announcement).toHaveAttribute('aria-live', 'polite');
  });

  it('offers the three filters as radio buttons, also with the keyboard', async () => {
    const onFilterChange = vi.fn();
    renderList(loading, { onFilterChange });
    const group = screen.getByRole('group', { name: 'Show' });
    const names = within(group)
      .getAllByRole('radio')
      .map((radio) => radio.closest('label').textContent);

    expect(names).toEqual(['Recent', 'High', 'Low']);
    expect(within(group).getByRole('radio', { name: 'Recent' })).toBeChecked();
    await userEvent.tab();
    await userEvent.keyboard('{ArrowRight}');

    expect(onFilterChange).toHaveBeenCalledWith('high');
  });
});
