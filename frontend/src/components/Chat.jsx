import { useState } from "react";

export default function Chat({ messages, loading, disabled, onSendOffer }) {
  const [text, setText] = useState("");

  function handleSubmit(e) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSendOffer(trimmed);
    setText("");
  }

  return (
    <div className="chat">
      <div className="chat-log">
        {messages.map((m) => (
          <div key={m.id} className={`message message-${m.role}`}>
            {m.text}
          </div>
        ))}
        {loading && <div className="message message-system gm-thinking">GM is thinking...</div>}
      </div>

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
    </div>
  );
}
