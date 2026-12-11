const PACKAGE = '@local/manju-workflow-console'
const VIEW_ID = PACKAGE + ':workflow-console'
const NS = PACKAGE + ':locale'
const STORAGE_PREFIX = PACKAGE + '.pipeline.'

/**
 * The only data this plugin owns: the pipeline master switch and the seven
 * steps, in the order supplied by the brief. Every value starts as enabled.
 */
const STEPS = [
  { id: 'novel', labelKey: 'step.novel' },
  { id: 'script', labelKey: 'step.script' },
  { id: 'bible', labelKey: 'step.bible' },
  { id: 'storyboard', labelKey: 'step.storyboard' },
  { id: 'frames', labelKey: 'step.frames' },
  { id: 'audio', labelKey: 'step.audio' },
  { id: 'video', labelKey: 'step.video' },
]

const KEYS = ['pipeline', ...STEPS.map(step => step.id)]

function defaultState() {
  const state = {}
  for (const key of KEYS) state[key] = true
  return state
}

/** Read only this plugin's own per-session flags; fall back to the supplied starting values. */
function readState(sessionId) {
  const state = defaultState()
  if (typeof localStorage === 'undefined' || !sessionId) return state
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + sessionId)
    if (raw === null) return state
    const stored = JSON.parse(raw)
    if (typeof stored !== 'object' || stored === null) return state
    for (const key of KEYS) {
      if (typeof stored[key] === 'boolean') state[key] = stored[key]
    }
  } catch (_error) {
    // Unavailable storage or malformed JSON keeps the supplied starting values.
  }
  return state
}

/** Write only this plugin's own per-session flags; never touches other keys. */
function writeState(sessionId, state) {
  if (typeof localStorage === 'undefined' || !sessionId) return
  try {
    localStorage.setItem(STORAGE_PREFIX + sessionId, JSON.stringify(state))
  } catch (_error) {
    // Storage quota or privacy mode: keep in-memory state for this mount.
  }
}

window.__ModuleLoader__.load({
  id: PACKAGE,
  factory(require) {
    const React = require('react')
    const h = React.createElement

    /**
     * Build the view component with the locale binder closed over. No globals
     * are mutated; the component itself has no module-level side effects.
     */
    function makeConsole(getT) {
      // Rendered as a React element so unmount removes it; a fresh mount re-adds it.
      function Styles() {
        return h('style', { 'data-manju-console': '' }, `
.mj-console { box-sizing: border-box; padding: 20px 22px 32px; width: 100%; color: var(--dsw-alias-label-primary); font-size: 13px; line-height: 1.5; }
.mj-console * { box-sizing: border-box; }
.mj-head { margin-bottom: 18px; }
.mj-title { margin: 0 0 6px; font-size: 18px; font-weight: 600; letter-spacing: .01em; }
.mj-subtitle { margin: 0; color: var(--dsw-alias-label-secondary); font-size: 12px; }
.mj-overview { display: flex; align-items: center; gap: 10px; padding: 12px 14px; margin: 0 0 18px; border: 1px solid var(--dsw-alias-border-l1); border-radius: 10px; background: var(--dsw-alias-bg-layer-1); }
.mj-overview-label { flex: 1; font-weight: 500; }
.mj-badge { padding: 2px 9px; border-radius: 999px; font-size: 11px; line-height: 18px; border: 1px solid var(--dsw-alias-border-l2); color: var(--dsw-alias-label-secondary); }
.mj-badge[data-on='true'] { color: var(--dsw-alias-brand-primary); border-color: var(--dsw-alias-brand-primary); }
.mj-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.mj-item { display: flex; align-items: center; gap: 12px; padding: 11px 14px; border: 1px solid var(--dsw-alias-border-l1); border-radius: 10px; background: var(--dsw-alias-bg-layer-1); }
.mj-item[data-off='true'] { opacity: .6; }
.mj-item[data-pipeline='true'] { background: var(--dsw-alias-bg-layer-2); border-color: var(--dsw-alias-border-l2); }
.mj-index { min-width: 18px; color: var(--dsw-alias-label-secondary); font-variant-numeric: tabular-nums; }
.mj-name { flex: 1; }
.mj-id { margin-left: 6px; color: var(--dsw-alias-label-secondary); font-size: 11px; }
.mj-state { color: var(--dsw-alias-label-secondary); font-size: 11px; }
.mj-switch { position: relative; width: 36px; height: 20px; flex: none; padding: 0; border: 1px solid var(--dsw-alias-border-l2); border-radius: 999px; background: var(--dsw-alias-bg-layer-2); cursor: pointer; transition: background .15s, border-color .15s; }
.mj-switch[aria-checked='true'] { background: var(--dsw-alias-brand-primary); border-color: var(--dsw-alias-brand-primary); }
.mj-knob { position: absolute; top: 2px; left: 2px; width: 14px; height: 14px; border-radius: 50%; background: var(--dsw-alias-label-primary); transition: transform .15s; }
.mj-switch[aria-checked='true'] .mj-knob { transform: translateX(16px); background: var(--dsw-alias-bg-layer-1); }
.mj-switch:disabled { cursor: default; opacity: .5; }
        `)
      }

      function Switch({ checked, onChange, label }) {
        return h('button', {
          type: 'button',
          role: 'switch',
          'aria-checked': checked ? 'true' : 'false',
          'aria-label': label,
          className: 'mj-switch',
          onClick: onChange,
        }, h('span', { className: 'mj-knob', 'aria-hidden': 'true' }))
      }

      return function WorkflowConsole({ sessionId }) {
        const t = getT()
        const [state, setState] = React.useState(() => readState(sessionId))

        // Rebind to the correct session whenever the tab is reused across Sessions.
        React.useEffect(() => {
          setState(readState(sessionId))
        }, [sessionId])

        const toggle = React.useCallback((key) => {
          setState(prev => {
            const next = { ...prev, [key]: !prev[key] }
            writeState(sessionId, next)
            return next
          })
        }, [sessionId])

        const enabledCount = KEYS.filter(key => state[key]).length
        const allOn = enabledCount === KEYS.length

        return h('div', { className: 'mj-console' },
          h(Styles),
          h('header', { className: 'mj-head' },
            h('h2', { className: 'mj-title' }, t('title')),
            h('p', { className: 'mj-subtitle' }, t('subtitle')),
          ),
          h('section', { className: 'mj-overview', 'aria-label': t('overview') },
            h('span', { className: 'mj-overview-label' }, t('overview')),
            h('span', { className: 'mj-badge', 'data-on': allOn ? 'true' : 'false' },
              t(allOn ? 'overview.on' : 'overview.off')),
            h('span', { className: 'mj-state' }, enabledCount + ' / ' + KEYS.length),
          ),
          h('ol', { className: 'mj-list' },
            h('li', {
              key: 'pipeline',
              className: 'mj-item',
              'data-pipeline': 'true',
              'data-off': state.pipeline ? undefined : 'true',
            },
              h('span', { className: 'mj-index' }, '—'),
              h('span', { className: 'mj-name' },
                t('pipeline'),
                h('span', { className: 'mj-id' }, 'pipeline'),
              ),
              h(Switch, {
                checked: state.pipeline === true,
                onChange: () => toggle('pipeline'),
                label: t('toggle.label') + ' ' + t('pipeline'),
              }),
            ),
            STEPS.map((step, index) => h('li', {
              key: step.id,
              className: 'mj-item',
              'data-off': state[step.id] ? undefined : 'true',
            },
              h('span', { className: 'mj-index' }, String(index + 1) + '.'),
              h('span', { className: 'mj-name' },
                t(step.labelKey),
                h('span', { className: 'mj-id' }, step.id),
              ),
              h(Switch, {
                checked: state[step.id] === true,
                onChange: () => toggle(step.id),
                label: t('toggle.label') + ' ' + t(step.labelKey),
              }),
            )),
          ),
        )
      }
    }

    return {
      inject: ['slots', 'locale'],
      apply(ctx) {
        const disposeLocale = ctx.locale.register(NS, {
          zh: {
            title: '漫剧工作流控制台',
            subtitle: '小说转漫剧工作流的全局策略与步骤开关，状态随会话保存到本机。',
            overview: '整条流水线',
            'overview.on': '使用',
            'overview.off': '部分停用',
            'toggle.label': '使用',
            pipeline: '全局策略（pipeline）',
            'step.novel': '小说生成',
            'step.script': '小说→剧本',
            'step.bible': '设定集生成',
            'step.storyboard': '剧本→分镜',
            'step.frames': '分镜→画面',
            'step.audio': '配音/音效',
            'step.video': '合成成片',
          },
          en: {
            title: 'Comic workflow console',
            subtitle: 'Global pipeline strategy and step switches, saved locally per session.',
            overview: 'Whole pipeline',
            'overview.on': 'Enabled',
            'overview.off': 'Partly disabled',
            'toggle.label': 'Use',
            pipeline: 'Global strategy (pipeline)',
            'step.novel': 'Novel generation',
            'step.script': 'Novel to script',
            'step.bible': 'Story bible',
            'step.storyboard': 'Script to storyboard',
            'step.frames': 'Storyboard to frames',
            'step.audio': 'Voice and sound',
            'step.video': 'Final video',
          },
        })
        const t = ctx.locale.bind(NS)
        const WorkflowConsole = makeConsole(() => t)

        ctx.effect(() => disposeLocale, PACKAGE + ': locale disposal')

        ctx.slots.inject('conversation.view', () => ctx.slots.register({
          name: 'conversation.view',
          id: VIEW_ID,
          order: 50,
          label: () => t('title'),
        }, WorkflowConsole))
      },
    }
  },
})
