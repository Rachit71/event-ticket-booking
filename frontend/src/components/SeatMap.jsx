const SEATS_PER_ROW = 8

export default function SeatMap({event,selected,toggle}) {
  const taken = new Set(event.reserved)
  const rows = Array.from({length:Math.ceil(event.capacity/SEATS_PER_ROW)},(_,i)=>i)

  return <div className="td-theatre" aria-label="Seat map">
    <div className="td-stage" aria-hidden="true">STAGE</div>
    <ul className="td-legend" aria-label="Seat legend">
      <li><span className="td-swatch" aria-hidden="true"/>Available</li>
      <li><span className="td-swatch is-selected" aria-hidden="true">✓</span>Selected</li>
      <li><span className="td-swatch is-reserved" aria-hidden="true">×</span>Reserved</li>
    </ul>
    <div className="td-seat-scroll" tabIndex={0} role="region" aria-label="Seat rows">
      {rows.map(row=>{
        const first = row*SEATS_PER_ROW+1
        const count = Math.min(SEATS_PER_ROW,event.capacity-first+1)
        return <div className="td-seat-row" role="group" aria-label={'Row '+(row+1)} key={row}>
          <span aria-hidden="true" className="td-row-tag">{row+1}</span>
          {Array.from({length:count},(_,i)=>{
            const seat=first+i, reserved=taken.has(seat), active=selected.includes(seat)
            return <button type="button" key={seat} className={'td-seat'+(i===4?' td-aisle':'')+
              (reserved?' is-reserved':active?' is-selected':'')} disabled={reserved}
              aria-label={'Seat '+seat+(reserved?' reserved':'')} aria-pressed={active}
              onClick={()=>toggle(seat)}>{seat}</button>
          })}
        </div>
      })}
    </div>
  </div>
}
