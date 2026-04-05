"use client"
import Link from "next/link";

export default function NavBar(){
  return (
    <header className="w-full border-b border-gray-200 bg-white/60 backdrop-blur-sm">
      <div className="mx-auto max-w-6xl px-6 py-4 flex items-center justify-between">
        <Link href="/" className="text-2xl font-semibold text-(--theme-1) font-mono">Salesiqo</Link>
        <nav className="flex items-center gap-6">
          <a className="text-sm text-(--theme-1) hover:text-(--theme-2) font-mono transition duration-300" href="#features">Features</a>
          <a className="text-sm text-(--theme-1) hover:text-(--theme-2) font-mono transition duration-300" href="#pricing">Pricing</a>
          <a className="text-sm text-(--theme-1) hover:text-(--theme-2) font-mono transition duration-300" href="#contact">Contact</a>
          <a className="inline-block rounded-full bg-(--theme-1) hover:bg-(--theme-2) transition duration-500 px-4 py-2 text-sm font-medium text-white font-mono" href="#">Get started</a>
        </nav>
      </div>
    </header>
  )
}
