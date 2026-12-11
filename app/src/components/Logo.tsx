// The SZPMath mark (option C2): a white sigma with a typing cursor on a sky-to-blue square.
export function Logo(props: { size?: number; title?: string }) {
  const size = props.size ?? 28;
  return (
    <svg width={size} height={size} viewBox="0 0 120 120" role="img" aria-label={props.title ?? "SZPMath"}>
      <defs>
        <linearGradient id="szp-logo-bg" x1="0" y1="0" x2="0.6" y2="1">
          <stop offset="0" stopColor="var(--logo-from)" />
          <stop offset="1" stopColor="var(--logo-to)" />
        </linearGradient>
      </defs>
      <rect width="120" height="120" rx="27" fill="url(#szp-logo-bg)" />
      <polygon points="30,27 76,27 76,40 48,40 66,60 48,80 76,80 76,93 30,93 30,86 52,60 30,34" fill="var(--color-on-logo, white)" />
      <rect x="86" y="27" width="6" height="66" rx="3" fill="var(--logo-cursor)" />
    </svg>
  );
}
