import streamlit as st
import csv
import re
import smtplib
import html as htmllib

from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# ==========================================
# PAGE CONFIGURATION
# =========================================p

st.set_page_config(
    page_title="IntervueAI | AI Interview Coach",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ==========================================
# HELPERS
# ==========================================

def html(markup: str):
    """Render raw HTML safely through st.markdown (strips indentation so
    Markdown never mistakes it for a code block)."""
    cleaned = "\n".join(
        line.strip() for line in markup.splitlines() if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


def esc(value) -> str:
    return htmllib.escape(str(value))


# ==========================================
# FILE STORAGE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "candidates.csv"

FIELDNAMES = [
    "name", "email", "phone", "role", "experience",
    "interview_type", "difficulty", "duration", "registration_date",
]


def save_candidate(candidate):
    file_exists = CSV_FILE.exists()

    data = candidate.copy()
    data["registration_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        if not file_exists or CSV_FILE.stat().st_size == 0:
            writer.writeheader()
        writer.writerow(data)

    return CSV_FILE


# ==========================================
# GMAIL EMAIL FUNCTION
# ==========================================

def build_email_html(candidate) -> str:
    rows = [
        ("Name", candidate["name"]),
        ("Email", candidate["email"]),
        ("Phone", candidate["phone"]),
        ("Target Role", candidate["role"]),
        ("Experience", candidate["experience"]),
        ("Interview Type", candidate["interview_type"]),
        ("Difficulty", candidate["difficulty"]),
        ("Duration", candidate["duration"]),
    ]
    table_rows = "".join(
        f"<tr><td style='padding:8px 12px;color:#64748b;'>{esc(k)}</td>"
        f"<td style='padding:8px 12px;font-weight:600;color:#0f172a;'>{esc(v)}</td></tr>"
        for k, v in rows
    )
    return f"""
    <div style="font-family:Segoe UI,Arial,sans-serif;background:#f1f5f9;padding:30px;">
      <div style="max-width:560px;margin:auto;background:#ffffff;border-radius:16px;overflow:hidden;">
        <div style="background:linear-gradient(135deg,#7c3aed,#0ea5e9);padding:32px;text-align:center;">
          <h1 style="color:#fff;margin:0;font-size:26px;">🎯 IntervueAI</h1>
          <p style="color:#e0f2fe;margin:8px 0 0;">Registration confirmed</p>
        </div>
        <div style="padding:28px;">
          <h2 style="color:#0f172a;margin-top:0;">Hello {esc(candidate['name'])},</h2>
          <p style="color:#475569;line-height:1.6;">
            Welcome aboard! Your profile is ready and your interview
            preparation journey can begin.
          </p>
          <table style="width:100%;border-collapse:collapse;background:#f8fafc;border-radius:10px;">
            {table_rows}
          </table>
          <h3 style="color:#0f172a;margin-top:26px;">What's next?</h3>
          <ul style="color:#475569;line-height:1.8;">
            <li>Practice realistic interview questions</li>
            <li>Build communication and confidence</li>
            <li>Get personalized feedback on your answers</li>
          </ul>
          <p style="color:#475569;">Best regards,<br><b>The IntervueAI Team</b></p>
        </div>
        <div style="background:#f8fafc;padding:16px;text-align:center;color:#94a3b8;font-size:12px;">
          Practice Smarter. Interview Better.<br>
          This is an automated message. Please do not reply.
        </div>
      </div>
    </div>
    """


def send_registration_email(candidate):
    try:
        # Read Gmail credentials from Streamlit secrets
        sender_email = st.secrets["email"]["sender"].strip()
        app_password = st.secrets["email"]["password"].replace(" ", "")

        if not sender_email or not app_password:
            raise ValueError("Gmail sender email or App Password is empty.")

        # Create email message
        message = MIMEMultipart("alternative")
        message["From"] = f"IntervueAI <{sender_email}>"
        message["To"] = candidate["email"]
        message["Subject"] = "Welcome to IntervueAI | Registration Confirmed"

        # Plain text email
        plain = f"""
Hello {candidate['name']},

Welcome to IntervueAI! Your registration has been completed.

YOUR REGISTRATION DETAILS

Name: {candidate['name']}
Email: {candidate['email']}
Phone: {candidate['phone']}
Target Role: {candidate['role']}
Experience: {candidate['experience']}
Interview Type: {candidate['interview_type']}
Difficulty: {candidate['difficulty']}
Duration: {candidate['duration']}

Best Regards,
IntervueAI Team

Practice Smarter. Interview Better.
"""

        message.attach(MIMEText(plain, "plain", "utf-8"))

        # HTML email
        message.attach(
            MIMEText(build_email_html(candidate), "html", "utf-8")
        )

        # Gmail SMTP using TLS
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=60
        ) as server:
            server.login(sender_email, app_password)
            server.send_message(message)

        return True

    except Exception as error:
        raise RuntimeError(
            f"Email sending failed: {error}"
        ) from error


# ==========================================
# QUESTION BANK + RULE-BASED ANALYSIS
# ==========================================

QUESTION_BANK = {
    "Technical Interview": [
        ("Walk me through a technical project you are most proud of. What was your role?",
         "Cover the problem, your design decisions, and the measurable outcome."),
        ("How do you approach debugging a problem you have never seen before?",
         "Describe a systematic process: reproduce, isolate, hypothesise, verify."),
        ("Explain a complex technical concept to a non-technical person.",
         "Use an analogy and keep it jargon-free."),
        ("How do you ensure the quality and maintainability of your code?",
         "Mention testing, reviews, readability, and documentation."),
        ("Describe a time you had to choose between two technical approaches.",
         "Explain the trade-offs and why you picked one."),
        ("How do you keep your technical skills up to date?",
         "Give concrete examples: courses, side projects, communities."),
        ("What would you do if a deployment you made broke production?",
         "Stay calm: mitigate first, communicate, then root-cause and prevent."),
        ("How would you improve the performance of a slow application?",
         "Measure first, find bottlenecks, then optimise the biggest one."),
        ("Tell me about a technical mistake you made and what you learned.",
         "Own it, explain the fix, and the lasting improvement."),
        ("How do you estimate the time a technical task will take?",
         "Break work down, add buffers, and revisit estimates as you learn."),
        ("How do you handle disagreements on technical decisions in a team?",
         "Use data, listen actively, and commit once a decision is made."),
        ("Where do you see the biggest risks in a typical software project?",
         "Think scope, dependencies, quality, and communication."),
    ],
    "HR Interview": [
        ("Tell me about yourself.",
         "Keep it to 60-90 seconds: present, past, future."),
        ("Why do you want to work for our company?",
         "Show research and link the company's mission to your goals."),
        ("What are your greatest strengths?",
         "Pick two relevant strengths and back each with an example."),
        ("What is your biggest weakness?",
         "Choose a real, non-critical weakness and show how you are improving."),
        ("Where do you see yourself in five years?",
         "Show ambition that is aligned with the role and company."),
        ("Why are you leaving your current role or looking for a new one?",
         "Stay positive; focus on growth, not complaints."),
        ("What are your salary expectations?",
         "Give a researched range and show flexibility."),
        ("What motivates you at work?",
         "Be genuine and connect it to the role."),
        ("How would your colleagues describe you?",
         "Use real feedback you have received."),
        ("Do you have any questions for us?",
         "Prepare thoughtful questions about team, growth, and success metrics."),
        ("What kind of work environment helps you do your best work?",
         "Be honest and show adaptability."),
        ("Why should we hire you over other candidates?",
         "Summarise your top value in 3 points with evidence."),
    ],
    "Behavioral Interview": [
        ("Tell me about a time you faced a significant challenge at work or in studies.",
         "Use STAR: Situation, Task, Action, Result."),
        ("Describe a time you worked in a team with a difficult teammate.",
         "Focus on empathy, communication, and the outcome."),
        ("Give an example of when you showed leadership.",
         "Leadership can be informal. Show initiative and impact."),
        ("Tell me about a time you failed. What did you learn?",
         "Be honest; the learning is the most important part."),
        ("Describe a situation where you had to meet a tight deadline.",
         "Show prioritisation and how you stayed organised."),
        ("Tell me about a time you had to learn something quickly.",
         "Describe your learning strategy and the result."),
        ("Give an example of how you handled constructive criticism.",
         "Show openness and what you changed afterwards."),
        ("Describe a time you went above and beyond.",
         "Quantify the extra impact if you can."),
        ("Tell me about a time you resolved a conflict.",
         "Highlight listening and finding common ground."),
        ("Describe a decision you made with incomplete information.",
         "Explain your reasoning and how you managed risk."),
        ("Tell me about a time you had to persuade someone.",
         "Use evidence, empathy, and show the result."),
        ("Describe a time you had to adapt to a big change.",
         "Show a positive, flexible mindset."),
    ],
}

QUESTION_COUNT = {
    "15 minutes": 5,
    "30 minutes": 8,
    "45 minutes": 10,
    "60 minutes": 12,
}


def build_questions(candidate):
    role = candidate["role"]
    itype = candidate["interview_type"]
    count = QUESTION_COUNT.get(candidate["duration"], 5)

    if itype == "Mixed Interview":
        pools = list(QUESTION_BANK.values())
        mixed = []
        for i in range(12):
            for pool in pools:
                mixed.append(pool[i])
        pool = mixed
    else:
        pool = QUESTION_BANK[itype]

    opener = (
        f"Tell me about yourself and why you are interested in the {role} role.",
        "Present, past, future: keep it relevant and under 90 seconds.",
    )
    return [opener] + pool[: count - 1]


FILLERS = ["um", "uh", "like", "basically", "actually", "you know", "kind of", "sort of"]
STAR_WORDS = {
    "Situation": ["situation", "when i", "at the time", "project", "context", "while working"],
    "Task": ["task", "goal", "responsible", "objective", "needed to", "had to"],
    "Action": ["i built", "i led", "i created", "i decided", "i implemented", "i developed",
               "i organised", "i organized", "i designed", "i worked", "i took", "i solved"],
    "Result": ["result", "outcome", "improved", "increased", "reduced", "achieved",
               "learned", "delivered", "saved"],
}


def analyse_answer(text: str) -> dict:
    text_clean = (text or "").strip()
    lower = text_clean.lower()
    words = re.findall(r"[A-Za-z0-9']+", text_clean)
    word_count = len(words)

    filler_count = sum(
        len(re.findall(rf"\b{re.escape(f)}\b", lower)) for f in FILLERS
    )
    star_hits = [
        label for label, keys in STAR_WORDS.items()
        if any(k in lower for k in keys)
    ]
    has_numbers = bool(re.search(r"\d", text_clean))

    length_score = min(40, word_count / 60 * 40)
    structure_score = len(star_hits) * 7.5
    evidence_score = 15 if has_numbers else 0
    clarity_score = 15 - min(15, filler_count * 5)
    total = round(length_score + structure_score + evidence_score + clarity_score)
    if word_count == 0:
        total = 0

    tips = []
    if word_count < 40:
        tips.append("Expand your answer. Aim for 60-120 words with a concrete example.")
    if len(star_hits) < 3 and word_count > 0:
        missing = [s for s in ["Situation", "Task", "Action", "Result"] if s not in star_hits]
        tips.append("Strengthen the structure by covering: " + ", ".join(missing) + ".")
    if not has_numbers and word_count > 0:
        tips.append("Add a number or metric to make your impact tangible.")
    if filler_count >= 2:
        tips.append("Reduce filler words such as 'like' and 'basically'.")
    if not tips and word_count > 0:
        tips.append("Strong answer. Keep it concise and confident.")

    return {
        "score": total,
        "words": word_count,
        "fillers": filler_count,
        "star": star_hits,
        "has_numbers": has_numbers,
        "tips": tips,
    }


# ==========================================
# SESSION STATE
# ==========================================

DEFAULTS = {
    "page": "home",
    "candidate": None,
    "email_status": None,
    "email_error": None,
    "questions": [],
    "q_index": 0,
    "answers": {},
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def navigate(page):
    st.session_state.page = page
    st.rerun()


def start_practice():
    st.session_state.questions = build_questions(st.session_state.candidate)
    st.session_state.q_index = 0
    st.session_state.answers = {}
    for k in [k for k in st.session_state.keys() if k.startswith("ans_")]:
        del st.session_state[k]
    navigate("practice")


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500&display=swap');

:root {
    --bg: #060914;
    --card: rgba(255,255,255,0.04);
    --card-border: rgba(255,255,255,0.10);
    --text: #F4F6FF;
    --muted: #A9B4D0;
    --violet: #8B5CF6;
    --sky: #38BDF8;
    --pink: #F472B6;
    --green: #34D399;
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(900px 500px at 85% -10%, rgba(139,92,246,0.28), transparent 60%),
        radial-gradient(700px 500px at -10% 30%, rgba(56,189,248,0.16), transparent 60%),
        radial-gradient(700px 500px at 60% 110%, rgba(244,114,182,0.12), transparent 60%),
        var(--bg);
    color: var(--text);
}

#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

.block-container {
    padding-top: 1.4rem;
    padding-bottom: 3rem;
    max-width: 1220px;
}

h1, h2, h3, h4 { color: var(--text) !important; font-weight: 800 !important; letter-spacing: -0.02em; }
p, li, label, span { color: var(--text); }

/* ---------- Brand + nav ---------- */
.brand {
    display: flex; align-items: center; gap: 12px;
    font-size: 24px; font-weight: 800; letter-spacing: -0.03em;
}
.brand-logo {
    width: 42px; height: 42px; border-radius: 12px;
    display: grid; place-items: center; font-size: 22px;
    background: linear-gradient(135deg, var(--violet), var(--sky));
    box-shadow: 0 8px 24px rgba(139,92,246,0.45);
}
.brand span.accent {
    background: linear-gradient(90deg, #C4B5FD, var(--sky));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}

/* ---------- Buttons ---------- */
.stButton button, .stFormSubmitButton button {
    border-radius: 12px;
    font-weight: 700;
    min-height: 46px;
    transition: all .2s ease;
    font-family: 'Plus Jakarta Sans', sans-serif;
}
button[kind="primary"], button[data-testid="stBaseButton-primary"],
button[kind="primaryFormSubmit"], button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(90deg, #8B5CF6, #2D9CF0) !important;
    color: #fff !important;
    border: none !important;
    box-shadow: 0 10px 28px rgba(99,102,241,0.38);
}
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover,
button[kind="primaryFormSubmit"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 34px rgba(99,102,241,0.55);
    color: #fff !important;
}
button[kind="secondary"], button[data-testid="stBaseButton-secondary"] {
    background: var(--card) !important;
    color: var(--text) !important;
    border: 1px solid var(--card-border) !important;
}
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover {
    border-color: #A78BFA !important;
    background: rgba(139,92,246,0.14) !important;
    color: #fff !important;
}

/* ---------- Hero ---------- */
.pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 7px 16px; border-radius: 999px;
    background: rgba(139,92,246,0.14);
    border: 1px solid rgba(167,139,250,0.35);
    color: #D6CCFF; font-size: 13px; font-weight: 700; letter-spacing: .04em;
}
.pill .dot {
    width: 8px; height: 8px; border-radius: 50%; background: var(--green);
    box-shadow: 0 0 0 0 rgba(52,211,153,.7); animation: pulse 2s infinite;
}
@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(52,211,153,.6); }
    70% { box-shadow: 0 0 0 10px rgba(52,211,153,0); }
    100% { box-shadow: 0 0 0 0 rgba(52,211,153,0); }
}
.hero-title {
    font-size: clamp(40px, 5.2vw, 66px);
    font-weight: 800; line-height: 1.06; letter-spacing: -0.04em;
    margin: 20px 0 18px;
}
.gradient-text {
    background: linear-gradient(90deg, #A78BFA, #38BDF8 55%, #F472B6);
    background-size: 200% auto;
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    animation: shine 6s linear infinite;
}
@keyframes shine { to { background-position: 200% center; } }
.hero-description {
    font-size: 18px; color: var(--muted); line-height: 1.7; max-width: 540px;
    margin-bottom: 8px;
}

/* ---------- Mock chat card ---------- */
.mock-wrap { position: relative; padding: 18px; }
.mock-wrap::before {
    content: ""; position: absolute; inset: 0; border-radius: 28px;
    background: linear-gradient(135deg, rgba(139,92,246,.45), rgba(56,189,248,.35));
    filter: blur(50px); opacity: .55; z-index: 0;
}
.mock {
    position: relative; z-index: 1;
    background: rgba(12,17,38,0.88);
    border: 1px solid var(--card-border);
    border-radius: 22px; padding: 22px;
    backdrop-filter: blur(14px);
    animation: float 6s ease-in-out infinite;
}
@keyframes float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
.mock-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.mock-dots span { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; }
.rec { font-size: 12px; font-weight: 700; color: #FCA5A5; display:flex; align-items:center; gap:6px; }
.rec i { width:8px; height:8px; border-radius:50%; background:#EF4444; display:inline-block; animation: blink 1.2s infinite; }
@keyframes blink { 50% { opacity: .2; } }
.bubble { padding: 12px 16px; border-radius: 16px; font-size: 14px; line-height: 1.55; margin-bottom: 12px; max-width: 88%; }
.bubble.ai { background: rgba(139,92,246,0.18); border: 1px solid rgba(167,139,250,0.3); }
.bubble.you { background: rgba(56,189,248,0.14); border: 1px solid rgba(56,189,248,0.3); margin-left: auto; }
.bubble small { display:block; font-weight:800; font-size:11px; letter-spacing:.08em; margin-bottom:4px; color: var(--muted); }
.meter { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 8px; }
.meter div { background: var(--card); border: 1px solid var(--card-border); border-radius: 12px; padding: 10px; text-align: center; }
.meter b { display:block; font-size: 20px; }
.meter span { font-size: 11px; color: var(--muted); }

/* ---------- Stats ---------- */
.stats {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
    margin: 48px 0 8px;
}
.stat {
    text-align: center; padding: 22px 10px; border-radius: 18px;
    background: var(--card); border: 1px solid var(--card-border);
}
.stat b {
    display:block; font-size: 32px; font-weight: 800;
    background: linear-gradient(90deg, #C4B5FD, #38BDF8);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.stat span { color: var(--muted); font-size: 13px; font-weight: 600; }

/* ---------- Sections + cards ---------- */
.section-title { text-align: center; font-size: 36px; font-weight: 800; letter-spacing: -0.03em; margin-top: 64px; }
.section-subtitle { text-align: center; color: var(--muted); margin: 8px auto 30px; max-width: 620px; line-height: 1.6; }

.feature-card {
    background: linear-gradient(160deg, rgba(255,255,255,0.06), rgba(255,255,255,0.02));
    border: 1px solid var(--card-border);
    border-radius: 20px; padding: 26px; min-height: 210px; margin-bottom: 12px;
    transition: all .25s ease; position: relative; overflow: hidden;
}
.feature-card:hover {
    transform: translateY(-6px);
    border-color: rgba(167,139,250,0.6);
    box-shadow: 0 20px 44px rgba(99,102,241,0.25);
}
.feature-card .icon {
    width: 52px; height: 52px; border-radius: 14px; display: grid; place-items: center;
    font-size: 26px; margin-bottom: 16px;
    background: linear-gradient(135deg, rgba(139,92,246,.35), rgba(56,189,248,.25));
    border: 1px solid rgba(167,139,250,.35);
}
.feature-card h3 { font-size: 19px; margin: 0 0 8px; }
.feature-card p { font-size: 14px; color: var(--muted) !important; line-height: 1.6; margin: 0; }
.step-no {
    font-family: 'JetBrains Mono', monospace; font-size: 34px; font-weight: 500;
    background: linear-gradient(90deg, #A78BFA, #38BDF8);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
}

/* ---------- Testimonials ---------- */
.quote {
    background: var(--card); border: 1px solid var(--card-border);
    border-radius: 20px; padding: 24px; height: 100%;
}
.quote p { color: #E4E9FA; font-size: 15px; line-height: 1.7; margin-bottom: 16px; }
.quote .who { display:flex; align-items:center; gap:12px; }
.avatar {
    width: 40px; height: 40px; border-radius: 50%; display:grid; place-items:center;
    font-weight: 800; background: linear-gradient(135deg, var(--violet), var(--pink)); color:#fff;
}
.quote .who b { display:block; font-size: 14px; }
.quote .who span { font-size: 12px; color: var(--muted); }

/* ---------- CTA banner ---------- */
.cta {
    margin-top: 64px; padding: 48px 30px; border-radius: 26px; text-align: center;
    background:
        radial-gradient(500px 200px at 20% 0%, rgba(56,189,248,.35), transparent 70%),
        radial-gradient(500px 220px at 90% 100%, rgba(244,114,182,.28), transparent 70%),
        linear-gradient(135deg, #2A1B6B, #14224F);
    border: 1px solid rgba(167,139,250,.4);
}
.cta h2 { font-size: 34px; margin: 0 0 10px; }
.cta p { color: #D6DDF5; margin: 0; }

.footer { text-align:center; padding: 26px; color: var(--muted); font-size: 13px; }

/* ---------- Forms ---------- */
div[data-testid="stForm"] {
    background: rgba(255,255,255,0.04);
    border: 1px solid var(--card-border);
    border-radius: 22px; padding: 28px;
}
[data-testid="stWidgetLabel"] p { color: var(--text) !important; font-size: 14px !important; font-weight: 700 !important; }
.stTextInput input, .stTextArea textarea {
    color: #fff !important; background: rgba(8,12,28,0.7) !important;
    border: 1px solid var(--card-border) !important; border-radius: 12px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #A78BFA !important; box-shadow: 0 0 0 3px rgba(139,92,246,.25) !important;
}
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: #8591B3 !important; opacity: 1 !important; }
div[data-baseweb="select"] > div { background: rgba(8,12,28,0.7) !important; border-radius: 12px !important; border-color: var(--card-border) !important; }

/* ---------- Side panel ---------- */
.side-panel {
    background: linear-gradient(160deg, rgba(139,92,246,.18), rgba(56,189,248,.08));
    border: 1px solid rgba(167,139,250,.3);
    border-radius: 22px; padding: 28px;
}
.side-panel h3 { margin-top: 0; }
.side-item { display:flex; gap:12px; margin: 18px 0; }
.side-item .ic {
    flex: 0 0 38px; height: 38px; border-radius: 10px; display:grid; place-items:center;
    background: rgba(255,255,255,0.08);
}
.side-item b { display:block; font-size: 14px; }
.side-item span { color: var(--muted); font-size: 13px; line-height: 1.5; }

.stepper { display:flex; gap: 8px; margin-bottom: 22px; flex-wrap: wrap; }
.stepper .s {
    padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
    background: var(--card); border: 1px solid var(--card-border); color: var(--muted);
}
.stepper .s.on {
    background: rgba(139,92,246,.22); border-color: #A78BFA; color: #fff;
}

/* ---------- Success / config chips ---------- */
.success-box {
    background: linear-gradient(135deg, rgba(52,211,153,.14), rgba(56,189,248,.12));
    border: 1px solid rgba(52,211,153,.4);
    border-radius: 24px; padding: 44px 26px; text-align: center; margin: 22px 0;
}
.success-box .big { font-size: 56px; }
.success-box h1 { margin: 6px 0 8px; font-size: 36px; }
.success-box p { color: #D4E4F5; margin: 0; }

.chips { display:flex; flex-wrap:wrap; gap:10px; margin: 12px 0 4px; }
.chip {
    padding: 8px 14px; border-radius: 999px; background: var(--card);
    border: 1px solid var(--card-border); font-size: 13px; font-weight: 600;
}
.chip b { color: #C4B5FD; margin-right: 6px; }

.info-grid { display:grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.info-cell { background: var(--card); border: 1px solid var(--card-border); border-radius: 14px; padding: 14px 16px; }
.info-cell span { display:block; font-size: 12px; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: .06em; }
.info-cell b { font-size: 16px; }

/* ---------- Practice ---------- */
.q-card {
    background: linear-gradient(160deg, rgba(139,92,246,.2), rgba(255,255,255,.03));
    border: 1px solid rgba(167,139,250,.35);
    border-radius: 22px; padding: 30px; margin: 14px 0 18px;
}
.q-card .tag { font-size: 12px; font-weight: 800; letter-spacing: .1em; color: #C4B5FD; }
.q-card h2 { font-size: 26px; margin: 8px 0 14px; line-height: 1.35; }
.tip {
    background: rgba(56,189,248,.1); border: 1px solid rgba(56,189,248,.3);
    border-radius: 12px; padding: 12px 14px; font-size: 14px; color: #CFEBFF;
}

/* ---------- Report ---------- */
.score-ring {
    width: 170px; height: 170px; border-radius: 50%; margin: 0 auto 10px;
    display:grid; place-items:center;
}
.score-ring .inner {
    width: 134px; height: 134px; border-radius: 50%; background: #0B1022;
    display:grid; place-items:center; text-align:center;
}
.score-ring b { font-size: 40px; display:block; line-height: 1; }
.score-ring span { font-size: 12px; color: var(--muted); }
.mini-bar { height: 8px; border-radius: 999px; background: rgba(255,255,255,.08); overflow: hidden; margin-top: 6px; }
.mini-bar i { display:block; height:100%; border-radius: 999px; background: linear-gradient(90deg, #8B5CF6, #38BDF8); }

@media (max-width: 800px) {
    .stats { grid-template-columns: repeat(2, 1fr); }
    .info-grid { grid-template-columns: 1fr; }
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# NAVIGATION BAR
# ==========================================

current = st.session_state.page

nav1, nav2, nav3, nav4 = st.columns([3.2, 1, 1, 1.3], vertical_alignment="center")

with nav1:
    html("""
    <div class="brand">
        <div class="brand-logo">🎯</div>
        <div>Intervue<span class="accent">AI</span></div>
    </div>
    """)

with nav2:
    if st.button("Home", use_container_width=True,
                 type="primary" if current == "home" else "secondary"):
        navigate("home")

with nav3:
    if st.button("Features", use_container_width=True,
                 type="primary" if current == "features" else "secondary"):
        navigate("features")

with nav4:
    if st.button("Get Started →", use_container_width=True,
                 type="primary" if current == "setup" else "secondary"):
        navigate("setup")

st.divider()


# ==========================================
# HOME PAGE
# ==========================================

if st.session_state.page == "home":

    left, right = st.columns([1.1, 1], gap="large", vertical_alignment="center")

    with left:
        html("""
        <div class="pill"><span class="dot"></span> AI-POWERED INTERVIEW COACH</div>
        <div class="hero-title">
            Your next <span class="gradient-text">opportunity</span><br>starts here.
        </div>
        <div class="hero-description">
            Practice realistic interviews, sharpen your answers and walk into
            every conversation with confidence, backed by instant,
            personalised feedback.
        </div>
        """)

        st.write("")
        b1, b2 = st.columns(2)
        with b1:
            if st.button("🚀 Start Your Interview", use_container_width=True, type="primary"):
                navigate("setup")
        with b2:
            if st.button("Explore Features", use_container_width=True):
                navigate("features")

    with right:
        html("""
        <div class="mock-wrap">
          <div class="mock">
            <div class="mock-head">
              <div class="mock-dots">
                <span style="background:#F87171"></span>
                <span style="background:#FBBF24"></span>
                <span style="background:#34D399"></span>
              </div>
              <div class="rec"><i></i> LIVE SESSION</div>
            </div>
            <div class="bubble ai"><small>AI INTERVIEWER</small>
              Tell me about a time you solved a difficult problem under pressure.</div>
            <div class="bubble you"><small>YOU</small>
              In my last project, our API slowed down before launch. I profiled it,
              fixed two queries and cut response time by 60%.</div>
            <div class="meter">
              <div><b style="color:#34D399">86</b><span>Confidence</span></div>
              <div><b style="color:#38BDF8">92</b><span>Clarity</span></div>
              <div><b style="color:#F472B6">78</b><span>Structure</span></div>
            </div>
          </div>
        </div>
        """)

    html("""
    <div class="stats">
        <div class="stat"><b>36+</b><span>Curated questions</span></div>
        <div class="stat"><b>3</b><span>Interview styles</span></div>
        <div class="stat"><b>4</b><span>Session lengths</span></div>
        <div class="stat"><b>24/7</b><span>Practice anytime</span></div>
    </div>
    """)

    html('<div class="section-title">Everything you need to <span class="gradient-text">get hired</span></div>')
    html('<div class="section-subtitle">A complete toolkit to prepare, practise and improve before the real interview.</div>')

    features = [
        ("🤖", "AI Interviewer", "Natural, role-aware questions that feel like a real conversation."),
        ("📊", "Instant Feedback", "See your score, structure and filler words right after you answer."),
        ("📈", "Track Progress", "Review each session and watch your answers get stronger."),
        ("🎯", "Personalized Practice", "Questions tailored to your role, level, type and difficulty."),
    ]

    columns = st.columns(4, gap="medium")
    for index, (icon, title, description) in enumerate(features):
        with columns[index]:
            html(f"""
            <div class="feature-card">
                <div class="icon">{icon}</div>
                <h3>{title}</h3>
                <p>{description}</p>
            </div>
            """)
            if st.button("Explore →", key=f"home_feature_{index}", use_container_width=True):
                navigate("features")

    html('<div class="section-title">How it works</div>')
    html('<div class="section-subtitle">From sign-up to feedback in four simple steps.</div>')

    steps = [
        ("01", "Create Profile", "Tell us your role, experience and goals."),
        ("02", "Choose Interview", "Pick the type, difficulty and duration."),
        ("03", "Start Practicing", "Answer questions one by one at your pace."),
        ("04", "Get Feedback", "Review a detailed report and improve."),
    ]
    step_columns = st.columns(4, gap="medium")
    for col, (num, title, desc) in zip(step_columns, steps):
        with col:
            html(f"""
            <div class="feature-card" style="min-height:170px;">
                <div class="step-no">{num}</div>
                <h3>{title}</h3>
                <p>{desc}</p>
            </div>
            """)

    html('<div class="section-title">Loved by job seekers</div>')
    html('<div class="section-subtitle">Candidates use IntervueAI to walk into interviews prepared.</div>')

    quotes = [
        ("The structured feedback showed me I never mentioned results. Fixed that and landed my first offer.",
         "Priya S.", "Fresher, Software Developer"),
        ("Practising behavioral questions here made me calmer and far more concise.",
         "Arjun M.", "2 yrs, Data Analyst"),
        ("The role-specific questions felt very close to the real thing. Great prep tool.",
         "Neha R.", "4 yrs, QA Engineer"),
    ]
    qcols = st.columns(3, gap="medium")
    for col, (text, name, meta) in zip(qcols, quotes):
        with col:
            html(f"""
            <div class="quote">
                <p>“{text}”</p>
                <div class="who">
                    <div class="avatar">{name[0]}</div>
                    <div><b>{name}</b><span>{meta}</span></div>
                </div>
            </div>
            """)

    html("""
    <div class="cta">
        <h2>Ready to ace your next interview?</h2>
        <p>Create your profile in under a minute and start practising today.</p>
    </div>
    """)
    st.write("")
    _, cta_col, _ = st.columns([1, 1, 1])
    with cta_col:
        if st.button("Get Started for Free →", use_container_width=True, type="primary", key="cta_btn"):
            navigate("setup")

    html("""
    <div class="footer">
        🎯 <b>IntervueAI</b> · Practice smarter. Interview better.<br>
        © 2026 IntervueAI. All rights reserved.
    </div>
    """)


# ==========================================
# FEATURES PAGE
# ==========================================

elif st.session_state.page == "features":

    html('<div class="section-title" style="margin-top:10px;">Explore <span class="gradient-text">IntervueAI</span></div>')
    html('<div class="section-subtitle">Discover how IntervueAI helps you prepare, practise and improve.</div>')

    feature_details = [
        ("🤖", "AI Interviewer",
         "Practice realistic interview conversations. Questions adapt to your target role, "
         "so every session feels relevant and professional.",
         ["Role-aware opening question", "Technical, HR, behavioral & mixed", "Coaching tip for every question"]),
        ("📊", "Instant Feedback",
         "After each session you receive a report with a score per answer, STAR-structure "
         "detection, filler-word count and clear tips.",
         ["Score out of 100", "STAR method check", "Actionable improvement tips"]),
        ("📈", "Track Progress",
         "Keep a record of your sessions and see how your answers improve as you keep practising.",
         ["Per-question breakdown", "Overall performance summary", "Repeat sessions anytime"]),
        ("🎯", "Personalized Practice",
         "Choose your role, experience level, interview type, difficulty and duration to "
         "configure the perfect session.",
         ["15 to 60 minute sessions", "Easy, Medium or Hard", "Fresher to 5+ years"]),
    ]

    for index, (icon, title, description, bullets) in enumerate(feature_details):
        with st.container(border=True):
            c1, c2 = st.columns([0.12, 1], vertical_alignment="center")
            with c1:
                html(f'<div class="feature-card" style="min-height:0;padding:18px;text-align:center;font-size:34px;">{icon}</div>')
            with c2:
                st.subheader(title)
                st.write(description)
                html('<div class="chips">' + "".join(f'<div class="chip">✓ {b}</div>' for b in bullets) + "</div>")

            if index in (0, 3):
                label = "Try AI Interviewer →" if index == 0 else "Customize Your Interview →"
                if st.button(label, key=f"feat_btn_{index}", type="primary"):
                    navigate("setup")

    st.write("")
    html('<div class="section-title" style="margin-top:30px;font-size:28px;">Frequently asked questions</div>')
    st.write("")

    faqs = [
        ("Is IntervueAI free to use?", "Yes. Create a profile and start practising right away."),
        ("How is my feedback calculated?",
         "Your answers are analysed for length, structure (STAR), measurable results and filler words. "
         "A deeper AI evaluation engine is planned for a later release."),
        ("Is my data safe?", "Your registration details are stored only to set up your practice profile."),
    ]
    for q, a in faqs:
        with st.expander(q):
            st.write(a)

    st.write("")
    f1, f2 = st.columns(2)
    with f1:
        if st.button("🚀 Get Started", use_container_width=True, type="primary"):
            navigate("setup")
    with f2:
        if st.button("← Back to Home", use_container_width=True):
            navigate("home")


# ==========================================
# REGISTRATION PAGE
# ==========================================

elif st.session_state.page == "setup":

    form_col, side_col = st.columns([1.5, 1], gap="large")

    with form_col:
        html("""
        <div class="stepper">
            <div class="s on">① Your profile</div>
            <div class="s">② Confirmation</div>
            <div class="s">③ Practice</div>
        </div>
        """)
        st.title("Let's get to know you! 👋")
        st.write("Tell us about yourself so we can tailor your interview.")

        with st.form("candidate_form"):

            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full Name", placeholder="Enter your name")
            with c2:
                email = st.text_input("Email Address", placeholder="you@example.com")

            c3, c4 = st.columns(2)
            with c3:
                phone = st.text_input("Phone Number", placeholder="10-digit phone number")
            with c4:
                role = st.text_input("Target Job Role", placeholder="e.g. Python Developer")

            c5, c6 = st.columns(2)
            with c5:
                experience = st.selectbox(
                    "Experience Level",
                    ["Fresher", "Less than 1 year", "1-3 years", "3-5 years", "More than 5 years"],
                )
            with c6:
                interview_type = st.selectbox(
                    "Interview Type",
                    ["Technical Interview", "HR Interview", "Behavioral Interview", "Mixed Interview"],
                )

            c7, c8 = st.columns(2)
            with c7:
                duration = st.selectbox(
                    "Interview Duration",
                    ["15 minutes", "30 minutes", "45 minutes", "60 minutes"],
                )
            with c8:
                difficulty = st.select_slider(
                    "Difficulty", ["Easy", "Medium", "Hard"], value="Medium"
                )

            submit = st.form_submit_button(
                "Continue →", use_container_width=True, type="primary"
            )

        if submit:

            if not all([name.strip(), email.strip(), phone.strip(), role.strip()]):
                st.warning("Please complete all required fields.")

            elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                st.error("Please enter a valid email address.")

            elif not re.fullmatch(r"[0-9]{10}", phone.strip()):
                st.error("Enter a valid 10-digit phone number.")

            else:
                candidate = {
                    "name": name.strip(),
                    "email": email.strip(),
                    "phone": phone.strip(),
                    "role": role.strip(),
                    "experience": experience,
                    "interview_type": interview_type,
                    "difficulty": difficulty,
                    "duration": duration,
                }

                try:
                    save_candidate(candidate)
                    st.session_state.candidate = candidate
                    st.session_state.email_status = "sending"
                    st.session_state.email_error = None

                    with st.spinner("Creating your profile and sending confirmation..."):
                        try:
                            send_registration_email(candidate)
                            st.session_state.email_status = "sent"
                            print("EMAIL SENT SUCCESSFULLY TO:", candidate["email"])
                        except Exception as email_error:
                            st.session_state.email_status = "failed"
                            st.session_state.email_error = str(email_error)
                            print("EMAIL SENDING ERROR:", repr(email_error))

                    navigate("success")

                except Exception as error:
                    st.error(f"Registration failed: {error}")

        if st.button("← Back to Homepage"):
            navigate("home")

    with side_col:
        html("""
        <div class="side-panel">
            <h3>Why create a profile?</h3>
            <div class="side-item"><div class="ic">🎯</div>
                <div><b>Tailored questions</b><span>Matched to your role and experience level.</span></div></div>
            <div class="side-item"><div class="ic">📊</div>
                <div><b>Detailed feedback</b><span>Score, structure check and tips after every session.</span></div></div>
            <div class="side-item"><div class="ic">⏱️</div>
                <div><b>Flexible sessions</b><span>From a quick 15 minutes to a full hour.</span></div></div>
            <div class="side-item"><div class="ic">✉️</div>
                <div><b>Email confirmation</b><span>Get your profile summary straight to your inbox.</span></div></div>
        </div>
        """)


# ==========================================
# SUCCESS PAGE
# ==========================================

elif st.session_state.page == "success":

    candidate = st.session_state.candidate

    if candidate is None:
        navigate("setup")

    html("""
    <div class="stepper">
        <div class="s">① Your profile</div>
        <div class="s on">② Confirmation</div>
        <div class="s">③ Practice</div>
    </div>
    <div class="success-box">
        <div class="big">🎉</div>
        <h1>You're all set!</h1>
        <p>Your profile has been registered successfully. Get ready for your AI interview.</p>
    </div>
    """)

    if st.session_state.email_status == "sent":
        st.success(f"📧 Confirmation email sent to {candidate['email']}")

    else:
        st.warning("Registration saved, but the confirmation email could not be sent.")

        if st.session_state.email_error:
            st.caption("Email setup issue: " + st.session_state.email_error)

        if st.button("Try Sending Email Again"):
            try:
                send_registration_email(candidate)
                st.session_state.email_status = "sent"
                st.session_state.email_error = None
                st.rerun()
            except Exception as error:
                st.session_state.email_status = "failed"
                st.session_state.email_error = str(error)
                st.error("Email could not be sent. Check your Gmail settings.")
                st.caption(str(error))

    st.subheader("Your Registration Details")

    cells = [
        ("Name", candidate["name"]), ("Email", candidate["email"]),
        ("Phone", candidate["phone"]), ("Target Role", candidate["role"]),
        ("Experience", candidate["experience"]), ("Interview Type", candidate["interview_type"]),
        ("Difficulty", candidate["difficulty"]), ("Duration", candidate["duration"]),
    ]
    html('<div class="info-grid">' + "".join(
        f'<div class="info-cell"><span>{esc(k)}</span><b>{esc(v)}</b></div>' for k, v in cells
    ) + "</div>")

    st.write("")
    b1, b2 = st.columns(2)
    with b1:
        if st.button("Start Your Interview 🚀", use_container_width=True, type="primary"):
            navigate("interview")
    with b2:
        if st.button("← Back to Homepage", use_container_width=True):
            navigate("home")


# ==========================================
# INTERVIEW LOBBY PAGE
# ==========================================

elif st.session_state.page == "interview":

    candidate = st.session_state.candidate

    if candidate is None:
        st.warning("Please complete registration first.")
        if st.button("Go to Registration", type="primary"):
            navigate("setup")

    else:
        html(f"""
        <div class="stepper">
            <div class="s">① Your profile</div>
            <div class="s">② Confirmation</div>
            <div class="s on">③ Practice</div>
        </div>
        <div class="pill"><span class="dot"></span> SESSION READY</div>
        <div class="hero-title" style="font-size:46px;">
            Hey <span class="gradient-text">{esc(candidate['name'])}</span>, ready when you are.
        </div>
        """)

        html(f"""
        <div class="chips">
            <div class="chip"><b>Role</b>{esc(candidate['role'])}</div>
            <div class="chip"><b>Level</b>{esc(candidate['experience'])}</div>
            <div class="chip"><b>Type</b>{esc(candidate['interview_type'])}</div>
            <div class="chip"><b>Difficulty</b>{esc(candidate['difficulty'])}</div>
            <div class="chip"><b>Duration</b>{esc(candidate['duration'])}</div>
        </div>
        """)

        st.write("")
        total_q = QUESTION_COUNT.get(candidate["duration"], 5)

        g1, g2, g3 = st.columns(3, gap="medium")
        guide = [
            ("📝", "How it works", f"You will answer {total_q} questions, one at a time, in your own words."),
            ("⭐", "Use the STAR method", "Situation, Task, Action, Result. Add numbers to show impact."),
            ("📊", "Get your report", "At the end you receive a score and tips for every answer."),
        ]
        for col, (ic, t, d) in zip((g1, g2, g3), guide):
            with col:
                html(f"""
                <div class="feature-card" style="min-height:170px;">
                    <div class="icon">{ic}</div><h3>{t}</h3><p>{d}</p>
                </div>
                """)

        st.info(
            "Your answers are analysed with rule-based checks (length, STAR structure, "
            "metrics, filler words). The conversational AI engine will be connected in a later stage."
        )

        b1, b2 = st.columns(2)
        with b1:
            if st.button("▶ Begin Practice Session", use_container_width=True, type="primary"):
                start_practice()
        with b2:
            if st.button("← Back to Home", use_container_width=True):
                navigate("home")


# ==========================================
# PRACTICE PAGE
# ==========================================

elif st.session_state.page == "practice":

    candidate = st.session_state.candidate
    questions = st.session_state.questions

    if candidate is None or not questions:
        st.warning("Please start a session first.")
        if st.button("Go to Registration", type="primary"):
            navigate("setup")

    else:
        idx = st.session_state.q_index
        total = len(questions)
        question, tip = questions[idx]
        key = f"ans_{idx}"

        top1, top2 = st.columns([3, 1], vertical_alignment="center")
        with top1:
            st.progress((idx) / total, text=f"Question {idx + 1} of {total}")
        with top2:
            html(f'<div class="chip" style="text-align:center;">⚡ {esc(candidate["difficulty"])}</div>')

        html(f"""
        <div class="q-card">
            <div class="tag">QUESTION {idx + 1}</div>
            <h2>{esc(question)}</h2>
            <div class="tip">💡 <b>Coach tip:</b> {esc(tip)}</div>
        </div>
        """)

        st.text_area(
            "Your answer",
            key=key,
            height=220,
            placeholder="Type your answer here. Aim for 60-120 words with a real example...",
        )

        live_words = len(re.findall(r"[A-Za-z0-9']+", st.session_state.get(key, "")))
        st.caption(f"{live_words} words")

        n1, n2, n3 = st.columns([1, 1, 1])
        with n1:
            if idx > 0 and st.button("← Previous", use_container_width=True):
                st.session_state.answers[idx] = st.session_state.get(key, "")
                st.session_state.q_index -= 1
                st.rerun()
        with n2:
            if st.button("Skip", use_container_width=True):
                st.session_state.answers[idx] = st.session_state.get(key, "")
                if idx < total - 1:
                    st.session_state.q_index += 1
                    st.rerun()
                else:
                    navigate("report")
        with n3:
            label = "Next →" if idx < total - 1 else "Finish & View Report ✓"
            if st.button(label, use_container_width=True, type="primary"):
                st.session_state.answers[idx] = st.session_state.get(key, "")
                if idx < total - 1:
                    st.session_state.q_index += 1
                    st.rerun()
                else:
                    navigate("report")

        st.write("")
        if st.button("End session"):
            st.session_state.answers[idx] = st.session_state.get(key, "")
            navigate("report")


# ==========================================
# REPORT PAGE
# ==========================================

elif st.session_state.page == "report":

    candidate = st.session_state.candidate
    questions = st.session_state.questions

    if candidate is None or not questions:
        st.warning("No session found.")
        if st.button("Go to Registration", type="primary"):
            navigate("setup")

    else:
        results = []
        for i, (q, tip) in enumerate(questions):
            text = st.session_state.answers.get(i, st.session_state.get(f"ans_{i}", ""))
            results.append((q, text, analyse_answer(text)))

        answered = [r for r in results if r[2]["words"] > 0]
        overall = round(sum(r[2]["score"] for r in answered) / len(answered)) if answered else 0
        deg = int(overall / 100 * 360)

        if overall >= 80:
            verdict, color = "Excellent. Interview ready!", "#34D399"
        elif overall >= 60:
            verdict, color = "Good progress. Polish a few areas.", "#38BDF8"
        elif overall >= 40:
            verdict, color = "Getting there. Keep practising.", "#FBBF24"
        else:
            verdict, color = "Needs more detail. Try the STAR method.", "#F472B6"

        html(f'<div class="section-title" style="margin-top:6px;">Your <span class="gradient-text">Performance Report</span></div>')
        html(f'<div class="section-subtitle">{esc(candidate["name"])} · {esc(candidate["role"])} · {esc(candidate["interview_type"])}</div>')

        r1, r2 = st.columns([1, 2], gap="large", vertical_alignment="center")
        with r1:
            html(f"""
            <div class="score-ring" style="background:conic-gradient({color} {deg}deg, rgba(255,255,255,.08) 0deg);">
                <div class="inner"><div><b>{overall}</b><span>OVERALL / 100</span></div></div>
            </div>
            <div style="text-align:center;font-weight:700;color:{color};">{verdict}</div>
            """)
        with r2:
            avg_words = round(sum(r[2]["words"] for r in answered) / len(answered)) if answered else 0
            total_fillers = sum(r[2]["fillers"] for r in answered)
            html(f"""
            <div class="stats" style="grid-template-columns:repeat(3,1fr);margin:0;">
                <div class="stat"><b>{len(answered)}/{len(questions)}</b><span>Answered</span></div>
                <div class="stat"><b>{avg_words}</b><span>Avg. words</span></div>
                <div class="stat"><b>{total_fillers}</b><span>Filler words</span></div>
            </div>
            """)

        st.write("")
        st.subheader("Question-by-question breakdown")

        for i, (q, text, res) in enumerate(results, start=1):
            with st.expander(f"Q{i}. {q}   |   Score: {res['score']}/100"):
                html(f'<div class="mini-bar"><i style="width:{res["score"]}%"></i></div>')
                st.write("")
                if res["words"] == 0:
                    st.caption("No answer submitted for this question.")
                else:
                    st.markdown("**Your answer**")
                    st.write(text)
                    star = ", ".join(res["star"]) if res["star"] else "None detected"
                    html(f"""
                    <div class="chips">
                        <div class="chip"><b>Words</b>{res['words']}</div>
                        <div class="chip"><b>STAR</b>{esc(star)}</div>
                        <div class="chip"><b>Metrics</b>{'Yes' if res['has_numbers'] else 'No'}</div>
                        <div class="chip"><b>Fillers</b>{res['fillers']}</div>
                    </div>
                    """)
                st.markdown("**How to improve**")
                for t in (res["tips"] or ["Provide an answer to receive feedback."]):
                    st.write(f"• {t}")

        st.caption(
            "This is a quick rule-based analysis. The AI evaluation engine "
            "will give deeper feedback in a later release."
        )

        st.write("")
        a1, a2, a3 = st.columns(3)
        with a1:
            if st.button("🔁 Practice Again", use_container_width=True, type="primary"):
                start_practice()
        with a2:
            if st.button("⚙️ Change Setup", use_container_width=True):
                navigate("setup")
        with a3:
            if st.button("🏠 Home", use_container_width=True):
                navigate("home")
