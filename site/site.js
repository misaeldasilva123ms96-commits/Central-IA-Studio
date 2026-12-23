const doc = document.documentElement
let mode = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
try { mode = localStorage.getItem('studio-theme') || mode } catch {}
doc.dataset.mode = mode
document.addEventListener('DOMContentLoaded', () => {
  doc.classList.add('js')
  const theme = document.querySelector('#theme')
  theme.hidden = false
  theme.onclick = () => {
    doc.dataset.mode = doc.dataset.mode === 'dark' ? 'light' : 'dark'
    try { localStorage.setItem('studio-theme', doc.dataset.mode) } catch {}
  }
  const tabs = [...document.querySelectorAll('.tabs a')]
  function select(hash) {
    const active = tabs.find(t => t.hash === hash) || tabs[0]
    for (const t of tabs) {
      t.setAttribute('aria-current', String(t === active))
      document.querySelector(t.hash).hidden = t !== active
    }
  }
  tabs.forEach(t => t.onclick = event => {
    event.preventDefault()
    select(t.hash)
    history.replaceState(null, '', t.hash)
  })
  select(location.hash)
  addEventListener('hashchange', () => select(location.hash))
})
