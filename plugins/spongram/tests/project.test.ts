import { expect, test, mock } from 'claude-code/testing'

// The band and /spongram:project read what scripts/project_status.py prints:
// the session's project and what the brain holds for it, recorded by the
// SessionStart hook. The process call is answered here, beneath the plugin.
const OPTIONS = { options: { brain_key: 'fixture-only' } }
const PROPS = { bodyColumns: 120, maxRows: 10, isCollapsed: false, hasSurvey: false, isWorking: false,
                scroll: { offset: 0, bodyRows: 9 }, view: {} }

type TestBody = NonNullable<Parameters<typeof test>[2]>
type On = Parameters<TestBody>[1]

function answer(on: On, status: () => object, seen?: (cwd: string | undefined) => void) {
  on('process.run', (_, e) => {
    seen?.(e.init?.cwd)
    return { value: { exitCode: 0, stdout: JSON.stringify(status()) + '\n', stderr: '',
                      isStdoutTruncated: false, isStderrTruncated: false } }
  })
}

const band = async ($: Parameters<TestBody>[0]) => JSON.stringify(await $.ui.render({
  component: 'AbovePrompt', requestId: 'band', surface: 'terminal', props: PROPS,
}))

const command = async ($: Parameters<TestBody>[0]) => (await $.command.run({
  command: 'spongram:project', args: '', origin: { kind: 'composer' },
  presentation: { columns: 90, isFullscreen: true },
})).text

test('the band follows the current project and the command refreshes it without a model', OPTIONS, async ($, on) => {
  let cwd = '/projects/one'
  let slug = 'one'
  let reads = 0
  mock.clock(on)
  on('session.cwd', () => ({ value: cwd }))
  answer(on, () => ({ project: slug, state: 'ok', lang: 'en' }), seen => {
    reads++
    expect(seen).toBe(cwd)
  })
  on('ui.render', () => ({ type: 'Text', children: ['previous band'] }))
  expect(await band($)).toContain('"one"')
  expect(await band($)).toContain('previous band')
  expect(reads).toBe(1)
  cwd = '/projects/two'
  slug = 'two'
  expect(await band($)).toContain('"two"')
  slug = 'override'
  expect(await command($)).toBe('Spongram · project override')
  expect(await band($)).toContain('"override"')
})

test('the real counts and the aliases are shown, in color', OPTIONS, async ($, on) => {
  mock.clock(on)
  on('session.cwd', () => ({ value: '/projects/rfp' }))
  answer(on, () => ({ project: 'rfp', state: 'ok', canonical: 'wf-proc-rfp-mgmt',
    aliases: ['claude-outputs', 'rfp', 'web', 'maestro', 'x'], memories: 3255, global: 539, lang: 'fr' }))
  const drawn = await band($)

  expect(drawn).toContain('"3 255 souvenirs"')
  expect(drawn).toContain('" · 539 globaux"')
  expect(drawn).toContain('" → wf-proc-rfp-mgmt"')
  expect(drawn).toContain('" (alias claude-outputs, web, maestro +1)"')
  expect(drawn).toContain('"color":"success"')
  expect(drawn).toContain('"color":"claude"')
  expect(await command($)).toBe(
    'Spongram · projet rfp → wf-proc-rfp-mgmt (alias claude-outputs, web, maestro +1)'
    + ' · 3 255 souvenirs, 539 globaux')
})

test('an unreachable brain and a missing instance are said', OPTIONS, async ($, on) => {
  let state = 'unreachable'
  mock.clock(on)
  on('session.cwd', () => ({ value: '/projects/spongram-' + state }))
  answer(on, () => ({ project: 'spongram', state, lang: 'en' }))

  let drawn = await band($)
  expect(drawn).toContain('"● memory unreachable"')
  expect(drawn).toContain('"color":"error"')
  expect(drawn).not.toContain('memories"')
  state = 'unconfigured'
  drawn = await band($)
  expect(drawn).toContain('"● no instance · /plugin"')
  expect(await command($)).toBe('Spongram · project spongram · no instance · /plugin')
})

test('a malformed answer never shows another project', OPTIONS, async ($, on) => {
  mock.clock(on)
  on('session.cwd', () => ({ value: '/projects/x' }))
  answer(on, () => ({ project: '../etc', state: 'ok', memories: 1, global: 1, lang: 'en' }))

  expect(await band($)).toContain('"unknown project"')
  expect(await command($)).toBe('Spongram · unknown project')
})

test('a stale persona is hidden in the band and command by default', OPTIONS, async ($, on) => {
  mock.clock(on)
  on('session.cwd', () => ({ value: '/projects/demo' }))
  answer(on, () => ({ project: 'demo', state: 'ok', persona: 'writing', lang: 'en' }))
  expect(await band($)).not.toContain('writing')
  expect(await command($)).toBe('Spongram · project demo')
})

test('an opted-in session can show the persona', { options: { ...OPTIONS.options, personas: true } }, async ($, on) => {
  mock.clock(on)
  on('session.cwd', () => ({ value: '/projects/demo' }))
  answer(on, () => ({ project: 'demo', state: 'ok', persona: 'writing', lang: 'en' }))
  expect(await band($)).toContain('persona writing')
  expect(await command($)).toBe('Spongram · project demo · persona writing')
})
