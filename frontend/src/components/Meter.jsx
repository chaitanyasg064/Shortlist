/**
 * Ten-segment score meter. Each segment fills in proportion to the score,
 * so 6.5 shows six full segments and one half-filled.
 */
export default function Meter({ value = 0, size = "", animate = false, label = "Score" }) {
  const v = Math.max(0, Math.min(10, Number(value) || 0));
  return (
    <div
      className={`meter ${size} ${animate ? "animate" : ""}`}
      role="img"
      aria-label={`${label}: ${v} out of 10`}
    >
      {Array.from({ length: 10 }, (_, i) => (
        <i key={i} style={{ "--i": i }}>
          <b style={{ width: `${Math.max(0, Math.min(1, v - i)) * 100}%` }} />
        </i>
      ))}
    </div>
  );
}
