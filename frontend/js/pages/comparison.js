import { plannedPage } from './planned.js';

export default async function render(root) {
  plannedPage(root, {
    title: 'Comparison',
    lead: 'Compare separate analyses side by side when the photos were taken under similar conditions.',
    will: [
      'Show two sessions next to each other with the difference for every measurement.',
      'Compare landmark positions and regions.',
      'Keep a history of sessions.',
      'Warn when two photos differ too much in head pose, distance or lighting to compare fairly.',
    ],
    needs: [
      'Saved sessions. The app does not save anything yet, so each analysis is lost when the tab is refreshed.',
      'A decision on what to store: measurements and landmarks, with photos only if you choose to keep them.',
      'Photo quality checks, which now exist, stored with every session.',
    ],
  });
}
