"use client";
import React from "react";
import { Vortex } from "../../components/ui/vortex";
import { useRouter } from "next/navigation";

export default function Hero() {
  const router = useRouter();
  return (
    <div className="w-full mx-auto rounded-md  h-120 overflow-hidden">
      <Vortex
        backgroundColor="#f8fafc"
        className="flex items-center flex-col justify-center px-2 md:px-10 py-4 w-full h-full"
      >
        <h2 className="text-(--theme-2) text-2xl md:text-6xl font-bold text-center font-mono flex">
          Salesiqo
        </h2>
        <p className="text-black text-sm md:text-2xl max-w-xl mt-6 text-center font-mono">
          Your Sales Analytics Platform
        </p>
        <div className="flex flex-col sm:flex-row items-center gap-4 mt-6">
          <button className="px-4 py-2 bg-(--theme-1) hover:bg-(--theme-2) font-mono transition duration-500 rounded-2xl text-white cursor-pointer ease-in-out"
          onClick={() => router.push("/dashboard")}>
            Try now
          </button>
          <button className="px-4 py-2 border border-transparent text-(--theme-1) font-mono hover:text-(--theme-2) hover:border-(--theme-2) rounded-2xl transition duration-500">
            Watch trailer
          </button>
        </div>
      </Vortex>
    </div>
  );
}
