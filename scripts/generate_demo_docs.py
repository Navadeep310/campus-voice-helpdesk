"""Generate 6 realistic multi-page Demo College documents (4 PDFs, 2 DOCXs)
with deliberate dated conflicts and deliberate information gaps for testing.
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from docx import Document
from docx.shared import Pt, RGBColor

DOCS_DIR = Path(__file__).resolve().parent.parent / "documents"


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CollegeHeader",
            parent=styles["Title"],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#102A43"),
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DocMeta",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#486581"),
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHead",
            parent=styles["Heading2"],
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#1D4ED8"),
            spaceBefore=10,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyTextClean",
            parent=styles["Normal"],
            fontSize=10.5,
            leading=15,
            spaceAfter=6,
        )
    )
    return styles


def make_table(data, col_widths=None):
    t = Table(data, colWidths=col_widths)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def create_timetable_pdf(styles):
    path = DOCS_DIR / "01_Academic_Timetable_2026_27.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=50, rightMargin=50, topMargin=45, bottomMargin=45)
    story = [
        Paragraph("DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", styles["CollegeHeader"]),
        Paragraph("Circular Ref: DC/ACAD/2026/01 | Issued Date: 10 Aug 2026 | Academic Year 2026-27", styles["DocMeta"]),
        Paragraph("1. General College Timings & Attendance Policy", styles["SectionHead"]),
        Paragraph(
            "Regular classes run Monday to Friday from 9:00 AM to 4:15 PM. "
            "Morning short break is 11:00 AM to 11:15 AM, and lunch break is 12:45 PM to 1:30 PM. "
            "On odd Saturdays (1st, 3rd, and 5th Saturdays), classes run from 9:00 AM to 1:00 PM. "
            "The 2nd and 4th Saturdays of every month are holidays for students.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "First-year B.Tech classes are held in Block A (Rooms A-101 to A-108). "
            "The Central Library is open from 8:30 AM to 7:30 PM (Monday to Saturday).",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Attendance Rule (Issued 10 Aug 2026): Every student must maintain at least 75% attendance "
            "in each subject to sit for end-semester examinations. Medical condonation down to 65% is "
            "permitted only with a Chief Medical Officer (CMO) certificate submitted within 7 working days.",
            styles["BodyTextClean"],
        ),
        Spacer(1, 8),
        make_table(
            [
                ["Period", "Time Slot", "Monday - Friday Activity"],
                ["Period 1", "09:00 AM - 10:00 AM", "Core Theory Lecture"],
                ["Period 2", "10:00 AM - 11:00 AM", "Core Theory Lecture"],
                ["Break", "11:00 AM - 11:15 AM", "Morning Tea Break"],
                ["Period 3", "11:15 AM - 12:45 PM", "Elective / Tutorial Session"],
                ["Lunch", "12:45 PM - 01:30 PM", "Lunch Break"],
                ["Afternoon", "01:30 PM - 04:15 PM", "Laboratory / Project Work"],
            ],
            col_widths=[90, 140, 240],
        ),
        PageBreak(),
        Paragraph("2. Department Classrooms, Labs & Subject Codes", styles["SectionHead"]),
        Paragraph(
            "Computer Science & Engineering (CSE) classes are conducted in Block B, Room B-201, "
            "and the AI & ML Lab is in Room B-204. Electronics & Communication (ECE) classes are in "
            "Block C, Room C-102, with the VLSI Lab in Room C-105.",
            styles["BodyTextClean"],
        ),
        Spacer(1, 6),
        make_table(
            [
                ["Code", "Subject Name", "Department", "Lab / Lecture Schedule"],
                ["CS301", "Data Structures & Algorithms", "CSE", "Mon/Wed 9:00 AM; Lab Tue 2:00 PM - 4:15 PM (B-204)"],
                ["CS302", "Database Management Systems", "CSE", "Tue/Thu 10:00 AM; Lab Thu 2:00 PM - 4:15 PM (B-204)"],
                ["CS303", "Operating Systems", "CSE", "Fri 9:00 AM - 11:00 AM (B-201)"],
                ["EC301", "Signals & Systems", "ECE", "Mon/Thu 9:00 AM (C-102)"],
                ["EC302", "Microprocessors & Interfacing", "ECE", "Wed 2:00 PM - 4:15 PM Lab (C-105)"],
            ],
            col_widths=[55, 145, 70, 200],
        ),
        Spacer(1, 10),
        Paragraph("3. Faculty Consultation Hours", styles["SectionHead"]),
        Paragraph(
            "Faculty office hours for doubt clearing are Monday and Wednesday from 4:15 PM to 5:00 PM "
            "in respective department staff rooms. Academic Advisor desk is open in Admin-102.",
            styles["BodyTextClean"],
        ),
    ]
    doc.build(story)


def create_exam_rules_pdf(styles):
    path = DOCS_DIR / "02_Exam_Rules_and_Schedule.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=50, rightMargin=50, topMargin=45, bottomMargin=45)
    story = [
        Paragraph("DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", styles["CollegeHeader"]),
        Paragraph("Circular Ref: DC/EXAM/2026/09 | Issued Date: 05 Sep 2026 | Examination Cell", styles["DocMeta"]),
        Paragraph("1. Assessment Structure & Passing Criteria", styles["SectionHead"]),
        Paragraph(
            "Each theory course carries 100 marks: 30 marks for Internal Assessment (two mid-semester tests "
            "held in October and November, plus assignments) and 70 marks for the End-Semester Examination.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "To pass a course, a student must score a minimum of 40% in the End-Semester Exam (28 out of 70) "
            "AND at least 40% aggregate (40 out of 100). Hall tickets must be downloaded from the student "
            "portal 3 days prior to the first exam and stamped at the Exam Cell (Room Admin-104).",
            styles["BodyTextClean"],
        ),
        PageBreak(),
        Paragraph("2. Examination Hall Conduct & Calculators", styles["SectionHead"]),
        Paragraph(
            "Students must report 20 minutes before the scheduled start time. Entry into the examination hall "
            "closes strictly 15 minutes after the exam begins; no latecomers are admitted thereafter.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Mobile phones, smartwatches, Bluetooth earphones, and programmable calculators are strictly banned. "
            "Only non-programmable scientific calculators (such as Casio fx-991ES Plus or equivalent) are allowed.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Malpractice Penalty: Possession of written chits, copying, or impersonation results in immediate "
            "cancellation of all registered subjects in that semester and a disciplinary committee hearing.",
            styles["BodyTextClean"],
        ),
        PageBreak(),
        Paragraph("3. Re-evaluation, Supplementary Exams & Grace Marks", styles["SectionHead"]),
        Paragraph(
            "Re-evaluation: Students may apply for answer-script re-evaluation within 15 days of result "
            "publication by paying Rs. 600 per subject at the Exam Cell.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Supplementary Exam Fee (Exam Circular dated 05 Sep 2026): The examination fee for each "
            "supplementary / backlog paper is Rs. 1,200 per subject.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Grace Marks Policy: A maximum of 5 grace marks total across all subjects is awarded only to "
            "final-year students who would otherwise complete their degree without backlogs.",
            styles["BodyTextClean"],
        ),
    ]
    doc.build(story)


def create_fee_schedule_pdf(styles):
    path = DOCS_DIR / "03_Fee_Schedule_Circular_2026.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=50, rightMargin=50, topMargin=45, bottomMargin=45)
    story = [
        Paragraph("DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", styles["CollegeHeader"]),
        Paragraph("Circular Ref: DC/FIN/2026/14 | Revised Fee Circular Date: 12 Oct 2026 | Accounts Office", styles["DocMeta"]),
        Paragraph("1. Annual Tuition & Academic Fee Structure (2026-27)", styles["SectionHead"]),
        make_table(
            [
                ["Fee Category", "Amount (INR)", "Frequency / Notes"],
                ["B.Tech Tuition (CSE / AI&DS)", "Rs. 95,000", "Annual tuition fee"],
                ["B.Tech Tuition (ECE / EEE / MECH)", "Rs. 85,000", "Annual tuition fee"],
                ["Semester Exam & Lab Fee", "Rs. 4,500", "Per semester"],
                ["Library Caution Deposit", "Rs. 3,000", "One-time, refundable on graduation"],
                ["Supplementary Exam Fee", "Rs. 1,500", "Per subject (Revised 12 Oct 2026)"],
            ],
            col_widths=[180, 100, 190],
        ),
        Spacer(1, 8),
        Paragraph(
            "Important Note (Issued 12 Oct 2026): Under this revised Finance Circular, the supplementary "
            "examination fee is Rs. 1,500 per subject.",
            styles["BodyTextClean"],
        ),
        PageBreak(),
        Paragraph("2. Payment Deadlines, Late Fines & Payment Modes", styles["SectionHead"]),
        Paragraph(
            "Semester fee due dates are July 15 for the Odd Semester and January 15 for the Even Semester. "
            "Payments made after the due date attract a late fine of Rs. 100 per day for the first 15 days. "
            "After 30 days overdue, a flat penalty of Rs. 2,000 applies and the exam hall ticket is placed on hold.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Accepted Payment Modes: Online via SBI Collect (UPI / NetBanking), Demand Draft drawn in favor of "
            "'Principal, Demo College', or at the Campus Accounts Counter (Room Admin-101, 10:00 AM to 3:30 PM). "
            "Cash payments exceeding Rs. 5,000 are not accepted.",
            styles["BodyTextClean"],
        ),
    ]
    doc.build(story)


def create_hostel_rules_pdf(styles):
    path = DOCS_DIR / "05_Hostel_Rules_2026.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=50, rightMargin=50, topMargin=45, bottomMargin=45)
    story = [
        Paragraph("DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", styles["CollegeHeader"]),
        Paragraph("Circular Ref: DC/HOSTEL/2026/03 | Hostel Manual Date: 15 Jul 2026 | Chief Warden Office", styles["DocMeta"]),
        Paragraph("1. Hostel Fee, Mess Timings & Room Rules", styles["SectionHead"]),
        Paragraph(
            "Annual Hostel + Mess Charges for 2026-27: Rs. 68,000 per year for twin-sharing non-AC rooms, "
            "and Rs. 92,000 per year for twin-sharing AC rooms. Fees include three meals and evening tea.",
            styles["BodyTextClean"],
        ),
        make_table(
            [
                ["Meal", "Timings", "Location"],
                ["Breakfast", "07:30 AM - 09:00 AM", "Central Hostel Dining Hall"],
                ["Lunch", "12:30 PM - 02:00 PM", "Central Hostel Dining Hall"],
                ["Evening Snacks", "05:00 PM - 05:45 PM", "Central Hostel Dining Hall"],
                ["Dinner", "07:45 PM - 09:15 PM", "Central Hostel Dining Hall"],
            ],
            col_widths=[110, 150, 210],
        ),
        Spacer(1, 8),
        Paragraph(
            "Quiet study hours are observed from 10:30 PM to 6:00 AM. High-wattage appliances such as "
            "electric kettles, irons, induction stoves, and room heaters are prohibited inside rooms "
            "and carry a fine of Rs. 1,000 per violation.",
            styles["BodyTextClean"],
        ),
        PageBreak(),
        Paragraph("2. Gate Curfew, Outpass & Medical Support", styles["SectionHead"]),
        Paragraph(
            "Hostel Gate Curfew (Hostel Manual dated 15 Jul 2026): The main hostel gate closes at "
            "9:30 PM on weekdays (Monday to Friday) and 10:00 PM on weekends (Saturday and Sunday).",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Outpass Rules: Overnight leave requires parent SMS confirmation plus Warden approval at least "
            "24 hours before departure. Visitors are permitted only in the hostel reception lounge between "
            "4:00 PM and 7:00 PM after registering with a valid government or college ID.",
            styles["BodyTextClean"],
        ),
        Paragraph(
            "Warden Offices are located in Room H-01 (Boys Hostel) and Room G-01 (Girls Hostel). "
            "The 24x7 campus medical clinic and ambulance extension number is ext. 108.",
            styles["BodyTextClean"],
        ),
    ]
    doc.build(story)


def add_docx_heading(doc, text, size=14, bold=True, color=(16, 42, 67)):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(*color)
    return p


def create_holiday_docx():
    path = DOCS_DIR / "04_Holiday_List_2026_27.docx"
    doc = Document()
    add_docx_heading(doc, "DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", size=15)
    add_docx_heading(
        doc,
        "Circular Ref: DC/ADMIN/2026/05 | Issued Date: 01 Jul 2026 | Academic Holiday Calendar 2026-27",
        size=10,
        bold=False,
        color=(72, 101, 129),
    )
    add_docx_heading(doc, "1. Odd Semester Gazetted & Festival Holidays (2026)", size=12, color=(29, 78, 216))
    holidays_p1 = [
        ("Independence Day", "15 Aug 2026 (Saturday)"),
        ("Ganesh Chaturthi", "14 Sep 2026 (Monday)"),
        ("Gandhi Jayanti", "02 Oct 2026 (Friday)"),
        ("Dussehra Vacation", "19 Oct 2026 to 23 Oct 2026"),
        ("Diwali", "08 Nov 2026 (Sunday)"),
        ("Christmas", "25 Dec 2026 (Friday)"),
    ]
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Occasion"
    table.rows[0].cells[1].text = "Date(s)"
    for name, dt in holidays_p1:
        row = table.add_row().cells
        row[0].text = name
        row[1].text = dt

    doc.add_page_break()

    add_docx_heading(doc, "2. Winter Break, Spring Holidays & Summer Vacation (2026-27)", size=12, color=(29, 78, 216))
    doc.add_paragraph(
        "Winter Break Policy (Holiday Circular dated 01 Jul 2026): Winter break for students runs from "
        "Dec 24, 2026 to Jan 02, 2027. Regular classes reopen on Jan 04, 2027."
    )
    holidays_p2 = [
        ("Sankranti / Pongal Vacation", "13 Jan 2027 to 16 Jan 2027"),
        ("Republic Day", "26 Jan 2027 (Tuesday)"),
        ("Holi", "22 Mar 2027 (Monday)"),
        ("Ugadi", "08 Apr 2027 (Thursday)"),
        ("Summer Vacation", "18 May 2027 to 20 Jun 2027"),
    ]
    table2 = doc.add_table(rows=1, cols=2)
    table2.style = "Table Grid"
    table2.rows[0].cells[0].text = "Occasion"
    table2.rows[0].cells[1].text = "Date(s)"
    for name, dt in holidays_p2:
        row = table2.add_row().cells
        row[0].text = name
        row[1].text = dt

    doc.save(str(path))


def create_scholarship_notice_docx():
    path = DOCS_DIR / "06_Scholarship_and_Campus_Notice.docx"
    doc = Document()
    add_docx_heading(doc, "DEMO COLLEGE OF ENGINEERING & TECHNOLOGY", size=15)
    add_docx_heading(
        doc,
        "Circular Ref: DC/DSA/2026/22 | Issued Date: 02 Nov 2026 | Dean of Student Affairs",
        size=10,
        bold=False,
        color=(72, 101, 129),
    )
    add_docx_heading(doc, "1. Scholarships & Financial Aid (2026-27)", size=12, color=(29, 78, 216))
    doc.add_paragraph(
        "Dean's Merit Scholarship: The top 5% of students in each engineering branch who hold a CGPA of "
        "8.5 or above with zero backlogs are eligible for a 25% tuition fee waiver for the academic year."
    )
    doc.add_paragraph(
        "Need-Cum-Merit Financial Aid: Students whose annual family income is below Rs. 3,00,000 and who "
        "maintain a CGPA of 7.0 or above receive an annual financial grant of Rs. 20,000."
    )
    doc.add_paragraph(
        "Application Deadline: Completed applications with a valid income certificate and previous semester "
        "marksheet must be submitted to the Scholarship Cell (Room Admin-108) on or before November 30, 2026."
    )

    doc.add_page_break()

    add_docx_heading(doc, "2. Revised Campus Notices (Issued 02 Nov 2026)", size=12, color=(29, 78, 216))
    doc.add_paragraph(
        "Revised Winter Hostel Gate Curfew (Notice dated 02 Nov 2026): Due to winter safety guidelines, "
        "effective November 10, 2026, the main hostel gate closes at 9:00 PM on all days (both weekdays "
        "and weekends)."
    )
    doc.add_paragraph(
        "Revised College Reopening Date After Winter Break (Notice dated 02 Nov 2026): To prepare for the "
        "annual-day model exhibition, the college will reopen after winter break on Jan 06, 2027 "
        "(changed from Jan 04, 2027)."
    )
    doc.add_paragraph(
        "Anti-Ragging Helpline: Demo College enforces a zero-tolerance anti-ragging policy. Students can call "
        "the 24x7 toll-free helpline 1800-180-5522 or email antiragging@democollege.edu.example."
    )
    doc.save(str(path))


def main():
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    styles = build_styles()
    create_timetable_pdf(styles)
    create_exam_rules_pdf(styles)
    create_fee_schedule_pdf(styles)
    create_hostel_rules_pdf(styles)
    create_holiday_docx()
    create_scholarship_notice_docx()
    print(f"Generated 6 Demo College documents in {DOCS_DIR}")


if __name__ == "__main__":
    main()
