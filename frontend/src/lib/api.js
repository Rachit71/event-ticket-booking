export async function request(path,{method='GET',body,signal}={}) {
  const response=await fetch('/api'+path,{method,signal,credentials:'same-origin',
    headers:{...(body?{'Content-Type':'application/json'}:{}),...(method==='GET'?{}:{'X-Ticket-Desk':'1'})},
    ...(body?{body:JSON.stringify(body)}:{})})
  const data=await response.json().catch(()=>null)
  if(!response.ok) {
    if(response.status===401 && !path.startsWith('/auth/')) {
      window.dispatchEvent(new Event('ticket-desk:unauthorized'))
    }
    const detail=data?.detail
    const error=new Error(Array.isArray(detail)?detail.map(item=>item.msg).join('; '):detail||'Request failed. Check that FastAPI and MySQL are running.')
    error.status=response.status
    throw error
  }
  return data
}
export const money=paise=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(paise/100)
export const when=iso=>new Intl.DateTimeFormat('en-IN',{dateStyle:'medium',timeStyle:'short'}).format(new Date(iso))
