"use client";

import { useEffect, useState } from "react";

function getIndiaTime(): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  }).format(new Date());
}

export default function LiveClock() {
  const [time, setTime] = useState("--:--:--");

  useEffect(() => {
    const interval = window.setInterval(() => setTime(getIndiaTime()), 1000);
    return () => window.clearInterval(interval);
  }, []);

  return <time className="live-clock">{time} IST</time>;
}
