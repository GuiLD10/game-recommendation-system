"use client";

import { Star } from "lucide-react";
import { useId, useState } from "react";

const LABELS = ["", "Não gostei", "Fraco", "Mediano", "Gostei", "Adorei"];

type Props = { value: number; onChange: (rating: number) => void };

/** Botões de rádio nativos: setas do teclado e leitores de tela funcionam sem código extra. */
export function StarInput({ value, onChange }: Props) {
  const name = useId();
  const [hovered, setHovered] = useState(0);
  const shown = hovered || value;

  return (
    <fieldset>
      <legend className="font-medium">Sua nota</legend>
      <div className="mt-1 flex flex-wrap items-center gap-x-3">
        <div className="-ml-1.5 flex" onPointerLeave={() => setHovered(0)}>
          {[1, 2, 3, 4, 5].map((n) => (
            <label
              key={n}
              onPointerEnter={(e) => e.pointerType === "mouse" && setHovered(n)}
              className="cursor-pointer rounded-lg p-1.5 has-focus-visible:outline-2 has-focus-visible:outline-star"
            >
              <input
                type="radio"
                name={name}
                value={n}
                checked={value === n}
                onChange={() => onChange(n)}
                className="sr-only"
              />
              <span className="sr-only">{`${n} de 5: ${LABELS[n]}`}</span>
              <Star
                aria-hidden
                className={`size-8 transition-colors ${n <= shown ? "fill-star text-star" : "text-control"}`}
              />
            </label>
          ))}
        </div>
        <span aria-hidden className="text-muted">{LABELS[shown]}</span>
      </div>
    </fieldset>
  );
}
