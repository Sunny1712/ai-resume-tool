import streamlit as st
import openai
import PyPDF2
import re
import os

# ------------------ Configuration ------------------
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_KEY:
    openai.api_key = OPENAI_KEY

# Skill aur education keywords list
SKILLS_DB = [
    "python","java","c++","c","javascript","react","node","flask","django",
    "machine learning","data analysis","sql","excel","git","aws","docker","kubernetes",
    "html","css","tensorflow","pytorch","nlp","opencv"
]

EDU_KEYWORDS = [
    "b.tech","b.e","be","bsc","msc","m.tech","mca","mba","phd",
    "diploma","10th","12th","high school","secondary"
]

# ------------------ Helper functions ------------------
def extract_text_from_upload(uploaded_file):
    """Extract text from PDF or TXT resume file."""
    try:
        if uploaded_file.type == "application/pdf" or uploaded_file.name.lower().endswith('.pdf'):
            reader = PyPDF2.PdfReader(uploaded_file)
            texts = []
            for p in reader.pages:
                txt = p.extract_text()
                if txt:
                    texts.append(txt)
            return "\n".join(texts)
        else:
            raw = uploaded_file.read()
            try:
                return raw.decode("utf-8")
            except:
                return raw.decode("latin-1", errors="ignore")
    except Exception:
        return ""

def parse_resume_text(text):
    """Return parsed resume details."""
    lowered = text.lower()

    emails = re.findall(r"\b[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,6}\b", text)
    phones = re.findall(r"(\+?\d{1,3}[\s-]?)?(?:\d{10}|\d{5}[\s-]\d{5}|\d{3}[\s-]\d{3}[\s-]\d{4})", text)
    phones_clean = ["".join(p).strip() if isinstance(p, tuple) else p for p in phones]

    emails = list(dict.fromkeys(emails))
    phones_clean = list(dict.fromkeys([p for p in phones_clean if p]))

    found_edu = [kw for kw in EDU_KEYWORDS if kw in lowered]
    found_skills = [s for s in SKILLS_DB if s in lowered]

    # Name guess: first short line with alphabets
    name_guess = "Not found"
    for line in text.splitlines():
        clean = line.strip()
        if (
            len(clean.split()) <= 4
            and len(clean) > 2
            and any(c.isalpha() for c in clean)
            and not re.search(r"@|\d", clean)
        ):
            name_guess = clean
            break

    summary = text[:800].strip()

    return {
        "name_guess": name_guess,
        "emails": emails,
        "phones": phones_clean,
        "education": found_edu,
        "skills": found_skills,
        "summary": summary,
        "full_text": text,
    }

def call_openai(prompt, max_tokens=250, temperature=0.2):
    """Call OpenAI ChatCompletion (gpt-3.5-turbo)."""
    if not OPENAI_KEY:
        return "[No OPENAI_API_KEY set. Set env var to call OpenAI.]"
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"[OpenAI error: {e}]"

# ------------------ Streamlit UI ------------------
st.set_page_config(page_title="AI Resume Tool", layout="wide")
st.title("🚀 AI Resume Toolkit")
st.markdown("Upload resume → parse → ask AI for suggestions, score, or cover letter.")

col1, col2 = st.columns([1, 2])

with col1:
    uploaded = st.file_uploader("Upload Resume (PDF or TXT)", type=["pdf", "txt"])
    jd_text = st.text_area("Optional: Paste Job Description", height=150)
    analyze = st.button("Parse Resume")

with col2:
    st.info("Results and AI analysis will appear here after upload.")

if uploaded and analyze:
    raw_text = extract_text_from_upload(uploaded)
    parsed = parse_resume_text(raw_text)

    st.subheader("Parsed Resume")
    st.write("**Name (guess):**", parsed["name_guess"])
    st.write("**Emails:**", parsed["emails"] or "Not found")
    st.write("**Phones:**", parsed["phones"] or "Not found")
    st.write("**Education keywords:**", parsed["education"] or "Not found")
    st.write("**Detected skills:**", parsed["skills"] or "Not found")

    st.subheader("Resume Preview")
    st.code(parsed["summary"])

    st.markdown("---")

    # AI Controls
    st.subheader("AI Actions")
    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button("Get Improvement Suggestions"):
            prompt = f"Give 6 concise improvement suggestions for this resume:\n{parsed['full_text']}"
            with st.spinner("Calling AI..."):
                suggestions = call_openai(prompt, max_tokens=250)
            st.markdown("**Suggestions:**")
            st.write(suggestions)

    with c2:
        if st.button("Get Resume Score"):
            prompt = f"Score this resume out of 10 with justification and 3 quick improvements:\n{parsed['full_text']}"
            with st.spinner("Scoring..."):
                score = call_openai(prompt, max_tokens=120)
            st.markdown("**Score & Feedback:**")
            st.write(score)

    with c3:
        if st.button("Generate Cover Letter"):
            position = st.text_input("Position / Job Title")
            company = st.text_input("Company name (optional)")
            if not position:
                position = "[Job Title]"
            if not company:
                company = "[Company]"

            prompt = (
                f"Write a 3-paragraph cover letter for {position} at {company} "
                f"using this resume:\n{parsed['full_text']}\nJob Description:\n{jd_text}"
            )
            with st.spinner("Generating cover letter..."):
                cover = call_openai(prompt, max_tokens=350)
            st.markdown("**Cover Letter:**")
            st.write(cover)
            st.download_button("Download Cover Letter", cover, "cover_letter.txt")

    st.markdown("---")
    if jd_text.strip():
        if st.button("Analyze JD Fit"):
            prompt = (
                f"Compare resume vs job description. Give compatibility %, "
                f"3 strengths, and 3 gaps.\nResume:\n{parsed['full_text']}\nJD:\n{jd_text}"
            )
            with st.spinner("Analyzing fit..."):
                fit = call_openai(prompt, max_tokens=220)
            st.markdown("**JD Match Analysis:**")
            st.write(fit)

st.caption("Made for hackathon demo. Keep API key secret. Use low token limits to save cost.")

OPENAI_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_KEY:
    openai.api_key = OPENAI_KEY
