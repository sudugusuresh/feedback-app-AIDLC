import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import FeedbackForm from '../src/pages/FeedbackForm.jsx';
import stubApi from './stubApi.js';

const REMOVE_EMAIL = 'Please remove the email address from this field.';
const NOT_SUBMITTED = 'Your feedback could not be submitted. Please try again.';
const TOO_LONG = 'The server took too long to answer. Please try again.';
const NOT_CONFIRMED = 'Something went wrong. Your feedback was not confirmed. Please try again.';

const field = (name) => screen.getByRole('textbox', { name });
const rating = (name) => screen.getByRole('radio', { name });
const submitButton = () => screen.getByRole('button', { name: /^Submit/ });
const typeAll = (name, value) => fireEvent.change(field(name), { target: { value } });

function openForm() {
  const api = stubApi();
  const user = userEvent.setup();
  const { unmount } = render(<FeedbackForm />);
  return { api, user, unmount };
}

/** Opens the form and fills it with a valid feedback. */
async function openFilledForm() {
  const page = openForm();
  await page.user.type(field('Product'), 'Phone X');
  await page.user.type(field('Email'), 'ravi@example.com');
  await page.user.click(rating('4'));
  await page.user.type(field('Comment'), 'Great battery');
  return page;
}

function expectValuesKept() {
  expect(field('Product')).toHaveValue('Phone X');
  expect(field('Email')).toHaveValue('ravi@example.com');
  expect(rating('4')).toBeChecked();
  expect(field('Comment')).toHaveValue('Great battery');
}

describe('the empty form', () => {
  it('shows four labelled fields, says they are required, and shows no message', () => {
    openForm();

    expect(screen.getByRole('heading', { level: 1, name: 'Give feedback' })).toBeInTheDocument();
    expect(screen.getByText('All fields are required.')).toBeInTheDocument();
    expect(screen.getAllByRole('textbox')).toHaveLength(3);
    for (const name of ['Product', 'Email', 'Comment']) {
      expect(field(name)).toHaveValue('');
      expect(field(name)).not.toHaveAttribute('aria-invalid');
    }
    expect(screen.getAllByRole('radio')).toHaveLength(5);
    expect(screen.getByRole('form')).toHaveAttribute('novalidate');
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });
});

describe('the check before sending', () => {
  it('sends nothing, shows a message per field, and focuses the first one', async () => {
    const { api, user } = openForm();
    await user.type(field('Comment'), '   ');

    await user.click(submitButton());

    expect(field('Product')).toHaveAccessibleDescription('Product is required.');
    expect(field('Email')).toHaveAccessibleDescription('Email is required.');
    expect(screen.getByRole('group', { name: 'Rating' })).toHaveAccessibleDescription(
      'Choose a rating from 1 to 5.',
    );
    expect(field('Comment')).toHaveAccessibleDescription('Comment is required. 0 / 1000');
    expect(field('Product')).toHaveFocus();
    expect(field('Comment')).toHaveValue('   ');
    expect(api.calls).toHaveLength(0);
  });

  it('focuses the rating before the comment, as on the form', async () => {
    const { api, user } = openForm();
    await user.type(field('Product'), 'Phone X');
    await user.type(field('Email'), 'ravi@example.com');

    await user.click(submitButton());

    expect(rating('1, Poor')).toHaveFocus();
    expect(api.calls).toHaveLength(0);
  });

  it('refuses an email address in the product and in the comment', async () => {
    const { api, user } = await openFilledForm();
    typeAll('Product', 'ravi@my-site.com');
    typeAll('Comment', 'mail ravi@site123.com');

    await user.click(submitButton());

    expect(field('Product')).toHaveAccessibleDescription(REMOVE_EMAIL);
    expect(field('Comment')).toHaveAccessibleDescription(`${REMOVE_EMAIL} 21 / 1000`);
    expect(api.calls).toHaveLength(0);
  });

  it('counts the limits in code points: 1001 emoji fail and 1000 pass', async () => {
    const { api, user } = await openFilledForm();
    typeAll('Product', 'x'.repeat(101));
    typeAll('Comment', '😀'.repeat(1001));
    await user.click(submitButton());
    expect(screen.getByText('Product must be 100 characters or fewer.')).toBeInTheDocument();
    expect(screen.getByText('Comment must be 1000 characters or fewer.')).toBeInTheDocument();

    typeAll('Product', 'x'.repeat(100));
    typeAll('Comment', '😀'.repeat(1000));
    await user.click(submitButton());

    expect(api.calls).toHaveLength(1);
  });

  it('checks a field again at every change, only after the first attempt', async () => {
    const { user } = openForm();
    await user.type(field('Email'), 'bob@');
    expect(field('Email')).not.toHaveAttribute('aria-invalid');

    await user.click(submitButton());
    expect(field('Email')).toHaveAccessibleDescription(
      'Enter an email address like name@example.com.',
    );

    await user.type(field('Email'), 'example.com');
    expect(field('Email')).not.toHaveAttribute('aria-invalid');
    expect(field('Product')).toBeInvalid();
    await user.clear(field('Email'));
    expect(field('Email')).toHaveAccessibleDescription('Email is required.');
  });
});

describe('while sending', () => {
  it('sends the trimmed values once and shows the busy state at once', async () => {
    const { api, user } = await openFilledForm();
    typeAll('Product', '  Phone X\u3000');
    typeAll('Comment', '\u0085Great battery\n');

    await user.click(submitButton());

    expect(api.calls).toHaveLength(1);
    expect(api.calls[0].body).toEqual({
      product: 'Phone X',
      email: 'ravi@example.com',
      comment: 'Great battery',
      rating: 4,
    });
    expect(submitButton()).toHaveAccessibleName('Submitting…');
    expect(submitButton()).toHaveAttribute('aria-disabled', 'true');
    expect(screen.getByRole('form')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByRole('status')).toHaveTextContent('Submitting…');
  });

  it('sends one request when two submits come in the same instant', async () => {
    const { api } = await openFilledForm();
    const button = submitButton();

    // Both clicks happen before the screen can redraw.
    act(() => {
      button.click();
      button.click();
    });

    expect(api.calls).toHaveLength(1);
  });

  it('ignores Enter, typing and rating changes', async () => {
    const { api, user } = await openFilledForm();
    await user.type(field('Product'), '{Enter}');
    expect(api.calls).toHaveLength(1);

    await user.type(field('Product'), 'abc{Enter}');
    await user.type(field('Email'), 'abc');
    await user.type(field('Comment'), 'abc');
    await user.click(rating('2'));
    await user.click(submitButton());

    expect(api.calls).toHaveLength(1);
    expectValuesKept();
  });

  it('is not cancelled when the person leaves the page', async () => {
    const { api, user, unmount } = await openFilledForm();
    await user.click(submitButton());

    unmount();

    expect(api.calls[0].signal.aborted).toBe(false);
    await api.calls[0].answer(201, { message: 'Feedback submitted' });
  });
});

describe('after a success', () => {
  it('shows the banner, clears the form, and checks only on Submit again', async () => {
    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await api.calls[0].answer(201, { message: 'Feedback submitted' });

    const banner = screen.getByText('Feedback submitted').closest('[role="status"]');
    expect(banner).toHaveFocus();
    for (const name of ['Product', 'Email', 'Comment']) expect(field(name)).toHaveValue('');
    for (const radio of screen.getAllByRole('radio')) expect(radio).not.toBeChecked();
    expect(submitButton()).toHaveAccessibleName('Submit feedback');
    expect(submitButton()).not.toHaveAttribute('aria-disabled');

    await user.type(field('Email'), 'b');
    expect(screen.queryByText('Feedback submitted')).not.toBeInTheDocument();
    expect(field('Email')).not.toHaveAttribute('aria-invalid');
  });
});

describe('after a failure', () => {
  const failures = [
    ['the API cannot be reached', (call) => call.fail(), NOT_SUBMITTED],
    ['the API answers 503', (call) => call.answer(503, null), NOT_SUBMITTED],
    [
      'a 422 names no field',
      (call) => call.answer(422, { message: 'x', errors: [] }),
      NOT_CONFIRMED,
    ],
    ['the address is wrong (404)', (call) => call.answer(404, null), NOT_CONFIRMED],
  ];

  it.each(failures)('keeps the values and focuses the banner when %s', async (_case, end, text) => {
    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await end(api.calls[0]);

    expect(screen.getByRole('alert')).toHaveTextContent(text);
    expect(screen.getByRole('alert')).toHaveFocus();
    expect(screen.queryByText('Feedback submitted')).not.toBeInTheDocument();
    expect(submitButton()).toHaveAccessibleName('Submit feedback');
    expectValuesKept();
    expect(api.calls).toHaveLength(1);
  });

  it('gives up after 10 seconds, keeps the values and frees the button', async () => {
    const { api } = await openFilledForm();
    vi.useFakeTimers();
    fireEvent.click(submitButton());

    await act(() => vi.advanceTimersByTimeAsync(9_999));
    expect(submitButton()).toHaveAccessibleName('Submitting…');
    await act(() => vi.advanceTimersByTimeAsync(1));

    expect(screen.getByRole('alert')).toHaveTextContent(TOO_LONG);
    expect(screen.getByRole('alert')).toHaveFocus();
    expect(submitButton()).not.toHaveAttribute('aria-disabled');
    expectValuesKept();
    expect(api.calls).toHaveLength(1);
  });

  it('shows the API field messages word for word, without a banner', async () => {
    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await api.calls[0].answer(422, {
      message: 'Some fields are invalid.',
      errors: [
        { field: 'comment', message: 'Comment <b>refused</b>.' },
        { field: 'email', message: 'The API says no.' },
      ],
    });

    expect(field('Email')).toHaveAccessibleDescription('The API says no.');
    expect(field('Comment')).toHaveAccessibleDescription('Comment <b>refused</b>. 13 / 1000');
    expect(field('Email')).toHaveFocus();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expectValuesKept();

    // Editing one field removes its message and leaves the other one.
    await user.type(field('Email'), 'm');
    expect(field('Email')).not.toHaveAttribute('aria-invalid');
    expect(field('Comment')).toBeInvalid();
  });

  it.each([
    ['a field is edited', (user) => user.type(field('Comment'), '!')],
    ['a rating is chosen', (user) => user.click(rating('5, Excellent'))],
  ])('removes the banner when %s', async (_case, edit) => {
    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await api.calls[0].fail();
    expect(screen.getByRole('alert')).toBeInTheDocument();

    await edit(user);

    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('sends the values again on "Try again" and moves focus to the button', async () => {
    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await api.calls[0].fail();

    await user.click(screen.getByRole('button', { name: 'Try again' }));

    expect(api.calls).toHaveLength(2);
    expect(api.calls[1].body).toEqual(api.calls[0].body);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(submitButton()).toHaveAccessibleName('Submitting…');
    expect(submitButton()).toHaveFocus();

    await api.calls[1].answer(201, { message: 'Feedback submitted' });
    expect(screen.getByText('Feedback submitted')).toBeInTheDocument();
  });
});

describe('the typed values', () => {
  it('never reach the console, the browser storage or the page address', async () => {
    const store = vi.spyOn(Storage.prototype, 'setItem');
    const consoleMethods = ['log', 'info', 'warn', 'error', 'debug'].map((method) =>
      vi.spyOn(console, method).mockImplementation(() => {}),
    );
    const addressBefore = window.location.href;

    const { api, user } = await openFilledForm();
    await user.click(submitButton());
    await api.calls[0].fail();
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await api.calls[1].answer(201, { message: 'Feedback submitted' });

    for (const method of consoleMethods) expect(method).not.toHaveBeenCalled();
    expect(store).not.toHaveBeenCalled();
    expect(document.cookie).toBe('');
    expect(window.location.href).toBe(addressBefore);
  });
});
