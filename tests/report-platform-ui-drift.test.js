/**
 * Unit tests for scripts/report-platform-ui-drift.js.
 *
 * Uses Node's built-in test runner (node --test); no extra dependencies.
 * Run: npm run test:ui-drift
 */

const { test } = require('node:test');
const assert = require('node:assert/strict');

const { extractUiTextProps } = require('../scripts/report-platform-ui-drift.js');

test('extracts add-button text passed through addLabel', () => {
  const source = '<ConnectorList addLabel="Connect Storage" onAdd={open} />';
  assert.deepEqual(extractUiTextProps(source).split('\n'), ['Connect Storage']);
});

test('extracts addLabel in every quoting form', () => {
  const source = [
    `<ObjectList addLabel='Add taint' />`,
    '<ObjectList addLabel={"Connect NetBox Instance"} />',
    '<ObjectList addLabel={`Connect Argo CD`} />',
  ].join('\n');
  assert.deepEqual(extractUiTextProps(source).split('\n'), [
    'Add taint',
    'Connect NetBox Instance',
    'Connect Argo CD',
  ]);
});

test('still extracts the existing text props', () => {
  const source = '<Sheet title="Create Storage Connector" saveText="Create" />';
  assert.deepEqual(extractUiTextProps(source).split('\n'), ['Create Storage Connector', 'Create']);
});

test('ignores addLabel passed as an expression', () => {
  assert.equal(extractUiTextProps('<ObjectList addLabel={addLabel} />'), '');
});
