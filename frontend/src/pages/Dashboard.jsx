import {useEffect,useState} from 'react'
import {request} from '../lib/api'
import EventCard from '../components/EventCard'

export default function Dashboard({open}) {
  const [filters,setFilters]=useState({q:'',city:''})
  const [state,setState]=useState({items:[],error:'',loading:true})
  useEffect(()=>{
    const control=new AbortController()
    request('/events?'+new URLSearchParams(filters),{signal:control.signal})
      .then(items=>setState({items,error:'',loading:false}))
      .catch(e=>{if(e.name!=='AbortError')setState({items:[],error:e.message,loading:false})})
    return ()=>control.abort()
  },[filters])

  function search(e){
    e.preventDefault()
    setState(s=>({...s,loading:true,error:''}))
    setFilters(Object.fromEntries(new FormData(e.currentTarget)))
  }

  return <section className="td-explore" aria-labelledby="explore-heading">
    <div className="td-hero">
      <div className="td-hero-copy">
        <p className="td-eyebrow">Live Events</p>
        <h1 id="explore-heading">Good nights<br/><em>start here.</em></h1>
        <p>Find a show you’ll love and pick your seats before you go.</p>
      </div>
      <div className="td-hero-art" aria-hidden="true">
        <div className="td-pass"><span>LIVE / ADMIT ONE</span><b>THE<br/>GOOD<br/>SEATS</b><i>✳</i></div>
      </div>
    </div>
    <form className="td-search" onSubmit={search}>
      <label>Search shows<input name="q" maxLength={100} placeholder="Show or city"/></label>
      <label>City (exact match)<input name="city" maxLength={80} placeholder="e.g. Mohali"/></label>
      <button type="submit" className="td-action">Search shows <span aria-hidden="true">→</span></button>
    </form>
    <div className="td-section-heading"><h2>Upcoming shows</h2>
      {!state.loading&&!state.error&&<p role="status">{state.items.length} {state.items.length===1?'show':'shows'}</p>}
    </div>
    {state.error?<p className="error" role="alert">{state.error}</p>:state.loading?<p role="status" className="td-empty">Loading shows…</p>:state.items.length===0?<p className="td-empty">No shows match those filters. Try another city or show name.</p>:
      <div className="td-card-grid">{state.items.map(event=><EventCard key={event.id} event={event} open={open}/>)}</div>}
  </section>
}
