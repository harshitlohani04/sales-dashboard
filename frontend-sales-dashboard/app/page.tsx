import NavBar from "./components/NavBar";
import Hero from "./components/Hero";
import Features from "./components/Features";
import UploadPanel from "./components/UploadPanel";
import DashboardPanel from "./components/DashboardPanel";
import Footer from "./components/Footer";

export default function Home(){
  return (
    <div className="min-h-screen bg-slate-50">
      <NavBar />
      <Hero />
      <UploadPanel />
      <DashboardPanel />
      <Features />
      <Footer />
    </div>
  )
}
