// Rule-based problem coach: the fallback for checkProblem() in ai.js when the AI call fails.
// It runs in the browser, sends nothing anywhere, and replaces the old mock/ version.
// Returns { tags, hints }: tags are names from the active list (1-5 when anything matches).

const STOP_WORDS = new Set(['and', 'the', 'for', 'with', 'of', 'to', 'in', 'a', 'an', 'on', 'or'])

const words = (s) =>
  String(s)
    .toLowerCase()
    .split(/[^a-z0-9+#]+/)
    .filter((w) => w.length > 1 && !STOP_WORDS.has(w))

const HINTS = [
  {
    test: /\b(role|engineer|developer|analyst|scientist|designer|manager|intern|internship|job|career|placement|position)\b/i,
    hint: 'Name the role or career you are aiming for.',
  },
  {
    test: /\b(\d+\s*(day|week|month|year)s?|weeks?|months?|year|semester|term|deadline|before|by\s+(january|february|march|april|may|june|july|august|september|october|november|december))\b/i,
    hint: 'Add a timeframe: when do you need this sorted by?',
  },
  {
    test: /\b(tried|attempted|already|so far|read|watched|followed|took|completed|practised|practiced|built)\b/i,
    hint: 'Say what you have already tried.',
  },
]

export function ruleBasedCoach(text, activeTags = []) {
  const description = String(text ?? '')
  const textWords = new Set(words(description))

  const scored = activeTags
    .map((name) => {
      const parts = words(name)
      const phrase = description.toLowerCase().includes(String(name).toLowerCase())
      const hits = parts.filter((p) => textWords.has(p)).length
      return { name, score: (phrase ? 2 : 0) + hits }
    })
    .filter((t) => t.score > 0)
    .sort((a, b) => b.score - a.score)

  return {
    tags: scored.slice(0, 5).map((t) => t.name),
    hints: HINTS.filter((h) => !h.test.test(description)).map((h) => h.hint),
  }
}
