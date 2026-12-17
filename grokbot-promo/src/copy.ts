// Every word that appears on screen. Edit here; scenes read from this file.
// All names and data are generic placeholders (no real people, brands or airlines).

export const PRODUCT_NAME = 'Grok Bot';

// The user's own line, NOT an official Grok Bot tagline. Confirm before publishing.
export const TAGLINE_UNOFFICIAL = 'Your work, handled.';
export const TAGLINE_SPECIAL_WORD = 'handled';

export const CTA = 'Try it today';

export const headlines = {
  s1: 'handle it.',
  s3: ['Inbox.', 'Calendar.', 'Flights.', 'Research.'],
  s5: 'Its own computer. Its own browser.',
  s7: 'Wake up to results.',
  s7Special: 'results',
  s9: ['Routines.', 'Reports.', 'Reminders.', 'Drafts.'],
  s11: 'One message. Everything moves.',
  s11Special: 'moves',
};

// VO lines: shown as lower-third captions in the silent cut, kept as timing markers for sound.
export const captions = {
  s2: 'You send one message.',
  s4: "It doesn't just answer. It gets it done.",
  s6: 'Even while you sleep.',
  s8: 'Build a team of bots, each with its own job.',
  s10: 'And you stay in control. Nothing goes out without your yes.',
};
export const SHOW_CAPTIONS = true; // caption on/off switch

export const chips = {
  computer: "Grok Bot's computer",
};

export const mock = {
  person: 'Alex',
  inbox: [
    { from: 'Alex', subject: 'Plan for Thursday', done: true },
    { from: 'Team', subject: 'Weekly numbers', done: false },
    { from: 'Billing', subject: 'Invoice #1042', done: false },
  ],
  calendarEvent: 'Team sync',
  flight: { route: 'Flight A to B', time: '09:40 to 12:15', price: '$212' },
  flights: [
    { route: 'Flight A to B', time: '06:10 to 08:55', price: '$248' },
    { route: 'Flight A to B', time: '09:40 to 12:15', price: '$212' },
    { route: 'Flight A to B', time: '13:05 to 15:50', price: '$231' },
    { route: 'Flight A to B', time: '17:30 to 20:05', price: '$264' },
    { route: 'Flight A to B', time: '21:15 to 23:58', price: '$199' },
  ],
  notes: ['3 vendors compared', 'Best value: Option B', 'Next step: book call'],
  emailDraft: 'Hi Alex, here is the plan for Thursday. Team sync is at 10:00 and the flight is booked.',
  form: [
    { label: 'Name', value: 'Alex Morgan' },
    { label: 'Email', value: 'alex@example.com' },
    { label: 'Date', value: 'Thu, 10:00' },
  ],
  browserTabs: ['Search', 'Booking', 'Docs'],
  url: 'example.com/booking',
  notifications: [
    { title: 'Inbox cleared', body: '14 emails sorted, 3 drafts ready' },
    { title: 'Flight booked', body: 'Flight A to B, Thu 09:40' },
    { title: 'Report ready', body: 'Weekly numbers, 2 pages' },
    { title: 'Meeting moved', body: 'Team sync, Thu 10:00' },
  ],
  morningMessage: "Done. Here's your summary.",
  morningSummary: ['Inbox: 14 sorted', 'Flight: booked', 'Report: ready'],
  bots: ['Research', 'Lead Finder', 'Scripts', 'Inbox', 'Scheduler', 'Travel', 'Reports', 'Social Posts', 'Support', 'Invoices', 'Recruiting', 'Data'],
  draft: {
    to: 'Alex',
    subject: 'Plan for Thursday',
    body: ['Hi Alex,', 'Team sync is at 10:00.', 'Your flight is booked.'],
  },
  routine: 'Every Monday, 9:00',
  reminder: 'Call Alex at 3:00',
};
