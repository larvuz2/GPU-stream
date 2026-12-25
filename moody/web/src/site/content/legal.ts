/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The legal pages' copy: the Privacy Policy and the Terms of Service.
 *
 * The text is generic and plain, written for this product, and kept to what it does: what the
 * control plane stores and for how long (a signed-out visitor's first reply kept an hour, a network
 * and an inbox kept only as keyed hashes, `moody/control/guest.py` and the sign-up grant), the
 * services the code calls, and how credits and plans work, with no price or credit amount, which the
 * catalog states elsewhere. The operator is "Moody" throughout: no company name, address, or
 * jurisdiction is named, since none is published, so the governing law is written neutrally. The
 * contact section is the template's own (`LegalPage.tsx`), with the one address `legal.ts` keeps.
 * @module
 */
import { brand } from '../../lib/catalog';
import type { LegalDocument } from '../legal';
import { STYLE_LIBRARY_NOTICE } from '../../styles/notice';

/** The Privacy Policy. */
export const privacyPolicy: LegalDocument = {
  slug: 'privacy',
  title: `Privacy Policy | ${brand}`,
  description: `How ${brand} collects, uses, shares, and keeps personal information, which services process it, and the choices and rights you have over it.`,
  lede: `This policy explains what information ${brand} collects when you use the website and the studio, what we do with it, who helps us process it, and the choices you have.`,
  sections: [
    {
      heading: 'Who we are',
      paragraphs: [
        `${brand} ("we", "us") is an AI creative studio at moody.tools, where a creative agent plans and makes films, games, music, designs, and other work with you in real creative software. This policy covers the website, the studio, and the services we run for them. It does not cover the websites or services of others that you reach from ${brand}, which have their own policies.`,
      ],
    },
    {
      heading: 'Information we collect',
      paragraphs: ['We collect only what we need to run the service:'],
      bullets: [
        'Account details: your email address and the identity your sign-in provider shares with us when you sign in with Google or GitHub, such as your name and profile picture, or the email and password you sign up with. Passwords are handled by our authentication provider and are never stored in readable form.',
        'Your work: projects, prompts, conversations with the agent, files you upload, files the agent and the apps make for you, and settings you choose.',
        'Usage and billing records: the credits you use and what used them, your plan, and your purchases. Card details go to our payment processor and are not stored by us.',
        'Promotions and offers: the promotions you redeem and your use of unlimited offers, which we record to apply their terms and fair-use limits.',
        'Technical logs: records our servers and providers keep when you use the service, such as request times, errors, and the browser you use, which we use to keep the service running and to fix problems.',
        'Signed-out first prompts: if you write a prompt before signing in, we keep it and its reply for about an hour so that you can carry it into a new project when you sign in, and then delete it.',
        'Abuse limits: to limit how often free features can be used, we keep a keyed hash of your network address, and of your email address for the one-time free credits, instead of the address itself.',
        'Connected accounts and keys: if you connect a GitHub repository, a social account, an ad account, or another service, or add your own Anthropic API key, we keep what is needed to act on your behalf there. Your own key is stored encrypted and used only for your requests.',
        'How you found us: when you sign up, we record the website that sent you to us, any campaign named in the link you followed, and your answer if you tell us how you found us.',
        'Messages you send us: if you write to us, we keep the message and our reply.',
      ],
    },
    {
      heading: 'How we use information',
      paragraphs: ['We use the information above to:'],
      bullets: [
        'provide the studio, run the agent and the apps, and store and deliver your work;',
        'create and secure your account and keep you signed in;',
        'measure usage, charge credits, and process payments;',
        'prevent fraud, spam, and abuse, and enforce our Terms of Service;',
        'answer your questions and requests and tell you about changes to the service; and',
        'understand and improve how the service works, using records about usage rather than the content of your projects.',
      ],
    },
    {
      heading: 'AI models and your content',
      paragraphs: [
        `To make what you ask for, ${brand} sends your prompts, conversations, and the files the work needs to the AI model providers that produce the results, such as Anthropic for the agent and the image, video, voice, and sound generation services the studio uses. Each provider receives only what its task needs and processes it under its own terms for business customers.`,
        `We do not use your projects to train AI models of our own, and we do not sell your content.`,
        `${brand} also learns how you like to work from what you write in your projects, and can open one of your projects from another, so that it can help you better. What it learns is for you and your agent; no other user can see it. You can read, change, delete, or download it, or turn it off, in Settings, Memory, and you can keep any one project out of it from that project's menu.`,
      ],
    },
    {
      heading: 'Service providers',
      paragraphs: [
        'We rely on other companies to run parts of the service. They process information on our behalf and only for the tasks we give them:',
      ],
      bullets: [
        'Authentication, database, and file storage: Supabase.',
        'Cloud computing for the agent and the apps: Modal.',
        'Website hosting: Netlify.',
        'Payments and subscriptions: Stripe.',
        'Bot checks for signed-out prompts: Cloudflare Turnstile.',
        'AI models and generation: Anthropic, OpenRouter, fal, ElevenLabs, and similar services that produce text, images, video, voices, and sound.',
        'Accounts you choose to connect: GitHub, your social media accounts through Upload-Post, your Meta Ads and Google Ads accounts through Pipeboard, which connects them and carries out the reads and changes you allow there, and other services you link, only when you connect them.',
      ],
    },
    {
      heading: 'How we share information',
      paragraphs: [
        'We do not sell your personal information, and we do not share it for advertising. We share it only with the service providers above, with services you connect yourself, when you choose to share or publish your work, when the law requires it, to protect the rights and safety of our users and others, or as part of a merger or sale of the business, in which case this policy continues to apply.',
      ],
    },
    {
      heading: 'Cookies and browser storage',
      paragraphs: [
        'We use the browser storage needed to keep you signed in, to remember your settings, and to note the website that sent you to us until you sign up. Cloudflare Turnstile may set what it needs to tell people from bots. We do not use advertising cookies or third-party tracking.',
      ],
    },
    {
      heading: 'How long we keep information',
      paragraphs: [
        'We keep your account and your work for as long as your account is open, so that the studio can show it to you. Signed-out first prompts are kept for about an hour. Billing records are kept as long as tax and accounting law requires. Logs are kept for a limited time and then deleted or summarized.',
        'You can delete a project at any time, and you can ask us to delete your account and the information tied to it. We delete it within a reasonable time, except what we must keep by law or to resolve disputes.',
      ],
    },
    {
      heading: 'Security',
      paragraphs: [
        'We protect information with encryption in transit, access controls that keep each account to its own data, and limited access by our team. No service can guarantee perfect security, so please use a strong password, keep your sign-in to yourself, and tell us if you think your account has been misused.',
      ],
    },
    {
      heading: 'International processing',
      paragraphs: [
        'Our providers run servers in several countries, including the United States, so your information may be processed outside the country where you live. Where the law requires it, we rely on safeguards such as the standard contractual clauses our providers offer.',
      ],
    },
    {
      heading: 'Children',
      paragraphs: [
        `${brand} is not for children under 13, or under 16 where the law sets that age for consent. We do not knowingly collect information from them. If you believe a child has given us information, contact us and we will delete it.`,
      ],
    },
    {
      heading: 'Your rights and choices',
      paragraphs: [
        'Depending on where you live, including under laws such as the GDPR in Europe and the CCPA in California, you may have the right to:',
      ],
      bullets: [
        'access the personal information we hold about you;',
        'correct information that is wrong;',
        'delete your information;',
        'receive a copy of your information in a portable form;',
        'object to or restrict some uses of it; and',
        'withdraw consent where we rely on it.',
      ],
    },
    {
      heading: 'Using your rights',
      paragraphs: [
        'To use any of these rights, contact us at the address below. We may need to confirm that the request comes from you. We will not treat you differently for using your rights. If you are not satisfied with our answer, you may complain to the data protection authority where you live.',
      ],
    },
    {
      heading: 'Changes to this policy',
      paragraphs: [
        'We may update this policy as the service changes. The date at the top shows when it last changed. If a change is significant, we will tell you in the service or by email before it takes effect.',
      ],
    },
  ],
};

/** The Terms of Service. */
export const termsOfService: LegalDocument = {
  slug: 'terms',
  title: `Terms of Service | ${brand}`,
  description: `The terms for using ${brand}: accounts, plans and credits, billing, promotions, acceptable use, your content and AI output, connected services, and the limits of our liability.`,
  lede: `These terms are the agreement between you and ${brand} for using the website, the studio, and the services we run for them. Please read them together with the Privacy Policy.`,
  sections: [
    {
      heading: 'Accepting these terms',
      paragraphs: [
        `By creating an account or using ${brand}, you agree to these terms. If you use ${brand} for an organization, you agree on its behalf and confirm that you may do so. If you do not agree, please do not use the service.`,
      ],
    },
    {
      heading: 'Who can use the service',
      paragraphs: [
        `You must be at least 13 years old, or 16 where the law sets that age, and old enough to agree to these terms where you live. If you are under the age of majority, a parent or guardian must agree to them for you. You may not use ${brand} where the law forbids it.`,
      ],
    },
    {
      heading: 'Your account',
      paragraphs: [
        'Give accurate information when you sign up and keep it current. Keep your sign-in to yourself: you are responsible for what happens under your account. Tell us at once if you think someone else has used it. One person should keep one account; creating extra accounts to get more free credits is not allowed.',
      ],
    },
    {
      heading: 'Plans, credits, and billing',
      paragraphs: [
        `${brand} runs on credits. Using the agent, generating media, and running apps on cloud machines uses credits, and the studio shows what a task costs or has cost. Free credits may be granted once per person when you sign up. Some features, such as cloud apps and video generation, need a paid plan.`,
        'Plans are billed monthly or annually in advance through Stripe and renew automatically, at the regular price of the plan you are on, until you cancel. The price you pay stays the same until you change plan: a new list price applies to new subscriptions, and to yours only if you switch plan or after we tell you about it in advance.',
        'Each plan includes a stated number of credits a week, the same on monthly and annual billing:',
      ],
      bullets: [
        'each week of the subscription starts with that number, and credits left at the end of a week do not carry over;',
        'a charge uses the week\'s credits first, then any other credits you have, such as those from credit packs; and',
        'the weekly credits end when the subscription ends.',
      ],
    },
    {
      heading: 'Changing or canceling a plan',
      paragraphs: [
        'A switch to a more expensive plan applies at once, and you are charged the prorated difference for the rest of the current period. A switch to a cheaper plan, or from annual to monthly billing, applies at the end of the current period. A switch from monthly to annual billing at the same or a lower yearly price starts at your next renewal.',
        'You can cancel at any time from your account. Canceling stops the next renewal: the plan and its weekly credits continue to the end of the period you paid for, including the rest of a paid year.',
      ],
    },
    {
      heading: 'Refunds',
      paragraphs: [
        'An annual plan is paid for the year in advance. Except where the law requires it, such as a statutory right of withdrawal, or where we said otherwise when you bought, payments are not refundable, and annual payments are not refunded in part for the months left. Where we do give a refund, it neither adds nor removes credits.',
        'Credits have no cash value and cannot be transferred or exchanged, whether they come from a plan, a credit pack, or an offer.',
      ],
    },
    {
      heading: 'Right of withdrawal',
      paragraphs: [
        'If you are a consumer in the European Union or the United Kingdom, you may have a right to withdraw from a purchase of digital services within 14 days. When you buy, you ask us to start providing the service at once, and you accept that you lose the right of withdrawal for the part of the service already provided, such as credits you have used. Checkout asks you to agree to these terms before you pay.',
      ],
    },
    {
      heading: 'Promotions',
      paragraphs: [
        'From time to time we may offer a promotion on plans. Each promotion states its discount (a percentage off, or a promotional price for each plan), the plans and billing interval it covers, how long the discount lasts (for example the first 3 months, or the first year of annual billing), whether it is for new subscribers only, and when it ends.',
      ],
      bullets: [
        'A promotion applies only to subscriptions started through checkout on our site before it ends. An order started before the end time and completed within 30 minutes still gets it.',
        'When the discount period is over, the regular price shown when you bought applies.',
        'One promotion applies per subscription. Promotions cannot be combined, transferred, or exchanged for cash, and they do not apply to plan changes made after purchase.',
        'We may end a promotion early. That never changes a subscription already started with it.',
      ],
    },
    {
      heading: 'Reference prices',
      paragraphs: [
        'A crossed-out price next to a plan\'s price is one of two things: the plan\'s current monthly-billing price, where an annual price is shown per month, or, during a promotion, the plan\'s regular price for that billing interval, which is the price charged once the promotion\'s discounted period ends. A saving shown as a percentage is worked out against that price.',
      ],
    },
    {
      heading: 'Unlimited offers and fair use',
      paragraphs: [
        'An offer of "unlimited" use of a model means that the named model\'s generations made in the studio cost no credits, up to the fair-use limits stated with the offer: a number a day and a number over the offer period. Past those limits, normal credit prices apply.',
      ],
      bullets: [
        'The offer period starts with your first such generation within the offer\'s window, on a plan the offer covers, and lasts the stated number of days. It is not extended for days you do not use it.',
        'It covers only the named model, and only generations made through the studio\'s agent, not through the API or connected tools.',
        'It ends early if your plan ends or changes to a plan the offer does not cover.',
        'Automated or abusive use, sharing an account, or generating in order to resell may end the offer for that account, as the acceptable use rules below describe.',
      ],
    },
    {
      heading: 'Taxes',
      paragraphs: [
        'Prices are shown before taxes. Taxes may be added at checkout where they apply.',
      ],
    },
    {
      heading: 'Acceptable use',
      paragraphs: ['You agree not to use the service to:'],
      bullets: [
        'make, store, or share anything illegal, including child sexual abuse material;',
        'infringe someone else\'s copyright, trademark, privacy, or other rights;',
        'depict a real person\'s likeness or voice without the rights or consent to do so, or create deceptive content meant to pass as real;',
        'create sexual or intimate images, video, or audio of a real person without their consent, or any sexual content involving a minor;',
        'harass, threaten, or harm others, or create content that promotes violence or hatred;',
        'create malware, phishing, spam, or anything that attacks other systems;',
        'get around credit limits, plan restrictions, bot checks, or security measures, or use the service in a way that harms it or other users; or',
        'access the service by automated means we have not offered, or copy or resell it without our permission.',
      ],
    },
    {
      heading: 'Your content',
      paragraphs: [
        'You keep whatever rights you have in what you put into the service, such as prompts and uploaded files, and in what it makes for you. You give us the license we need to host, process, and show that content, and to send it to the providers that do the work, only so we can run the service for you. That license ends when you delete the content, except for copies we must keep by law or that you shared with others.',
        'You are responsible for having the rights to what you upload. AI results may be similar to results others receive, and they are not guaranteed to be unique or to be protected by copyright or other rights where you live.',
      ],
    },
    {
      heading: 'AI output',
      paragraphs: [
        'AI models can be wrong. Results may be inaccurate, incomplete, or unsuitable, and the agent may misunderstand what you asked. Review the output before you rely on it, publish it, or use it for anything important, and do not use it as professional advice.',
      ],
    },
    {
      heading: 'Third-party services and connected accounts',
      paragraphs: [
        'The service works with other companies\' services, such as AI model providers, GitHub, social networks, and other tools you connect. When you connect an account or ask the agent to act there, you authorize us to do so on your behalf, and that service\'s own terms apply. We are not responsible for services we do not run.',
      ],
    },
    {
      heading: 'Open-source and licensed software',
      paragraphs: [
        'Many of the apps the studio opens, such as Blender, are open-source software offered under their own licenses, and nothing in these terms limits the rights those licenses give you. Some apps come under their makers\' own licenses; the next section covers Unreal Engine.',
        STYLE_LIBRARY_NOTICE,
      ],
    },
    {
      heading: 'Unreal Engine',
      paragraphs: [
        `Unreal Engine is provided by Epic Games under its own license. You use it in ${brand} under these terms, and you agree to Epic's license in the studio before you publish a game made with it. Games you export contain Unreal Engine code and remain under Epic's license, including its royalty terms.`,
        `What you make with Unreal Engine in ${brand} is yours: Epic owns Unreal Engine itself and claims no ownership of your games, and neither do we.`,
        'To the extent the law allows, we give no warranty for Unreal Engine and accept no liability arising from it.',
      ],
    },
    {
      heading: 'Our intellectual property',
      paragraphs: [
        `${brand}'s name, logo, website, and software, other than open-source software and your content, belong to us or our licensors. These terms give you the right to use the service as offered, not ownership of it. If you send us feedback, we may use it without owing you anything.`,
      ],
    },
    {
      heading: 'Suspension and termination',
      paragraphs: [
        'You can stop using the service and close your account at any time. We may suspend or close an account that breaks these terms, puts others at risk, or must be closed by law, and where reasonable we will tell you why first. When an account closes, your access ends and we delete its content as the Privacy Policy describes. The parts of these terms that by their nature should continue, such as those on liability, continue to apply.',
      ],
    },
    {
      heading: 'Disclaimers',
      paragraphs: [
        'The service is provided "as is" and "as available". To the extent the law allows, we make no promises about it beyond those in these terms, including that it will be uninterrupted, error-free, or fit for a particular purpose, or that work will never be lost. Keep copies of anything important.',
      ],
    },
    {
      heading: 'Limitation of liability',
      paragraphs: [
        'To the extent the law allows, we are not liable for indirect, incidental, special, consequential, or punitive damages, or for lost profits, data, or goodwill. Our total liability for any claim about the service is limited to the amount you paid us in the 12 months before the claim. Nothing in these terms limits liability that cannot be limited by law.',
      ],
    },
    {
      heading: 'Indemnity',
      paragraphs: [
        'If someone brings a claim against us because of content you put into the service or your breach of these terms, you agree to cover the reasonable costs and losses that result, to the extent the law allows.',
      ],
    },
    {
      heading: 'Changes',
      paragraphs: [
        'We may change the service and these terms. The date at the top shows when the terms last changed. If a change is significant, we will tell you in the service or by email before it takes effect. If you keep using the service after that, you accept the new terms; if you do not, you may close your account.',
      ],
    },
    {
      heading: 'Governing law',
      paragraphs: [
        'These terms are governed by the laws of the jurisdiction where the operator of the service is established, without regard to its conflict-of-law rules. This does not take away any protection the consumer laws of the place where you live give you.',
      ],
    },
  ],
};

/** The legal pages, in the order the footer links them. */
export const legalDocuments: readonly LegalDocument[] = [termsOfService, privacyPolicy];
