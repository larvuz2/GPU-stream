/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page's head: its title, description, and canonical address, and structured
 * data that describes the page (`WebPage`), where it sits (`BreadcrumbList`), its questions
 * (`FAQPage`), and each example video (`VideoObject`), which is what lets a search engine show
 * the videos themselves.
 *
 * It is written by the same `headHtml` as every other page (`site/head.ts`), and its nodes point at
 * the publisher, the site, and the product by the `@id`s the landing page describes them under.
 * @module
 */
import type { Head, HeadContext } from '../site/head';
import type { JsonLd } from '../site/structured';
import {
  EXAMPLES,
  EXAMPLES_MADE,
  findStyle,
  HERO_EXAMPLE,
  posterSrc,
  QUESTIONS,
  VIDEO_DESCRIPTION,
  VIDEO_LABEL,
  VIDEO_PATH,
  VIDEO_TITLE,
  VIDEO_UPDATED,
  videoSrc,
  type ExampleVideo,
} from './page';

/**
 * An example video as structured data.
 *
 * @param example The example.
 * @param origin The site's origin.
 * @param page The page's absolute address.
 * @returns The `VideoObject` node.
 */
function videoObject(example: ExampleVideo, origin: string, page: string): JsonLd {
  const style = findStyle(example.style)?.name ?? example.style;
  return {
    '@type': 'VideoObject',
    '@id': `${page}#${example.file}`,
    name: `${example.topic} (${style})`,
    description: example.description,
    thumbnailUrl: `${origin}${posterSrc(example)}`,
    contentUrl: `${origin}${videoSrc(example)}`,
    uploadDate: EXAMPLES_MADE,
    duration: `PT${String(Math.round(example.seconds))}S`,
    width: 720,
    height: 1280,
    inLanguage: 'en',
    isPartOf: { '@id': `${page}#webpage` },
    publisher: { '@id': `${origin}/#organization` },
  };
}

/**
 * The page's head.
 *
 * @param context What the build knows.
 * @returns The head.
 */
export function videoLandingHead(context: HeadContext): Head {
  const { origin } = context;
  const url = `${origin}${VIDEO_PATH}`;
  return {
    title: VIDEO_TITLE,
    description: VIDEO_DESCRIPTION,
    path: VIDEO_PATH,
    noindex: false,
    graph: [
      {
        '@type': 'WebPage',
        '@id': `${url}#webpage`,
        url,
        name: VIDEO_TITLE,
        description: VIDEO_DESCRIPTION,
        inLanguage: 'en',
        dateModified: VIDEO_UPDATED,
        isPartOf: { '@id': `${origin}/#website` },
        about: { '@id': `${origin}/#software` },
        publisher: { '@id': `${origin}/#organization` },
        breadcrumb: { '@id': `${url}#breadcrumb` },
        primaryImageOfPage: `${origin}${posterSrc(HERO_EXAMPLE)}`,
      },
      {
        '@type': 'BreadcrumbList',
        '@id': `${url}#breadcrumb`,
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: 'Home', item: `${origin}/` },
          { '@type': 'ListItem', position: 2, name: VIDEO_LABEL, item: url },
        ],
      },
      {
        '@type': 'FAQPage',
        '@id': `${url}#faq`,
        url,
        isPartOf: { '@id': `${origin}/#website` },
        mainEntity: QUESTIONS.map((entry) => ({
          '@type': 'Question',
          name: entry.question,
          acceptedAnswer: { '@type': 'Answer', text: entry.answer },
        })),
      },
      ...EXAMPLES.map((example) => videoObject(example, origin, url)),
    ],
  };
}
