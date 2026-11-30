'use client';

import { useViewMode } from '@/lib/viewMode';

export type Relation =
  | 'father' | 'mother' | 'child' | 'sibling' | 'partner' | 'friend' | 'colleague' | 'teacher' | 'other';

export const RELATIONS: Array<{ id: Relation; label: string }> = [
  { id: 'father', label: 'Father' },
  { id: 'mother', label: 'Mother' },
  { id: 'child', label: 'Child' },
  { id: 'sibling', label: 'Brother or sister' },
  { id: 'partner', label: 'Partner' },
  { id: 'friend', label: 'Friend' },
  { id: 'colleague', label: 'Colleague' },
  { id: 'teacher', label: 'Teacher' },
  { id: 'other', label: 'Someone else' },
];

export interface BondLink {
  kind: string;
  tone: 'ease' | 'lesson' | 'bond';
  weight: number;
  simple: string;
  astro: string;
  provenance: string;
  mutual?: boolean;
}

export interface BondResult {
  relation: Relation;
  relation_label: string;
  theme: string;
  depth: 'deep' | 'marked' | 'light';
  nature: string;
  summary: string;
  counts: { karmic: number; ease: number; lesson: number };
  links: BondLink[];
  reading: string | null;
  birth_time_used: { a: boolean; b: boolean };
}

const TONE: Record<BondLink['tone'], { label: string; cls: string }> = {
  ease: { label: 'Ease', cls: 'text-emerald-300 border-emerald-300/40' },
  lesson: { label: 'Lesson', cls: 'text-amber-300 border-amber-300/40' },
  bond: { label: 'Bond', cls: 'text-gold-300 border-gold-300/40' },
};

/** Relation picker: who the second person is to the first. */
export function RelationPicker({ value, onChange, otherName, ownName = '' }: {
  value: Relation; onChange: (r: Relation) => void; otherName: string; ownName?: string;
}) {
  return (
    <fieldset>
      <legend className="mb-3 text-sm text-ivory-2">{otherName || 'Person 2'} is {ownName || 'Person 1'}&rsquo;s&hellip;</legend>
      <div className="flex flex-wrap gap-2">
        {RELATIONS.map((r) => (
          <button
            key={r.id}
            type="button"
            aria-pressed={value === r.id}
            onClick={() => onChange(r.id)}
            className={`h-11 rounded-full border px-4 text-sm transition-colors ${value === r.id
              ? 'border-gold-300 bg-gold-300/15 text-ivory'
              : 'border-[color:var(--line)] text-ivory-2 hover:text-ivory'}`}
          >
            {r.label}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Reading({ text }: { text: string }) {
  return (
    <div className="space-y-3">
      {text.split('\n').map((line) => line.trim()).filter(Boolean).map((line, i) =>
        line.startsWith('#')
          ? <h4 key={i} className="pt-2 text-base text-gold-200">{line.replace(/^#+\s*/, '')}</h4>
          : <p key={i} className="text-sm leading-relaxed text-ivory-2">{line.replace(/\*\*/g, '')}</p>)}
    </div>
  );
}

/** The shared karmic journey: summary, the AI reading and every computed link. */
export function KarmicBondView({ result, nameA, nameB }: { result: BondResult; nameA: string; nameB: string }) {
  const { astro } = useViewMode();
  const missingTime = !result.birth_time_used.a || !result.birth_time_used.b;
  return (
    <div className="space-y-6">
      <section className="nadi-card text-center">
        <p className="nadi-eyebrow">Shared karmic journey</p>
        <h2 className="mt-2 text-2xl text-ivory">{nameA} and {nameB}</h2>
        <p className="mt-1 text-sm text-ivory-2">{nameB} as {nameA}&rsquo;s {result.relation_label}</p>
        <p className="mt-4 text-lg text-gold-200">{result.summary}</p>
        <dl className="mt-4 grid grid-cols-3 gap-2 text-center">
          {([['Karmic links', result.counts.karmic], ['Ease', result.counts.ease], ['Lessons', result.counts.lesson]] as const).map(([k, v]) => (
            <div key={k} className="rounded-xl border border-[color:var(--line)] px-2 py-3">
              <dt className="nadi-eyebrow !text-[0.6rem]">{k}</dt>
              <dd className="mt-1 text-xl text-ivory">{v}</dd>
            </div>
          ))}
        </dl>
      </section>

      {result.reading && (
        <section className="nadi-card" aria-label="Reading">
          <Reading text={result.reading} />
        </section>
      )}

      <section className="nadi-card" aria-labelledby="bond-links">
        <h3 id="bond-links" className="text-lg text-ivory">What links you</h3>
        <ul className="mt-4 space-y-3">
          {result.links.map((l, i) => (
            <li key={i} className="rounded-xl border border-[color:var(--line)] p-4">
              <span className={`inline-block rounded-full border px-2 py-0.5 text-[0.65rem] uppercase tracking-wider ${TONE[l.tone].cls}`}>
                {TONE[l.tone].label}{l.mutual ? ' · both ways' : ''}
              </span>
              <p className="mt-2 text-sm text-ivory">{l.simple}</p>
              {astro && (
                <>
                  <p className="mt-2 text-xs text-ivory-muted">{l.astro}</p>
                  <p className="mt-1 text-[0.7rem] italic text-ivory-muted">Source: {l.provenance}</p>
                </>
              )}
            </li>
          ))}
        </ul>
      </section>

      <p className="text-center text-xs text-ivory-muted">
        {missingTime && 'Without a birth time, links that need the rising sign and houses are left out. '}
        The comparison is calculated exactly; its meaning comes from tradition. No dates are predicted.
      </p>
    </div>
  );
}
