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

void test('contributing guide points to the shipped commit template', async () => {
  /** @param {string} path */
  const read = (path) =>
    readFile(new URL(`../${path}`, import.meta.url), 'utf8')
  const [guide, commitTemplate] = await Promise.all([
    read('docs/contributing.md'),
    read('.github/commit-template.txt')
  ])
  assert.match(
    guide,
    /git config --local commit\.template \.github\/commit-template.txt/
  )
  for (const field of ['Why', 'How', 'Tags']) {
    assert.ok(
      commitTemplate.split('\n').includes(`${field}:`),
      `${field} in commit template`
    )
  }
})
