import { expect, test, mock } from 'claude-code/testing'

test('the band follows the current project and the command refreshes it without a model', { options: { brain_key: 'fixture-only' } }, async ($, on) => {
  let cwd = '/projects/one'
  let slug = 'one'
  let reads = 0
  mock.clock(on)
  on('session.cwd', () => ({ value: cwd }))
  on('process.run', (_, e) => {
    reads++
    expect(e.init?.cwd).toBe(cwd)
    return { value: { exitCode: 0, stdout: 'Spongram · ' + slug + '\n', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('ui.render', () => ({ type: 'Text', children: ['previous band'] }))
  const band = () => $.ui.render({
    component: 'AbovePrompt', requestId: 'band', surface: 'terminal',
    props: { bodyColumns: 90, maxRows: 10, isCollapsed: false, hasSurvey: false, isWorking: false,
             scroll: { offset: 0, bodyRows: 9 }, view: {} },
  })
  expect(JSON.stringify(await band())).toContain('Spongram · one')
  expect(JSON.stringify(await band())).toContain('previous band')
  expect(reads).toBe(1)
  cwd = '/projects/two'
  slug = 'two'
  expect(JSON.stringify(await band())).toContain('Spongram · two')
  slug = 'override'
  const result = await $.command.run({ command: 'spongram:project', args: '', origin: { kind: 'composer' }, presentation: { columns: 90, isFullscreen: true } })
  expect(result.text).toBe('Spongram · override')
  expect(JSON.stringify(await band())).toContain('Spongram · override')
})
