import {money} from '../lib/api'
export default function BookingConfirmation({booking,go}){
 return <section className="panel stack"><h1>Reservation confirmed</h1><p>Booking #{booking.id}</p>
  <p>Seats: {booking.seats.join(', ')}</p><p>Booking value: {money(booking.total_paise)}. No payment was collected.</p>
  <button className="primary" onClick={()=>go('bookings')}>My bookings</button></section>
}
