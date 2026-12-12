export type PatternType = 'epistemic_trespassing' | 'leader_speak' | 'hybrid';

export interface PatternMeta {
  id: PatternType;
  label: string;
  shortLabel: string;
  theoreticalRoot: string;
  description: string;
  badgeClass: string;
  accentBorderClass: string;
}

export const PATTERN_META: Record<PatternType, PatternMeta> = {
  epistemic_trespassing: {
    id: 'epistemic_trespassing',
    label: 'Epistemic Trespassing',
    shortLabel: 'Trespassing',
    theoreticalRoot: 'Nathan Ballantyne',
    description:
      'Experts or high-status figures crossing from their domain of verified competence into an unrelated field to pass confident judgment without acquiring domain expertise.',
    badgeClass:
      'bg-amber-100 text-amber-950 border border-amber-300',
    accentBorderClass: 'border-l-amber-600',
  },
  leader_speak: {
    id: 'leader_speak',
    label: 'Leader-Speak',
    shortLabel: 'Leader-Speak',
    theoreticalRoot: "J.L. Austin's Speech Act Theory",
    description:
      'Perlocutionary rhetoric tracking the strategic gap between literal wording (locution), hidden institutional signaling (illocution), and the real-world shift being engineered (perlocution).',
    badgeClass:
      'bg-indigo-100 text-indigo-950 border border-indigo-300',
    accentBorderClass: 'border-l-indigo-700',
  },
  hybrid: {
    id: 'hybrid',
    label: 'Hybrid',
    shortLabel: 'Hybrid',
    theoreticalRoot: 'Ballantyne + Speech Act Theory',
    description:
      'Pronouncements that simultaneously project authority across an unfamiliar domain and deploy perlocutionary leverage to shift norms, markets, or regulatory frameworks.',
    badgeClass:
      'bg-teal-100 text-teal-950 border border-teal-300',
    accentBorderClass: 'border-l-teal-700',
  },
};

export const ALL_PATTERNS: PatternType[] = [
  'epistemic_trespassing',
  'leader_speak',
  'hybrid',
];

export function slugify(input: string): string {
  return input
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function withBase(path: string): string {
  const base = import.meta.env.BASE_URL || '/';
  const normalizedBase = base.endsWith('/') ? base : `${base}/`;
  const normalizedPath = path.startsWith('/') ? path.slice(1) : path;
  return `${normalizedBase}${normalizedPath}`;
}

export function formatEntryDate(date: Date, dateDisplay?: string): string {
  if (dateDisplay) {
    return dateDisplay;
  }
  return new Intl.DateTimeFormat('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    timeZone: 'UTC',
  }).format(date);
}
