import './auth-shell.css'

export default function AuthShell({step,title,children,registering=false}) {
  const verify=step===2
  const signup=registering||step===undefined
  return <section className="td-auth" aria-labelledby="td-auth-title">
    <div className="td-auth-poster" aria-hidden="true">
      <p className="td-auth-kicker"><span>✦</span> TICKET DESK</p>
      <div className="td-auth-message">
        <p className="td-auth-kicker">LIVE SHOWS, REAL SEATS</p>
        <p>Make it<br/>a <em>night out.</em></p>
      </div>
      <div className="td-auth-ticket">
        <div><span>TICKET DESK / LIVE</span><strong>See you<br/>at the show.</strong></div>
        <div className="td-auth-stub">ADMIT<br/>ONE <b>✳</b></div>
      </div>
    </div>
    <div className="td-auth-content">
      <div className="td-auth-inner">
        {!step ? <p className="td-auth-kicker">NEW TO TICKET DESK?</p> : <ol className="td-auth-steps" aria-label={signup?"Registration steps":"Sign-in steps"}>
          <li aria-current={!verify?'step':undefined}><span aria-hidden="true">{verify?'✓':'1'}</span> {signup?'Create account':'Sign in'}</li>
          <li aria-current={verify?'step':undefined}><span aria-hidden="true">2</span> Email code</li>
        </ol>}
        <h1 id="td-auth-title">{title}</h1>
        {children}
      </div>
    </div>
  </section>
}
