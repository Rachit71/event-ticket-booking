import {money} from '../lib/api'
export default function BookingSummary({event,seats}){
  return <div className="panel stack"><h2>Booking summary</h2>
    <p>{event.title}</p><p>Seats: {seats.length?seats.join(', '):'None selected'}</p><p className="font-bold">Total: {money(event.price_paise*seats.length)}</p>
  </div>
}
