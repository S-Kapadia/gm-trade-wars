export default function AssetChip({ selected, disabled, onClick, variant = "player", children }) {
  return (
    <button
      type="button"
      className={`asset-chip asset-chip-${variant} ${selected ? "asset-chip-selected" : ""}`}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
