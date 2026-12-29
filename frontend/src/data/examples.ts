import type { SampleExample } from '../types/brief';

export const FALLBACK_EXAMPLES: SampleExample[] = [
  {
    id: 'business-website',
    label: 'Vague Business Website',
    category: 'Website',
    request_text: 'Build a modern website quickly for my business.',
  },
  {
    id: 'portfolio-dated',
    label: 'Portfolio with Deadline',
    category: 'Portfolio',
    request_text:
      'Create a three-page portfolio website with a contact form. Deliver it by February 15.',
  },
  {
    id: 'mobile-payments',
    label: 'Mobile App + Payments',
    category: 'Mobile App',
    request_text:
      'Develop a simple mobile application with login and payment functionality.',
  },
  {
    id: 'ecommerce-exclusion',
    label: 'E-commerce (No Payment)',
    category: 'E-commerce',
    request_text:
      'Build an e-commerce website, but do not include online payment.',
  },
  {
    id: 'minimal-request',
    label: 'Minimal Request',
    category: 'Website',
    request_text: 'Create a website.',
  },
];
