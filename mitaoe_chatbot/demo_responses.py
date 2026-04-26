"""
MITAOE Demo Mode — realistic pre-written responses for every category.
Used when AI_PROVIDER=demo in .env  (no API key needed, zero cost).
"""

import random

DEMO_RESPONSES = {
    "admission": [
        """**Welcome to MITAOE Admissions! 🎓**

Here is everything you need to know about joining MIT Academy of Engineering, Alandi, Pune:

**Eligibility**
- 10+2 / HSC with Physics, Chemistry & Mathematics (minimum 45% for General, 40% for SC/ST)
- Valid MHT-CET score (Maharashtra students) or JEE Main score
- Direct Second Year (DSE): Diploma holders with 45%+

**Admission Process — Step by Step**
1. Register at **cetcell.mahacet.org** for MHT-CET
2. Fill MITAOE preference during CAP Round counselling
3. Document verification at MITAOE Admissions Cell
4. Pay fee and confirm seat

**Documents Required**
- 10th & 12th marksheets + passing certificates
- MHT-CET / JEE scorecard
- Domicile Certificate (Maharashtra students)
- Caste certificate (if applicable)
- 4 passport-size photographs
- Aadhar card

**Contact Admissions Cell**
📞 020-27653731 | 📧 admissions@mitaoe.ac.in
🕐 Mon–Sat, 9:00 AM – 5:00 PM

Is there anything specific about the admission process you'd like to know?""",

        """**MITAOE Admission Cutoffs & Branches 📊**

**Available B.Tech Branches (2024–25)**
| Branch | Seats | Approx. CET Cutoff (Percentile) |
|--------|-------|----------------------------------|
| Computer Engineering | 120 | 90–95 |
| CSE (AI & ML) | 60 | 88–93 |
| Mechanical Engineering | 60 | 75–82 |
| Electronics & Telecom | 60 | 78–85 |
| Civil Engineering | 60 | 60–70 |

> Cutoffs vary each year based on state-level seat availability.

**Application Deadline**
CAP rounds are announced by DTE Maharashtra — usually July–August each year.

Visit **dte.maharashtra.gov.in** for official CAP round schedule.

Need help with document verification or fee structure?"""
    ],

    "fees": [
        """**MITAOE Fee Structure 2024–25 💰**

**B.Tech (Engineering) — Annual Fees**
| Component | Amount (INR) |
|-----------|-------------|
| Tuition Fee | ₹1,10,000 |
| Development Fee | ₹15,000 |
| Exam Fee (University) | ₹5,000 |
| **Total (Approx.)** | **₹1,30,000/year** |

> Fees are approved by Shikshan Shulkha Samiti (Fee Regulator), Maharashtra.

**Hostel Fees (Optional)**
- Boys Hostel: ₹75,000–₹85,000/year (boarding + lodging)
- Girls Hostel: ₹80,000–₹90,000/year

**Scholarships Available**
✅ **EBC Scholarship** — Family income < ₹8 LPA (up to 50% tuition waiver)
✅ **SC/ST/OBC** — Government of Maharashtra scholarships
✅ **Minority Scholarship** — Central & State government schemes
✅ **TFWS (Tuition Fee Waiver Scheme)** — Top rank students

**Fee Payment**
- Online via MITAOE Student Portal
- Bank challan at designated branches

📞 Fees Enquiry: 020-27653731 Ext. 201
📧 fees@mitaoe.ac.in

Would you like details about scholarship application deadlines?""",
    ],

    "syllabus": [
        """**MITAOE Academic Curriculum — B.Tech Overview 📚**

**Affiliated to:** Savitribai Phule Pune University (SPPU)
**Scheme:** Choice-Based Credit System (CBCS)

**Semester Structure (CSE / CSE-AIML)**

**Semester 1 & 2 — Foundation**
- Engineering Mathematics I & II
- Engineering Physics / Chemistry
- Python Programming
- Digital Logic Design
- Communication Skills

**Semester 3 & 4 — Core**
- Data Structures & Algorithms
- Database Management Systems
- Computer Networks
- Object-Oriented Programming (Java)
- Machine Learning Fundamentals *(CSE-AIML)*

**Semester 5 & 6 — Specialization**
- Artificial Intelligence
- Deep Learning & Neural Networks
- Cloud Computing
- Software Engineering
- Mini Project

**Semester 7 & 8 — Capstone**
- Electives (GenAI / IoT / Cybersecurity / FinTech)
- Industry Internship (6 months)
- Major Project
- Entrepreneurship & IPR

📥 Download full syllabus: **sppu.ac.in → Academics → Syllabus**

Which specific subject or semester would you like more details on?""",
    ],

    "existing_student": [
        """**Student Services — MITAOE 🎓**

Here are the most common student queries and solutions:

**📋 Attendance**
- Minimum required: **75%** (SPPU norms)
- Check attendance: Student ERP Portal → Attendance tab
- Low attendance condonation: Apply to HOD with valid medical/reason documents before exam

**📊 Results & Marksheets**
- Results declared on: **unipune.ac.in** (University portal)
- Internal marks: MITAOE ERP portal
- Revaluation: Apply within 15 days of result via University portal

**🪪 ID Card & Documents**
- New/Replacement ID Card: Administrative Office (₹50 fee)
- Bonafide Certificate: Office in 2 working days (free)
- Leaving Certificate / Migration: 15 working days

**📅 Exam Hall Tickets**
- Download from: Student ERP portal (1 week before exams)
- Issue with hall ticket: Contact Exam Cell, Ground Floor Admin Block

**🏠 Hostel Complaints**
- Warden office: Ground Floor, Boys/Girls Hostel Block
- Emergency: Security Office (24×7)

**📞 Student Helpdesk:** 020-27653731 Ext. 105
**📧** studenthelp@mitaoe.ac.in

What specific issue can I help you with?""",
    ],

    "parent": [
        """**Parent Connect — MITAOE 👨‍👩‍👧**

Welcome! Here's how you can stay connected with your ward's academic journey:

**📱 Parent Portal Access**
- URL: **erp.mitaoe.ac.in/parent**
- Login: Ward's enrollment number + parent mobile number (registered at admission)
- View: Attendance, Internal marks, Fee receipts, Exam schedule

**📊 Academic Performance Tracking**
- Internal assessment marks: Updated after each unit test
- Attendance alerts: SMS sent when attendance drops below 80%
- Parent-Teacher Meeting (PTM): Held once per semester (you'll receive invite via SMS/email)

**💰 Fee Payment Status**
- Check receipts and pending dues on Parent Portal
- For payment issues: fees@mitaoe.ac.in

**🆘 When to Contact Directly**
| Concern | Contact |
|---------|---------|
| Academic issues | Class Mentor / HOD |
| Attendance / Conduct | Dean Students' Welfare |
| Medical emergency | Campus Doctor + Security |
| Fee concession | Fees Committee |

**📞 Dean Students' Welfare:** 020-27653731 Ext. 108
**📧** parents@mitaoe.ac.in

How can I assist you regarding your ward today?""",
    ],

    "career": [
        """**Career & Placement — MITAOE 💼**

**Training & Placement Cell Overview**

**📈 Placement Highlights (2023–24)**
- Companies Visited: 80+
- Students Placed: 85%+ of eligible students
- Highest Package: ₹18 LPA
- Average Package: ₹5.5 LPA
- Top Recruiters: TCS, Infosys, Wipro, Persistent, KPIT, Capgemini, L&T, Cognizant

**🎯 Placement Preparation — Year-wise Plan**
| Year | Focus Area |
|------|-----------|
| 1st Year | Python, Aptitude basics, English communication |
| 2nd Year | DSA, LeetCode, ML projects, Cloud certifications |
| 3rd Year | Internship (6 months), System design, Mock interviews |
| 4th Year | Campus drives, GATE prep, Startup/Research track |

**🏢 Internship Support**
- MITAOE has MoUs with Persistent Systems, KPIT, TCS
- Internship portal opens every February
- Minimum 6-month internship mandatory in 3rd year

**📅 Campus Drive Calendar**
- Pre-placement talks: August–September
- Technical + HR rounds: October–March
- Offer letters: Rolling basis

**📞 T&P Cell:** 020-27653731 Ext. 115
**📧** placements@mitaoe.ac.in

Would you like tips on resume building or interview preparation?""",
    ],

    "general": [
        """**About MIT Academy of Engineering (MITAOE) 🏛️**

**Established:** 2004
**Location:** Alandi (Dehu Road), Pune – 412105, Maharashtra
**Affiliated to:** Savitribai Phule Pune University (SPPU)
**Approved by:** AICTE, Government of Maharashtra
**Accreditation:** NAAC Accredited | NBA Accredited Programs

**🎓 Programs Offered**
- B.Tech in Computer Engineering, CSE (AI & ML), Mechanical, E&TC, Civil
- M.Tech programs (select branches)
- MBA

**🏆 Rankings & Recognition**
- NIRF ranked engineering institution in Maharashtra
- NBA Tier-1 accredited departments
- NAAC Grade 'B++' (last cycle)

**🏫 Campus Facilities**
- 25+ modern labs including AI Lab, IoT Lab, VLSI Lab
- Central Library with 50,000+ books and e-resources
- Sports ground, Gymnasium
- Boys & Girls Hostel
- 24×7 Wi-Fi campus

**📍 How to Reach**
- From Pune Railway Station: 25 km via Nagar Road
- From Pune Airport: 28 km
- Bus: PMPML routes to Alandi; Shuttle from Alandi to campus

**📞 General Enquiry:** 020-27653731
**📧** info@mitaoe.ac.in
**🌐** www.mitaoe.ac.in

What would you like to know more about?""",
    ],
}


def get_demo_response(category: str, user_message: str) -> tuple[str, int]:
    """Return a demo response. Picks from pool; adds user context."""
    responses = DEMO_RESPONSES.get(category, DEMO_RESPONSES["general"])
    base = random.choice(responses)

    # Append a note so users/admins know this is demo mode
    note = (
        "\n\n---\n"
        "⚠️ *Running in **Demo Mode** — responses are pre-written samples. "
        "Connect an AI API key for live, context-aware answers.*"
    )
    full = base + note
    # Fake token count (for analytics)
    tokens = len(user_message.split()) + len(base.split())
    return full, tokens


def classify_demo(user_message: str) -> dict:
    """Keyword-based classifier — no API needed."""
    msg = user_message.lower()

    rules = [
        (["admission", "apply", "cap round", "mht-cet", "jee", "eligibility",
          "document", "cutoff", "seat", "enrollment"], "admission"),
        (["fee", "fees", "tuition", "scholarship", "payment", "hostel fee",
          "ebc", "tfws", "concession", "challan"], "fees"),
        (["syllabus", "curriculum", "subject", "semester", "course", "elective",
          "cbcs", "sppu", "exam pattern", "credits"], "syllabus"),
        (["attendance", "result", "marksheet", "hall ticket", "revaluation",
          "id card", "bonafide", "leaving certificate", "erp", "backlog"], "existing_student"),
        (["parent", "ward", "father", "mother", "guardian", "parent portal",
          "ptm", "progress", "my son", "my daughter", "my child"], "parent"),
        (["placement", "job", "internship", "company", "package", "lpa",
          "campus drive", "recruitment", "career", "resume", "interview",
          "tcs", "infosys", "wipro", "persistent"], "career"),
    ]

    for keywords, cat in rules:
        if any(k in msg for k in keywords):
            return {"category": cat, "confidence": 0.85, "intent": f"demo-classified as {cat}"}

    return {"category": "general", "confidence": 0.70, "intent": "general query"}
