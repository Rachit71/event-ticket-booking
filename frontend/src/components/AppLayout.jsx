import {useState} from 'react'
import {useAuth} from '../context/AuthContext'
import './app-header.css'

const paths={
  ticket:'M4 6h16v4a2 2 0 0 0 0 4v4H4v-4a2 2 0 0 0 0-4V6Zm10 0v2m0 3v2m0 3v2',
  explore:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm3.5 5.5-2 5-5 2 2-5 5-2Z',
  admin:'M4 7h5m4 0h7M4 17h9m4 0h3M9 4v6m8 4v6',
  exit:'M11 5H5v14h6m3-11 4 4-4 4m-5-4h9',
}
function NavIcon({name}){
  return <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false"><path d={paths[name]}/></svg>
}

export default function AppLayout({children,go,page}){
  const {session,logout}=useAuth()
  const [signingOut,setSigningOut]=useState(false),[logoutError,setLogoutError]=useState('')
  const isAdmin=session?.user.role==='admin'
  const tabs=[['dashboard','Explore','explore'],['bookings','My bookings','ticket']]
  if(isAdmin) tabs.push(['admin','Admin','admin'])
  const active=page==='bookings'||(page==='admin'&&isAdmin)?page:'dashboard'

  async function signOut(){
    setSigningOut(true)
    setLogoutError('')
    try{await logout();go('login')}catch(e){setLogoutError(e.message)}finally{setSigningOut(false)}
  }

  return <>
    <header className="td-topbar">
      <div className="td-topbar-inner">
        <button type="button" className="td-brand" onClick={()=>go(session?'dashboard':'login')} aria-label="Ticket Desk home">
          <span className="td-brand-mark"><NavIcon name="ticket"/></span>
          <span className="td-brand-text"><strong>Ticket<span>Desk</span></strong><small>LIVE EVENTS</small></span>
        </button>
        {session&&<>
          <nav className="td-top-nav" aria-label="Main">
            {tabs.map(([id,label,icon])=><button key={id} type="button" aria-current={id===active?'page':undefined} onClick={()=>go(id)}>
              <NavIcon name={icon}/><span>{label}</span>
            </button>)}
          </nav>
          <div className="td-top-tools">
            {isAdmin&&<span className="td-role"><span aria-hidden="true"/>Admin mode</span>}
            <button type="button" className="td-signout" disabled={signingOut} onClick={signOut}>
              <NavIcon name="exit"/><span>{signingOut?'Signing out…':'Sign out'}</span>
            </button>
          </div>
        </>}
      </div>
    </header>
    <main className="mx-auto max-w-6xl px-5 py-8">
      {logoutError&&<p className="error mb-4" role="alert">{logoutError}</p>}
      {children}
    </main>
  </>
}
