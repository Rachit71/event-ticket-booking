import {useEffect,useState} from 'react'
import {money,request,when} from '../lib/api'
import {useAuth} from '../context/AuthContext'
import './booking-history.css'

export default function MyBookings(){
  const {session}=useAuth()
  const [view,setView]=useState('visible')
  const [reload,setReload]=useState(0)
  const [rows,setRows]=useState(null),[error,setError]=useState('')
  const [notice,setNotice]=useState(''),[busy,setBusy]=useState(false)

  useEffect(()=>{
    const control=new AbortController()
    request('/bookings/history?visibility='+view,{signal:control.signal})
      .then(data=>{
        if(!Array.isArray(data)) throw new Error('Booking history returned an unexpected response. Check that FastAPI is running.')
        if(!control.signal.aborted) setRows(data)
      }).catch(err=>{
        if(control.signal.aborted||err.name==='AbortError') return
        if(err.status===404||err.message==='Not Found') {
          setError('The booking history update is not loaded. Copy both update folders, then restart FastAPI from this project folder.')
        } else {
          setError(err.message)
        }
      })
    return ()=>control.abort()
  },[view,reload])

  function switchView(next){
    if(view===next) return
    setRows(null);setError('');setNotice('');setView(next)
  }

  async function action(id,name){
    if(name==='hide'&&!window.confirm('Move this booking to Hidden bookings? This will not cancel it or release seats.'))return
    if(name==='cancel'&&!window.confirm('Cancel this reservation and release its seats?'))return
    setBusy(true);setError('');setNotice('')
    try {
      await request('/bookings/'+id+'/'+name,{method:'POST'})
      setRows(null)
      setNotice({hide:'Moved to Hidden bookings. No seats were released.',
        restore:'Moved back to My bookings.',cancel:'Booking cancelled. Seats released.'}[name])
      setReload(n=>n+1)
    } catch(err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <section className="td-history" aria-labelledby="history-title">
    <header className="td-history-banner">
      <div>
        <p className="td-history-kicker">TICKET DESK / YOUR TICKETS</p>
        <h1 id="history-title">My bookings</h1>
        <p className="td-history-account">Signed in as <strong>{session.user.email}</strong></p>
      </div>
      <svg className="td-history-mark" viewBox="0 0 120 80" fill="none" aria-hidden="true">
        <path d="M10 13h100v17a10 10 0 0 0 0 20v17H10V50a10 10 0 0 0 0-20V13Z"/>
        <path d="M85 13v54" strokeDasharray="3 4"/>
        <path d="m48 25 4 11 12 1-9 7 3 11-10-6-10 6 3-11-9-7 12-1Z"/>
      </svg>
    </header>
    <div className="td-history-tools">
      <div className="td-history-toggle" role="group" aria-label="Booking history views">
        <button type="button" aria-pressed={view==='visible'} disabled={busy} onClick={()=>switchView('visible')}>History</button>
        <button type="button" aria-pressed={view==='hidden'} disabled={busy} onClick={()=>switchView('hidden')}>Hidden bookings</button>
      </div>
      <button type="button" className="td-history-refresh" disabled={busy} onClick={()=>{setError('');setRows(null);setReload(n=>n+1)}}>
        <span aria-hidden="true">↻</span> Refresh
      </button>
    </div>
    {notice&&<p className="td-history-notice" role="status">{notice}</p>}
    {error&&<p className="error" role="alert">{error}</p>}
    {!rows&&!error&&<p className="td-history-empty" role="status">Loading bookings…</p>}
    {rows?.length===0&&<div className="td-history-empty">
      <h2>{view==='hidden'?'No hidden bookings':'No bookings in history'}</h2>
      <p>{view==='hidden'?'Tickets you hide will appear here.':'If you hid a booking, check Hidden bookings.'}</p>
    </div>}
    {rows?.length>0&&<ul className="td-ticket-list">
      {rows.map(r=>{
        const status=r.canceled?'Cancelled':r.upcoming?'Reserved':'Past show'
        const tone=r.canceled?'cancelled':r.upcoming?'reserved':'past'
        return <li key={r.id}><article className="td-history-ticket">
          <div className="td-ticket-info">
            <p className="td-history-kicker">BOOKING #{r.id}</p>
            <h2>{r.title}</h2>
            <p className="td-ticket-date">{r.city} · {Number.isFinite(Date.parse(r.starts_at))?when(r.starts_at):'Show time unavailable'}</p>
            <div className="td-history-seats" aria-label="Seats">
              <span>Seats</span>{r.seats.map(seat=><b key={seat}>#{seat}</b>)}
            </div>
          </div>
          <div className="td-ticket-stub">
            <div className="td-ticket-status">
              <span className={'td-ticket-badge is-'+tone}>{status}</span>
              {Boolean(r.archived)&&<span className="td-ticket-badge is-past">Archived</span>}
            </div>
            <p className="td-ticket-price"><small>Booking total</small><strong>{money(r.total_paise)}</strong></p>
          </div>
          <div className="td-ticket-actions">
            {Boolean(r.canceled)&&r.cancellation_reason&&<p>Show cancelled: {r.cancellation_reason}</p>}
            {!r.canceled&&!r.can_cancel&&<p>Cancellation closed because the show has already started.</p>}
            {!r.canceled&&Boolean(r.can_cancel)&&<button type="button" className="td-ticket-cancel" disabled={busy} onClick={()=>action(r.id,'cancel')}>Cancel booking</button>}
            {view==='hidden'?
              <button type="button" className="td-ticket-link" disabled={busy} onClick={()=>action(r.id,'restore')}>Restore to history</button>:
              <button type="button" className="td-ticket-link" disabled={busy} onClick={()=>action(r.id,'hide')}>Hide from history</button>}
          </div>
        </article></li>
      })}
    </ul>}
  </section>
}
