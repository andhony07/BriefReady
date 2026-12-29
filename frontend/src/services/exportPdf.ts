import { jsPDF } from 'jspdf';
import type { AnalyzeResponse } from '../types/brief';

export function buildMarkdownFromAnalysis(analysis: AnalyzeResponse): string {
  const { project_overview: brief, deliverables, client_questions, conflicts, roadmap, tech_recommendations, summary } = analysis;

  const bullets = (items: string[], fallback = 'To be confirmed.') =>
    items.length > 0 ? items.map((i) => `- ${i}`).join('\n') : `- ${fallback}`;

  const sections = [
    `# ${brief.title}`,
    '',
    `> **Clarity Score:** ${summary.clarity_score}% (${summary.clarity_label})  `,
    `> **Confirmed:** ${summary.confirmed_count} | **Unclear:** ${summary.unclear_count} | **Missing:** ${summary.missing_count}`,
    '',
    '## 1. Project Overview',
    brief.summary,
    '',
    `**Delivery date:** ${brief.delivery_date}`,
    '',
    '## 2. Project Objectives',
    bullets(brief.objectives),
    '',
    '## 3. Confirmed Requirements',
    bullets(brief.confirmed_requirements),
    '',
    '## 4. Unclear Requirements',
    bullets(brief.unclear_requirements, 'None identified.'),
    '',
    '## 5. Missing Information',
    bullets(brief.missing_information, 'None identified.'),
    '',
    '## 6. Constraints and Responsibilities',
    bullets(brief.constraints_and_responsibilities),
    '',
    '## 7. Open Decisions',
    bullets(brief.open_decisions, 'None remaining.'),
  ];

  if (conflicts.length > 0) {
    sections.push(
      '',
      '## Potential Conflicts & Scope Tensions',
      ...conflicts.map((c) => `- **[${c.severity.toUpperCase()}] ${c.title}:** ${c.description}`)
    );
  }

  if (deliverables.length > 0) {
    sections.push(
      '',
      '## Deliverables Checklist',
      ...deliverables.map(
        (d) =>
          `- [${d.completed ? 'x' : ' '}] **${d.title}** *(${
            d.status === 'confirmed' ? 'Confirmed' : 'To be confirmed'
          })* — ${d.description}`
      )
    );
  }

  if (client_questions.length > 0) {
    sections.push(
      '',
      '## Prioritised Client Questions',
      ...client_questions.map(
        (q, i) => `${i + 1}. **[${q.category} · ${q.priority.toUpperCase()}]** ${q.question}`
      )
    );
  }

  if (roadmap.length > 0) {
    sections.push('', '## Project Roadmap');
    for (const p of roadmap) {
      sections.push(`### ${p.name} (${p.timing_label})`, p.goal, ...p.deliverables.map((d) => `- ${d}`), '');
    }
  }

  if (tech_recommendations.length > 0) {
    sections.push(
      '',
      '## Recommended Technology Stack *(Advisory Only)*',
      ...tech_recommendations.map((t) => `- **${t.layer}:** ${t.technology} — ${t.rationale}`)
    );
  }

  return sections.join('\n').trim() + '\n';
}

export function exportAnalysisToPdf(analysis: AnalyzeResponse): void {
  const { project_overview: brief, deliverables, client_questions, roadmap, summary } = analysis;
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });

  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 44;
  const contentWidth = pageWidth - margin * 2;
  let y = 52;

  const ensureSpace = (needed: number) => {
    if (y + needed > pageHeight - 48) {
      doc.addPage();
      y = 50;
    }
  };

  // Header band
  doc.setFillColor(16, 21, 43);
  doc.rect(0, 0, pageWidth, 88, 'F');
  doc.setTextColor(167, 139, 250);
  doc.setFontSize(9);
  doc.setFont('helvetica', 'bold');
  doc.text('BRIEFREADY 2.0  ·  PROJECT BLUEPRINT', margin, 30);

  doc.setTextColor(255, 255, 255);
  doc.setFontSize(18);
  doc.text(brief.title.slice(0, 60), margin, 56);

  doc.setTextColor(72, 214, 174);
  doc.setFontSize(9.5);
  doc.text(
    `Clarity: ${summary.clarity_score}% (${summary.clarity_label})   |   Confirmed: ${summary.confirmed_count}   |   Unclear: ${summary.unclear_count}   |   Missing: ${summary.missing_count}`,
    margin,
    75
  );

  y = 114;

  const addHeading = (text: string) => {
    ensureSpace(32);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(12);
    doc.setTextColor(41, 38, 95);
    doc.text(text, margin, y);
    y += 6;
    doc.setDrawColor(231, 233, 241);
    doc.line(margin, y, pageWidth - margin, y);
    y += 14;
  };

  const addParagraph = (text: string) => {
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    doc.setTextColor(32, 36, 58);
    const wrapped = doc.splitTextToSize(text, contentWidth);
    ensureSpace(wrapped.length * 14 + 8);
    doc.text(wrapped, margin, y);
    y += wrapped.length * 14 + 8;
  };

  const addBullets = (items: string[], fallback = 'To be confirmed.') => {
    const list = items.length > 0 ? items : [fallback];
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(9.5);
    doc.setTextColor(32, 36, 58);
    for (const item of list) {
      const wrapped = doc.splitTextToSize(`•  ${item}`, contentWidth - 8);
      ensureSpace(wrapped.length * 13 + 4);
      doc.text(wrapped, margin + 4, y);
      y += wrapped.length * 13 + 4;
    }
    y += 6;
  };

  addHeading('1. Project Overview');
  addParagraph(brief.summary);
  addParagraph(`Delivery date: ${brief.delivery_date}`);

  addHeading('2. Project Objectives');
  addBullets(brief.objectives);

  addHeading('3. Confirmed Requirements');
  addBullets(brief.confirmed_requirements);

  addHeading('4. Unclear Requirements');
  addBullets(brief.unclear_requirements, 'None identified.');

  addHeading('5. Missing Information');
  addBullets(brief.missing_information, 'None identified.');

  addHeading('6. Constraints & Responsibilities');
  addBullets(brief.constraints_and_responsibilities);

  addHeading('7. Open Decisions');
  addBullets(brief.open_decisions, 'None remaining.');

  if (deliverables.length > 0) {
    addHeading('Deliverables Checklist');
    addBullets(
      deliverables.map(
        (d) =>
          `[${d.completed ? 'x' : ' '}] ${d.title} (${
            d.status === 'confirmed' ? 'Confirmed' : 'To be confirmed'
          })`
      )
    );
  }

  if (client_questions.length > 0) {
    addHeading('Prioritised Client Questions');
    addBullets(
      client_questions.map(
        (q, idx) => `${idx + 1}. [${q.category} · ${q.priority.toUpperCase()}] ${q.question}`
      )
    );
  }

  if (roadmap.length > 0) {
    addHeading('Project Roadmap');
    for (const phase of roadmap) {
      ensureSpace(24);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(10);
      doc.setTextColor(101, 87, 245);
      doc.text(`${phase.name} — ${phase.timing_label}`, margin, y);
      y += 14;
      addBullets(phase.deliverables);
    }
  }

  const slug =
    brief.title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '') || 'briefready-brief';
  doc.save(`${slug}.pdf`);
}
