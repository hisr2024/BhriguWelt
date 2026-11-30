import { act, fireEvent, render, screen } from '@testing-library/react';
import { KarmicBondView, RelationPicker, type BondResult } from '@/app/components/KarmicBond';

const RESULT: BondResult = {
  relation: 'father', relation_label: 'father', theme: 'the debt to father and ancestors',
  depth: 'deep', nature: 'mostly a lesson', summary: 'A deep karmic bond, mostly a lesson.',
  counts: { karmic: 6, ease: 3, lesson: 6 },
  links: [{ kind: 'nodes', tone: 'lesson', weight: 0.85, mutual: true,
    simple: 'Between Asha and Ravi there is a bond that pulls strongly.',
    astro: "Asha's Rahu is in Capricorn on Ravi's Sun (within 5°).", provenance: 'modern synthesis' }],
  reading: '## What connects you\nA bond of duty and care.',
  birth_time_used: { a: true, b: false },
};

describe('KarmicBondView', () => {
  beforeEach(() => localStorage.clear());

  it('shows plain words only in the Simple view', () => {
    render(<KarmicBondView result={RESULT} nameA="Asha" nameB="Ravi" />);
    expect(screen.getByText('A deep karmic bond, mostly a lesson.')).toBeInTheDocument();
    expect(screen.getByText('What connects you')).toBeInTheDocument();
    expect(screen.getByText(/pulls strongly/)).toBeInTheDocument();
    expect(screen.getByText(/Lesson · both ways/)).toBeInTheDocument();
    expect(screen.queryByText(/Rahu/)).not.toBeInTheDocument();
    expect(screen.getByText(/Without a birth time/)).toBeInTheDocument();
  });

  it('adds the placements in the Astrologer view', () => {
    localStorage.setItem('predictionViewMode', 'astrologer');
    render(<KarmicBondView result={RESULT} nameA="Asha" nameB="Ravi" />);
    expect(screen.getByText(/Rahu is in Capricorn/)).toBeInTheDocument();
    expect(screen.getByText('Source: modern synthesis')).toBeInTheDocument();
  });
});

describe('RelationPicker', () => {
  it('marks the chosen relation', () => {
    const onChange = jest.fn();
    render(<RelationPicker value="partner" onChange={onChange} otherName="Ravi" ownName="Asha" />);
    expect(screen.getByText(/Ravi is Asha/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Partner' })).toHaveAttribute('aria-pressed', 'true');
    act(() => { fireEvent.click(screen.getByRole('button', { name: 'Father' })); });
    expect(onChange).toHaveBeenCalledWith('father');
  });
});
