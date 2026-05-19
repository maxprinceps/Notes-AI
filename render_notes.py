"""
render_notes.py
Converts JSON notes from Claude API into a styled HTML file,
then exports it as a PDF using Playwright.
Matches the Multi Atoms PDF style closely.

Install dependencies:
    pip install playwright jinja2
    playwright install chromium
"""

import json
from jinja2 import Template
from playwright.sync_api import sync_playwright

# ── HTML Template ─────────────────────────────────────────────────────────────

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  /* ── Page setup: A4 portrait ── */
  @page {
    size: A4 portrait;
    margin: 0;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
    background: white;
    color: #1a1a1a;
  }

  /* ── Each topic starts on a new page ── */
  .topic-page {
    width: 210mm;
    min-height: 297mm;
    padding: 0;
    page-break-after: always;
    background: white;
    position: relative;
  }

  /* ── Grid background like Multi Atoms ── */
  .grid-bg {
    background-color: #ffffff;
    background-image:
      linear-gradient(#e8e8e8 1px, transparent 1px),
      linear-gradient(90deg, #e8e8e8 1px, transparent 1px);
    background-size: 20px 20px;
    padding: 14mm 12mm 10mm 12mm;
  }

  /* ── Header bar ── */
  .header-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #fff;
    border: 2px solid #1a1a1a;
    padding: 8px 16px;
    margin-bottom: 14px;
    font-weight: 700;
    font-size: 14px;
    letter-spacing: 1px;
  }

  .header-bar .subject { font-size: 13px; }
  .header-bar .unit-label {
    background: #f5a623;
    color: #fff;
    padding: 3px 12px;
    border-radius: 4px;
    font-size: 12px;
  }

  /* ── Topic title box ── */
  .topic-title {
    display: inline-block;
    border: 2px solid #1a1a1a;
    padding: 5px 16px;
    font-weight: 700;
    font-size: 15px;
    margin-bottom: 12px;
    background: white;
  }

  /* ── Definition box (orange) ── */
  .definition-box {
    background: #f5a623;
    color: #1a1a1a;
    padding: 12px 16px;
    border-radius: 4px;
    margin-bottom: 14px;
    font-size: 13px;
    line-height: 1.6;
  }

  .definition-box .def-label {
    font-weight: 700;
    font-size: 14px;
    display: block;
    margin-bottom: 4px;
  }

  /* ── Simple explanation box (light orange) ── */
  .explanation-box {
    background: #fff8ee;
    border-left: 4px solid #f5a623;
    padding: 10px 14px;
    margin-bottom: 14px;
    border-radius: 0 4px 4px 0;
    font-size: 12.5px;
    line-height: 1.6;
    color: #333;
  }

  /* ── Section header ── */
  .section-header {
    display: inline-block;
    border: 1.5px solid #1a1a1a;
    padding: 4px 14px;
    font-weight: 600;
    font-size: 12.5px;
    margin-bottom: 8px;
    margin-top: 4px;
    background: white;
    border-radius: 2px;
  }

  /* ── Key points list ── */
  .key-points {
    background: #eef6ff;
    border-radius: 4px;
    padding: 10px 14px 10px 28px;
    margin-bottom: 14px;
  }

  .key-points li {
    font-size: 12.5px;
    line-height: 1.7;
    color: #1a1a1a;
    margin-bottom: 2px;
  }

  /* ── Important terms table ── */
  .terms-table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 14px;
    font-size: 12px;
  }

  .terms-table th {
    background: #f5a623;
    color: #1a1a1a;
    font-weight: 600;
    padding: 6px 10px;
    text-align: left;
    border: 1px solid #e0960a;
  }

  .terms-table td {
    padding: 6px 10px;
    border: 1px solid #ddd;
    line-height: 1.5;
  }

  .terms-table tr:nth-child(even) td {
    background: #fffbf2;
  }

  .terms-table tr:nth-child(odd) td {
    background: #ffffff;
  }

  /* ── Example box ── */
  .example-box {
    background: #fff3e0;
    border-left: 4px solid #e67e00;
    padding: 10px 14px;
    margin-bottom: 14px;
    border-radius: 0 4px 4px 0;
    font-size: 12.5px;
    line-height: 1.6;
  }

  .example-box .ex-label {
    font-weight: 700;
    color: #e67e00;
    margin-bottom: 4px;
    display: block;
  }

  /* ── How it works steps ── */
  .steps-list {
    margin-bottom: 14px;
    padding-left: 0;
    list-style: none;
  }

  .steps-list li {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 6px;
    font-size: 12.5px;
    line-height: 1.6;
  }

  .step-num {
    background: #f5a623;
    color: white;
    font-weight: 700;
    font-size: 11px;
    min-width: 22px;
    height: 22px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 1px;
  }

  /* ── Mermaid flowchart container ── */
  .flowchart-container {
    background: white;
    border: 1px solid #ddd;
    border-radius: 4px;
    padding: 12px;
    margin-bottom: 14px;
    text-align: center;
    min-height: 80px;
  }

  /* ── Exam questions box (red) ── */
  .exam-box {
    background: #c0392b;
    color: white;
    padding: 14px 16px;
    border-radius: 4px;
    margin-top: 14px;
    page-break-inside: avoid;
  }

  .exam-box .exam-title {
    font-weight: 700;
    font-size: 14px;
    text-align: center;
    margin-bottom: 10px;
    letter-spacing: 0.5px;
  }

  .exam-box .exam-section {
    font-weight: 600;
    font-size: 12.5px;
    margin-bottom: 4px;
    margin-top: 8px;
  }

  .exam-box ol {
    padding-left: 18px;
    font-size: 12px;
    line-height: 1.7;
  }

  .exam-box ol li { margin-bottom: 2px; }

  /* ── Unit badge ── */
  .unit-badge {
    background: #e74c3c;
    color: white;
    display: inline-block;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: 600;
    border-radius: 2px;
    margin-bottom: 8px;
  }

  /* ── Mermaid styling overrides ── */
  .mermaid svg { max-width: 100%; height: auto; }
</style>

<!-- Mermaid for auto flowcharts -->
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
  mermaid.initialize({
    startOnLoad: true,
    theme: 'default',
    flowchart: { useMaxWidth: true, htmlLabels: true },
    themeVariables: {
      primaryColor: '#f5a623',
      primaryTextColor: '#1a1a1a',
      primaryBorderColor: '#e0960a',
      lineColor: '#666',
      secondaryColor: '#fff8ee',
      tertiaryColor: '#eef6ff'
    }
  });
</script>
</head>
<body>

{% for note in notes %}
<div class="topic-page grid-bg">

  <!-- Header -->
  <div class="header-bar">
    <span class="subject">{{ subject | upper }}</span>
    <span>ONE SHOT</span>
    <span class="unit-label">UNIT-{{ loop.index }}</span>
  </div>

  <!-- Topic title -->
  <div class="topic-title">{{ loop.index }}. {{ note.topic | upper }}</div>

  <!-- Definition -->
  <div class="definition-box">
    <span class="def-label">📌 Definition</span>
    {{ note.definition }}
  </div>

  <!-- Simple explanation -->
  <div class="section-header">💡 Simple Explanation</div>
  <div class="explanation-box">
    {{ note.simple_explanation }}
  </div>

  <!-- Key points -->
  <div class="section-header">🧠 Key Points</div>
  <ul class="key-points">
    {% for point in note.key_points %}
    <li>{{ point }}</li>
    {% endfor %}
  </ul>

  <!-- How it works steps -->
  {% if note.how_it_works %}
  <div class="section-header">🔧 How It Works</div>
  <ul class="steps-list">
    {% for step in note.how_it_works %}
    <li>
      <span class="step-num">{{ loop.index }}</span>
      <span>{{ step }}</span>
    </li>
    {% endfor %}
  </ul>
  {% endif %}

  <!-- Auto flowchart using Mermaid -->
  <div class="section-header">📊 Flowchart</div>
  <div class="flowchart-container">
    <div class="mermaid">
{{ note.mermaid_diagram }}
    </div>
  </div>

  <!-- Real example -->
  <div class="section-header">📍 Real-World Example</div>
  <div class="example-box">
    <span class="ex-label">💡 Example:</span>
    {{ note.real_example }}
  </div>

  <!-- Important terms table -->
  {% if note.important_terms %}
  <div class="section-header">📖 Important Terms</div>
  <table class="terms-table">
    <thead>
      <tr>
        <th style="width:35%">Term</th>
        <th>Meaning</th>
      </tr>
    </thead>
    <tbody>
      {% for item in note.important_terms %}
      <tr>
        <td><strong>{{ item.term }}</strong></td>
        <td>{{ item.meaning }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% endif %}

  <!-- Exam questions -->
  <div class="exam-box">
    <div class="exam-title">Expected Exam Questions (PYQ Style)</div>
    <div class="exam-section">🔹 Short Answer (2 Marks)</div>
    <ol>
      {% for q in note.exam_questions_short %}
      <li>{{ q }}</li>
      {% endfor %}
    </ol>
    <div class="exam-section">🔹 Long Answer (7 Marks)</div>
    <ol>
      {% for q in note.exam_questions_long %}
      <li>{{ q }}</li>
      {% endfor %}
    </ol>
  </div>

</div>
{% endfor %}

</body>
</html>
"""

# ── Mermaid diagram generator ─────────────────────────────────────────────────

def generate_mermaid(note: dict) -> str:
    """
    Auto-generates a Mermaid flowchart from the topic's key points.
    Claude will generate this properly — this is a fallback builder.
    """
    topic = note["topic"]
    key_points = note.get("key_points", [])[:4]  # max 4 nodes to keep it clean

    lines = ["flowchart TD"]
    lines.append(f'    A["{topic}"]')

    node_ids = ["B", "C", "D", "E"]
    for i, point in enumerate(key_points):
        # Truncate long labels for cleaner diagram
        label = point[:40] + "..." if len(point) > 40 else point
        label = label.replace('"', "'")
        lines.append(f'    A --> {node_ids[i]}["{label}"]')

    return "\n".join(lines)


# ── Main renderer ─────────────────────────────────────────────────────────────

def render_notes_to_pdf(notes_json: dict, output_path: str = "notes.pdf"):
    """
    Takes the JSON output from your FastAPI backend and renders it to PDF.

    Args:
        notes_json: dict with keys "subject" and "notes" (list of topic dicts)
        output_path: where to save the PDF
    """
    subject = notes_json["subject"]
    notes = notes_json["notes"]

    # Add mermaid diagram to each note
    for note in notes:
        note["mermaid_diagram"] = generate_mermaid(note)

    # Render HTML
    template = Template(HTML_TEMPLATE)
    html_content = template.render(subject=subject, notes=notes)

    # Save HTML for debugging (optional)
    with open("debug_output.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    print("HTML saved to debug_output.html — open in browser to preview")

    # Convert to PDF using Playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        # Load HTML content
        page.set_content(html_content, wait_until="networkidle")

        # Wait for Mermaid diagrams to render
        page.wait_for_timeout(2000)

        # Export as A4 portrait PDF
        page.pdf(
            path=output_path,
            format="A4",
            print_background=True,
            margin={
                "top": "0mm",
                "bottom": "0mm",
                "left": "0mm",
                "right": "0mm"
            }
        )

        browser.close()

    print(f"PDF saved to: {output_path}")


# ── Test with sample data ─────────────────────────────────────────────────────

if __name__ == "__main__":

    # Sample data — replace this with actual output from your FastAPI backend
    sample_notes = {
        "subject": "Cyber Forensics Analysis",
        "notes": [
            {
                "topic": "Cyber Space",
                "definition": "Cyber Space is a virtual, non-physical space formed by the global network of computers, mobile devices, servers, software, and digital communication technologies where all online activities occur.",
                "simple_explanation": "Think of cyber space as a giant invisible world that lives inside and between computers. Just like you can walk around in the physical world, people, companies, and governments interact in this digital world — sending messages, doing banking, sharing files.",
                "key_points": [
                    "Global network of interconnected computers and devices",
                    "Enables real-time communication across the world",
                    "Backbone of banking, education, healthcare and commerce",
                    "Has no physical boundaries or geographic limits",
                    "Vulnerable to cyber attacks, hacking and data theft"
                ],
                "real_example": "When you use PhonePe to pay at a shop in Delhi, your transaction travels through cyber space — from your phone, through servers, to the shopkeeper's bank in seconds.",
                "how_it_works": [
                    "Your device connects to the internet via a network provider",
                    "Data is broken into packets and sent through routers",
                    "Packets travel across global server infrastructure",
                    "Destination device receives and reassembles the data"
                ],
                "important_terms": [
                    {"term": "Network", "meaning": "Group of connected computers that can share data"},
                    {"term": "Server", "meaning": "A powerful computer that stores and serves data to other computers"},
                    {"term": "Protocol", "meaning": "Set of rules that govern how data is transmitted (e.g. HTTP, TCP/IP)"},
                    {"term": "IP Address", "meaning": "Unique number identifying each device on a network"}
                ],
                "exam_questions_short": [
                    "Define Cyber Space. Give any two examples.",
                    "What are the key features of Cyber Space?",
                    "Why is Cyber Space important for modern society?"
                ],
                "exam_questions_long": [
                    "Explain the concept of Cyber Space in detail. Discuss its features, importance, and risks.",
                    "What are the technical components of Cyber Space? Explain each with examples."
                ]
            }
        ]
    }

    render_notes_to_pdf(sample_notes, output_path="sample_notes.pdf")