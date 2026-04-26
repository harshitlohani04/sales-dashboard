"use client"
import React from 'react'
import { Chart as ChartJS, ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement, PointElement, LineElement } from 'chart.js'
import { Pie, Bar, Line } from 'react-chartjs-2'

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement, PointElement, LineElement)

type SalesRecord = { [k:string]: any }

export default function DashboardCharts({ payload }: { payload: Record<string, SalesRecord[]> }){
  const sales_storewise = payload.sales_storewise || []
  const gender_season_sales = payload.gender_season_sales || []
  const overall_sales = payload.overall_sales || []

  // Pie: sales_storewise (expect records with Store, Net_Amt)
  const pieLabels = sales_storewise.map((r:any)=> r.Store ?? r.store ?? r.label ?? 'Unknown')
  const pieDataVals = sales_storewise.map((r:any)=> Number(r.Net_Amt ?? r.net_amt ?? Object.values(r).slice(-1)[0] ?? 0))

  const pieData = { labels: pieLabels, datasets: [{ data: pieDataVals, backgroundColor: ['#06b6d4','#6366f1','#f59e0b','#ef4444','#10b981'], hoverOffset:6 }] }

  // Bar: gender_season_sales (records with Gender, Season_Period, Net_Amt). We'll group by Gender or Season_Period.
  const barLabels = Array.from(new Set(gender_season_sales.map((r:any)=> r.Season_Period ?? r.season_period ?? r.Season ?? 'Unknown')))
  const genders = Array.from(new Set(gender_season_sales.map((r:any)=> r.Gender ?? r.gender ?? 'Unknown')))
  const barDatasets = genders.map((g, idx)=>{
    const data = barLabels.map((lbl:any)=>{
      const match = gender_season_sales.find((r:any)=> (r.Gender==g || r.gender==g) && (r.Season_Period==lbl || r.season_period==lbl || r.Season==lbl))
      return Number(match?.Net_Amt ?? match?.net_amt ?? 0)
    })
    const colors = ['#06b6d4','#6366f1','#f59e0b']
    return { label: g, data, backgroundColor: colors[idx % colors.length] }
  })

  // Line: overall_sales (Month, Net_Amt)
  const lineLabels = overall_sales.map((r:any)=> r.Month ?? r.month ?? r.label ?? '')
  const lineDataVals = overall_sales.map((r:any)=> Number(r.Net_Amt ?? r.net_amt ?? 0))
  const lineData = { labels: lineLabels, datasets: [{ label: 'Sales', data: lineDataVals, borderColor: '#06b6d4', backgroundColor: '#06b6d4', tension: 0.3 }] }

  return (
    <section className="mx-auto max-w-6xl px-6 py-8 space-y-8">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="rounded-lg bg-white p-4 shadow">
          <h4 className="text-sm font-medium">Store sales (top)</h4>
          <Pie data={pieData} />
        </div>
        <div className="md:col-span-2 rounded-lg bg-white p-4 shadow">
          <h4 className="text-sm font-medium">Gender / Season sales</h4>
          <Bar data={{ labels: barLabels, datasets: barDatasets }} />
        </div>
      </div>

      <div className="rounded-lg bg-white p-4 shadow">
        <h4 className="text-sm font-medium">Overall sales by month</h4>
        <Line data={lineData} />
      </div>
    </section>
  )
}
