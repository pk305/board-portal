import type { SVGProps } from "react";

import { cn } from "@/lib/utils";

import { SYMBOLS, type IconName } from "./symbols.generated";

export type { IconName };

type IconProps = Omit<SVGProps<SVGSVGElement>, "children"> & {
  /** Material Symbols name (Outlined), e.g. "calendar_month"; "-fill" names are the filled variant. */
  name: IconName;
  /** Accessible label. Without one the icon is decorative and hidden from screen readers. */
  label?: string;
};

/**
 * A Google Material Symbol (Outlined, weight 400) as inline SVG.
 *
 * Defaults to 24px like the previous icon set, so the shadcn/ui rules that size
 * icons inside buttons and menus (`[&_svg]:size-4`) keep working. Size it with
 * Tailwind (`className="size-5"`); colour follows `currentColor`.
 *
 * New icons: add the name to scripts/gen-icons.mjs and run `pnpm icons`.
 * shadcn/ui has no Material Symbols option, so components added with
 * `shadcn add` arrive importing lucide-react: replace those with <Icon>.
 */
export function Icon({ name, label, className, ...props }: IconProps) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 -960 960 960"
      width={24}
      height={24}
      fill="currentColor"
      data-slot="icon"
      data-icon={name}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
      className={cn("shrink-0", className)}
      {...props}
    >
      <path d={SYMBOLS[name]} />
    </svg>
  );
}
