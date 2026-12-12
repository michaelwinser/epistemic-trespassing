import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

const epistemicTrespassingSchema = z.object({
  claim: z.string(),
  speaker_domain: z.object({
    verified_competence: z.string(),
    institutional_incentive: z.string(),
  }),
  target_domain_reality: z.object({
    domain: z.string(),
    empirical_consensus: z.string(),
  }),
});

const leaderSpeakSchema = z.object({
  text: z.string(),
  subtext: z.string(),
  lever: z.object({
    target: z.string(),
    desired_shift: z.string(),
  }),
});

const entrySchema = z
  .object({
    title: z.string(),
    speaker: z.string(),
    speaker_role: z.string(),
    date: z.coerce.date(),
    date_display: z.string().optional(),
    source_url: z.url().optional(),
    source_context: z.string(),
    pattern_type: z.enum(['epistemic_trespassing', 'leader_speak', 'hybrid']),
    sub_pattern: z.string(),
    confidence_score: z.number().int().min(1).max(10),
    tags: z.array(z.string()).default([]),
    epistemic_trespassing: epistemicTrespassingSchema.optional(),
    leader_speak: leaderSpeakSchema.optional(),
  })
  .superRefine((data, ctx) => {
    if (
      (data.pattern_type === 'epistemic_trespassing' ||
        data.pattern_type === 'hybrid') &&
      !data.epistemic_trespassing
    ) {
      ctx.addIssue({
        code: 'custom',
        path: ['epistemic_trespassing'],
        message: `epistemic_trespassing breakdown is required for pattern_type "${data.pattern_type}"`,
      });
    }
    if (
      (data.pattern_type === 'leader_speak' ||
        data.pattern_type === 'hybrid') &&
      !data.leader_speak
    ) {
      ctx.addIssue({
        code: 'custom',
        path: ['leader_speak'],
        message: `leader_speak breakdown is required for pattern_type "${data.pattern_type}"`,
      });
    }
  });

const entries = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/entries' }),
  schema: entrySchema,
});

export const collections = { entries };
