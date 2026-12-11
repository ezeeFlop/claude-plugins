import type { EngineInterface, Register } from 'claude-code'

// What scripts/project_status.py prints: the session's project and what the
// brain holds for it, as the SessionStart hook recorded it (lib/brain_status.py).
// No network and no key on this side.
type Status = {
  project: string
  state: 'ok' | 'unreachable' | 'unconfigured' | 'pending' | 'unknown'
  canonical?: string
  aliases: string[]
  memories?: number
  global?: number
  lang: 'fr' | 'en'
}

const SLUG = /^[a-z0-9][a-z0-9-]{0,99}$/
const STATES = ['ok', 'unreachable', 'unconfigured', 'pending']

const WORDS = {
  fr: {
    project: 'projet', memories: 'souvenirs', global: 'globaux', aliases: 'alias',
    unreachable: 'mémoire injoignable', unconfigured: 'aucune instance · /plugin',
    pending: 'en attente du démarrage', unknown: 'projet inconnu', sep: ' ',
  },
  en: {
    project: 'project', memories: 'memories', global: 'global', aliases: 'aliases',
    unreachable: 'memory unreachable', unconfigured: 'no instance · /plugin',
    pending: 'waiting for session start', unknown: 'unknown project', sep: ',',
  },
}

function parse(stdout: string): Status | undefined {
  try {
    const raw = JSON.parse(stdout)
    if (!raw || typeof raw.project !== 'string' || !SLUG.test(raw.project)) return undefined
    const counted = typeof raw.memories === 'number' && typeof raw.global === 'number'
    return {
      project: raw.project,
      state: STATES.includes(raw.state) ? raw.state : 'pending',
      canonical: typeof raw.canonical === 'string' && SLUG.test(raw.canonical) ? raw.canonical : undefined,
      aliases: Array.isArray(raw.aliases) ? raw.aliases.filter((a: unknown) => typeof a === 'string') : [],
      memories: counted ? raw.memories : undefined,
      global: counted ? raw.global : undefined,
      lang: raw.lang === 'fr' ? 'fr' : 'en',
    }
  } catch {
    return undefined
  }
}

async function readStatus($: EngineInterface, cwd: string): Promise<Status> {
  try {
    const script = $.plugin.root + '/scripts/project_status.py'
    const result = await $.process.run(['python3', '-Es', script], { cwd, timeoutMs: 2000 })
    const status = result.exitCode === 0 ? parse(result.stdout.trim()) : undefined
    if (status) return status
  } catch {
    // Surface a missing resolver without reusing another project's status.
  }
  return { project: '?', state: 'unknown', aliases: [], lang: 'en' }
}

let cached: { cwd: string; until: number; status: Promise<Status> } | undefined
async function current($: EngineInterface, force = false) {
  const cwd = await $.session.cwd()
  const now = await $.clock.now()
  if (force || !cached || cached.cwd !== cwd || now >= cached.until) {
    cached = { cwd, until: now + 15000, status: readStatus($, cwd) }
  }
  return cached.status
}

const group = (n: number, sep: string) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, sep)

function aliasList(s: Status) {
  const names = s.aliases.filter(a => a !== s.project)
  if (names.length === 0) return ''
  return names.slice(0, 3).join(', ') + (names.length > 3 ? ` +${names.length - 3}` : '')
}

// One line of text, for /spongram:project and clients that draw no band.
function asText(s: Status) {
  const w = WORDS[s.lang]
  if (s.state === 'unknown') return `Spongram · ${w.unknown}`
  let line = `Spongram · ${w.project} ${s.project}`
  if (s.canonical && s.canonical !== s.project) line += ` → ${s.canonical}`
  const aliases = aliasList(s)
  if (aliases) line += ` (${w.aliases} ${aliases})`
  if (s.state === 'ok' && s.memories !== undefined && s.global !== undefined) {
    return `${line} · ${group(s.memories, w.sep)} ${w.memories}, ${group(s.global, w.sep)} ${w.global}`
  }
  return s.state === 'ok' ? line : `${line} · ${w[s.state]}`
}

export const register: Register = on => {
  // commands/project.md also exposes this name on clients without mods.
  on('command.run', { command: 'spongram:project' }, async $ => ({
    text: asText(await current($, true)), isTextDisplayOnly: true,
  }))

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const s = await current($)
    const w = WORDS[s.lang]
    const aliases = aliasList(s)

    const parts = [
      <Text key="brand" color="claude" bold>◆ Spongram</Text>,
      <Text key="sep1" color="subtle"> · </Text>,
      <Text key="project" bold>{s.state === 'unknown' ? w.unknown : s.project}</Text>,
    ]
    if (s.canonical && s.canonical !== s.project) {
      parts.push(<Text key="canonical" color="subtle">{` → ${s.canonical}`}</Text>)
    }
    if (aliases) {
      parts.push(<Text key="aliases" color="suggestion">{` (${w.aliases} ${aliases})`}</Text>)
    }
    parts.push(<Text key="sep2" color="subtle"> · </Text>)
    if (s.state === 'ok' && s.memories !== undefined && s.global !== undefined) {
      parts.push(
        <Text key="dot" color="success">● </Text>,
        <Text key="memories">{`${group(s.memories, w.sep)} ${w.memories}`}</Text>,
        <Text key="global" color="subtle">{` · ${group(s.global, w.sep)} ${w.global}`}</Text>,
      )
    } else if (s.state === 'ok') {
      parts.push(<Text key="dot" color="success">●</Text>)
    } else if (s.state === 'unreachable') {
      parts.push(<Text key="state" color="error">{`● ${w.unreachable}`}</Text>)
    } else if (s.state === 'unconfigured') {
      parts.push(<Text key="state" color="warning">{`● ${w.unconfigured}`}</Text>)
    } else if (s.state === 'pending') {
      parts.push(<Text key="state" dimColor>{`○ ${w.pending}`}</Text>)
    } else {
      parts.push(<Text key="state" color="warning">●</Text>)
    }

    return (
      <Box flexDirection="column">
        {await next(e)}
        <Text wrap="truncate-end">{parts}</Text>
      </Box>
    )
  })
}
