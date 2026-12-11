import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'

const documents = {
  'requirements.md': '# Requirements',
  'evidence-record.md': '# Evidence Record'
}

for (const [file, heading] of Object.entries(documents)) {
  void test(`document shell: ${file}`, async () => {
    const content = await readFile(
      new URL(`../docs/${file}`, import.meta.url),
      'utf8'
    )
    assert.ok(content.startsWith(`${heading}\n`), 'expected document heading')
    assert.ok(
      content.trim().length > heading.length,
      'expected document structure'
    )
  })
}

void test('contributing guide points to the shipped hook and commit template', async () => {
  /** @param {string} path */
  const read = (path) =>
    readFile(new URL(`../${path}`, import.meta.url), 'utf8')
  const [guide, hooks, messageHook, commitTemplate] = await Promise.all([
    read('docs/contributing.md'),
    read('lefthook.yml'),
    read('.credit-guard/hook_entry.py'),
    read('.github/commit-template.txt')
  ])
  assert.match(guide, /`lefthook install`/)
  assert.match(
    guide,
    /git config --local commit\.template \.github\/commit-template\.txt/
  )
  assert.match(guide, /`\.credit-guard\/hook_entry\.py commit-msg`/)
  assert.match(guide, /\bpython3\b/)
  const commitHook = hooks
    .split(/\r?\n(?=\S)/)
    .find((section) => section.startsWith('commit-msg:'))
  assert.ok(commitHook, 'commit-msg hook section')
  assert.match(
    commitHook,
    /^\s+run:\s+python3\s+\.credit-guard\/hook_entry\.py\s+commit-msg\s+\{1\}\s*$/m
  )
  assert.match(messageHook, /['"]commit-msg['"]/)
  for (const field of ['Why', 'How', 'Tags']) {
    assert.ok(
      commitTemplate.split('\n').includes(`${field}:`),
      `${field} in commit template`
    )
  }
})
