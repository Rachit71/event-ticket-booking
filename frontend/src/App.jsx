import {useState} from 'react'
import {useAuth} from './context/AuthContext'
import {request} from './lib/api'
import AppLayout from './components/AppLayout'
import Login from './pages/Login'
import Register from './pages/Register'
import VerifyOtp from './pages/VerifyOtp'
import Dashboard from './pages/Dashboard'
import ShowDetails from './pages/ShowDetails'
import SeatSelection from './pages/SeatSelection'
import Checkout from './pages/Checkout'
import BookingConfirmation from './pages/BookingConfirmation'
import MyBookings from './pages/MyBookings'
import AdminEvents from './pages/AdminEvents'

export default function App(){
  const {session,checking,restoreError,restore}=useAuth()
  const [page,go]=useState('login'),[challenge,setChallenge]=useState(null),[event,setEvent]=useState(null)
  const [seats,setSeats]=useState([]),[booking,setBooking]=useState(null),[error,setError]=useState(''),[loading,setLoading]=useState(false)
  const [verifiedEmail,setVerifiedEmail]=useState('')
  function startOtp(result,email){setVerifiedEmail('');setChallenge({...result,email});go('verify')}
  function emailVerified(email){setChallenge(null);setVerifiedEmail(email);go('login')}
  async function open(id,target='show'){
    setLoading(true);setError('')
    try{setEvent(await request('/events/'+id));setSeats([]);go(target)}
    catch(e){setError(e.message)}finally{setLoading(false)}
  }
  function nav(next){setError('');if(next!=='login')setVerifiedEmail('');go(next)}
  let screen
  if(checking)screen=<p role="status">Checking your session…</p>
  else if(restoreError)screen=<section className="panel stack"><h1>Couldn’t check your session</h1>
    <p className="error" role="alert">{restoreError}</p><button className="primary" onClick={()=>restore()}>Retry</button></section>
  else if(!session){
    screen=page==='register'?<Register go={nav} next={startOtp}/>:page==='verify'&&challenge?
      <VerifyOtp {...challenge} go={nav} verified={emailVerified}/>:
      <Login go={nav} next={startOtp} verifiedEmail={verifiedEmail}/>
  } else if(page==='show'&&event)screen=<ShowDetails event={event} choose={()=>open(event.id,'seats')}/>
  else if(page==='seats'&&event)screen=<SeatSelection event={event} seats={seats} setSeats={setSeats} go={nav}/>
  else if(page==='checkout'&&event)screen=<Checkout event={event} seats={seats} confirm={value=>{setBooking(value);go('confirmed')}} back={()=>open(event.id,'seats')}/>
  else if(page==='confirmed'&&booking)screen=<BookingConfirmation booking={booking} go={nav}/>
  else if(page==='bookings')screen=<MyBookings/>
  else if(page==='admin'&&session.user.role==='admin')screen=<AdminEvents/>
  else screen=<Dashboard open={open}/>
  return <AppLayout go={nav} page={page}>{error&&<p className="error mb-4" role="alert">{error}</p>}{loading?<p>Loading show…</p>:screen}</AppLayout>
}
