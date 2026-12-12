import {useState} from 'react'
import {useAuth} from '../context/AuthContext'
import AuthShell from '../components/AuthShell'

export default function VerifyOtp({challenge,email,purpose,go,verified}) {
  const auth=useAuth()
  const signup=purpose==='verify_email'
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)

  async function submit(e) {
    e.preventDefault()
    const code=new FormData(e.currentTarget).get('code')
    setBusy(true)
    setError('')
    try {
      const result=await auth.verify(challenge,code)
      if(result.status==='email_verified') verified(email)
      else go('dashboard')
    } catch(err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return <AuthShell step={2} registering={signup} title={signup?'Verify your email.':'Check your inbox.'}>
    <p className="td-auth-note">Enter the six-digit code sent to <strong>{email}</strong>. It expires after five minutes.</p>
    <form className="td-auth-form" onSubmit={submit} aria-busy={busy}>
      <div>
        <label htmlFor="td-verify-code">Verification code</label>
        <input id="td-verify-code" className="td-auth-code" name="code" inputMode="numeric" autoComplete="one-time-code"
          pattern="[0-9]{6}" maxLength={6} placeholder="000000" required/>
      </div>
      {error&&<p role="alert" className="error">{error}</p>}
      <button className="td-auth-primary" disabled={busy}>{busy?'Verifying…':signup?'Verify email':'Verify and sign in'} <span aria-hidden="true">→</span></button>
    </form>
    <p className="td-auth-footer"><button type="button" className="td-auth-link" disabled={busy} onClick={()=>go('login')}>← Back to sign in</button>{signup&&<> · Sign in to request a new code.</>}</p>
  </AuthShell>
}
