"""
render_notes.py — Updated
Fixes:
  1. Vibrant colors matching Multi Atoms style
  2. Smart Mermaid diagrams — hierarchy/process/comparison based on topic content
"""

import json
from jinja2 import Template
from playwright.sync_api import sync_playwright

# ── Mermaid generator — smart, topic-aware ────────────────────────────────────

def build_mermaid(diagram_type: str, diagram_data: list) -> str:
    """
    Converts structured diagram_data from Claude into Mermaid syntax.
    Supports hierarchy, process, and comparison diagram types.
    """
    if not diagram_data or diagram_type == "none":
        return ""

    lines = []

    if diagram_type == "hierarchy":
        lines.append("flowchart TD")
        # Style the root node differently
        lines.append(f'    classDef root fill:#e67e00,stroke:#c0640a,color:#fff,font-weight:bold')
        lines.append(f'    classDef child fill:#fff8ee,stroke:#f5a623,color:#1a1a1a')
        lines.append(f'    classDef grandchild fill:#eef6ff,stroke:#3498db,color:#1a1a1a')

        # First pass: define all nodes with labels
        for node in diagram_data:
            nid = node["id"]
            label = node["label"].replace('"', "'")
            lines.append(f'    {nid}["{label}"]')

        # Second pass: create connections
        for node in diagram_data:
            nid = node["id"]
            for child_id in node.get("children", []):
                lines.append(f'    {nid} --> {child_id}')

        # Apply styles
        lines.append(f'    class A root')
        # Children of root get child style, rest get grandchild
        root = next((n for n in diagram_data if n["id"] == "A"), None)
        if root:
            child_ids = root.get("children", [])
            for node in diagram_data:
                if node["id"] in child_ids:
                    lines.append(f'    class {node["id"]} child')
                elif node["id"] != "A":
                    lines.append(f'    class {node["id"]} grandchild')

    elif diagram_type == "process":
        lines.append("flowchart LR")
        lines.append(f'    classDef step fill:#f5a623,stroke:#e67e00,color:#1a1a1a,font-weight:bold')

        # First pass: define all nodes with labels
        for node in diagram_data:
            nid = node["id"]
            label = node["label"].replace('"', "'")
            lines.append(f'    {nid}["{label}"]')

        # Second pass: create connections and apply styles
        for node in diagram_data:
            nid = node["id"]
            for child_id in node.get("children", []):
                lines.append(f'    {nid} --> {child_id}')
            lines.append(f'    class {nid} step')

    elif diagram_type == "comparison":
        lines.append("flowchart TD")
        lines.append(f'    classDef root fill:#e67e00,stroke:#c0640a,color:#fff,font-weight:bold')
        lines.append(f'    classDef left fill:#fff8ee,stroke:#f5a623,color:#1a1a1a')
        lines.append(f'    classDef right fill:#eef6ff,stroke:#3498db,color:#1a1a1a')
        lines.append(f'    classDef detail fill:#f9f9f9,stroke:#ccc,color:#333')

        root = next((n for n in diagram_data if n["id"] == "A"), None)
        left_id = root["children"][0] if root and len(root.get("children", [])) > 0 else None
        right_id = root["children"][1] if root and len(root.get("children", [])) > 1 else None

        # First pass: define all nodes with labels
        for node in diagram_data:
            nid = node["id"]
            label = node["label"].replace('"', "'")
            lines.append(f'    {nid}["{label}"]')

        # Second pass: create connections
        for node in diagram_data:
            nid = node["id"]
            for child_id in node.get("children", []):
                lines.append(f'    {nid} --> {child_id}')

        lines.append(f'    class A root')
        if left_id:
            lines.append(f'    class {left_id} left')
        if right_id:
            lines.append(f'    class {right_id} right')

    return "\n".join(lines)


# ── HTML Template — vibrant Multi Atoms style ─────────────────────────────────

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  @page { size: A4 portrait; margin: 0; }
  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
    background: white;
    color: #1a1a1a;
  }

  /* ── Page ── */
  .topic-page {
    width: 210mm;
    min-height: 297mm;
    padding: 0;
    page-break-after: always;
    background: white;
  }

  /* ── Grid background — crisp like Multi Atoms ── */
  .grid-bg {
    background-color: #f9f9f9;
    background-image:
      linear-gradient(rgba(180,180,180,0.4) 1px, transparent 1px),
      linear-gradient(90deg, rgba(180,180,180,0.4) 1px, transparent 1px);
    background-size: 18px 18px;
    padding: 12mm 12mm 10mm 12mm;
  }

  /* ── Header bar — bold, strong ── */
  .header-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #ffffff;
    border: 2.5px solid #1a1a1a;
    padding: 9px 18px;
    margin-bottom: 12px;
    font-weight: 800;
    font-size: 13.5px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
  }

  .unit-badge {
    background: #f5a623;
    color: #1a1a1a;
    font-weight: 800;
    padding: 3px 14px;
    border-radius: 3px;
    font-size: 12px;
    letter-spacing: 1px;
  }

  /* ── Topic title ── */
  .topic-title {
    display: inline-block;
    border: 2px solid #1a1a1a;
    padding: 5px 16px;
    font-weight: 800;
    font-size: 15px;
    margin-bottom: 12px;
    background: white;
    border-radius: 2px;
    letter-spacing: 0.5px;
  }

  /* ── Definition box — deep vibrant orange ── */
  .definition-box {
    background: #f5a623;
    color: #1a1a1a;
    padding: 13px 16px;
    border-radius: 4px;
    margin-bottom: 12px;
    font-size: 13px;
    line-height: 1.7;
    border: 1.5px solid #e0900a;
    font-weight: 500;
  }

  .definition-box strong {
    display: block;
    font-size: 13.5px;
    font-weight: 800;
    margin-bottom: 5px;
  }

  /* ── Explanation box — warm light ── */
  .explanation-box {
    background: #fffaf0;
    border-left: 5px solid #f5a623;
    padding: 10px 14px;
    margin-bottom: 12px;
    font-size: 12.5px;
    line-height: 1.7;
    color: #2c2c2c;
    border-radius: 0 4px 4px 0;
  }

  /* ── Section header — strong bordered ── */
  .section-header {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    border: 1.5px solid #1a1a1a;
    padding: 4px 14px;
    font-weight: 700;
    font-size: 12.5px;
    margin-bottom: 7px;
    margin-top: 4px;
    background: white;
    border-radius: 3px;
  }

  /* ── Key points — strong blue tint ── */
  .key-points {
    background: #e8f4fd;
    border-radius: 4px;
    padding: 10px 14px 10px 30px;
    margin-bottom: 12px;
    border: 1px solid #aed6f1;
  }

  .key-points li {
    font-size: 12.5px;
    line-height: 1.75;
    color: #1a1a1a;
    margin-bottom: 1px;
    font-weight: 500;
  }

  /* ── Steps — numbered circles ── */
  .steps-list {
    list-style: none;
    margin-bottom: 12px;
    padding: 0;
  }

  .steps-list li {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 7px;
    font-size: 12.5px;
    line-height: 1.65;
  }

  .step-num {
    background: #e67e00;
    color: white;
    font-weight: 800;
    font-size: 11px;
    min-width: 24px;
    height: 24px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    margin-top: 1px;
    box-shadow: 0 1px 3px rgba(230,126,0,0.4);
  }

  /* ── Diagram box ── */
  .diagram-box {
    background: white;
    border: 1.5px solid #ddd;
    border-radius: 4px;
    padding: 14px 10px;
    margin-bottom: 12px;
    text-align: center;
    min-height: 90px;
  }

  .diagram-title {
    font-weight: 700;
    font-size: 12px;
    color: #e67e00;
    margin-bottom: 8px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  /* ── Terms table — vivid ── */
  .terms-table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 12px;
    font-size: 12px;
  }

  .terms-table thead tr th {
    background: #e67e00;
    color: #ffffff;
    font-weight: 700;
    padding: 7px 11px;
    text-align: left;
    font-size: 12.5px;
    border: 1px solid #c0640a;
  }

  .terms-table tbody tr:nth-child(odd) td {
    background: #fffbf2;
  }

  .terms-table tbody tr:nth-child(even) td {
    background: #fff8e8;
  }

  .terms-table td {
    padding: 6px 11px;
    border: 1px solid #f0d090;
    line-height: 1.55;
    vertical-align: top;
  }

  .terms-table td:first-child {
    font-weight: 700;
    color: #c0640a;
  }

  /* ── Example box — warm orange ── */
  .example-box {
    background: #fff3cd;
    border-left: 5px solid #e67e00;
    padding: 10px 14px;
    margin-bottom: 12px;
    border-radius: 0 4px 4px 0;
    font-size: 12.5px;
    line-height: 1.7;
    border-top: 1px solid #f5d78a;
    border-bottom: 1px solid #f5d78a;
    border-right: 1px solid #f5d78a;
  }

  .example-label {
    font-weight: 800;
    color: #e67e00;
    margin-bottom: 4px;
    font-size: 13px;
  }

  /* ── Exam box — deep vivid red ── */
  .exam-box {
    background: #c0392b;
    color: #ffffff;
    padding: 14px 18px;
    border-radius: 4px;
    margin-top: 14px;
    border: 2px solid #a93226;
    page-break-inside: avoid;
  }

  .exam-title {
    font-weight: 800;
    font-size: 14px;
    text-align: center;
    margin-bottom: 10px;
    letter-spacing: 0.5px;
    border-bottom: 1.5px solid rgba(255,255,255,0.3);
    padding-bottom: 8px;
  }

  .exam-section-label {
    font-weight: 700;
    font-size: 12.5px;
    margin: 8px 0 4px 0;
    color: #ffd5d0;
    display: flex;
    align-items: center;
    gap: 5px;
  }

  .exam-box ol {
    padding-left: 18px;
    font-size: 12px;
    line-height: 1.75;
  }

  .exam-box ol li { margin-bottom: 2px; }

  /* ── Mermaid overrides ── */
  .mermaid { display: inline-block; max-width: 100%; }
  .mermaid svg { max-width: 100% !important; height: auto !important; }
</style>

<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
  mermaid.initialize({
    startOnLoad: true,
    theme: 'base',
    flowchart: { useMaxWidth: true, htmlLabels: true, curve: 'basis' },
    themeVariables: {
      fontSize: '13px',
      fontFamily: 'Segoe UI, Arial, sans-serif'
    }
  });
</script>
</head>
<body>

{% for note in notes %}
<div class="topic-page grid-bg">

  <!-- Header -->
  <div class="header-bar">
    <span>{{ subject | upper }}</span>
    <span>ONE SHOT</span>
    <span class="unit-badge">UNIT-{{ loop.index }}</span>
  </div>

  <!-- Topic title -->
  <div class="topic-title">{{ loop.index }}. {{ note.topic | upper }}</div>

  <!-- Definition -->
  <div class="definition-box">
    <strong>📌 Definition</strong>
    {{ note.definition }}
  </div>

  <!-- Simple explanation -->
  <div class="section-header">💡 Simple Explanation</div>
  <div class="explanation-box">{{ note.simple_explanation }}</div>

  <!-- Key points -->
  <div class="section-header">🧠 Key Points</div>
  <ul class="key-points">
    {% for point in note.key_points %}
    <li>• {{ point }}</li>
    {% endfor %}
  </ul>

  <!-- How it works -->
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

  <!-- Smart flowchart — only if diagram exists -->
  {% if note.mermaid_code %}
  <div class="section-header">📊 {{ note.diagram_title }}</div>
  <div class="diagram-box">
    <div class="mermaid">
{{ note.mermaid_code }}
    </div>
  </div>
  {% endif %}

  <!-- Real example -->
  <div class="section-header">📍 Real-World Example</div>
  <div class="example-box">
    <div class="example-label">💡 Example:</div>
    {{ note.real_example }}
  </div>

  <!-- Important terms -->
  {% if note.important_terms %}
  <div class="section-header">📖 Important Terms</div>
  <table class="terms-table">
    <thead>
      <tr>
        <th style="width:32%">Term</th>
        <th>Meaning</th>
      </tr>
    </thead>
    <tbody>
      {% for item in note.important_terms %}
      <tr>
        <td>{{ item.term }}</td>
        <td>{{ item.meaning }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% endif %}

  <!-- Exam questions -->
  <div class="exam-box">
    <div class="exam-title">⭐ Expected Exam Questions (PYQ Style)</div>
    <div class="exam-section-label">🔹 Short Answer Type (2 Marks)</div>
    <ol>
      {% for q in note.exam_questions_short %}
      <li>{{ q }}</li>
      {% endfor %}
    </ol>
    <div class="exam-section-label">🔹 Long Answer Type (7 Marks)</div>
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

# ── Renderer ──────────────────────────────────────────────────────────────────

def render_notes_to_pdf(notes_json: dict, output_path: str = "notes.pdf"):
    subject = notes_json["subject"]
    notes = notes_json["notes"]

    # Build Mermaid code for each note
    for note in notes:
        note["mermaid_code"] = build_mermaid(
            note.get("diagram_type", "none"),
            note.get("diagram_data", [])
        )

    template = Template(HTML_TEMPLATE)
    html_content = template.render(subject=subject, notes=notes)

    # Save HTML for preview
    with open("debug_output.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    print("Preview saved → debug_output.html")

    # Convert to PDF
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html_content, wait_until="networkidle")
        page.wait_for_timeout(2500)  # wait for Mermaid to render
        page.pdf(
            path=output_path,
            format="A4",
            print_background=True,
            margin={"top": "0mm", "bottom": "0mm", "left": "0mm", "right": "0mm"}
        )
        browser.close()

    print(f"PDF saved → {output_path}")


# ── Test data with correct diagram_data ──────────────────────────────────────

if __name__ == "__main__":
    sample = {
        "subject": "Cyber Forensics Analysis",
        "notes": [
            {
                "topic": "Cyber Crime",
                "definition": "Cyber Crime refers to any illegal activity that involves a computer, network, or digital device — either as a tool, target, or both. It includes hacking, data theft, phishing, and attacks on national infrastructure.",
                "simple_explanation": "Think of cyber crime like real-world crime, but happening in the digital world. Just like a thief can steal your wallet physically, a cyber criminal can steal your bank details, passwords, or even shut down an entire hospital's computers — all without ever leaving their room.",
                "key_points": [
                    "Involves computers, networks, or digital devices",
                    "Can be committed from anywhere in the world anonymously",
                    "Classified into crimes against individuals, property, government, and society",
                    "Governed in India under the IT Act 2000",
                    "Growing rapidly with increasing internet penetration"
                ],
                "real_example": "During IPL 2023, several illegal betting apps operating on Telegram collected crores from users — this is cyber crime against society (illegal gambling), investigated by Cyber Crime cells across India.",
                "how_it_works": [
                    "Criminal identifies a target — person, organization, or government system",
                    "Uses digital tools — malware, phishing links, fake websites",
                    "Gains unauthorized access or deceives the victim",
                    "Extracts money, data, or causes damage, often anonymously via VPN"
                ],
                "important_terms": [
                    {"term": "Hacking", "meaning": "Unauthorized access to a computer system or network"},
                    {"term": "Phishing", "meaning": "Tricking users into revealing personal info via fake websites or emails"},
                    {"term": "Malware", "meaning": "Malicious software designed to damage or gain access to systems"},
                    {"term": "Ransomware", "meaning": "Malware that locks your files and demands money to unlock them"}
                ],
                "diagram_type": "hierarchy",
                "diagram_title": "Classification of Cyber Crime",
                "diagram_data": [
                    {"id": "A", "label": "Cyber Crime", "children": ["B", "C", "D", "E"]},
                    {"id": "B", "label": "Against Individuals", "children": ["F", "G"]},
                    {"id": "C", "label": "Against Property", "children": ["H", "I"]},
                    {"id": "D", "label": "Against Government", "children": []},
                    {"id": "E", "label": "Against Society", "children": []},
                    {"id": "F", "label": "Cyber Stalking", "children": []},
                    {"id": "G", "label": "Identity Theft", "children": []},
                    {"id": "H", "label": "Data Theft", "children": []},
                    {"id": "I", "label": "Ransomware", "children": []}
                ],
                "exam_questions_short": [
                    "Define Cyber Crime. Write its types.",
                    "What is the difference between hacking and phishing?",
                    "Name any two laws that deal with cyber crime in India."
                ],
                "exam_questions_long": [
                    "Explain various types of cyber crimes with suitable examples.",
                    "Discuss the classification of cyber crime and explain each category with real-world examples."
                ]
            }
        ]
    }

    render_notes_to_pdf(sample, "sample_notes.pdf")