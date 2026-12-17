"use client";

import { useRef, type ReactNode, type WheelEvent } from "react";
import { motion, useInView } from "framer-motion";

export function handleSmartScrollWheel(e: WheelEvent<HTMLDivElement>) {
  const el = e.currentTarget;
  const hasOverflow = el.scrollHeight > el.clientHeight + 2;
  if (!hasOverflow) {
    el.removeAttribute("data-lenis-prevent");
    return;
  }
  const atTop = el.scrollTop <= 1;
  const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 2;
  const goingUp = e.deltaY < 0;
  const goingDown = e.deltaY > 0;

  if ((goingUp && !atTop) || (goingDown && !atBottom)) {
    el.setAttribute("data-lenis-prevent", "true");
  } else {
    el.removeAttribute("data-lenis-prevent");
  }
}

export function Reveal({
  children,
  delay = 0,
  className = "",
}: {
  children: ReactNode;
  delay?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-40px" });

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 20 }}
      animate={inView ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
      transition={{ duration: 0.55, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}
