import ArchitectureSection from "@/components/ArchitectureSection";
import ContactSection from "@/components/ContactSection";
import GridOverlay from "@/components/GridOverlay";
import HeroSection from "@/components/HeroSection";
import Navbar from "@/components/Navbar";
import TechnicalLedger from "@/components/TechnicalLedger";
import WorksShowcase from "@/components/WorksShowcase";

export default function Home() {
  return (
    <>
      <GridOverlay />
      <div className="site-frame">
        <Navbar />
        <main>
          <HeroSection />
          <ArchitectureSection />
          <WorksShowcase />
          <TechnicalLedger />
        </main>
        <ContactSection />
      </div>
    </>
  );
}
