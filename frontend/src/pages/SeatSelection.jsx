import {money,when} from '../lib/api'
import SeatMap from '../components/SeatMap'

export default function SeatSelection({event,seats,setSeats,go}){
  function toggle(seat){setSeats(prev=>prev.includes(seat)?prev.filter(s=>s!==seat):prev.length<8?[...prev,seat].sort((a,b)=>a-b):prev)}

  return <section className="td-seat-page">
    <button type="button" className="secondary" onClick={()=>go('show')}>← Show details</button>
    <header>
      <p className="td-eyebrow">01 / SEAT SELECTION</p>
      <h1>Choose your seats</h1>
      <p className="td-subtle">{event.title} · {event.city} · {when(event.starts_at)}</p>
    </header>
    <div className="td-seat-layout">
      <SeatMap event={event} selected={seats} toggle={toggle}/>
      <aside className="td-seat-summary" aria-labelledby="selection-heading">
        <p className="td-eyebrow">YOUR TICKETS</p><h2 id="selection-heading">Booking summary</h2>
        <div role="status">
          <p className="td-subtle">{seats.length} of 8 seats selected</p>
          <p className="td-seat-chips">{seats.length?seats.map(seat=><span key={seat}>#{seat}</span>):'Select a seat on the map.'}</p>
          <div className="td-total"><span>Total</span><strong>{money(event.price_paise*seats.length)}</strong></div>
        </div>
        <button type="button" className="td-action" disabled={!seats.length} onClick={()=>go('checkout')}>Review booking <span aria-hidden="true">→</span></button>
        <p className="td-subtle">Seats are held only after you confirm.</p>
      </aside>
    </div>
  </section>
}
