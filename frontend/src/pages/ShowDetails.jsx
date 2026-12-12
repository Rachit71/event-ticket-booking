import {money,when} from '../lib/api'
import {EventArtwork} from '../components/EventCard'

export default function ShowDetails({event,choose}) {
  const started = new Date(event.starts_at)<=new Date()
  const soldOut = event.reserved.length>=event.capacity
  return <article className="td-show-detail">
    <EventArtwork event={event}/>
    <div className="td-show-copy">
      <p className="td-eyebrow">{event.city}</p>
      <h1>{event.title}</h1>
      <p className="td-subtle">{when(event.starts_at)}</p>
      <p>{event.description}</p>
      <div className="td-card-footer">
        <p><small>Per seat</small><strong>{money(event.price_paise)}</strong></p>
        <button type="button" className="td-action" disabled={soldOut||started} onClick={choose}>
          {started?'Show started':soldOut?'Sold out':'Choose seats'} <span aria-hidden="true">→</span>
        </button>
      </div>
    </div>
  </article>
}
