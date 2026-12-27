import type { Metadata } from "next";
import Navbar from "@/components/Navbar";
import PhilChat from "./phil-chat";
import "./phil.css";

export const metadata: Metadata = {
  title: "Phil — Aditya Giri",
  description:
    "A live conversation with Logos-52M, a philosopher language model trained from scratch on pre-1900 texts.",
};

export default function PhilPage() {
  return (
    <div className="site-frame">
      <Navbar />
      <main className="phil-page">
        <PhilChat />
      </main>
    </div>
  );
}
