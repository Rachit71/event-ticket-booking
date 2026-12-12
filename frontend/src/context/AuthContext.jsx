import {createContext,useCallback,useContext,useEffect,useState} from 'react'
import {request} from '../lib/api'

const AuthContext=createContext(null)

export function AuthProvider({children}) {
  const [session,setSession]=useState(null)
  const [checking,setChecking]=useState(true)
  const [restoreError,setRestoreError]=useState('')
  const clearSession=useCallback(()=>setSession(null),[])

  const restore=useCallback(async (signal)=>{
    setChecking(true)
    setRestoreError('')
    try {
      const user=await request('/auth/me',{signal})
      setSession({user})
    } catch(err) {
      if(err.name!=='AbortError') {
        setSession(null)
        if(err.status!==401) setRestoreError(err.message)
      }
    } finally {
      if(!signal?.aborted) setChecking(false)
    }
  },[])

  useEffect(()=>{
    const control=new AbortController()
    restore(control.signal)
    return ()=>control.abort()
  },[restore])

  useEffect(()=>{
    window.addEventListener('ticket-desk:unauthorized',clearSession)
    return ()=>window.removeEventListener('ticket-desk:unauthorized',clearSession)
  },[clearSession])

  useEffect(()=>{
    if(!session?.user.expires_at) return
    const expiry=Date.parse(session.user.expires_at)
    if(!Number.isFinite(expiry)) return
    const timer=window.setTimeout(clearSession,Math.max(0,expiry-Date.now()))
    return ()=>window.clearTimeout(timer)
  },[session,clearSession])

  async function readUser() {
    const user=await request('/auth/me')
    setSession({user})
  }

  async function login(values) {
    const result=await request('/auth/login',{method:'POST',body:values})
    if(result.status==='signed_in') await readUser()
    return result
  }

  async function verify(challenge,code) {
    const result=await request('/auth/verify',{method:'POST',body:{challenge,code}})
    if(result.status==='signed_in') await readUser()
    return result
  }

  async function logout() {
    await request('/auth/logout',{method:'POST'})
    clearSession()
  }

  return <AuthContext.Provider value={{session,checking,restoreError,restore,login,verify,logout}}>
    {children}
  </AuthContext.Provider>
}

export function useAuth(){return useContext(AuthContext)}
