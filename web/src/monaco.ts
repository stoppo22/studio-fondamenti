import * as monaco from 'monaco-editor/editor/editor.api.js'
import 'monaco-editor/features/codeEditor/register.js'
import 'monaco-editor/features/bracketMatching/register.js'
import 'monaco-editor/features/caretOperations/register.js'
import 'monaco-editor/features/clipboard/register.js'
import 'monaco-editor/features/comment/register.js'
import 'monaco-editor/features/contextmenu/register.js'
import 'monaco-editor/features/cursorUndo/register.js'
import 'monaco-editor/features/dnd/register.js'
import 'monaco-editor/features/find/register.js'
import 'monaco-editor/features/folding/register.js'
import 'monaco-editor/features/indentation/register.js'
import 'monaco-editor/features/lineSelection/register.js'
import 'monaco-editor/features/linesOperations/register.js'
import 'monaco-editor/features/multicursor/register.js'
import 'monaco-editor/features/smartSelect/register.js'
import 'monaco-editor/features/suggest/register.js'
import 'monaco-editor/features/toggleTabFocusMode/register.js'
import 'monaco-editor/features/wordHighlighter/register.js'
import 'monaco-editor/features/wordOperations/register.js'
import 'monaco-editor/features/codicon/register.js'
import 'monaco-editor/languages/definitions/python/register.js'
import Worker from 'monaco-editor/editor/editor.worker.js?worker'
import { alCambio, token } from './tema'

self.MonacoEnvironment = { getWorker: () => new Worker() }

function tema() {
  const scuro = document.documentElement.dataset.tema === 'scuro'
  const c = (n: string) => token(n)
  const hex = (n: string) => token(n).slice(1)
  monaco.editor.defineTheme('regolo', {
    base: scuro ? 'vs-dark' : 'vs',
    inherit: false,
    rules: [
      { token: '', foreground: hex('ink') },
      { token: 'keyword', foreground: hex('kw'), fontStyle: 'bold' },
      { token: 'string', foreground: hex('str') },
      { token: 'number', foreground: hex('str') },
      { token: 'comment', foreground: hex('tenue') },
      { token: 'delimiter', foreground: hex('ink') },
    ],
    colors: {
      'editor.background': c('alto'),
      'editor.foreground': c('ink'),
      'editorCursor.foreground': c('ink'),
      'editorLineNumber.foreground': c('tenue'),
      'editorLineNumber.activeForeground': c('ink'),
      'editor.lineHighlightBackground': c('sel'),
      'editor.lineHighlightBorder': c('sel'),
      'editor.selectionBackground': c('linea'),
      'editor.inactiveSelectionBackground': c('sel'),
      'editorIndentGuide.background1': c('linea'),
      'editorWidget.background': c('piano'),
      'editorWidget.border': c('linea'),
      'editorSuggestWidget.selectedBackground': c('sel'),
      'editorSuggestWidget.selectedForeground': c('ink'),
      'editorSuggestWidget.highlightForeground': c('ink'),
      'editorBracketMatch.background': c('sel'),
      'editorBracketMatch.border': c('ink'),
      'input.background': c('alto'),
      'focusBorder': c('ink'),
      'editorGutter.background': c('alto'),
      'editorBracketHighlight.foreground1': c('ink'),
      'editorBracketHighlight.foreground2': c('ink'),
      'editorBracketHighlight.foreground3': c('ink'),
    },
  })
  monaco.editor.setTheme('regolo')
}

export function preparaTema() {
  tema()
  return alCambio(tema)
}

export { monaco }
