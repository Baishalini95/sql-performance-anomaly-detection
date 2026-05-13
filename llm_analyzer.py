import os
from groq import Groq

_client = None

def _get_client() -> Groq:
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable not set")
        _client = Groq(api_key=api_key)
    return _client


def analyze(anomalies: list[dict], recommendations: list[dict], metrics_summary: dict, server: str, database: str) -> str:
    if not anomalies:
        return "✅ No anomalies detected. SQL Server is performing within normal thresholds."

    # Build compact context for the prompt
    anomaly_text = "\n".join([
        f"- [{a['severity']}] {a['metric']}: {a['detail']}"
        + (f" | Query: {a.get('query_text','')[:120]}" if a.get('query_text') else "")
        for a in anomalies
    ])

    rec_text = "\n".join([
        f"- [{r['area']}] {r['action']}"
        for r in recommendations if r.get('area') != 'Missing Index'
    ])

    index_text = "\n".join([
        f"- {r['action']}"
        for r in recommendations if r.get('area') == 'Missing Index'
    ])

    prompt = f"""You are a senior SQL Server DBA and performance tuning expert.

Analyze the following performance anomalies detected on SQL Server instance '{server}', database '{database}':

ANOMALIES DETECTED:
{anomaly_text}

RULE-BASED RECOMMENDATIONS:
{rec_text or 'None'}

MISSING INDEX SUGGESTIONS:
{index_text or 'None'}

METRICS SUMMARY (record counts collected):
{metrics_summary}

Provide a concise diagnostic report with:
1. **Root Cause Analysis** - What is likely causing each anomaly
2. **Business Impact** - What could happen if not addressed
3. **Immediate Actions** - What to do right now (top 3)
4. **Long-term Fixes** - Structural improvements
5. **Risk Level** - Overall health score (Critical / Warning / Healthy)

Be specific, technical, and actionable. Keep it under 400 words."""

    client = _get_client()
    response = client.chat.completions.create(
        model="llama3-70b-8192",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=600,
    )
    return response.choices[0].message.content
