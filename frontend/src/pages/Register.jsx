import {useState} from 'react'
import {request} from '../lib/api'
import AuthShell from '../components/AuthShell'

export default function Register({go,next}) {
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [visible,setVisible]=useState(false)

  async function submit(e) {
    e.preventDefault()
    const form=e.currentTarget
    const {email,password}=Object.fromEntries(new FormData(form))
    setError('')
    if (password!==form.querySelector('#td-register-confirm').value) {
      setError('Passwords do not match. Check both fields and try again.')
      form.querySelector('#td-register-confirm').focus()
      return
    }
    setBusy(true)
    try {
      const result=await request('/auth/register',{method:'POST',body:{email,password}})
      next(result,email)
    } catch(err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <AuthShell title="Create your account.">
    <p className="td-auth-note">Save your seats and manage all your bookings in one place.</p>
    <form className="td-auth-form" onSubmit={submit} aria-busy={busy}>
      <div>
        <label htmlFor="td-register-email">Email address</label>
        <input id="td-register-email" name="email" type="email" autoComplete="email"
          placeholder="you@example.com" maxLength={254} required/>
      </div>
      <div>
        <label htmlFor="td-register-password">Password</label>
        <div className="td-auth-password">
          <input id="td-register-password" name="password" type={visible?'text':'password'}
            autoComplete="new-password" minLength={8} maxLength={128} required aria-describedby="td-register-rule"/>
          <button type="button" className="td-auth-link" aria-controls="td-register-password td-register-confirm"
            aria-label={visible?'Hide passwords':'Show passwords'} onClick={()=>setVisible(v=>!v)}>
            {visible?'Hide':'Show'}
          </button>
        </div>
        <p id="td-register-rule" className="td-auth-note text-xs mt-1">Use at least 8 characters.</p>
      </div>
      <div>
        <label htmlFor="td-register-confirm">Confirm password</label>
        <input id="td-register-confirm" type={visible?'text':'password'} autoComplete="new-password"
          minLength={8} maxLength={128} required/>
      </div>
      {error&&<p role="alert" className="error">{error}</p>}
      <button className="td-auth-primary" disabled={busy}>
        {busy?'Creating account…':'Create account'} <span aria-hidden="true">→</span>
      </button>
      <p className="td-auth-note td-auth-hint">Next, verify the email code to activate your account.</p>
    </form>
    <p className="td-auth-footer">Already registered? <button type="button" className="td-auth-link" disabled={busy}
      onClick={()=>go('login')}>Sign in</button></p>
  </AuthShell>
}
