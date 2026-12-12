import {useState} from 'react'
import {request} from '../lib/api'
import BookingSummary from '../components/BookingSummary'
export default function Checkout({event,seats,confirm,back}){
  const [error,setError]=useState(''),[busy,setBusy]=useState(false)
  async function submit(){setBusy(true);setError('')
    try{confirm(await request('/bookings',{method:'POST',body:{event_id:event.id,seats}}))}
    catch(e){setError(e.message)}finally{setBusy(false)}
  }
  return <section className="stack"><h1>Confirm your booking</h1><BookingSummary event={event} seats={seats}/>
    <p className="muted">This reserves seats only. Online payment is not enabled, and no money will be charged.</p>
    {error&&<p role="alert" className="error">{error}</p>}
    <button className="primary" onClick={submit} disabled={busy||!seats.length}>{busy?'Reserving…':'Confirm reservation'}</button>
    <button className="secondary ml-2" onClick={back} disabled={busy}>Refresh seats</button>
  </section>
}
