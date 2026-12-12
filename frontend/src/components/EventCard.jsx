import {money, when} from '../lib/api'

export function EventArtwork({event}) {
  const title = event.title.toLowerCase()
  const theme = /music|concert|band|dj/.test(title) ? 'music' :
    /comedy|stand.up|improv/.test(title) ? 'comedy' : 'live'

  return <div className={'td-art td-art--'+theme} aria-hidden="true">
    <span className="td-art-caption">TICKET DESK <span>✳</span></span>
    <svg viewBox="0 0 340 164" focusable="false">
      <path className="td-art-orbit" d="M-10 130C50 12 87 29 124 64S205 129 270 58S364 12 385 63M-8 148C47 56 78 44 125 82S216 152 284 71S371 38 386 92M8 172C60 82 91 70 138 102S230 166 296 95S374 68 383 125"/>
      {theme==='music' ? <g className="td-art-icon">
        <circle cx="224" cy="94" r="43"/><circle cx="224" cy="94" r="32"/><circle cx="224" cy="94" r="9"/>
        <path d="M247 81a26 26 0 0 1 0 26m-46 0a26 26 0 0 1 0-26m70-19h23v49l-14 13"/>
      </g> : theme==='comedy' ? <g className="td-art-icon" transform="rotate(24 225 92)">
        <rect x="209" y="49" width="32" height="64" rx="16"/><path d="M209 67h32m-32 10h32m-39 17v5a23 23 0 0 0 46 0v-5m-23 28v16m-13 0h26M263 69l12-9m-10 21h17"/>
      </g> : <g className="td-art-icon" transform="rotate(-12 236 96)">
        <path d="M187 70h95v16a10 10 0 0 0 0 20v16h-95v-16a10 10 0 0 0 0-20zM255 71v52m-38-38 3 8 9 1-7 5 2 8-7-5-7 5 2-8-7-5 9-1z"/>
      </g>}
    </svg>
  </div>
}

export default function EventCard({event,open}) {
  const soldOut = event.remaining === 0
  return <article className="td-card">
    <EventArtwork event={event}/>
    <div className="td-card-body">
      <div className="td-card-meta">
        <span>{event.city}</span>
        <span className={soldOut?'td-badge td-badge--sold':'td-badge'}>
          {soldOut?'Sold out':event.remaining+' seats left'}
        </span>
      </div>
      <h3>{event.title}</h3>
      <p className="td-subtle">{when(event.starts_at)}</p>
      <div className="td-card-footer">
        <p><small>Per seat</small><strong>{money(event.price_paise)}</strong></p>
        <button type="button" className="td-action" onClick={()=>open(event.id)} aria-label={'View show: '+event.title}>
          View show <span aria-hidden="true">↗</span>
        </button>
      </div>
    </div>
  </article>
}
