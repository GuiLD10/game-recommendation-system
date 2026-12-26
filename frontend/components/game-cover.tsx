"use client";

import { Gamepad2 } from "lucide-react";
import Image from "next/image";
import { useState } from "react";

type Props = { src: string; eager?: boolean; className?: string };

/** Capa da Steam (460x215). Algumas já saíram do ar: nesse caso mostra um ícone. */
export function GameCover({ src, eager = false, className = "" }: Props) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);

  return (
    <div className={`grid aspect-[460/215] place-items-center overflow-hidden rounded-xl bg-raised ${className}`}>
      {src && failedSrc !== src ? (
        <Image
          // A imagem pode falhar antes de o React assumir a página, sem disparar onError.
          ref={(img) => {
            if (img?.complete && img.naturalWidth === 0) setFailedSrc(src);
          }}
          src={src}
          alt=""
          width={460}
          height={215}
          unoptimized
          loading={eager ? "eager" : "lazy"}
          onError={() => setFailedSrc(src)}
          className="size-full object-cover"
        />
      ) : (
        <Gamepad2 aria-hidden className="size-10 text-muted" />
      )}
    </div>
  );
}
