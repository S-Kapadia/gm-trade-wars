import { useState } from "react";

export default function TextFallback({ disabled, onSendOffer }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSendOffer(trimmed);
    setText("");
  }

  return (
    <div className="text-fallback">
      <button type="button" className="text-fallback-toggle" onClick={() => setOpen((v) => !v)}>
        {open ? "Hide typed offer" : "Or type an offer"}
      </button>

      {open && (
        <form className="chat-input-row" onSubmit={handleSubmit}>
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Propose a trade..."
            disabled={disabled}
          />
          <button type="submit" disabled={disabled || !text.trim()}>
            Offer
          </button>
        </form>
      )}
    </div>
  );
}
