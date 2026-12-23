import { expect, it } from 'vitest'
import { tasti } from './tasti'

it('scorciatoie fuori dal Mac', () => {
  expect(tasti('⌘⇧↵', true)).toBe('⌘⇧↵')
  expect(tasti('⌘⇧↵', false)).toBe('Ctrl+Maiusc+Invio')
  expect(tasti('⌃1-7', false)).toBe('Ctrl+1-7')
  expect(tasti('⇧← ⇧→', false)).toBe('Maiusc+← Maiusc+→')
  expect(tasti('⌃⇧M', false)).toBe('Ctrl+M')
})
