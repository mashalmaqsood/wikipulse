import type { ReactNode } from "react";

interface StatTileProps {
  label: string;
  value: string;
  sublabel?: string;
  trailing?: ReactNode;
  wide?: boolean;
  stale?: boolean;
  testId?: string;
}

export function StatTile({ label, value, sublabel, trailing, wide, stale, testId }: StatTileProps) {
  return (
    <div className={`stat-tile${wide ? " stat-tile--wide" : ""}`} data-testid={testId}>
      <div className="stat-tile__main">
        <span className="stat-tile__label">{label}</span>
        <span className={`stat-tile__value${stale ? " stat-tile__value--stale" : ""}`} data-testid={testId ? `${testId}-value` : undefined}>
          {value}
        </span>
        {sublabel && <span className="stat-tile__sublabel">{sublabel}</span>}
      </div>
      {trailing && <div className="stat-tile__trailing">{trailing}</div>}
    </div>
  );
}
