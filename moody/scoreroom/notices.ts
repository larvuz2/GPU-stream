/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The notices page of the build, collected from the installed packages rather than written by hand.
 *
 * It lists the project itself and every package whose code, styles, or fonts are in the build: those
 * the bundler loaded a module of (recorded by `overlay/vite.config.ts`, workers included) and those
 * the program's stylesheets import or take a file from. Each is given with every license, notice,
 * and third-party notice file it ships. A package with none fails the build.
 * @module
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';

/** A file that is part of a package's license. */
const LICENSE_FILE = /^(licen[cs]e|copying|notice|ofl|third[-_]party[-_]notices)/i;

/** What a stylesheet names of a package: `@import 'name'` or `url('name/…')`, never a relative path. */
const STYLE_IMPORT = /(?:@import\s+|url\()\s*['"]((?:@[a-z0-9-]+\/)?[a-z0-9][a-z0-9.-]*)/g;

/** One package of the notices. */
interface Notice {
  name: string;
  version: string;
  license: string;
  files: { name: string; text: string }[];
}

/** Text as it stands in HTML. */
function escaped(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** The license files of a folder. */
function licenseFiles(folder: string): { name: string; text: string }[] {
  return readdirSync(folder)
    .filter((name) => LICENSE_FILE.test(name) && statSync(path.join(folder, name)).isFile())
    .sort()
    .map((name) => ({ name, text: readFileSync(path.join(folder, name), 'utf8') }));
}

/** The packages the program's stylesheets take from. */
function styledPackages(folder: string): string[] {
  return readdirSync(folder, { recursive: true, encoding: 'utf8' })
    .filter((file) => file.endsWith('.css'))
    .flatMap((file) => [...readFileSync(path.join(folder, file), 'utf8').matchAll(STYLE_IMPORT)])
    .map((match) => match[1] ?? '')
    .filter((name) => existsSync(path.join(folder, '..', '..', 'node_modules', name, 'package.json')));
}

/** A text field of a parsed manifest. */
function field(value: unknown, key: string): string | undefined {
  const found: unknown = typeof value === 'object' && value !== null ? Object.entries(value).find(([name]) => name === key)?.[1] : undefined;
  return typeof found === 'string' ? found : undefined;
}

/** What the package in a folder is and its licenses. */
function noticeOf(folder: string): Notice {
  const manifest: unknown = JSON.parse(readFileSync(path.join(folder, 'package.json'), 'utf8'));
  const name = field(manifest, 'name');
  const version = field(manifest, 'version');
  if (name === undefined || version === undefined) {
    throw new Error(`${folder}/package.json does not say its name and version`);
  }
  const files = licenseFiles(folder);
  if (files.length === 0) {
    throw new Error(`${name} ships no license file: add its text before bundling it`);
  }
  return { name, version, license: field(manifest, 'license') ?? 'see the files', files };
}

/**
 * The notices page.
 *
 * @param source The checkout the build was made in.
 * @param bundled The file that lists the folders of the bundled packages.
 * @param upstream The pinned project.
 * @returns The page's HTML.
 * @throws Error where a bundled package ships no license.
 */
export function noticesPage(source: string, bundled: string, upstream: { repository: string; commit: string }): string {
  const read: unknown = JSON.parse(readFileSync(bundled, 'utf8'));
  const listed = Array.isArray(read) ? read.filter((folder: unknown) => typeof folder === 'string') : [];
  const folders = new Set([
    ...listed.map((folder) => path.join(source, folder)),
    ...styledPackages(path.join(source, 'app', 'frontend')).map((name) => path.join(source, 'node_modules', name)),
  ]);
  const packages = new Map(
    [...folders].map((folder) => {
      const notice = noticeOf(folder);
      return [`${notice.name}@${notice.version}`, notice] as const;
    }),
  );
  const project: Notice = {
    name: 'Ambient Town',
    version: upstream.commit,
    license: 'MIT',
    files: licenseFiles(source),
  };
  const sections = [project, ...[...packages.keys()].sort().flatMap((key) => packages.get(key) ?? [])].map(
    (notice) =>
      `<section><h2>${escaped(notice.name)}</h2><p>${escaped(notice.version)} · ${escaped(notice.license)}</p>` +
      notice.files.map((file) => `<h3>${escaped(file.name)}</h3><pre>${escaped(file.text)}</pre>`).join('') +
      '</section>',
  );
  return (
    '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Score Room credits</title>' +
    '<style>body{background:#101010;color:#f2f0e8;font:14px/1.5 system-ui,sans-serif;margin:0 auto;max-width:52rem;padding:1rem}' +
    'pre{white-space:pre-wrap;word-wrap:break-word;font-size:12px;color:#bbb}h2{border-top:1px solid #333;padding-top:1rem}a{color:#e0a458}</style>' +
    '</head><body><h1>Credits</h1><p>The Score Room is built from the open-source works below, each under its own license. ' +
    `It is built from <a href="${escaped(upstream.repository)}">Ambient Town</a>, commit ${escaped(upstream.commit)}.</p>` +
    `${sections.join('\n')}</body></html>\n`
  );
}
