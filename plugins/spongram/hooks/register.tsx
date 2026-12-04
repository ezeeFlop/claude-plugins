import type { EngineInterface, Register } from 'claude-code'

async function readLabel($: EngineInterface, cwd: string) {
  try {
    const script = $.plugin.root + '/scripts/project_status.py'
    const result = await $.process.run(['python3', '-Es', script], { cwd, timeoutMs: 2000 })
    const label = result.stdout.trim()
    if (result.exitCode === 0 && /^Spongram · [a-z0-9][a-z0-9-]*$/.test(label)) return label
  } catch {
    // Surface a missing resolver without reusing another project's label.
  }
  return 'Spongram · ?'
}

let cached: { cwd: string; until: number; label: Promise<string> } | undefined
async function project($: EngineInterface, force = false) {
  const cwd = await $.session.cwd()
  const now = await $.clock.now()
  if (force || !cached || cached.cwd !== cwd || now >= cached.until) {
    cached = { cwd, until: now + 15000, label: readLabel($, cwd) }
  }
  return cached.label
}

export const register: Register = on => {
  // commands/project.md also exposes this name on clients without mods.
  on('command.run', { command: 'spongram:project' }, async $ => ({
    text: await project($, true), isTextDisplayOnly: true,
  }))
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    return <Box flexDirection="column">{await next(e)}<Text dimColor>{await project($)}</Text></Box>
  })
}
