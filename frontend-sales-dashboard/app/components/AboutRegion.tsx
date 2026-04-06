"use client";
import { cn } from "@/lib/utils";
import { CanvasText } from "@/components/ui/canvas-text";
import { TextGenerateEffect } from "@/components/ui/text-generate-effect";

export default function AboutRegion() {
  return (
    <>
    <div className="flex min-h-40 items-center justify-center p-4 space-y-1">
      <h4
        className={cn(
          "group relative mx-auto mt-4 max-w-2xl text-center text-2xl leading-20 font-bold font-mono tracking-tighter text-wrap text-neutral-600 sm:text-3xl md:text-4xl xl:text-4xl dark:text-neutral-700",
        )}
      >
        Turn your excel Chaos into{" "}
        <CanvasText
          text="Business Insights"
          backgroundClassName="bg-(--theme-1) dark:bg-blue-700"
          colors={[
            "rgba(255, 255, 200, 1)", 
            "rgba(255, 255, 200, 0.9)", 
            "rgba(255, 255, 200, 0.8)", 
            "rgba(255, 255, 200, 0.7)", 
            "rgba(255, 255, 200, 0.6)", 
            "rgba(255, 255, 200, 0.5)", 
            "rgba(255, 255, 200, 0.4)", 
            "rgba(255, 255, 200, 0.3)", 
            "rgba(255, 255, 200, 0.2)", 
            "rgba(255, 255, 200, 0.1)", 
          ]}
          lineGap={4}
          animationDuration={20}
        />
      </h4> 
    </div>
    <div className="mb-30 space-y-0">
      <TextGenerateEffect words="Stop struggling with messy sheets and manual calculations." className="text-center text-lg text-muted-foreground font-mono" />
      <TextGenerateEffect words="Upload your Excel files and instantly get dashboards, trends, and answers — powered by AI." className="text-center text-lg text-muted-foreground font-mono" />
    </div>
    </>
  );
}
