import { plannedPage } from './planned.js';

export default async function render(root) {
  plannedPage(root, {
    title: 'Facial Intelligence Map',
    lead: 'An interactive map of facial regions, their landmarks and their measurements.',
    will: [
      'Group the face into regions: upper face and forehead, midface, eye region, nose, mouth, chin and lower face, jaw and cheek.',
      'Let you select a region to see its landmarks, measurements, formulas and methods.',
      'Draw the measurement lines for that region and let you hide or show landmarks.',
      'Mark questionable or unavailable landmarks instead of hiding them.',
      'Show quality indicators that come from real data, such as head pose and missing landmarks.',
    ],
    needs: [
      'A regions file that maps each region to landmark indices, built from checked landmark positions.',
      'The landmark checks from Landmark Studio on several real photos.',
      'Real per-region measurements from the backend. Nothing will be filled in with example values.',
    ],
    note: 'The map will show points on the surface of the face. It will not show bones, muscles or other internal structure, which one photo cannot reveal.',
  });
}
