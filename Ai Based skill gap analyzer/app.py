from flask import Flask, render_template, request, send_file
import os

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import requests

from myutils import extract_text, preprocess
from model import (
    extract_skills,
    match_top_jobs,
    skill_gap,
    calculate_ats_score,
    career_suggestions,
    learning_recommendations
)

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


app = Flask(__name__)   


report_data = {}

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("static", exist_ok=True)



def fetch_jobs(role):
    APP_ID = "your_app_id"
    APP_KEY = "your_app_key"

    url = f"https://api.adzuna.com/v1/api/jobs/in/search/1?app_id={APP_ID}&app_key={APP_KEY}&what={role}"

    try:
        res = requests.get(url)
        data = res.json()

        jobs = []
        for job in data.get("results", [])[:5]:
            jobs.append({
                "title": job.get("title"),
                "company": job.get("company", {}).get("display_name"),
                "location": job.get("location", {}).get("display_name"),
                "url": job.get("redirect_url")
            })

        return jobs
    except:
        return []


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":

        file = request.files["resume"]
        if file.filename == "":
            return render_template("index.html", error="Upload file")

        path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(path)

        text = extract_text(path)
        clean = preprocess(text)

        skills = extract_skills(clean)
        if not skills:
            return render_template("index.html", error="No skills detected")

        skills_text = " ".join(skills)

        top_jobs = match_top_jobs(skills_text, skills)
        best_job = top_jobs[0][0]

        missing = skill_gap(skills, best_job)
        matched = list(set(skills) - set(missing))

        
        score = calculate_ats_score(clean, skills, best_job)

        careers = career_suggestions(top_jobs)
        learning = learning_recommendations(missing)

    
        names = [j for j, s in top_jobs]
        scores = [s for j, s in top_jobs]

        plt.figure()
        plt.bar(names, scores)
        plt.xlabel("Jobs")
        plt.ylabel("Score")
        plt.title("Top Job Matches")

        graph_path = "static/graph.png"
        plt.savefig(graph_path)
        plt.close()
graph_path = "static/graph.png"
plt.savefig(graph_path)
plt.close()

global report_data

report_data = {
    "skills": skills,
    "matched": matched,
    "missing": missing,
    "score": score
}

real_jobs = fetch_jobs(best_job)

return render_template(
    "index.html",
    skills=skills,
    top_jobs=top_jobs,
    missing=missing,
    matched=matched,
    score=score,
    careers=careers,
    learning=learning,
    graph=graph_path,
    real_jobs=real_jobs
)

    return render_template("index.html")


@app.route('/download')
def download():

    global report_data

    if not report_data:
        return "Please analyze a resume first."

    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "AI Resume Analysis Report", ln=True)

    pdf.ln(10)

    pdf.set_font("Arial", size=12)

    pdf.multi_cell(
        0,
        8,
        f"""
ATS Score: {report_data['score']}%

Skills:
{', '.join(report_data['skills'])}

Matched Skills:
{', '.join(report_data['matched'])}

Missing Skills:
{', '.join(report_data['missing'])}
"""
    )

    pdf.output("report.pdf")

    return send_file(
        "report.pdf",
        as_attachment=True
    )
if __name__ == "__main__":
    app.run(debug=True)