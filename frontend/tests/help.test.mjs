import assert from 'node:assert/strict';
import test from 'node:test';
import { build } from 'esbuild';

const bundle = await build({ entryPoints: ['src/help.ts'], bundle: true, write: false, format: 'esm' });
const { helpAnswer, lessonLink } = await import('data:text/javascript;base64,' +
  Buffer.from(bundle.outputFiles[0].contents).toString('base64'));

test('common questions prioritize the action over a generic noun', () => {
  for (const [question, expected] of [
    ['How do I import my Excel spreadsheet?', /XLSX/],
    ['What does R² mean?', /Pearson/],
    ['Copy my spline equation', /Copy fitted function/],
    ['Fit a cubic spline', /boundaries/],
    ['What is overfitting?', /validation/],
    ['Can I show residuals?', /smaller plot/],
    ['Show min and max gradients', /Automatic limits/],
    ['Export statistics as CSV', /Export stat data/],
    ['Download Python code', /Export Python code/],
    ['Change the fit color', /Series style/],
    ['Rename my fitted line', /Fitted line label/],
    ['How can I plot error bars?', /Y > Error bars/],
    ['Compare two groups', /Series A/],
  ]) assert.match(helpAnswer(question).answer, expected, question);
});

test('follow-ups have context and only point to valid video steps', () => {
  const first = helpAnswer('check for outliers');
  const next = helpAnswer('What’s next?', first);
  assert.equal(lessonLink(next).url, '/tutorial/outliers-and-data-cleaning?step=3#watch');
  const exclude = helpAnswer('Can I exclude it?', next);
  assert.match(exclude.answer, /Exclude checked from fit/);
  assert.match(helpAnswer('undo that', exclude).answer, /Restore checked/);
  assert.match(helpAnswer('remove the legend', next).answer, /Graph > Legend/);
  assert.match(helpAnswer('next', exclude).answer, /last step/);
  assert.equal(helpAnswer('Export a PDF', next).lesson, 'exporting');
  const unknown = helpAnswer('unrelated question', next);
  assert.match(unknown.answer, /couldn.t match/);
  assert.equal(lessonLink(unknown), null);
  assert.equal(lessonLink(helpAnswer('Next step')), null);
});
