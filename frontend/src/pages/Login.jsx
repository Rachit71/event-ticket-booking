import {useState} from 'react'
import {useAuth} from '../context/AuthContext'
import AuthShell from '../components/AuthShell'

export default function Login({next,go,verifiedEmail}) {
  const auth=useAuth()
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [visible,setVisible]=useState(false)

  async function submit(e) {
    e.preventDefault()
    const values=Object.fromEntries(new FormData(e.currentTarget))
    setBusy(true)
    setError('')
    try {
      const res=await auth.login(values)
      if(res.status==='signed_in') go('dashboard')
      else next(res,values.email)
    } catch(err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <AuthShell step={1} title="Welcome back.">
    <p className="td-auth-note">Sign in to explore shows and manage your bookings.</p>
    {verifiedEmail&&<p className="td-auth-note" role="status"><strong>Email verified.</strong> You can now sign in with your password.</p>}
    <form className="td-auth-form" onSubmit={submit} aria-busy={busy}>
      <div>
        <label htmlFor="td-login-email">Email address</label>
        <input id="td-login-email" name="email" type="email" autoComplete="username" placeholder="you@example.com" defaultValue={verifiedEmail||''} required maxLength={254}/>
      </div>
      <div>
        <label htmlFor="td-login-password">Password</label>
        <div className="td-auth-password">
          <input id="td-login-password" name="password" type={visible?'text':'password'} autoComplete="current-password" required minLength={8} maxLength={128}/>
          <button type="button" className="td-auth-link" aria-controls="td-login-password"
            aria-label={visible?'Hide password':'Show password'} onClick={()=>setVisible(v=>!v)}>{visible?'Hide':'Show'}</button>
        </div>
      </div>
      {error&&<p role="alert" className="error">{error}</p>}
      <button className="td-auth-primary" disabled={busy}>{busy?'Signing in…':'Sign in'} <span aria-hidden="true">→</span></button>
      <p className="td-auth-note td-auth-hint">Admin sign-in requires an email code.</p>
    </form>
    <p className="td-auth-footer">New to Ticket Desk? <button type="button" className="td-auth-link" disabled={busy} onClick={()=>go('register')}>Create account</button></p>
  </AuthShell>
}
