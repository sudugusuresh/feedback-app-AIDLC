import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import RatingInput from '../src/components/RatingInput.jsx';
import SubmitButton from '../src/components/SubmitButton.jsx';
import TextArea from '../src/components/TextArea.jsx';
import TextField from '../src/components/TextField.jsx';

const nothing = () => {};
const FIRST = '1, Poor';

describe('TextField and TextArea', () => {
  it('have a visible label and report every change', async () => {
    const onChange = vi.fn();
    render(<TextField id="product" label="Product" value="" onChange={onChange} />);
    const field = screen.getByRole('textbox', { name: 'Product' });

    expect(screen.getByText('Product')).toBeVisible();
    expect(field).not.toHaveAttribute('aria-invalid');
    expect(field).not.toHaveAttribute('aria-describedby');
    await userEvent.type(field, 'P');

    expect(onChange).toHaveBeenCalledWith('P');
  });

  it('link the message and the count to the field, with a decorative icon', () => {
    render(
      <TextArea
        id="comment"
        label="Comment"
        value="abc"
        onChange={nothing}
        error="Comment is required."
        maxLength={1000}
      />,
    );
    const field = screen.getByRole('textbox', { name: 'Comment' });

    expect(field).toBeInvalid();
    expect(field).toHaveAccessibleDescription('Comment is required. 3 / 1000');
    const icon = screen.getByText('Comment is required.').parentElement.querySelector('svg');
    expect(icon).toHaveAttribute('aria-hidden', 'true');
  });

  it('show the count only from the given length, in code points after trimming', () => {
    const product = (value) => (
      <TextField
        id="product"
        label="Product"
        value={value}
        onChange={nothing}
        maxLength={100}
        showCountFrom={80}
      />
    );
    const { rerender } = render(product(`${'😀'.repeat(79)}   `));
    expect(screen.queryByText(/ \/ 100$/)).not.toBeInTheDocument();

    rerender(product('😀'.repeat(80)));
    expect(screen.getByText('80 / 100')).toBeInTheDocument();
  });

  it('count past the limit without cutting the text', () => {
    const { rerender } = render(
      <TextArea
        id="comment"
        label="Comment"
        value={'x'.repeat(1003)}
        onChange={nothing}
        maxLength={1000}
      />,
    );

    expect(screen.getByText('1003 / 1000')).toHaveClass('is-over');
    expect(screen.getByRole('textbox')).not.toHaveAttribute('maxlength');

    rerender(
      <TextArea id="comment" label="Comment" value="" onChange={nothing} maxLength={1000} />,
    );
    expect(screen.getByText('0 / 1000')).not.toHaveClass('is-over');
  });

  it('can be read-only, and the email field offers the known address', async () => {
    const onChange = vi.fn();
    render(
      <TextField id="email" label="Email" type="email" value="a" onChange={onChange} readOnly />,
    );
    const field = screen.getByRole('textbox', { name: 'Email' });

    expect(field).toHaveAttribute('type', 'email');
    expect(field).toHaveAttribute('autocomplete', 'email');
    expect(field).toHaveAttribute('readonly');
    await userEvent.type(field, 'b');
    expect(onChange).not.toHaveBeenCalled();
  });
});

function ControlledRating({ first = null, ...props }) {
  const [rating, setRating] = useState(first);
  return <RatingInput value={rating} onChange={setRating} {...props} />;
}

describe('RatingInput', () => {
  it('offers only 1 to 5, with Poor and Excellent at the ends', () => {
    render(<ControlledRating />);
    const group = screen.getByRole('group', { name: 'Rating' });
    const radios = within(group).getAllByRole('radio');

    expect(radios).toHaveLength(5);
    ['1, Poor', '2', '3', '4', '5, Excellent'].forEach((name, index) => {
      expect(radios[index]).toHaveAccessibleName(name);
    });
    expect(within(group).getByText('Poor')).toBeVisible();
    expect(within(group).getByText('Excellent')).toBeVisible();
    expect(within(group).getByRole('radio', { name: FIRST })).not.toBeChecked();
  });

  it('can be chosen and changed with the keyboard alone', async () => {
    const user = userEvent.setup();
    render(<ControlledRating />);

    await user.tab();
    expect(screen.getByRole('radio', { name: FIRST })).toHaveFocus();
    await user.keyboard(' ');
    expect(screen.getByRole('radio', { name: FIRST })).toBeChecked();
    await user.keyboard('{ArrowRight}{ArrowRight}');

    expect(screen.getByRole('radio', { name: '3' })).toBeChecked();
    expect(screen.getByRole('radio', { name: '3' })).toHaveFocus();
  });

  it('links its message to the group', () => {
    render(<ControlledRating error="Choose a rating from 1 to 5." />);

    expect(screen.getByRole('group', { name: 'Rating' })).toHaveAccessibleDescription(
      'Choose a rating from 1 to 5.',
    );
  });

  it('ignores changes while busy and keeps the chosen rating', async () => {
    const user = userEvent.setup();
    render(<ControlledRating first={4} busy />);

    await user.click(screen.getByRole('radio', { name: '2' }));
    await user.keyboard('{ArrowRight}');

    expect(screen.getByRole('radio', { name: '4' })).toBeChecked();
    for (const radio of screen.getAllByRole('radio')) {
      expect(radio).toHaveAttribute('aria-disabled', 'true');
    }
  });
});

describe('SubmitButton', () => {
  it('reads "Submitting…" and stays focusable while busy', () => {
    const { rerender } = render(<SubmitButton submitting={false} />);
    const button = screen.getByRole('button', { name: 'Submit feedback' });
    expect(button).toHaveAttribute('type', 'submit');
    expect(button).not.toHaveAttribute('aria-disabled');

    rerender(<SubmitButton submitting />);
    expect(button).toHaveAccessibleName('Submitting…');
    expect(button).toHaveAttribute('aria-disabled', 'true');
    button.focus();
    expect(button).toHaveFocus();
  });
});
