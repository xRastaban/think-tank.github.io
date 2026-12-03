import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { glob } from 'astro/loaders';

const articles = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/articles' }),
  schema: z.object({
    title: z.string(),
    description: z.string(),
    date: z.coerce.date(),
    updated: z.coerce.date().optional(),
    tags: z.array(z.string()).default([]),
    // The article's own picture: shown at the top of the article and used for link previews
    image: z.string().optional(),
    imageAlt: z.string().optional(),
    // For the featured card on the home page: a finished card picture with the words on it (wide screens),
    // and a picture without words for the card the site builds itself (phones)
    card: z.string().optional(),
    cardArt: z.string().optional(),
    featured: z.boolean().default(false),
    draft: z.boolean().default(false),
  }),
});

export const collections = { articles };
