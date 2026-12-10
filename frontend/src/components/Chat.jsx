export default function Chat({ messages, loading }) {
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
    </div>
  );
}
