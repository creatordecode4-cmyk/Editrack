// Every on-screen line lives here. Placeholders are kept verbatim until the client confirms them.
export const COPY = {
  hook: [['Your', 'next', 'idea,'], ['started', 'already.']],
  problem: {
    tiles: ['Email', 'Reports', 'Slides'],
    line1: 'Too many tabs.',
    line2: 'Too little time.',
  },
  reveal: {
    headline: ['Meet', 'Gemini.'],
    sub: ['Your', 'AI', 'for', 'work', 'and', 'ideas.'],
  },
  demo: {
    // UI rebuilt in code from the supplied Gemini app screenshot (reference/gemini_app_screenshot.jpg),
    // laid out landscape for 16:9.
    appName: 'Gemini',
    greeting: 'Ready when you are',
    suggestions: ['Draft my self-review for me', 'Build a weekly checklist from my routine', 'Compare budget noise-canceling earbuds'],
    modes: ['Chat', 'Task'],
    upgrade: 'Upgrade',
    avatar: 'A',
    inputPlaceholder: 'Ask Gemini',
    prompt: 'Summarise my week and draft a reply to the client.',
    button: 'Generate',
    // Illustrative sample answer content (not a product claim).
    answers: [
      {title: 'Your week', body: '3 client calls, 2 reports shipped, launch deck in review.', keys: ['3', 'client', 'calls,', '2', 'reports', 'launch', 'deck']},
      {title: 'Draft reply', body: 'Hi Sam, thanks for the update. The revised timeline is attached.', keys: ['revised', 'timeline']},
      {title: 'Next step', body: 'Send the reply and book Friday’s review.', keys: ['Friday’s', 'review.']},
    ],
  },
  benefits: [
    {line: 'Faster drafts', claim: '[CLAIM]'},
    {line: 'Clearer summaries', claim: '[CLAIM]'},
    {line: 'Works across your apps.', claim: '[CLAIM]'},
  ],
  cta: {
    headline: 'Try Gemini today.',
    button: 'Get started at [URL]',
  },
};
