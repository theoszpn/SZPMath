import { ChartColumn, Dices, FlaskConical, Grid3x3, Network, Spline, Target, type LucideIcon } from "lucide-react";
import type { ModuleEntry } from "../curriculum/registry";

export const MODULE_ICON: Record<ModuleEntry["icon"], LucideIcon> = {
  grid: Grid3x3,
  wave: Spline,
  bars: ChartColumn,
  dice: Dices,
  flask: FlaskConical,
  target: Target,
  network: Network,
};
