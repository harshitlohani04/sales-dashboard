"use client"
import React, { useEffect, useState } from 'react'

function parseAmount(row: Record<string, any>){
  if(row.amount) return Number(String(row.amount).replace(/[^0-9.-]+/g,''))
  if(row.sale) return Number(String(row.sale).replace(/[^0-9.-]+/g,''))
  for(const k of Object.keys(row)){
    if(/amount|sale|total|value/i.test(k)){
      return Number(String(row[k]).replace(/[^0-9.-]+/g,''))
    }
  }
  return NaN
}

export default function DashboardPanel(){
  const [data, setData] = useState<Record<string, any>[]>([])

  useEffect(()=>{
    try{ const raw = localStorage.getItem('salesiqo:data'); if(raw) setData(JSON.parse(raw)) }catch(e){}
    function onData(){ try{ const raw=localStorage.getItem('salesiqo:data'); if(raw) setData(JSON.parse(raw)) }catch(e){} }
    window.addEventListener('salesiqo:data', onData)
    return ()=> window.removeEventListener('salesiqo:data', onData)
  },[])

  if(!data || data.length === 0){
    return <section className="mx-auto max-w-6xl px-6 py-8"><div className="rounded-lg bg-white p-6 shadow">No data loaded — upload a CSV to view metrics.</div></section>
  }

  const amounts = data.map(parseAmount).filter(a => !Number.isNaN(a))
  const total = amounts.reduce((s,a) => s + a, 0)
  const avg = amounts.length ? total / amounts.length : 0

  return (
    <section className="mx-auto max-w-6xl px-6 py-8">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="rounded-lg bg-white p-6 shadow">
          <div className="text-sm text-slate-500">Total sales</div>
          <div className="mt-2 text-xl font-bold">${total.toLocaleString(undefined,{maximumFractionDigits:2})}</div>
        </div>
        <div className="rounded-lg bg-white p-6 shadow">
          <div className="text-sm text-slate-500">Average sale</div>
          <div className="mt-2 text-xl font-bold">${avg.toLocaleString(undefined,{maximumFractionDigits:2})}</div>
        </div>
        <div className="rounded-lg bg-white p-6 shadow">
          <div className="text-sm text-slate-500">Rows</div>
          <div className="mt-2 text-xl font-bold">{data.length}</div>
        </div>
      </div>
    </section>
  )
}
