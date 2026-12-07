export default function CounterCard({ give, receive, loading, onAccept, onDecline }) {
  return (
    <div className="counter-card">
      <h3>Counter Offer</h3>
      <div className="counter-columns">
        <div>
          <h4>You Give</h4>
          <ul>
            {give.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4>You Receive</h4>
          <ul>
            {receive.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
      </div>
      <div className="counter-actions">
        <button className="btn-accept" disabled={loading} onClick={onAccept}>
          Accept
        </button>
        <button className="btn-decline" disabled={loading} onClick={onDecline}>
          Decline
        </button>
      </div>
    </div>
  );
}
