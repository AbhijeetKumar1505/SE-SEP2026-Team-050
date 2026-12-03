"""AI features: the problem coach, mentor fit notes and feedback summaries (US-22, US-23, US-24).

provider.py calls the model (OpenRouter, with a free model). services.py asks it and falls back to
rules when it cannot answer. Each feature has its own module, and routes.py holds the endpoints. AI
output only advises: people decide what to do with it, and no personal data is sent to the model.
"""
