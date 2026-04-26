"use client"
import React, { useRef, useState, useCallback } from 'react'
import Papa from 'papaparse'
import { useRouter } from "next/navigation";

export default function UploadPanel(){
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [status, setStatus] = useState('No file selected')
  const [fileName, setFileName] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  const parseFile = useCallback((file: File) => {
    setFileName(file.name)
    setStatus(`Parsing ${file.name}...`)

    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results: any) => {
        const raw = results.data || []
        try{ localStorage.setItem('salesiqo:data', JSON.stringify(raw)) }catch(e){}
        window.dispatchEvent(new CustomEvent('salesiqo:data'))
        setStatus(`Parsed ${raw.length} rows`)
      },
      error: (err: Error) => setStatus('Error: ' + err.message)
    })
  }, [])

  const uploadFileToBackend = async (file: File) => {
    const formData = new FormData()
    const router = useRouter();
    formData.append("file", file)
    let res=null
    let data=""
    try {
      res = await fetch("http://127.0.0.1:8000/upload", {
      method: "POST",
      body: formData,
      })
      try{
        if(res.ok) data = await res.json()
        else setStatus(`Upload successful: ${res.status} ${res.statusText}`)
      }
      catch(e){
        setStatus('Upload failed at data level: ' + (e instanceof Error ? e.message : String(e)))
        return
      }
      setStatus('Upload successful')
    }
    catch(e){
      setStatus('Upload failed at response level: ' + (e instanceof Error ? e.message : String(e)))
      return
    }
    if (status.startsWith('Upload successful')) {
      router.push("/charts")
    }
  };


  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>){
    const file = e.target.files?.[0]
    if(!file) return

    setSelectedFile(file)
    parseFile(file)
  }

  function handleChooseClick(){
    inputRef.current?.click()
  }

  function handleDrop(e: React.DragEvent<HTMLDivElement>){
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    if(file) parseFile(file)
  }

  function handleDragOver(e: React.DragEvent<HTMLDivElement>){ e.preventDefault(); }

  return (
    <section id="upload" className="mx-auto max-w-6xl px-6 py-8 font-mono">
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {/* LEFT: Upload card */}
        <div className="rounded-lg bg-white p-6 shadow-lg">
          <h3 className="text-xl font-semibold">Upload your sales CSV</h3>
          <p className="mt-2 text-sm text-slate-600">Drop a CSV here or click <strong>Choose file</strong>. The parser looks for numeric columns like <code>amount</code> / <code>sale</code>. Optional <code>product</code> / <code>region</code> columns will be aggregated.</p>

          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            className="mt-6 flex flex-col items-center justify-center rounded-md border-2 border-dashed hover:border-(--theme-2) transition duration-500 border-slate-200 p-6 text-center"
            role="region"
            aria-label="CSV upload dropzone"
          >
            <input id="sales-file" aria-label="Upload CSV file" ref={inputRef} className="sr-only" type="file" accept=".csv,text/csv" onChange={handleFileChange} />
            <p className="text-sm text-slate-500">Drag & drop your CSV here</p>
            <div className="mt-4 flex items-center gap-3">
              <button onClick={handleChooseClick} className="rounded-full bg-(--theme-1) hover:bg-(--theme-2) transition duration-500 px-4 py-2 text-sm font-medium text-white cursor-pointer">Choose file</button>
              <a href="/sample-sales.csv" download className="text-sm text-(--theme-2) hover:font-bold transition-all duration-500 underline">Download sample CSV</a>
            </div>
            <div className="mt-3 text-sm text-slate-500">{fileName ? `Selected: ${fileName}` : status}</div>
          </div>

          <div className="mt-4 flex items-center justify-center  text-sm text-slate-500">
            {/* <div>File parsed client-side. Data stored locally for demo purposes.</div> */}
            <button className="text-md px-4 py-2 border border-transparent hover:border-(--theme-2) hover:text-(--theme-2) transition duration-500 rounded-2xl"
            onClick={ async () => {
                if(!selectedFile) {
                  setStatus('No file selected for upload')
                  return
                }
                await uploadFileToBackend(selectedFile)
            } }>
                Upload
            </button>
          </div>
          <div className={selectedFile ? "mt-3 text-sm text-slate-500 w-full justify-center flex" : "hidden"}>
            {status}
          </div>
        </div>

        {/* RIGHT: Placeholder panel */}
        <aside className="rounded-lg bg-white p-6 shadow-lg">
          <h4 className="text-lg font-semibold">Quick preview</h4>
          <p className="mt-2 text-sm text-slate-600">This panel can show a preview, quick insights, or instructions. For now it&apos;s placeholder content.</p>
          <div className="mt-4 space-y-3">
            <div className="rounded-md bg-slate-50 p-3">
              <strong>Tip:</strong> Use the sample CSV to try the uploader quickly.
            </div>
            <div className="rounded-md bg-slate-50 p-3">
              <strong>Note:</strong> Columns are detected heuristically.
            </div>
            <div className="rounded-md bg-slate-50 p-3">
              <em>Random text:</em> Salesiqo helps you find your top products fast.
            </div>
          </div>
        </aside>
      </div>
    </section>
  )
}
