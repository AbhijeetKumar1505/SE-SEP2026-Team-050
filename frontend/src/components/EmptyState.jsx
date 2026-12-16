// An empty list says what is missing and what to do next, with a small drawing in the brand's colours.
// art: "conversation", "checklist", "calendar" or "inbox".

const ART = {
  conversation: (
    <>
      <rect x="22" y="6" width="50" height="30" rx="13" fill="#8db9f0" />
      <rect x="4" y="26" width="46" height="28" rx="12" fill="#f5b69e" stroke="#fff" strokeWidth="3" />
      <rect x="13" y="36" width="24" height="3.5" rx="1.75" fill="#fff" />
      <rect x="13" y="43" width="16" height="3.5" rx="1.75" fill="#fff" opacity=".8" />
    </>
  ),
  checklist: (
    <>
      <rect x="10" y="4" width="56" height="54" rx="12" fill="#fff" stroke="#cbc8e8" strokeWidth="2" />
      <rect x="18" y="15" width="10" height="10" rx="3" fill="#8db9f0" />
      <path d="m20.5 20 2 2 3.5-4" fill="none" stroke="#18233a" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="33" y="18" width="24" height="4" rx="2" fill="#dcdaf2" />
      <rect x="18" y="31" width="10" height="10" rx="3" fill="none" stroke="#cbc8e8" strokeWidth="2" />
      <rect x="33" y="34" width="18" height="4" rx="2" fill="#dcdaf2" />
      <circle cx="58" cy="50" r="8" fill="#f5b69e" />
      <path d="M58 46.5v7M54.5 50h7" stroke="#18233a" strokeWidth="1.8" strokeLinecap="round" />
    </>
  ),
  calendar: (
    <>
      <rect x="8" y="8" width="60" height="50" rx="12" fill="#fff" stroke="#cbc8e8" strokeWidth="2" />
      <path d="M8 22h60" stroke="#cbc8e8" strokeWidth="2" />
      <rect x="20" y="3" width="4" height="10" rx="2" fill="#59627c" />
      <rect x="52" y="3" width="4" height="10" rx="2" fill="#59627c" />
      {[0, 1, 2, 3].map((c) => (
        <rect key={`a${c}`} x={16 + c * 12} y="29" width="8" height="8" rx="2.5" fill="#e9e8f8" />
      ))}
      {[0, 1, 2, 3].map((c) => (
        <rect key={`b${c}`} x={16 + c * 12} y="42" width="8" height="8" rx="2.5" fill={c === 2 ? '#f5b69e' : '#e9e8f8'} />
      ))}
    </>
  ),
  inbox: (
    <>
      <path d="M8 34 16 12h44l8 22v14a8 8 0 0 1-8 8H16a8 8 0 0 1-8-8Z" fill="#fff" stroke="#cbc8e8" strokeWidth="2" />
      <path d="M8 34h16l4 7h20l4-7h16" fill="none" stroke="#cbc8e8" strokeWidth="2" strokeLinejoin="round" />
      <rect x="27" y="17" width="22" height="13" rx="6" fill="#8db9f0" />
    </>
  ),
}

export default function EmptyState({ title, children, action, art = 'conversation' }) {
  return (
    <div className="empty-state">
      <svg viewBox="0 0 76 62" aria-hidden="true" focusable="false">
        {ART[art] ?? ART.conversation}
      </svg>
      <div className="flex-grow-1">
        {title && <p className="empty-state-title">{title}</p>}
        {children && <p>{children}</p>}
        {action && <div className="mt-2">{action}</div>}
      </div>
    </div>
  )
}
