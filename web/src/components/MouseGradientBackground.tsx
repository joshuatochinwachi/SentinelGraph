"use client";

import { useEffect, useRef } from "react";

export function MouseGradientBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const mouseRef = useRef({ x: 0.5, y: 0.35 });
  const targetRef = useRef({ x: 0.5, y: 0.35 });
  const timeRef = useRef(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener("resize", resize);

    const handleMouseMove = (e: MouseEvent) => {
      targetRef.current = {
        x: e.clientX / Math.max(1, window.innerWidth),
        y: e.clientY / Math.max(1, window.innerHeight),
      };
    };

    const handleTouchMove = (e: TouchEvent) => {
      if (e.touches.length > 0) {
        targetRef.current = {
          x: e.touches[0].clientX / Math.max(1, window.innerWidth),
          y: e.touches[0].clientY / Math.max(1, window.innerHeight),
        };
      }
    };

    window.addEventListener("mousemove", handleMouseMove, { passive: true });
    window.addEventListener("touchmove", handleTouchMove, { passive: true });

    let animationId = 0;

    const animate = () => {
      timeRef.current += 0.014;

      mouseRef.current.x += (targetRef.current.x - mouseRef.current.x) * 0.045;
      mouseRef.current.y += (targetRef.current.y - mouseRef.current.y) * 0.045;

      const { x, y } = mouseRef.current;
      const w = canvas.width;
      const h = canvas.height;
      const t = timeRef.current;

      ctx.fillStyle = "#050505";
      ctx.fillRect(0, 0, w, h);

      const pulse = 0.95 + Math.sin(t * 1.8) * 0.05;
      const pulse2 = 0.95 + Math.cos(t * 1.2) * 0.05;

      // Primary Radiant Green Glow tracking cursor
      const gradient = ctx.createRadialGradient(
        x * w,
        y * h,
        0,
        x * w,
        y * h,
        Math.max(w, h) * 0.62
      );
      gradient.addColorStop(0, `rgba(0, 255, 136, ${0.16 * pulse})`);
      gradient.addColorStop(0.22, `rgba(24, 168, 98, ${0.11 * pulse})`);
      gradient.addColorStop(0.5, `rgba(14, 92, 54, ${0.05 * pulse})`);
      gradient.addColorStop(0.85, `rgba(6, 36, 22, ${0.015 * pulse})`);
      gradient.addColorStop(1, "rgba(5, 5, 5, 0)");
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, w, h);

      // Counter-balance subtle amber/gold glow
      const cx2 = (1 - x) * w * 0.8 + Math.sin(t) * 35;
      const cy2 = (1 - y) * h * 0.8 + Math.cos(t) * 35;
      const gradient2 = ctx.createRadialGradient(
        cx2,
        cy2,
        0,
        (1 - x) * w * 0.8,
        (1 - y) * h * 0.8,
        Math.max(w, h) * 0.42
      );
      gradient2.addColorStop(0, `rgba(210, 160, 40, ${0.09 * pulse2})`);
      gradient2.addColorStop(0.35, `rgba(140, 100, 24, ${0.04 * pulse2})`);
      gradient2.addColorStop(1, "rgba(5, 5, 5, 0)");
      ctx.fillStyle = gradient2;
      ctx.fillRect(0, 0, w, h);

      // Soft ambient emerald drift
      const gradient3 = ctx.createRadialGradient(
        w * 0.5 + Math.sin(t * 0.6) * w * 0.2,
        h * 0.4 + Math.cos(t * 0.4) * h * 0.2,
        0,
        w * 0.5,
        h * 0.5,
        Math.max(w, h) * 0.5
      );
      gradient3.addColorStop(0, `rgba(0, 255, 136, ${0.04 * pulse})`);
      gradient3.addColorStop(1, "rgba(5, 5, 5, 0)");
      ctx.fillStyle = gradient3;
      ctx.fillRect(0, 0, w, h);

      animationId = requestAnimationFrame(animate);
    };

    animate();

    return () => {
      window.removeEventListener("resize", resize);
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("touchmove", handleTouchMove);
      cancelAnimationFrame(animationId);
    };
  }, []);

  return (
    <>
      <canvas
        ref={canvasRef}
        className="fixed inset-0 z-0 pointer-events-none"
        style={{ background: "#050505" }}
      />
      <div className="fixed inset-0 z-[1] pointer-events-none overflow-hidden opacity-[0.06]">
        <div
          className="absolute inset-0"
          style={{
            backgroundImage: `
              linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px),
              linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px)
            `,
            backgroundSize: "72px 72px",
          }}
        />
        <div className="hidden md:block absolute top-[10%] left-[5%] font-mono text-[10px] text-[#00ff88]/80 space-y-0.5">
          <div>CHAIN_ID: 1 [ETH_MAINNET]</div>
          <div>ENGINE: DETERMINISTIC [R-01..R-08]</div>
        </div>
        <div className="hidden md:block absolute top-[14%] right-[6%] font-mono text-[10px] text-amber-300/70 text-right space-y-0.5">
          <div>EVIDENCE: OBSERVED | INFERRED</div>
          <div>SANCTIONS: OFAC_SDN_XML</div>
        </div>
      </div>
      <div className="fixed inset-0 z-[2] vignette" />
    </>
  );
}
