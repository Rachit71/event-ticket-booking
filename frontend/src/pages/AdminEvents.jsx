import {useEffect,useRef,useState} from 'react'
import {money,request,when} from '../lib/api'
import './admin-events.css'

function localDate(iso) {
  const date=new Date(iso)
  return Number.isFinite(date.valueOf())?new Date(date-date.getTimezoneOffset()*60000).toISOString().slice(0,16):''
}

export default function AdminEvents(){
  const [rows,setRows]=useState([])
  const [edit,setEdit]=useState(null)
  const [view,setView]=useState('current')
  const [loading,setLoading]=useState(true)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [target,setTarget]=useState(null)
  const [mode,setMode]=useState('delete')
  const [reason,setReason]=useState('')
  const [deleteError,setDeleteError]=useState('')
  const titleField=useRef(null)
  const dialog=useRef(null)
  const deleteButton=useRef(null)

  async function load(signal){
    setLoading(true)
    try {
      const list=await request('/admin/events',{signal})
      if(!signal?.aborted) setRows(list)
    } catch(err) {
      if(err.name!=='AbortError') setError(err.message)
    } finally {
      if(!signal?.aborted) setLoading(false)
    }
  }
  useEffect(()=>{
    const c=new AbortController()
    load(c.signal)
    return ()=>c.abort()
  },[])
  useEffect(()=>{
    if(edit) titleField.current?.focus()
  },[edit])
  useEffect(()=>{
    if(target&&!dialog.current?.open) dialog.current?.showModal()
  },[target])

  async function submit(e){
    e.preventDefault()
    const form=e.currentTarget
    const values=Object.fromEntries(new FormData(form))
    const start=new Date(values.starts_at)
    setError('');setNotice('')
    if(!Number.isFinite(start.valueOf())||start<=new Date()){
      setError('Choose a show time in the future.')
      return
    }
    const body={title:values.title,city:values.city,description:values.description,
      starts_at:start.toISOString(),capacity:Number(values.capacity),price_paise:Math.round(Number(values.price)*100)}
    setBusy(true)
    try {
      await request('/admin/events'+(edit?'/'+edit.id:''),{method:edit?'PUT':'POST',body})
      setNotice(edit?'Show updated.':'Show created.')
      if(!edit) form.reset()
      setEdit(null)
      setView('current')
      await load()
    } catch(err) {setError(err.message)}
    finally{setBusy(false)}
  }

  function openAction(row,trigger,nextMode) {
    setMode(nextMode);setReason('')
    deleteButton.current=trigger
    setDeleteError('')
    setTarget(row)
  }

  function closeDelete() {
    dialog.current?.close()
    setTarget(null)
    if(deleteButton.current?.isConnected) deleteButton.current.focus()
  }

  async function remove() {
    if(!target||busy) return
    setBusy(true);setDeleteError('');setError('');setNotice('')
    try {
      await request('/admin/events/'+target.id,{method:'DELETE'})
      if(edit?.id===target.id) setEdit(null)
      setRows(all=>all.map(row=>row.id===target.id?{...row,archived:true}:row))
      setNotice('“'+target.title+'” was removed from Explore. Booking history was kept.')
      closeDelete()
    } catch(err) {
      setDeleteError(err.message)
    } finally {setBusy(false)}
  }

  async function cancelOrRetry(row, retry=false) {
    if(busy||(!retry&&!reason.trim())) return
    setBusy(true);setDeleteError('');setError('');setNotice('')
    try {
      const data=await request('/admin/events/'+row.id+(retry?'/retry-notices':'/cancel'),
        {method:'POST',...(retry?{}:{body:{reason:reason.trim()}})})
      if(!retry) {
        if(edit?.id===row.id) setEdit(null)
        closeDelete()
      }
      setNotice((retry?'':`Show cancelled. ${data.bookings_cancelled} bookings cancelled; seats released. `)
        +`${data.emails_sent} notice(s) sent. `
        +(data.emails_pending?`${data.emails_pending} pending. Retry emails before deleting.`:'You can now delete the show.'))
      await load()
    } catch(err) {
      if(retry) setError(err.message)
      else setDeleteError(err.message)
    } finally {setBusy(false)}
  }

  const live=rows.filter(row=>!row.archived)
  const removed=rows.filter(row=>row.archived)
  const list=view==='current'?live:removed

  return <section className="td-admin" aria-labelledby="admin-title">
    <header className="td-admin-banner">
      <div><p className="td-admin-eyebrow">TICKET DESK / ADMIN</p><h1 id="admin-title">Show management</h1>
        <p>Add, edit and remove shows from Explore.</p></div>
      <div className="td-admin-metric"><strong>{live.length}</strong><span>Not deleted</span></div>
    </header>
    {error&&<p className="error" role="alert">{error}</p>}
    {notice&&<p className="td-admin-notice" role="status">{notice}</p>}
    <div className="td-admin-layout">
      <form key={edit?.id??'new'} className="td-admin-form" onSubmit={submit} aria-labelledby="admin-form-title">
        <header><p className="td-admin-eyebrow">{edit?'UPDATE SHOW':'CREATE SHOW'}</p>
          <h2 id="admin-form-title">{edit?'Edit show':'New show'}</h2></header>
        <label>Title<input ref={titleField} name="title" required maxLength={120} placeholder="e.g. Indie Music Night" defaultValue={edit?.title}/></label>
        <label>City<input name="city" required maxLength={80} placeholder="e.g. Mohali" defaultValue={edit?.city}/></label>
        <label>Description<textarea name="description" rows={3} maxLength={1000} placeholder="What can guests expect?" defaultValue={edit?.description}/></label>
        <label>Start time (your local time)<input type="datetime-local" name="starts_at" required defaultValue={edit?localDate(edit.starts_at):''}/></label>
        <div className="td-admin-fields">
          <label>Seats<input type="number" min="1" max="300" name="capacity" required defaultValue={edit?.capacity}/></label>
          <label>Price per seat (₹)<input type="number" min="0" max="100000" step="0.01" name="price" required defaultValue={edit?edit.price_paise/100:''}/></label>
        </div>
        <div className="td-admin-actions">
          <button type="submit" className="td-admin-action td-admin-primary" disabled={busy}>{busy?'Working…':edit?'Save changes':'Create show'}</button>
          {edit&&<button type="button" className="td-admin-action" disabled={busy} onClick={()=>setEdit(null)}>Cancel edit</button>}
        </div>
      </form>
      <div className="td-admin-list">
        <div className="td-admin-toolbar">
          <div role="group" aria-label="Show list">
            <button type="button" className="td-admin-action" aria-pressed={view==='current'} disabled={busy} onClick={()=>setView('current')}>Shows ({live.length})</button>
            <button type="button" className="td-admin-action" aria-pressed={view==='removed'} disabled={busy} onClick={()=>setView('removed')}>Archived ({removed.length})</button>
          </div>
          <button type="button" className="td-admin-action" disabled={busy||loading} onClick={()=>{setError('');load()}}>↻ Refresh</button>
        </div>
        {loading&&<p className="td-admin-empty" role="status">Loading shows…</p>}
        {!loading&&!error&&!list.length&&<p className="td-admin-empty">{view==='current'?'No shows yet. Create your first show.':'No archived shows.'}</p>}
        {list.map(row=>{
          const date=Date.parse(row.starts_at)
          const status=row.archived?'Archived':row.cancellation_reason?'Cancelled':date<=Date.now()?'Past show':'Upcoming'
          return <article className="td-admin-card" key={row.id}>
            <div className="td-admin-card-body"><p className="td-admin-eyebrow">{row.city} · #{row.id}</p><h3>{row.title}</h3>
              <p>{Number.isFinite(date)?when(row.starts_at):'Show time unavailable'}</p>
              {row.cancellation_reason&&<p>Cancellation reason: {row.cancellation_reason}</p>}</div>
            <span className={'td-admin-status'+(status==='Upcoming'?' is-live':'')}>{status}</span>
            <div className="td-admin-card-foot"><p>{row.capacity} seats · {money(row.price_paise)} per seat{row.reserved_count>0?` · ${row.reserved_count} reserved`:null}</p>
              {!row.archived&&<div className="td-admin-actions">
                {!row.cancellation_reason&&<>
                  <button type="button" className="td-admin-action" disabled={busy} onClick={()=>setEdit(row)}>Edit</button>
                  <button type="button" className="td-admin-action td-admin-danger" disabled={busy} onClick={e=>openAction(row,e.currentTarget,'cancel')}>Cancel show</button>
                </>}
                {row.emails_pending>0&&<button type="button" className="td-admin-action" disabled={busy} onClick={()=>cancelOrRetry(row,true)}>Retry emails ({row.emails_pending})</button>}
                {row.reserved_count===0&&row.emails_pending===0&&<button type="button" className="td-admin-action td-admin-danger" disabled={busy} onClick={e=>openAction(row,e.currentTarget,'delete')}>Delete show</button>}
              </div>}
            </div>
          </article>
        })}
      </div>
    </div>
    <dialog ref={dialog} className="td-admin-dialog" aria-labelledby="admin-delete-title"
      onCancel={e=>{e.preventDefault();if(!busy)closeDelete()}}>
      <h2 id="admin-delete-title">{mode==='cancel'?'Cancel this show?':'Delete this show?'}</h2>
      <p className="td-admin-delete-name">{target?.title}</p>
      {mode==='cancel'?<>
        <p>Reservations will be cancelled, seats released, and guests with active bookings notified. This cannot be undone. No payments were collected.</p>
        <label>Cancellation reason<textarea className="td-admin-reason" rows={2} maxLength={300} disabled={busy} value={reason} onChange={e=>setReason(e.target.value)} placeholder="e.g. Venue unavailable"/></label>
        <div className="td-admin-email-preview" aria-label="Cancellation email preview">
          <strong>Ticket Desk: Show cancelled</strong>
          <p>The show “{target?.title}” has been cancelled.</p>
          <p>Reason: {reason.trim()||'[your reason]'}</p>
          <p>Your reservation has been cancelled. You can still find it in My Bookings.</p>
        </div>
      </>:<p>The show will be removed from Explore and moved to Archived. Existing booking history stays.</p>}
      {deleteError&&<p className="error" role="alert">{deleteError}</p>}
      <div className="td-admin-actions">
        <button type="button" className="td-admin-action" disabled={busy} onClick={closeDelete} autoFocus>Keep show</button>
        <button type="button" className="td-admin-action td-admin-danger" disabled={busy||(mode==='cancel'&&!reason.trim())}
          onClick={mode==='cancel'?()=>cancelOrRetry(target):remove}>{busy?'Working…':mode==='cancel'?'Cancel show and notify':'Confirm delete'}</button>
      </div>
    </dialog>
  </section>
}
